import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD, TEST_USER_EMAIL, onboarding_url


@pytest.mark.scenario("DOM-006")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_join_password_quest_with_correct_password(desktop_safari_driver):
    """A signed-in user starting a password-protected quest is asked for the password and joins with the right one."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        HomepageHelper(driver).sign_in_and_open(onboarding_url(OPEN_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)
        assert access.is_password_prompt_visible(custom_timeout=30), "Starting the quest should ask for its password"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "The right password should open the quest"
        assert has_quest_grant(TEST_USER_EMAIL, OPEN_QUEST_ID), "Joining should write a questGrants doc"
