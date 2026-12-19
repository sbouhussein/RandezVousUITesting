# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Automated UI test suite for the RandezVous product, built with Appium + Selenium + pytest. Covers:
- **iOS app** (`tests/ios/`) — driven via Appium/XCUITest against a local iOS Simulator.
- **Web app** (`tests/web/`) — driven via Selenium against a local Desktop Safari (or Chrome via `--browser chrome`), pointed at a React app the test suite spins up itself in rvsite's **QA mode** (`npm start`: backend on port 3000 + Vite `--mode qa` on port **5174**, both against `randezvous-qa`; located at `WEB_APP_PATH` — a repo checked out alongside this one's parent directory, default `../../RandezVousSite/rvsite`). Also covers mobile-browser variants of that same app via `mobile_chrome_driver` (desktop Chrome, spoofed UA) and `android_chrome_driver` (real Chrome on an Android emulator).

Both platforms share one Firebase backend, which tests clean up via the Firebase Admin SDK.

## Setup

```
./setup.sh                 # creates .venv, installs requirements.txt
source .venv/bin/activate
cp .env.example .env       # then fill in device/simulator values
```

Required one-time manual steps (not scriptable):
- Appium Inspector: `appium plugin install inspector`
- Appium XCUITest driver: `appium driver install xcuitest`
- Seed the web fixtures once per QA project: `python scripts/firebase/seed_qa_web_fixtures.py` (idempotent; creates the `web-*` quests under org `test-org` plus the test accounts — see "Web fixtures" below).
- Firebase service account key for the **`randezvous-qa`** project → save to `private/service-account-key-qa.json` (gitignored, not committed; `firebase_init` in `conftest.py` hard-fails at session start if this file is missing). This suite never uses prod's key.
- iOS app must be built from `RandevousMain` with the "RandezVous QA" scheme (embeds `GoogleService-Info-QA.plist`), and `FIREBASE_APP_CHECK_DEBUG_TOKEN` must be registered in Console → `randezvous-qa` → App Check, or `joinQuest` fails with "unauthenticated".
- `.env` values `DEVICE_NAME` / `PLATFORM_VERSION` / `UDID` must match the actual Simulator (Xcode → Window → Devices and Simulators)

Android (`android_chrome_driver`): `./setup.sh` runs `scripts/setup_android.sh`, which installs the SDK, `adb`, a Google Play system image (real Chrome, not AOSP) and the AVD named by `ANDROID_DEVICE_NAME` (several GB; `SKIP_ANDROID=1 ./setup.sh` skips it). Still manual:
- Appium UiAutomator2 driver: `appium driver install uiautomator2` (`setup.sh` warns if it's missing)
- Boot the AVD before running Android tests (`~/Library/Android/sdk/emulator/emulator -avd Pixel_8_API_34 -no-snapshot -no-audio`) — `android_chrome_driver` targets whatever `adb devices` reports (or `ANDROID_UDID` in `.env` if more than one device is attached). `conftest.py` finds `adb` and defaults `ANDROID_HOME` under `~/Library/Android/sdk`, so no shell-profile edits are needed.
- Don't `lsof -ti:5173 | xargs kill` while the emulator is up — its `adb reverse` tunnels show up as connections on those ports and you'd kill the emulator. The fixture's `kill-port` only hits listeners, so it's safe.
- The first web run after a fresh `npm install` can fail while Vite re-optimizes dependencies; re-run once.

## Common commands

```bash
# Run everything
pytest RandezVousUITests

# Run one test (path convention: Tests/<platform>/suite_<area>/tst_<name>/test.py).
# Use the on-disk casing (`Tests/`, `suite_Quest_Activity`, ...): pytest matches paths case-sensitively ("ERROR: not found").
pytest RandezVousUITests/Tests/ios/suite_Quest_Activity/tst_Complete_Quest_From_Login/test.py --udid <simulator-udid>

# Run by test name
pytest RandezVousUITests/tests -k "complete_quest_from_login"

# Web tests without a window taking over your screen (desktop Safari can't run headless)
pytest RandezVousUITests/Tests/web --browser chrome --headless

# iOS headless (no visible simulator window)
pytest RandezVousUITests/Tests/ios/suite_Quest_Activity/tst_Complete_Quest_From_Login/test.py --udid <simulator-udid> --headless

# Verbose + stop on first failure + show prints
pytest -s -v --maxfail=1
```

`pytest.ini` (in `RandezVousUITests/`) sets `testpaths = tests`, discovers files named exactly `test.py`, and always runs with `-v -s --capture=tee-sys`. `pythonpath = .` means imports in tests/helpers are rooted at `RandezVousUITests/` (e.g. `from helpers.ios.login_page_helper import LoginPageHelper`).

Every test run auto-generates an HTML dashboard in `RandezVousUITests/reports/Execution_Report_<timestamp>.html` (aggregated logs, failure line/screenshot per test) — this is a `pytest_sessionfinish` hook in `conftest.py`, not `pytest-html`, and it also merges each test's result into `reports/test_results.json` for the coverage page.

## Architecture

### conftest.py — shared fixtures (session root: `RandezVousUITests/`)

- **`appium_server`** (session scope): kills anything already on `APPIUM_PORT`, launches `appium` as a subprocess (with `--allow-insecure uiautomator2:chromedriver_autodownload`, needed for `android_chrome_driver`'s `chromedriverAutodownload` capability to actually work), logs to `RandezVousUITests/tests/logs/appium_server.log`.
- **`firebase_init`** (session scope, autouse): initializes `firebase_admin` from `private/service-account-key-qa.json` (the `randezvous-qa` project; there is no `--env` switch and prod is never used). Fails the whole session immediately if the key is missing.
- **`rv_driver`**: fresh Appium session against the RandezVous iOS app (`RV_BUNDLE_ID`), full reset each test. Default fixture for iOS tests.
- **`rv_driver_no_reset`**: same but `noReset=True` — use when a test needs to preserve app state from a prior session.
- **`safari_driver`**: Appium session against mobile Safari (`SAFARI_BUNDLE_ID`) — for iOS deep-link flows that start in a browser.
- **`desktop_safari_driver`**: native macOS Desktop Safari (or Chrome/Firefox via `--browser`), navigates to `http://localhost:5174`, clears storage and waits for React to hydrate (a visible header "Login" link or email input). Used by all web tests. Teardown always runs (even if setup fails): it closes every window, quits the driver and ends that session's own `Safari --automation` process, which otherwise blocks the next session; it prints "Safari automation processes left after teardown: N" (should be 0). Safari takes over the screen, so use `--browser chrome --headless` day to day.
- **`mobile_chrome_driver`**: desktop Chrome pinned to an Android user-agent string — cheap way to make `rvsite`'s `detectPlatform()` treat the session as a phone browser without needing a real device; can only observe the fallback *href*, not real intent-link navigation.
- **`android_chrome_driver`**: real mobile Chrome on an Android emulator/device via Appium's UiAutomator2 driver; the Android counterpart to `safari_driver`, and the only fixture that exercises Android intent-link resolution. Targets `ANDROID_UDID`, else the single device `adb devices` reports. Runs `adb reverse` for ports 5174/3000 on setup (removed on teardown) so the emulator reaches the host's dev servers. RV's TWA (`com.randezvous.RandezVous`, `RV_ANDROID_PACKAGE`) is live on Google Play, so this setup could later drive it via `appPackage`/`appActivity`.
- **`web_servers`** (session scope) and **`restart_node_server_for_web`** (function scope, autouse, only for tests under a `/web/` path): `web_servers` kills anything on ports 3000/5173/5174, runs `npm start` in `WEB_APP_PATH` (rvsite's QA target: backend + Vite `--mode qa` together; never `start:prod`) **once per session** and polls both ports until ready; the autouse fixture only makes sure it is running. The servers are therefore shared by every web test in a run, including rvsite's in-memory quest cache (10 minutes). **`fresh_web_backend`** (opt in with `@pytest.mark.usefixtures`) restarts only the backend (port 3000, where the cache lives) before and after a test, for tests that edit a QA quest; restarting Vite as well made sign-in stall. This means **web tests require the `RandezVousSite/rvsite` repo to be checked out and runnable** at `WEB_APP_PATH`.
- **`setup_teardown`** (autouse): reads the `@pytest.mark.cleanup(type=..., value=..., score=...)` marker and calls `cleanup_user_data()` from `helpers/ios/firebase_cleanup_helper.py` to wipe Firestore test fields (`username`, `questHist`, optionally `score`) by username or email, directly against Firebase. Most tests that log in as a real seeded test account carry this marker.
- Both driver fixtures pass `FIREBASE_APP_CHECK_DEBUG_TOKEN` (if set) as a process arg so Firebase App Check accepts requests from the automation build.

### Page Object Model — `helpers/`

Split by platform: `helpers/ios/`, `helpers/android/`, `helpers/web/`. iOS and web each have a `base_helper.py` with `BaseHelper` (wraps `WebDriverWait`, exposes `is_visible()` / `click()`); the web `click()` also scrolls into view and falls back to a JS click if a native click is intercepted. `helpers/android/` only has `device_helper.py`; Android tests otherwise reuse the web page objects. Both `DeviceHelper`s subclass `helpers/common/device_helper_base.py`'s `DeviceHelperBase`, keyed by bundle ID (iOS) or package name (Android).

`HomepageHelper.login()` / `login_from_url()` go through `_submit_credentials`, which retries a stalled Firebase sign-in (page stays on `/login`, form filled, no error — or `auth/network-request-failed`) by reloading the login page and resubmitting up to 3 times. Root cause of the stall is unresolved and it is still intermittent in desktop Safari; see the README's Known Quirks.

Tests import helper classes from the package (`from helpers.ios import CustomQuestPage, LoginPageHelper`, `from helpers.web import HomepageHelper`); each package's `__init__.py` re-exports its helpers' classes, so add new ones there. Data modules (`feed_data_helper`, `quest_test_data`, `helpers/common/access_data_helper.py`) are imported by module. `CustomQuestPage.sign_in_and_join(email, password, quest)` is the usual start of an iOS test; `GuestJoinHelper` covers the guest path, and shared iOS constants live in `helpers/ios/ios_test_data.py`.

Convention per helper class:
- Locators are **class-level attributes**, not set in `__init__`, so they're inspectable without instantiating.
- `__init__` only sets `driver` / `wait`.
- Methods are **actions only** — no `assert` inside helpers; assertions belong in the test file.
- Comments are terse, one line if possible: state the non-obvious *why*, not the debugging history.
- iOS: prefer `AppiumBy.IOS_CLASS_CHAIN` for elements without a unique Accessibility ID; `AppiumBy.XPATH` is last resort. When `.click()` is unreliable on overlapping XCUITest elements, use `driver.execute_script('mobile: tap', {'element': el.id, 'x': .., 'y': ..})`.

### Tests — `tests/{ios,web}/suite_<feature_area>/tst_<what_it_tests>/test.py`

`tests/web/android/` groups the quest-onboarding suite (`suite_Quest_Onboarding_Access`) — the tests merged in with the Android emulator work. Only one of them uses the emulator (`android_chrome_driver`); the rest run in desktop Chrome/Safari or iOS Safari, so Android tests can be selected or skipped by path (`pytest RandezVousUITests/tests/web/android`). It stays under `web/` because the web-server fixture keys off that path segment.

One test function per file, named `test_<what_it_tests>`, taking a driver fixture as its argument. No setup/teardown logic in the test itself (lives in `conftest.py`). Conditional navigation (e.g. `if welcome.verify_welcome_modal_is_displayed(): ...`) is acceptable for screens that only appear on first launch or after specific state changes.

### scripts/firebase/

Standalone Firebase Admin scripts (not part of the pytest suite) for direct data manipulation — e.g. `delete_account.py`, `firebase_admin_client.py`. Use these for one-off data resets outside of test runs.

## Web fixtures (randezvous-qa)

Everything (iOS, web, the web servers, Admin SDK calls) runs against `randezvous-qa`. The iOS suite uses quest `test-automation-quest`. The web suite takes its fixtures from `helpers/web/quest_test_data.py` (ports, org `test-org`, quest IDs, accounts, usernames); tests import the constants. `scripts/firebase/seed_qa_web_fixtures.py` (re-runnable) creates the `web-*` quests (cloned from `test-automation-quest`) and the email/password accounts. Accounts need a `username` or rvsite parks them on "Create Your Username"; the seed sets it. Activity names are `"<Type> Activity"` because the web helpers locate on rvsite's headings and aria-labels. Change an ID in `quest_test_data.py`, then re-run the seed. List quests in the org's `qids`; `privateQids` is reserved for password-protected quests (rvsite shows non-admins the org-wide leaderboard instead of a private quest's).

The domain-restricted **happy path** (`tst_join_domain_quest_with_correct_domain`) signs in as a *fabricated Google-provider* account, `google_domain_user@randezvous.com` (created by the seed with `auth.import_users()`), via `helpers/web/google_identity_helper.py`: it mints a custom token, exchanges it in the page and POSTs the ID token to `/api/auth/session-login` (the dev backend skips App Check). rvsite's `google_hd` policy only accepts a `google.com` provider entry on an allowed domain, so the email/password `test_user@randezvous.com` can't pass it. A second account, `google_wrong_domain_user@gmail.com`, drives the **unhappy path** (`tst_join_domain_quest_blocked_for_wrong_google_domain`): it is refused with "This quest requires a @randezvous.com email." under "You're signed in as <email>." and a Switch-accounts button, never reaches the quest and gets no `questGrants` doc (the wrong-*domain* branch, distinct from the email/password wrong-*provider* branch). These cover the backend domain check and rendering, not real Google consent-screen behavior.

Known web-suite caveats: `tst_join_domain_quest_not_signed_in` checks that a signed-out visitor entering a restricted quest's code gets a Sign In modal on `/find-quest` and no quest content; `tst_onboarding_ios_safari_fallback_*` and `..._deep_link_opens_app_*` are mutually exclusive (one needs the RV app uninstalled), so one always skips on a simulator that has it installed.

## Web access, ban and timing tests

- **`Tests/web/conftest.py`** holds the shared `banned_user` and `restrict` fixtures; `restrict` creates quest or org restrictions (optionally expiring, or filed under another uid with the same email) and removes them afterwards.
- **`suite_Quest_Bans`**: `tst_cannot_join_when_banned_or_ended` (org-wide ban, same email under another uid, ended quest) and `tst_user_can_join_when_ban_does_not_apply` (ban for another quest, expired quest ban, expired org ban). `tst_new_user_must_create_username` and `tst_enter_code_not_signed_in` are in `suite_Custom_Quest_Entry_Point`.
- **Temporary QA edits** (`access_data_helper.edited_quest` / `edited_activity`) change a shared quest for one test and restore it in a `finally`: `tst_complete_quest_by_points` (`pointsToWin`), `tst_complete_domain_restricted_quest` (`accessPolicy`) and the start-time tests (`customStartString` in the quest's Storage file). rvsite keeps quest definitions in a 10-minute in-memory cache shared by the whole session, so these tests also use `fresh_web_backend` (a backend restart before, so the edit is seen, and after, so the edited quest isn't served to later tests) and edit before the page loads. The helpers that delete or overwrite data refuse any project but `randezvous-qa`.
- **`suite_Quest_Feed` (web)**: `tst_photo_feed_posting` and `tst_prompt_feed_posting` (three cases each: public with the feed on, private, public with the feed off) read the feed through `access_data_helper.wait_for_feed_post`; the feed flag is switched with `edited_quest(hasFeed=...)`. Web has a "Share publicly" checkbox on both dialogs (`QuestHelper.set_share_publicly`). **`suite_Quest_Leaderboard` (web)**: `tst_leaderboard_points` checks 25 starting points then 375 after finishing; `tst_leaderboard_order_by_completion_date` checks that equal scores are listed by completion time (the backend returns ties in descending uid order and the page re-sorts them with `rankParticipants`, so the smaller uid finishes first).
- **Event locks on web**: `tst_fail_to_complete_activity_before_start_time` ("Not Yet Available" in place of the Complete button, more than 1 hour before) and `tst_fail_to_complete_location_activity_after_window` ("Window has passed" in the dialog, more than 24 hours after). The iOS app has no such lock.
- **Event window** (rvsite `ActivityCompletion.jsx`): an activity with a start time unlocks 1 hour before it; only location activities also close, 24 hours after. `tst_complete_activity_with_start_time` (honor, 30 minutes before / 23 hours after) and `tst_complete_location_activity_with_start_time` (23 hours after) check completion inside the window; the locked states are not covered yet.
- **Bans on web** show as soon as the quest page loads: the quest API returns `banReason` with an unlocked quest, so onboarding shows "You're restricted from this quest" in place of Start Quest. A domain- or password-locked quest only returns a teaser, so there the ban appears after Start Quest.
- **Ended quests on web** are view-only: onboarding shows "This quest ended" and "View Quest" and never sends the join. `tst_complete_expired_quest` seeds a grant and finished activities on `web-expired-quest` (`preload_progress`), then lets the page finish the quest (the backend refuses per-activity completions after the end but allows the final complete-quest call).

- **Multiple-choice trivia** (ACT-010, ACT-011, LB-004; web and iOS): `edited_quest(ORG_ID, ACTIVITY_QUEST_ID, **MC_FIELDS)` turns the Trivia activity (1003) into multiple choice for one test (`helpers/common/multiple_choice_data.py`: options, correct answer, a 30-point penalty, explanation); `access_data_helper.wrong_picks` reads the recorded misses (`questHist.<qid>.wrongPicks`). The leaderboard checks (web `tst_multiple_choice_penalty_points`, iOS `tst_Multiple_Choice_Activity`) need rvsite's updated scoring Cloud Function deployed to `randezvous-qa`; the iOS tests need a QA build that includes multiple choice.
- **Team points quest** (`TEAM_POINTS_QUEST_ID`, `web-team-points`; web and iOS, open to guests): a seeded team quest with 200 points to win, every activity type and two multiple-choice questions, Trivia (1003, 30 per miss) and Riddle (1005, 20 per miss); fields and figures are in `TEAM_POINTS_FIELDS` (`multiple_choice_data.py`). Honor plus Trivia after one miss is 195, just short of the goal; the Riddle is never needed for it, so it can be answered afterwards. Once a question is answered both apps replace its options with the explanation, so check greyed-out misses on an unanswered one. Cleanup doesn't delete `teams` docs, so give each test's team a unique name and delete it.

## iOS feed and access suites

- **`suite_Quest_Feed`**: public photo (also checks the visibility toggle), private photo, new post. The feed is shared, so tests identify their post by a unique caption/text; `feed_data_helper` (Admin SDK, refuses any project but `randezvous-qa`) deletes only the test account's posts, and the suite's autouse fixture clears the Photo flags before and after. The private-photo test also deletes the account's stored photos first, uploads `fixtures/private_photo.png` (magenta | green, added to the simulator as the newest image), checks the stored file is that image, and reads the file from Storage as the owner (200) and as `test_user@randezvous.com` (403). That read takes the web API key from `.env.qa` under `WEB_APP_PATH`.
- **`suite_Quest_Access_Restrictions`** (plus `tst_cannot_join_ended_quest` in `suite_Custom_Quest_Entry_Point`): `AccessHelper` runs the join up to the refusal and reads the app's message (the ban's `externalReason`, "This quest has ended and can no longer be joined."). The `restrict` fixture creates restrictions via `access_data_helper.restrict_user` (quest or org level, optional expiry, optionally keyed under another uid with the same `targetEmail`) and always removes them; an autouse fixture resets both test accounts' quest history and grants. A held `questGrants` doc skips the ban check, so each case joins a different quest or starts clean. After exiting a quest the Find page didn't open reliably, so the multi-case test signs in fresh each time.
- **`suite_Quest_Leaderboard`** (`tst_leaderboard_points_and_order`, on the one-activity `OPEN_QUEST_ID` quest): 25 starting points after joining, then 375 after finishing (25 + 100 per activity + 250 bonus; defaults in `functions/scoring.js`, mirrored by `LeaderboardHelper.expected_score`). Equal scores share a rank number and are listed by completion time, so the test compares row order, with the alphabetically-later user finishing first.
- **iOS feed and points rows**: `suite_Quest_Feed` also has `tst_public_prompt_posts_to_feed`, `tst_private_prompt_stays_out_of_feed` (the prompt screen's Public / Private selector, `complete_prompt_activity(..., visibility=...)`; responses are checked in `submission-meta` via `feed_data_helper.prompt_response`) and the feed-off cases `tst_public_prompt_with_feed_disabled` / `tst_public_photo_with_feed_disabled`, which switch `hasFeed` off on `test-automation-quest` with `edited_quest` (the app reads Firestore live, so no server restart is needed). `suite_Quest_Activity` has `tst_complete_quest_by_points` (`pointsToWin` edited to 200) and `tst_complete_expired_quest` (a seeded grant and finished activities on `web-expired-quest`, which `joinQuest` accepts because the idempotent grant check comes before the ended check). `click_activity` prefers a real button that isn't a feed row, because earlier submissions in the feed can contain the same word and sort before the card.
- **Guest tests start signed out.** A keychain login survives the app's full reset and makes a quest link open the "already signed in" welcome with no username step, so `tst_joining_quest_through_url` calls `sign_out_if_signed_in()` first; it then exits the quest (a guest leaves with no confirmation sheet) and repeats the link signed in. `tst_complete_activity_with_start_time` is the iOS start-time test.
- **Joining on iOS**: Quests tab -> Find ("Enter Quest Code") -> Find Quest runs the access checks and the join, with no Start Quest confirm; first-time users get a "Start Adventure!" screen (`CustomQuestPage.wait_for_joined_quest`). An ended quest shows "<name> has ended and can no longer be joined."
- **Domain-restricted quests on iOS**: before any join the app refuses an account none of whose emails (account email or provider emails) is on the allowed domain: an "Access Required" step ("<quest> requires a verified @randezvous.com email"), and one notice, "You're signed in as <email>, which doesn't have access…"; for `google_hd` quests the step offers "Continue with Google" and the notice warns that continuing signs the account out (Google's real sign-in can't be driven). Guests get the same step. An account on the domain goes to the join, where the server accepts a Google/Apple provider email or a *verified* email/password email, so `test_user@randezvous.com` (seeded verified) now joins; an unverified one gets "Check Your Inbox" and a verification email. The correct-domain tests use the `domain_user` fixture (`Tests/ios/conftest.py`): `access_data_helper.temporary_google_domain_user` imports an account that signs in with email and password (a SHA-256 salted hash) and also lists a fake `google.com` provider on `ios_google_domain@randezvous.com`. Its uid is fixed, so it is wiped before and after the test (`delete_user_by_email(email, uid)`: the account, Users doc, QuestHist, questGrants and leaderboard rows in every org); otherwise points add up across runs. Used by `tst_join_domain_quest_with_correct_domain`, `tst_banned_user_with_right_domain_cannot_join_domain_quest`, `tst_complete_domain_restricted_quest` (which temporarily restricts `web-activity-quest` with `edited_quest`) and the domain password tests. The `wrong_domain_user` fixture is the same account on `ios_google_wrong_domain@gmail.com`.
- **Password-protected quests** (DOM-006..013; iOS `suite_Quest_Access_Restrictions`, web `suite_Quest_Password`): `access_data_helper.join_password(org, qid, password)` sets `hasJoinPassword` on the quest and stores it as plain `{value}` in the server-only `{quest}/private/joinPassword` doc (no Firestore rule matches it; the backend compares trimmed and case-insensitively), then restores both and clears the per-user wrong-guess counters (10 per 15 minutes). The server checks, in order: grant (skips everything), ended, ban, domain, password. iOS asks for the password on the client ("Password Required", a plain TextField, "Unlock Quest") after its own domain check and sends it with the join, so a banned user still sees the prompt; web only shows its password form ("Password Required", `aria-label="Quest password"`, "Unlock Quest") once the join is denied with `password_required`, so a banned user sees the ban straight away. A wrong password reads "That password doesn't match. Check it with your organizer and try again." on both. Web password tests use `fresh_web_backend` (the quest cache) through the suite's conftest.

## Notification tests (rows 42-45)

- **`suite_Quest_Notifications`** (iOS and web, four setting tests each plus a default-setting test): the iOS Quest Feed bell menu (`NotificationHelper.choose_setting`) and rvsite's "Notifications" dropdown (`NotificationSettingHelper`, which grants Chrome's notification permission through CDP) pick 0 none / 1 announcements only / 2 all; the tests assert the choice is saved on `Organizations/{org}/quests/{qid}/subscribers/{uid}`.
- **iOS** then locks the simulator and calls `NotificationHelper.lock_screen_notification(org, qid, kind, expected)`: it posts an announcement or comment (`notification_data_helper.sent_item`, time-stamped plain text), waits until the Cloud Function has handled it (a control subscriber's sentinel token disappears) and reads the lock screen from the page source for `RANDEZVOUS, now, <title>, <message>`. Announcements read "Test announcement" / "Automated test announcement, please ignore (HH:MM:SS)"; posts read "@testauthor posted to your quest" / "Automated test post, please ignore (HH:MM:SS)". A post's author must not be the control uid (the function never notifies an item's author).
- **Web** uses `user_notified`: a malformed sentinel token on the user is deleted by the function only if it selected the user (`sendCustomQuestFeedNotification`: subscribers with `notificationSetting > 0` for announcements, `> 1` for posts).
- **Never wipe the simulator Keychain in these tests.** `mobile: clearKeychains` (`DeviceHelper.fast_reset_to_signed_out`) also deletes apsd's stored push token; afterwards apsd logs `SecItemCopyMatching() failed: -25291` and `isAppSpecificTokenValid? ... found cached token NO`, and every push is dropped as "completely unknown token" even though FCM and APNs accepted it. The notification tests therefore call `sign_in_and_join(keep_keychain=True)`, which logs out through Profile → Log out. With that, lock-screen pushes arrive session after session on the iOS 26 simulator. Still flaky: a launch that leaves the Profile tab unfindable (skeleton Explore screen, tab bar stuck mid-animation) fails one notification test per run, before any push is sent.
- **Simulator permission**: the app's notification permission lives in the simulator's `BulletinBoard/VersionedSectionInfo.plist` (`authorizationStatus` 2 = allowed). If it is denied (1), reinstall the QA app (`xcrun simctl uninstall` / `install`) so the launch prompt is answered again.
- **Defaults**: a quest's default is its `defaultNotificationSetting` (1 or 2, admin Settings tab); iOS applies it when a member joins and falls back to All Notifications when unset. The iOS default test sets it to 1 with `edited_quest` and expects Announcements Only. rvsite never writes a subscriber doc on join, so a new web member sees None whatever the quest default (`web/.../tst_announcements_only_is_default_setting`, `xfail(strict=True)`).
- **rvsite after a pull**: run `npm install` in rvsite when Vite fails with "Cannot find module" (a pull added `qrcode`).

## Scenarios and coverage (keep in step on every test change)

`RandezVousUITests/scenarios.yaml` is the scenario list (the old Google Sheet); `COVERAGE.md` is generated from it and the tests. When adding, renaming, removing or changing what a test checks:
- Give each test function `@pytest.mark.scenario("<ID>", ...)` for every scenario it covers; add `partial="<what's missing>"` when it covers only part. Platform is derived from the driver fixture (`rv_driver*`/`safari_driver` → ios, `desktop_safari_driver`/`mobile_chrome_driver` → web, `android_chrome_driver` → android); pass `platform=` only if a test uses none of them.
- If no scenario fits, add one with `python scripts/scenarios.py new --title ... --category ... --path happy|unhappy --platforms ios,web --setup ...` (assigns the next ID, files it with its category, validates and re-renders), or by hand in `scenarios.yaml`: next free ID in its prefix (IDs are never reused), a `categories:` entry from the list at the top, `path`, `platforms` (where it *should* be covered) and `setup`. A scenario with no tests yet is fine: it shows as a gap.
- When a feature changes, update the affected scenarios' titles/setup and add scenarios for new behavior even if the tests come later.
- Run `python scripts/scenarios.py render`, then `python scripts/scenarios.py check`, and commit `COVERAGE.md`. CI fails the PR otherwise.
- A "New test scenario" GitHub issue becomes a `scenarios.yaml` entry plus tests; reference the issue in the PR (`Closes #N`).
- The coverage page (`scenarios.py open`; published from `main` to GitHub Pages) is built from `scripts/coverage_template.html`; its Claude prompts for gaps are built there too (`gapTask`, `footer`), so update them when these conventions change. Locally it also shows each test's latest result from `reports/test_results.json`, which `conftest.py`'s `_update_results_file` merges after every run; `COVERAGE.md` never includes results, so `check` stays deterministic.

## Naming conventions

| Thing | Convention | Example |
|---|---|---|
| Test/suite directories | `snake_case` | `tst_joining_quest_after_logging_in`, `suite_custom_quest_entry_point` |
| Helper files | `snake_case` | `quest_page_helper.py` |
| Helper classes | `PascalCase` | `CustomQuestPage` |
| Locator attributes | `snake_case` class-level | `start_quest_button = (...)` |
| Action methods | `snake_case` | `click_start_quest()` |
| Test functions | `test_<snake_case>` | `test_joining_quest_after_logging_in` |

## Secrets / gitignored paths

Never read or commit: `.env`, `private/` (contains `service-account-key-qa.json`). `.claude/` is also gitignored locally.
