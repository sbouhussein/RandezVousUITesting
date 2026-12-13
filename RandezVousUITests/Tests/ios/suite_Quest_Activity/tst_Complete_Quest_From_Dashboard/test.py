import pytest

from helpers.ios import CustomQuestPage, DeviceHelper, LeaderboardHelper, QuestHelper, QuestOnboardingHelper
from helpers.ios.ios_test_data import GUEST_USERNAME, QUEST_ID


@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_complete_quest_from_dashboard(rv_driver):
    app, onboarding = QuestHelper(rv_driver), QuestOnboardingHelper(rv_driver)
    app.open_guest_dashboard()
    app.click_enter_quest_code()
    onboarding.submit_code(QUEST_ID)
    onboarding.finish_as_new_user()

    DeviceHelper(rv_driver).set_simulator_location()
    quest = CustomQuestPage(rv_driver)
    quest.complete_all_activities()
    quest.dismiss_quest_completion_overlay()

    # Guest usernames repeat across leftover rows, so accept any row for this name at the expected score.
    expected, points = LeaderboardHelper(rv_driver).scores_for(GUEST_USERNAME, activities_completed=5, quest_completed=True)
    assert expected in points, f"Expected {expected} points for '{GUEST_USERNAME}' after completing the quest, saw {points}"
