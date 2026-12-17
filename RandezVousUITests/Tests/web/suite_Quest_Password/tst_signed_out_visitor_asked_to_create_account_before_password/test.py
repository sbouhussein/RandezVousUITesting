import pytest

from helpers.common.access_data_helper import join_password
from helpers.web import AccessControlHelper
from helpers.web.quest_test_data import OPEN_QUEST_ID, ORG_ID, QUEST_JOIN_PASSWORD, onboarding_url


@pytest.mark.scenario("DOM-014")
def test_signed_out_visitor_asked_to_create_account_before_password(desktop_safari_driver):
    """Signed out, a password-protected quest (no domain restriction) asks for an account and shows no password field."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        driver.get(onboarding_url(OPEN_QUEST_ID))
        access = AccessControlHelper(driver)

        banner = access.get_access_requirement_banner()
        assert banner and "account" in banner and "password" in banner, f"The lock banner should name both requirements, got {banner!r}"
        assert access.is_visible(access.create_account_link, custom_timeout=10), "A signed-out visitor should be asked to create an account"
        assert not access.is_password_prompt_visible(custom_timeout=2), "No password field before signing in"
