"""Direct Firestore setup/teardown for quest-access scenarios (bans, stale grants) shared by iOS and web.
Mirrors the restriction schema in rvsite's backend/lib/restrictionUtils.js; needs firebase_init (randezvous-qa)."""
import hashlib
import json
from contextlib import contextmanager
import time
from datetime import datetime, timedelta, timezone

import firebase_admin
from firebase_admin import auth as fb_auth, firestore, storage

QA_PROJECT = "randezvous-qa"
QA_BUCKET = "randezvous-qa.firebasestorage.app"


def _require_qa():
    """Guards the helpers that delete or overwrite data: they only run against the QA project."""
    project = firebase_admin.get_app().project_id
    if project != QA_PROJECT:
        raise RuntimeError(f"Refusing to change data: Admin app is on '{project}', not '{QA_PROJECT}'.")


def clear_stale_grant(email, qid):
    """Deletes any leftover questGrants doc so it doesn't skip the ban check on /join (which is idempotent)."""
    uid = fb_auth.get_user_by_email(email).uid
    firestore.client().collection("Users").document(uid).collection("questGrants").document(qid).delete()


def restrict_user(email, org_id, level="quest", qid=None, expires_in=None, doc_id=None,
                  reason="Automated test restriction"):
    """Creates a restriction as if an org admin banned `email`, and returns the restricted doc's id.

    level: "quest" (needs `qid`) or "org". expires_in: None for no end date, else a timedelta from now
    (negative = already expired). doc_id: key the doc under another uid, to model a banned person who
    re-registered with the same email; the join check also matches on `targetEmail`."""
    if level == "quest" and not qid:
        raise ValueError("A quest-level restriction needs qid")
    doc_id = doc_id or fb_auth.get_user_by_email(email).uid
    data = {
        "restrictionLevel": level,
        "endDate": None if expires_in is None else datetime.now(timezone.utc) + expires_in,
        "internalReason": "",
        "externalReason": reason,
        "targetEmail": email.strip().lower(),
        "bannedAt": firestore.SERVER_TIMESTAMP,
        "bannedBy": "automation",
    }
    if level == "quest":
        data["questId"] = qid
    firestore.client().collection("Organizations").document(org_id).collection("restricted").document(doc_id).set(data)
    return doc_id


def ban_user_from_quest(email, org_id, qid, reason="Automated test restriction"):
    """A permanent quest-level restriction for `email`; returns the uid it is keyed under."""
    return restrict_user(email, org_id, level="quest", qid=qid, reason=reason)


def unban_user(org_id, uid):
    firestore.client().collection("Organizations").document(org_id).collection("restricted").document(uid).delete()


def has_quest_grant(email, qid):
    """True if `email` has a questGrants doc for `qid`, which /api/quest/join writes only after its checks pass."""
    uid = fb_auth.get_user_by_email(email).uid
    return firestore.client().collection("Users").document(uid).collection("questGrants").document(qid).get().exists


def user_uid(email):
    return fb_auth.get_user_by_email(email).uid


def create_user_without_username(email, password):
    """Creates an email/password account with no username, as a brand-new sign-up has before it picks one."""
    _require_qa()
    delete_user_by_email(email)
    return fb_auth.create_user(email=email, password=password).uid


@contextmanager
def _temporary_user(email, uid, username, create):
    """Clears any earlier account on `email` or `uid` with its leftover quest data, calls `create()`, writes the Users doc
    with `username`, and removes it all on exit. Fixed test uids are reused, so stale data would carry over between runs."""
    _require_qa()
    delete_user_by_email(email, uid)
    create()
    firestore.client().collection("Users").document(uid).set(
        {"username": username, "uid": uid, "email": email, "lastUpdated": firestore.SERVER_TIMESTAMP}, merge=True)
    try:
        yield uid
    finally:
        delete_user_by_email(email, uid)


def temporary_google_domain_user(email, password, uid, username):
    """An account that signs in with email and password but also lists a fake `google.com` provider entry on `email`,
    so an app that checks the provider's domain (iOS) accepts it without Google's sign-in screen.
    The password hash is SHA-256 of salt + password."""
    salt = b"qa-fake-google-salt"

    def create():
        record = fb_auth.ImportUserRecord(
            uid=uid, email=email, email_verified=True, display_name=f"QA {username}",
            password_hash=hashlib.sha256(salt + password.encode()).digest(), password_salt=salt,
            provider_data=[fb_auth.UserProvider(uid=f"qa-google-{uid}", provider_id="google.com", email=email,
                                                display_name=f"QA {username}")])
        result = fb_auth.import_users([record], hash_alg=fb_auth.UserImportHash.sha256(rounds=1))
        if result.failure_count:
            raise RuntimeError(f"Could not create {email}: {[e.reason for e in result.errors]}")

    return _temporary_user(email, uid, username, create)


def temporary_password_user(email, password, uid, username, verified=True):
    """An ordinary email/password account with a username (email confirmed unless verified=False)."""
    return _temporary_user(email, uid, username, lambda: fb_auth.create_user(
        uid=uid, email=email, password=password, email_verified=verified, display_name=f"QA {username}"))


def clear_quest_residue(uid):
    """Deletes the uid's QuestHist and questGrants docs and its leaderboard row in every org; keeps Users/{uid}.
    A leftover grant makes the join skip its checks; a leftover leaderboard row makes points add up across runs."""
    _require_qa()
    db = firestore.client()
    user_ref = db.collection("Users").document(uid)
    for subcollection in ("QuestHist", "questGrants"):
        for doc in user_ref.collection(subcollection).list_documents():
            doc.delete()
    for org in db.collection("Organizations").list_documents():
        org.collection("leaders").document(uid).delete()


def delete_user_by_email(email, uid=None):
    """Removes the account on `email` (and any account on `uid`), its Users doc and its quest residue, if present."""
    _require_qa()
    uids = {uid} if uid else set()
    try:
        uids.add(fb_auth.get_user_by_email(email).uid)
    except fb_auth.UserNotFoundError:
        pass
    for u in uids:
        clear_quest_residue(u)
        firestore.client().collection("Users").document(u).delete()
        try:
            fb_auth.delete_user(u)
        except fb_auth.UserNotFoundError:
            pass


@contextmanager
def edited_quest(org_id, qid, **fields):
    """Temporarily sets top-level fields on a QA quest doc and always puts the originals back.
    A field the quest didn't have is deleted again, not left as null.
    Edit before the browser loads the quest: rvsite caches quest definitions per server process."""
    _require_qa()
    ref = firestore.client().collection("Organizations").document(org_id).collection("quests").document(qid)
    original = ref.get().to_dict() or {}
    ref.update(fields)
    try:
        yield
    finally:
        ref.update({k: original[k] if k in original else firestore.DELETE_FIELD for k in fields})


def _join_secret_ref(org_id, qid):
    # rvsite/functions joinSecretRef: a server-only doc under the quest
    return (firestore.client().collection("Organizations").document(org_id)
            .collection("quests").document(qid).collection("private").document("joinPassword"))


def set_join_password(org_id, qid, password):
    """Stores `password` as the quest's join password: plain `{value}` in the server-only doc, which the backend compares trimmed and case-insensitively."""
    _require_qa()
    _join_secret_ref(org_id, qid).set({"value": password, "updatedAt": firestore.SERVER_TIMESTAMP, "updatedBy": "automation"})


def clear_join_password_attempts(org_id, qid):
    """Deletes the per-user wrong-password counters, so the 10-guess lockout never carries over between tests."""
    _require_qa()
    for doc in _join_secret_ref(org_id, qid).collection("attempts").list_documents():
        doc.delete()


@contextmanager
def join_password(org_id, qid, password):
    """Temporarily protects a QA quest with a join password (hasJoinPassword on the quest doc, its value in the quest's private/joinPassword doc),
    then restores the quest and its secret doc and clears the wrong-guess counters.
    Enter it before the browser loads the quest: rvsite caches quest definitions per server process."""
    _require_qa()
    original = _join_secret_ref(org_id, qid).get()
    clear_join_password_attempts(org_id, qid)
    try:
        set_join_password(org_id, qid, password)
        with edited_quest(org_id, qid, hasJoinPassword=True):
            yield
    finally:
        clear_join_password_attempts(org_id, qid)
        if original.exists:
            _join_secret_ref(org_id, qid).set(original.to_dict())
        else:
            _join_secret_ref(org_id, qid).delete()


def grant_quest_access(email, org_id, qid):
    """Writes the questGrants doc a successful join leaves, so the user counts as a member of `qid`."""
    _require_qa()
    uid = fb_auth.get_user_by_email(email).uid
    firestore.client().collection("Users").document(uid).collection("questGrants").document(qid).set({
        "grantedAt": firestore.SERVER_TIMESTAMP,
        "questPath": {"questType": "organization", "orgId": org_id, "uid": None, "qid": qid},
    })


def preload_progress(email, org_id, qid, completed_ids):
    """Gives `email` a grant and finished activities on `qid`, as if they were completed while it was active.
    completed_ids maps typeKey ("honor challenge:1000") to "<qid>-<activityId>"."""
    grant_quest_access(email, org_id, qid)
    uid = fb_auth.get_user_by_email(email).uid
    firestore.client().collection("Users").document(uid).set({"questHist": {qid: {"orgId": org_id, "completedIds": completed_ids}}}, merge=True)


def quest_completed_date(email, qid):
    """The user's questHist completedDate for `qid`, or None if the quest isn't completed."""
    uid = fb_auth.get_user_by_email(email).uid
    hist = (firestore.client().collection("Users").document(uid).get().to_dict() or {}).get("questHist", {})
    return (hist.get(qid) or {}).get("completedDate")


def event_start(offset):
    """A customStartString (UTC ISO, as the admin form writes it) `offset` from now; negative is in the past."""
    return (datetime.now(timezone.utc) + offset).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def edited_activity(org_id, qid, activity_id, **fields):
    """Temporarily sets fields on one activity in the quest's Storage activity file (e.g. customStartString)
    and always restores the original file. Edit before the app or browser loads the quest."""
    _require_qa()
    blob = storage.bucket(QA_BUCKET).blob(f"OrganizationQuests/{org_id}/Quests/{qid}/{qid}.json")
    original = blob.download_as_bytes()
    activities = json.loads(original)
    target = next(a for a in activities if a["id"] == activity_id)
    target.update(fields)
    blob.upload_from_string(json.dumps(activities), content_type="application/json")
    try:
        yield
    finally:
        blob.upload_from_string(original, content_type="application/json")


def _feed_ref(org_id, qid):
    return firestore.client().collection("Organizations").document(org_id).collection("quests").document(qid).collection("feed")


def feed_posts(email, org_id, qid, since=None, post_type=None):
    """Feed docs authored by `email` on `qid`, optionally limited to those at or after `since` (UTC datetime) and a type."""
    uid = fb_auth.get_user_by_email(email).uid
    posts = []
    for doc in _feed_ref(org_id, qid).stream():
        data = doc.to_dict()
        if (data.get("author") or {}).get("id") != uid:
            continue
        if since is not None and data["timestamp"] < since:
            continue
        if post_type and data.get("type") != post_type:
            continue
        posts.append({**data, "id": doc.id})
    return posts


def wait_for_feed_post(email, org_id, qid, since, post_type=None, predicate=None, timeout=15):
    """Polls until a matching feed post exists and returns it, or None after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while True:
        for post in feed_posts(email, org_id, qid, since, post_type):
            if predicate is None or predicate(post):
                return post
        if time.monotonic() > deadline:
            return None
        time.sleep(1)


def delete_feed_posts(email, org_id, qid, since):
    """Removes the feed posts `email` authored on `qid` since `since`; returns how many."""
    _require_qa()
    posts = feed_posts(email, org_id, qid, since)
    for post in posts:
        _feed_ref(org_id, qid).document(post["id"]).delete()
    return len(posts)


def _subscriber_ref(email, org_id, qid):
    uid = fb_auth.get_user_by_email(email).uid
    return firestore.client().collection("Organizations").document(org_id).collection("quests").document(qid).collection("subscribers").document(uid)


def get_notification_setting(email, org_id, qid):
    """The quest's notificationSetting for `email` (0 none, 1 announcements, 2 all), or None without a subscriber doc."""
    snap = _subscriber_ref(email, org_id, qid).get()
    return snap.to_dict().get("notificationSetting") if snap.exists else None


def delete_subscriber(email, org_id, qid):
    """Removes the user's subscriber doc so the next join starts from the app's default setting."""
    _require_qa()
    _subscriber_ref(email, org_id, qid).delete()


def wrong_picks(email, qid, activity_id, expected=None, timeout=10):
    """The user's recorded multiple-choice misses for one activity (questHist.<qid>.wrongPicks), waiting up to `timeout` for `expected`."""
    uid = fb_auth.get_user_by_email(email).uid
    key = f"{qid}-{activity_id}"
    deadline = time.monotonic() + timeout
    while True:
        hist = (firestore.client().collection("Users").document(uid).get().to_dict() or {}).get("questHist", {})
        picks = ((hist.get(qid) or {}).get("wrongPicks") or {}).get(key, [])
        if expected is None or picks == expected or time.monotonic() > deadline:
            return picks
        time.sleep(1)
