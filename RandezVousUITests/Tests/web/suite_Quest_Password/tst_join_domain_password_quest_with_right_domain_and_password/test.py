import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, GoogleIdentityHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import GOOGLE_DOMAIN_EMAIL, ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID, onboarding_url


@pytest.mark.scenario("DOM-008", partial="fabricated Google-provider account; consent screen not driven")
@pytest.mark.cleanup(type="email", value=GOOGLE_DOMAIN_EMAIL)
def test_join_domain_password_quest_with_right_domain_and_password(desktop_safari_driver):
    """An account on the allowed domain passes the domain check, is then asked for the password, and joins."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        GoogleIdentityHelper(driver).sign_in()
        driver.get(onboarding_url(RESTRICTED_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)
        assert access.is_password_prompt_visible(custom_timeout=30), "After the domain check passes, the password should be asked for"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "The right domain and password should open the quest"
        assert has_quest_grant(GOOGLE_DOMAIN_EMAIL, RESTRICTED_QUEST_ID), "Joining should write a questGrants doc"
