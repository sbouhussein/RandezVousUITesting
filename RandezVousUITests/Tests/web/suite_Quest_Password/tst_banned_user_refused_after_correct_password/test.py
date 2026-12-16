import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, GoogleIdentityHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import GOOGLE_DOMAIN_EMAIL, ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID, onboarding_url

REASON = "Automated test restriction: password quest ban"


@pytest.mark.scenario("DOM-012", partial="fabricated Google-provider account; consent screen not driven")
@pytest.mark.cleanup(type="email", value=GOOGLE_DOMAIN_EMAIL)
def test_banned_user_refused_after_correct_password(desktop_safari_driver, restrict):
    """A banned user on the allowed domain gets the ban, not a password prompt: the server checks the ban before the
    password, and web only shows the prompt when the server asks for one."""
    driver = desktop_safari_driver
    restrict(GOOGLE_DOMAIN_EMAIL, level="quest", qid=RESTRICTED_QUEST_ID, reason=REASON)
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        GoogleIdentityHelper(driver).sign_in()
        driver.get(onboarding_url(RESTRICTED_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)

        assert access.is_restricted_banner_visible(custom_timeout=30), "A banned user should get the ban banner"
        assert REASON in driver.page_source, "The banner should show the ban's reason"
        assert not access.is_password_prompt_visible(custom_timeout=2), "The ban comes before the password, so no prompt"
        assert not quest.is_visible(quest.honor_activity_locator, custom_timeout=2), "The quest's activities must stay hidden"
        assert not has_quest_grant(GOOGLE_DOMAIN_EMAIL, RESTRICTED_QUEST_ID), "A banned user must not get a questGrants doc"
