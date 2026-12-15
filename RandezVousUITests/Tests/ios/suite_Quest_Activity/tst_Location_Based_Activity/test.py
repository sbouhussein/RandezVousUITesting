import pytest

from helpers.ios import CustomQuestPage, LeaderboardHelper, DeviceHelper
from helpers.ios.ios_test_data import TEST_EMAIL


@pytest.mark.scenario("ACT-006")
@pytest.mark.cleanup(type="email", value=TEST_EMAIL)
def test_location_based_activity(rv_driver):
    quest = CustomQuestPage(rv_driver)
    quest.sign_in_and_join()
    DeviceHelper(rv_driver).set_simulator_location()
    quest.complete_location_activity("Location")

    expected, actual = LeaderboardHelper(rv_driver).score_check(activities_completed=1)
    assert actual == expected, f"Expected {expected} points on the leaderboard after the activity, got {actual}"
