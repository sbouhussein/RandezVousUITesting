import pytest

from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper
from helpers.web.quest_test_data import ORG_ID, OPEN_QUEST_ID, TEST_USER_EMAIL, onboarding_url


@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_onboarding_desktop_shows_restricted_banner_when_banned(desktop_safari_driver, banned_user):
    """A banned user sees RestrictedBanner on load, with no Start Quest button; uses the open quest so no domain check applies."""
    banned_user(TEST_USER_EMAIL, ORG_ID, OPEN_QUEST_ID)
    HomepageHelper(desktop_safari_driver).sign_in_and_open(onboarding_url(OPEN_QUEST_ID))
    onboarding = OnboardingPageHelper(desktop_safari_driver)

    assert AccessControlHelper(desktop_safari_driver).is_restricted_banner_visible(custom_timeout=30), \
        "Expected the RestrictedBanner for a banned user"
    assert not onboarding.is_visible(onboarding.start_quest_button, custom_timeout=2), "A banned user must not get Start Quest"
