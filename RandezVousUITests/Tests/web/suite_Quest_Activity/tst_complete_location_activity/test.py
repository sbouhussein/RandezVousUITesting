import pytest

from helpers.web import HomepageHelper, QuestHelper
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, TEST_USER_EMAIL, ACTIVITY_QUEST_LOCATION


@pytest.mark.scenario("ACT-006")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_complete_location_activity(desktop_safari_driver):
    HomepageHelper(desktop_safari_driver).sign_in_and_find_quest(ACTIVITY_QUEST_ID)
    quest = QuestHelper(desktop_safari_driver)
    quest.mock_geo_location(*ACTIVITY_QUEST_LOCATION)
    quest.complete_location_activity()

    assert quest.verify_activity_completion("Location"), "Location activity was not marked as completed!"
