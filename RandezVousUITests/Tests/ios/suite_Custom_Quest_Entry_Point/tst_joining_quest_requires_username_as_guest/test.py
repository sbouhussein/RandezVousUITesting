import pytest

from helpers.ios import QuestHelper, QuestOnboardingHelper
from helpers.ios.ios_test_data import GUEST_USERNAME, QUEST_ID


@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_joining_quest_requires_username_as_guest(rv_driver):
    """A guest entering a code on the Quests tab must choose a username before Join Quest is enabled."""
    app, onboarding = QuestHelper(rv_driver), QuestOnboardingHelper(rv_driver)
    app.open_guest_dashboard()
    app.click_enter_quest_code()
    onboarding.submit_code(QUEST_ID)

    assert onboarding.is_username_step_displayed(), "A guest should be asked to choose a username"
    assert onboarding.is_join_enabled() is False, "Join Quest should be disabled until a username is entered"
    onboarding.enter_username(GUEST_USERNAME)
    assert onboarding.is_join_enabled() is True, "Join Quest should be enabled once a username is entered"
    onboarding.submit_username()
    onboarding.click_start_adventure()
    assert onboarding.is_joined(timeout=15), "The guest should land in the quest"
