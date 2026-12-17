import pytest

from helpers.common.access_data_helper import clear_stale_grant, edited_quest, has_quest_grant
from helpers.web import HomepageHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import OPEN_QUEST_ID, ORG_ID, onboarding_url


@pytest.mark.scenario("DOM-016")
def test_unverified_account_joins_require_account_quest(desktop_safari_driver, unverified_user):
    """An account with an unconfirmed email joins an account-required quest with no domain restriction."""
    email, password = unverified_user
    clear_stale_grant(email, OPEN_QUEST_ID)
    driver = desktop_safari_driver
    with edited_quest(ORG_ID, OPEN_QUEST_ID, requireAccount=True):
        HomepageHelper(driver).sign_in_and_open(onboarding_url(OPEN_QUEST_ID), email, password)
        OnboardingPageHelper(driver).click_start_quest()
        quest = QuestHelper(driver)

        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "No email confirmation is needed without a domain restriction"
        assert has_quest_grant(email, OPEN_QUEST_ID), "Joining should write a questGrants doc"
