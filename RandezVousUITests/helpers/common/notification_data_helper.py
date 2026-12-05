"""Which quest notifications the deployed function sends, checked without a device.
sendCustomQuestFeedNotification deletes any token FCM rejects, so a junk "sentinel" token on the user disappears
exactly when the user was picked. A control subscriber on All gets its own sentinel to show the function ran."""
import time
import uuid
from contextlib import contextmanager

from firebase_admin import auth as fb_auth, firestore, messaging

from helpers.common.access_data_helper import _feed_ref, _require_qa, _subscriber_ref

CONTROL_UID = "qa-notification-control"
TEST_AUTHOR = "testauthor"
AUTHOR_UID = "qa-notification-author"  # the function never notifies an item's author, so posts come from someone else


def _db():
    return firestore.client()


def _tokens(uid):
    return _db().collection("Users").document(uid).collection("NotificationTokens")


def _sentinel():
    return f"sentinel-{uuid.uuid4().hex[:12]}:" + "A" * 140  # well-formed enough for FCM to reject it as invalid


def _feed_item(kind, author_uid, stamp):
    # announcements look like the ones rvsite's admin tool writes; stamp keeps runs apart on the lock screen
    if kind == "announcement":
        return {"type": "announcement", "title": "Test announcement", "message": f"Automated test announcement, please ignore ({stamp})",
                "author": {"id": "x", "username": "Admin", "icon": -10}}
    return {"type": "comment", "message": f"Automated test post, please ignore ({stamp})", "author": {"id": author_uid, "username": TEST_AUTHOR}}


def notification_text(kind, stamp):
    """(title, body) of the push for a `_feed_item`."""
    if kind == "announcement":
        return "Test announcement", f"Automated test announcement, please ignore ({stamp})"
    return f"@{TEST_AUTHOR} posted to your quest", f"Automated test post, please ignore ({stamp})"


def user_notified(org_id, qid, email, kind, timeout=60):
    """Posts an "announcement" or "post" and returns whether `email` was picked. Raises if the function never ran."""
    uid = fb_auth.get_user_by_email(email).uid
    user_token = _sentinel()
    _tokens(uid).document(user_token).set({"platform": "ios", "createdAt": firestore.SERVER_TIMESTAMP})
    try:
        with sent_item(org_id, qid, kind) as item:
            item.wait_processed(timeout)
        return not _tokens(uid).document(user_token).get().exists
    finally:
        _tokens(uid).document(user_token).delete()


def _token_is_live(token):
    """True if FCM still accepts the token (a dry run sends nothing)."""
    try:
        messaging.send(messaging.Message(token=token, data={"check": "1"}), dry_run=True)
        return True
    except Exception:
        return False


def wait_for_web_token(email, since, timeout=45):
    """True once a web token newer than `since` that FCM accepts exists. The page registers several and the first can be
    replaced, so an existing token isn't enough."""
    _require_qa()
    uid = fb_auth.get_user_by_email(email).uid
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for d in _tokens(uid).where("platform", "==", "web").stream():
            data = d.to_dict()
            if data.get("createdAt") and data["createdAt"] > since and _token_is_live(data["token"]):
                return True
        time.sleep(2)
    return False


def delete_web_tokens(email, since):
    """Deletes web tokens created after `since` so they don't pile up."""
    _require_qa()
    uid = fb_auth.get_user_by_email(email).uid
    for d in _tokens(uid).where("platform", "==", "web").stream():
        if d.to_dict().get("createdAt") and d.to_dict()["createdAt"] > since:
            d.reference.delete()


class SentItem:
    def __init__(self, title, body, processed):
        self.title, self.body, self._processed = title, body, processed

    def wait_processed(self, timeout=60):
        """Waits for the control subscriber's sentinel to be deleted; raises on timeout."""
        self._processed(timeout)


@contextmanager
def sent_item(org_id, qid, kind):
    """Posts an announcement or post and yields a SentItem with the expected title and body. Deletes everything on exit."""
    _require_qa()
    quest = _db().collection("Organizations").document(org_id).collection("quests").document(qid)
    control_token = _sentinel()
    quest.collection("subscribers").document(CONTROL_UID).set({"notificationSetting": 2, "uid": CONTROL_UID})
    _tokens(CONTROL_UID).document(control_token).set({"platform": "ios", "createdAt": firestore.SERVER_TIMESTAMP})
    stamp = time.strftime("%H:%M:%S")
    item = _feed_item(kind, AUTHOR_UID, stamp)
    item["timestamp"] = firestore.SERVER_TIMESTAMP
    ref = _feed_ref(org_id, qid).add(item)[1]

    def processed(timeout):
        deadline = time.monotonic() + timeout
        while _tokens(CONTROL_UID).document(control_token).get().exists:
            if time.monotonic() > deadline:
                raise RuntimeError("The notification function never handled the feed item (control token was not removed)")
            time.sleep(2)

    try:
        yield SentItem(*notification_text(kind, stamp), processed)
    finally:
        ref.delete()
        _tokens(CONTROL_UID).document(control_token).delete()
        quest.collection("subscribers").document(CONTROL_UID).delete()
