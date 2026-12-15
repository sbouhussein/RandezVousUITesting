import pytest

from helpers.common.access_data_helper import get_notification_setting
from helpers.common.notification_data_helper import user_notified
from helpers.web import NotificationSettingHelper
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, ORG_ID, TEST_USER_EMAIL


@pytest.mark.scenario("NOT-001")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_announcements_only_notifications_setting(desktop_safari_driver):
    """With Announcements only, the user is selected for an announcement but not for a feed post."""
    setting = NotificationSettingHelper.open(desktop_safari_driver, ACTIVITY_QUEST_ID)
    setting.choose_setting(1)
    assert get_notification_setting(TEST_USER_EMAIL, ORG_ID, ACTIVITY_QUEST_ID) == 1, f"Announcements only should be saved to the quest ({setting.error_text()})"

    assert user_notified(ORG_ID, ACTIVITY_QUEST_ID, TEST_USER_EMAIL, "announcement"), "An announcement should notify an Announcements only user"
    assert not user_notified(ORG_ID, ACTIVITY_QUEST_ID, TEST_USER_EMAIL, "post"), "A feed post should not notify an Announcements only user"
    assert setting.push_arrives(ORG_ID, ACTIVITY_QUEST_ID, TEST_USER_EMAIL, "announcement", True), "The announcement's push should show in the browser"
    assert not setting.push_arrives(ORG_ID, ACTIVITY_QUEST_ID, TEST_USER_EMAIL, "post", False), "No push should show for a post"
