import pytest

from helpers.common.access_data_helper import edited_quest, wrong_picks
from helpers.common.multiple_choice_data import CORRECT, EARNED_AFTER_ONE_MISS, EXPLANATION, MC_FIELDS, MISS_MESSAGE, TRIVIA_ID, WORTH_BEFORE_ANSWERING, WRONG
from helpers.web import HomepageHelper, QuestHelper
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, BASE_URL, ORG_ID, TEST_USER_EMAIL


@pytest.mark.scenario("ACT-010")
@pytest.mark.usefixtures("fresh_web_backend")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_complete_multiple_choice_activity(desktop_safari_driver):
    """A wrong pick is greyed out and recorded; the correct pick completes the activity with the penalty applied and shows the explanation."""
    driver = desktop_safari_driver
    with edited_quest(ORG_ID, ACTIVITY_QUEST_ID, **MC_FIELDS):  # restored even if the test fails
        driver.get(BASE_URL)
        HomepageHelper(driver).sign_in_and_find_quest(ACTIVITY_QUEST_ID)
        quest = QuestHelper(driver)
        quest.open_trivia_complete_form()
        assert quest.is_text_visible(WORTH_BEFORE_ANSWERING), "The activity's worth and penalty should be shown before answering"

        quest.pick_choice(WRONG)
        assert quest.is_text_visible(MISS_MESSAGE), "A wrong pick should show the gentle miss message"
        assert quest.is_choice_disabled(WRONG), "A wrong pick should be greyed out"
        assert quest.is_text_visible(f"Worth 100 {EARNED_AFTER_ONE_MISS} pts"), "The lowered worth should show next to the struck-out original"
        assert wrong_picks(TEST_USER_EMAIL, ACTIVITY_QUEST_ID, TRIVIA_ID, expected=[WRONG]) == [WRONG], "The miss should be recorded on the user doc"

        quest.pick_choice(CORRECT)
        assert quest.is_text_visible(f"Correct! +{EARNED_AFTER_ONE_MISS} points — {EXPLANATION}"), "The toast should show the points after the penalty and the explanation"
        assert quest.verify_activity_completion("Trivia"), "The multiple-choice activity should be completed"
        assert quest.is_text_on_activity_details("Trivia", EXPLANATION), "The explanation should show once the activity is completed"
