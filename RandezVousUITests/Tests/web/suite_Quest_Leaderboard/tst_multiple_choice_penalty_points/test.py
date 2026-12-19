import pytest

from helpers.common.access_data_helper import edited_quest
from helpers.common.multiple_choice_data import CORRECT, MC_FIELDS, MISS_MESSAGE, SCORE_AFTER_ONE_MISS, WRONG
from helpers.web import HomepageHelper, LeaderboardPageHelper, QuestHelper
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, BASE_URL, ORG_ID, TEST_USER_EMAIL

USERNAME = "OmarTesting"


@pytest.mark.scenario("LB-004")
@pytest.mark.usefixtures("fresh_web_backend")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_multiple_choice_penalty_points(desktop_safari_driver):
    """The leaderboard credits a multiple-choice activity minus the penalty per wrong pick (needs the scoring Cloud Function deployed to QA)."""
    driver = desktop_safari_driver
    with edited_quest(ORG_ID, ACTIVITY_QUEST_ID, **MC_FIELDS):  # restored even if the test fails
        driver.get(BASE_URL)
        HomepageHelper(driver).sign_in_and_find_quest(ACTIVITY_QUEST_ID)
        quest = QuestHelper(driver)
        quest.open_trivia_complete_form()
        quest.pick_choice(WRONG)
        assert quest.is_text_visible(MISS_MESSAGE), "A wrong pick should show the gentle miss message"
        quest.pick_choice(CORRECT)
        assert quest.verify_activity_completion("Trivia"), "The multiple-choice activity should be completed"

        row = LeaderboardPageHelper(driver).get_row(ACTIVITY_QUEST_ID, USERNAME, points=SCORE_AFTER_ONE_MISS, timeout=30)
        assert row and row["points"] == SCORE_AFTER_ONE_MISS, f"Expected {SCORE_AFTER_ONE_MISS} points after one miss, got {row}"
