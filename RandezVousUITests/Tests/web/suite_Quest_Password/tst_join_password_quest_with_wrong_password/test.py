import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import (
    ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD, TEST_USER_EMAIL, WRONG_QUEST_JOIN_PASSWORD, onboarding_url,
)


@pytest.mark.scenario("DOM-007")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_join_password_quest_with_wrong_password(desktop_safari_driver):
    """A wrong password is refused by the server with no grant and no quest content; the prompt stays, and a retry with the right one joins."""
    driver = desktop_safari_driver
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        HomepageHelper(driver).sign_in_and_open(onboarding_url(OPEN_QUEST_ID))
        OnboardingPageHelper(driver).click_start_quest()
        access, quest = AccessControlHelper(driver), QuestHelper(driver)
        access.submit_quest_password(WRONG_QUEST_JOIN_PASSWORD)

        error = access.get_password_error()
        assert error and "doesn't match" in error, f"Expected the server's wrong-password message, got {error!r}"
        assert access.is_password_prompt_visible(custom_timeout=5), "The password prompt should stay for a retry"
        assert "/onboarding" in driver.current_url, "A wrong password must not open the quest"
        assert not quest.is_visible(quest.honor_activity_locator, custom_timeout=2), "The quest's activities must stay hidden"
        assert not has_quest_grant(TEST_USER_EMAIL, OPEN_QUEST_ID), "A wrong password must not write a questGrants doc"

        access.submit_quest_password(QUEST_JOIN_PASSWORD)
        assert quest.is_visible(quest.honor_activity_locator, custom_timeout=30), "Retrying with the right password should join"
