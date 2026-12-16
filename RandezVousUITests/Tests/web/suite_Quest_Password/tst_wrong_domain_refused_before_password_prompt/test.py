import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, GoogleIdentityHelper, OnboardingPageHelper
from helpers.web.quest_test_data import (
    GOOGLE_WRONG_DOMAIN_EMAIL, GOOGLE_WRONG_DOMAIN_UID, ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID, onboarding_url,
)


@pytest.mark.scenario("DOM-009")
@pytest.mark.cleanup(type="email", value=GOOGLE_WRONG_DOMAIN_EMAIL)
def test_wrong_domain_refused_before_password_prompt(desktop_safari_driver):
    """On a domain-restricted, password-protected quest, a wrong-domain account is refused on the domain and never sees the password field."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        GoogleIdentityHelper(driver).sign_in(GOOGLE_WRONG_DOMAIN_UID)
        driver.get(onboarding_url(RESTRICTED_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access = AccessControlHelper(driver)

        message = access.get_wrong_domain_message()
        assert message and "@randezvous.com" in message, f"Expected the wrong-domain refusal naming the domain, got {message!r}"
        assert access.is_visible(access.switch_accounts_button, custom_timeout=5), "Expected a 'Switch accounts' remedy"
        assert not access.is_password_prompt_visible(custom_timeout=3), "The password field must not appear for a wrong-domain account"
        assert not has_quest_grant(GOOGLE_WRONG_DOMAIN_EMAIL, RESTRICTED_QUEST_ID), "A wrong-domain account must not get a questGrants doc"
