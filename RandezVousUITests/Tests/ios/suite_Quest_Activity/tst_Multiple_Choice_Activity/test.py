import pytest

from helpers.common.access_data_helper import edited_quest, wrong_picks
from helpers.common.multiple_choice_data import (CORRECT, EARNED_AFTER_ONE_MISS, EXPLANATION, MC_FIELDS, MISS_MESSAGE,
                                                 SCORE_AFTER_ONE_MISS, TRIVIA_ID, WORTH_BEFORE_ANSWERING, WRONG)
from helpers.ios import CustomQuestPage, LeaderboardHelper
from helpers.ios.ios_test_data import TEST_EMAIL, TEST_USERNAME
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, ORG_ID


@pytest.mark.scenario("ACT-010", "LB-004")
@pytest.mark.cleanup(type="email", value=TEST_EMAIL)
def test_multiple_choice_activity(rv_driver):
    """A wrong pick is greyed out, lowers the activity's worth and is recorded; the correct pick completes the activity and scores the rest.
    The leaderboard check needs the scoring Cloud Function deployed to QA."""
    with edited_quest(ORG_ID, ACTIVITY_QUEST_ID, **MC_FIELDS):  # restored even if the test fails
        quest = CustomQuestPage(rv_driver)
        quest.sign_in_and_join(quest_code=ACTIVITY_QUEST_ID)
        quest.open_multiple_choice("Trivia")
        assert quest.is_label_visible(WORTH_BEFORE_ANSWERING), "The activity's worth and penalty should be shown before answering"

        quest.pick_choice(WRONG)
        assert quest.is_label_visible(MISS_MESSAGE), "A wrong pick should show the gentle miss message"
        assert quest.is_choice_disabled(WRONG), "A wrong pick should be greyed out"
        assert wrong_picks(TEST_EMAIL, ACTIVITY_QUEST_ID, TRIVIA_ID, expected=[WRONG]) == [WRONG], "The miss should be recorded on the user doc"

        quest.pick_choice(CORRECT)
        labels = quest.points_screen_labels(f"Correct! {EXPLANATION}")
        assert labels, "The points screen should headline the explanation"
        assert f"+ {EARNED_AFTER_ONE_MISS} points" in labels, f"The points screen should show the points after the penalty, got {labels}"
        quest.finish_after_correct_pick()

        actual = LeaderboardHelper(rv_driver).get_score(TEST_USERNAME, expected_points=SCORE_AFTER_ONE_MISS, timeout=30)
        assert actual == SCORE_AFTER_ONE_MISS, f"Expected {SCORE_AFTER_ONE_MISS} points after one miss, got {actual}"
