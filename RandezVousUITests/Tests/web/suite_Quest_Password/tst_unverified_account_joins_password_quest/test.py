import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant, join_password
from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import OPEN_QUEST_ID, ORG_ID, QUEST_JOIN_PASSWORD, onboarding_url


@pytest.mark.scenario("DOM-015")
def test_unverified_account_joins_password_quest(desktop_safari_driver, unverified_user):
    """An account with an unconfirmed email joins a password-protected quest with no domain restriction: password, then in."""
    email, password = unverified_user
    clear_stale_grant(email, OPEN_QUEST_ID)
    driver = desktop_safari_driver
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        HomepageHelper(driver).sign_in_and_open(onboarding_url(OPEN_QUEST_ID), email, password)
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)
        assert access.is_password_prompt_visible(custom_timeout=30), "Starting the quest should ask for its password"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "No email confirmation is needed without a domain restriction"
        assert has_quest_grant(email, OPEN_QUEST_ID), "Joining should write a questGrants doc"
