import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, GoogleIdentityHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import (
    GOOGLE_DOMAIN_EMAIL, ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID, WRONG_QUEST_JOIN_PASSWORD, onboarding_url,
)


@pytest.mark.scenario("DOM-010", partial="fabricated Google-provider account; consent screen not driven")
@pytest.mark.cleanup(type="email", value=GOOGLE_DOMAIN_EMAIL)
def test_right_domain_with_wrong_password_refused(desktop_safari_driver):
    """An account on the allowed domain reaches the password prompt, and the server refuses a wrong password."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        GoogleIdentityHelper(driver).sign_in()
        driver.get(onboarding_url(RESTRICTED_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)
        access.submit_quest_password(WRONG_QUEST_JOIN_PASSWORD)

        error = access.get_password_error()
        assert error and "doesn't match" in error, f"Expected the server's wrong-password message, got {error!r}"
        assert "/onboarding" in driver.current_url, "A wrong password must not open the quest"
        assert not quest.is_visible(quest.honor_activity_locator, custom_timeout=2), "The quest's activities must stay hidden"
        assert not has_quest_grant(GOOGLE_DOMAIN_EMAIL, RESTRICTED_QUEST_ID), "A wrong password must not write a questGrants doc"
