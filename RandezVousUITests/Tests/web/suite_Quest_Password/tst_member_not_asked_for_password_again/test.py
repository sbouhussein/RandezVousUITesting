import pytest

from helpers.common.access_data_helper import grant_quest_access, join_password, set_join_password
from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import (
    CHANGED_QUEST_JOIN_PASSWORD, ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD, TEST_USER_EMAIL, onboarding_url,
)


@pytest.mark.scenario("DOM-011")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_member_not_asked_for_password_again(desktop_safari_driver):
    """A member who joined before the admin changed the password goes straight into the quest, with no password prompt."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        grant_quest_access(TEST_USER_EMAIL, ORG_ID, OPEN_QUEST_ID)  # joined under the old password
        set_join_password(ORG_ID, OPEN_QUEST_ID, CHANGED_QUEST_JOIN_PASSWORD)
        HomepageHelper(driver).sign_in_and_open(onboarding_url(OPEN_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)

        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "A member should go straight into the quest"
        assert not access.is_password_prompt_visible(custom_timeout=2), "A member must not be asked for the password again"
