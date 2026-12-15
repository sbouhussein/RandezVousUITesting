import pytest

from helpers.common.access_data_helper import get_notification_setting
from helpers.ios import CustomQuestPage, FeedHelper, NotificationHelper
from helpers.ios.ios_test_data import QUEST_ID, TEST_EMAIL
from helpers.web.quest_test_data import ORG_ID


@pytest.mark.scenario("NOT-001")
@pytest.mark.cleanup(type="email", value=TEST_EMAIL)
def test_announcements_only_setting(rv_driver):
    """With Announcements Only, an announcement reaches the lock screen with the right message, and a feed post doesn't."""
    CustomQuestPage(rv_driver).sign_in_and_join(keep_keychain=True)
    FeedHelper(rv_driver).open_feed()
    bell = NotificationHelper(rv_driver)
    bell.choose_setting(1)
    assert get_notification_setting(TEST_EMAIL, ORG_ID, QUEST_ID) == 1, "Choosing Announcements Only should be saved to the quest"

    bell.lock_device()
    announcement = bell.arrives(ORG_ID, QUEST_ID, "announcement", expected=True)
    post = bell.arrives(ORG_ID, QUEST_ID, "post", expected=False)
    bell.unlock_device()
    assert announcement, "An announcement should reach the lock screen with Announcements Only"
    assert not post, "A feed post should not reach the lock screen with Announcements Only"
