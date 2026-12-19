import pytest

from helpers.common.access_data_helper import edited_quest, wrong_picks
from helpers.common.multiple_choice_data import CORRECT, MC_FIELDS, TRIVIA_ID, WRONG
from helpers.ios import CustomQuestPage
from helpers.ios.ios_test_data import TEST_EMAIL
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, ORG_ID


@pytest.mark.scenario("ACT-011")
@pytest.mark.cleanup(type="email", value=TEST_EMAIL)
def test_multiple_choice_wrong_pick_persists(rv_driver):
    """A wrong pick stays disabled when the prompt is reopened (read back from the profile), while the other options stay open."""
    with edited_quest(ORG_ID, ACTIVITY_QUEST_ID, **MC_FIELDS):  # restored even if the test fails
        quest = CustomQuestPage(rv_driver)
        quest.sign_in_and_join(quest_code=ACTIVITY_QUEST_ID)
        quest.open_multiple_choice("Trivia")
        quest.pick_choice(WRONG)
        assert wrong_picks(TEST_EMAIL, ACTIVITY_QUEST_ID, TRIVIA_ID, expected=[WRONG]) == [WRONG], "The miss should be recorded on the user doc"

        quest.close_prompt()
        quest.click_view_prompt()
        assert quest.is_choice_disabled(WRONG), "The wrong pick should still be disabled after reopening the prompt"
        assert not quest.is_choice_disabled(CORRECT), "Options not yet picked should stay enabled"
