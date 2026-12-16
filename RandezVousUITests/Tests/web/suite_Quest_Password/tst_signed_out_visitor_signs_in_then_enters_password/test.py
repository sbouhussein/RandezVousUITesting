import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, GoogleIdentityHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import GOOGLE_DOMAIN_EMAIL, ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID, onboarding_url


@pytest.mark.scenario("DOM-013", partial="signs in with a minted token for the fabricated Google account, not the login form")
@pytest.mark.cleanup(type="email", value=GOOGLE_DOMAIN_EMAIL)
def test_signed_out_visitor_signs_in_then_enters_password(desktop_safari_driver):
    """Signed out, the quest asks for sign-in and shows no password field; once signed in on the allowed domain, the password comes next."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        driver.get(onboarding_url(RESTRICTED_QUEST_ID))
        access, quest = AccessControlHelper(driver), QuestHelper(driver)

        banner = access.get_access_requirement_banner()
        assert banner and "@randezvous.com" in banner and "password" in banner, f"The lock banner should name both requirements, got {banner!r}"
        assert access.is_visible(access.continue_with_email_link, custom_timeout=10), "A signed-out visitor should be asked to sign in"
        assert not access.is_password_prompt_visible(custom_timeout=2), "No password field before signing in"

        GoogleIdentityHelper(driver).sign_in()
        driver.get(onboarding_url(RESTRICTED_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        assert access.is_password_prompt_visible(custom_timeout=30), "After signing in on the allowed domain, the password comes next"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "The right password should open the quest"
        assert has_quest_grant(GOOGLE_DOMAIN_EMAIL, RESTRICTED_QUEST_ID), "Joining should write a questGrants doc"
