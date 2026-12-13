import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant
from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper
from helpers.web.quest_test_data import RESTRICTED_QUEST_ID, TEST_USER_EMAIL, onboarding_url


@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_onboarding_desktop_shows_switch_accounts_for_wrong_domain_email(desktop_safari_driver):
    """A verified email/password account off the allowed domain gets the wrong-domain step and "Switch accounts"."""
    clear_stale_grant(TEST_USER_EMAIL, RESTRICTED_QUEST_ID)  # a leftover grant would skip the domain check
    HomepageHelper(desktop_safari_driver).sign_in_and_open(onboarding_url(RESTRICTED_QUEST_ID))
    OnboardingPageHelper(desktop_safari_driver).click_start_quest()

    access = AccessControlHelper(desktop_safari_driver)
    assert access.is_wrong_domain_message_visible(custom_timeout=15), "Expected the wrong-domain step"
    message = access.get_wrong_domain_message()
    assert TEST_USER_EMAIL in message and "@randezvous.com" in message, f"Message should name both: {message!r}"
    assert access.is_visible(access.switch_accounts_button, custom_timeout=5), "Expected 'Switch accounts'"
    assert not access.is_visible(access.sign_in_with_google_button, custom_timeout=2), \
        "Signed-in users switch accounts; Google sign-in is only offered when signed out"
    assert not has_quest_grant(TEST_USER_EMAIL, RESTRICTED_QUEST_ID), "A wrong-domain join must not create a grant"
