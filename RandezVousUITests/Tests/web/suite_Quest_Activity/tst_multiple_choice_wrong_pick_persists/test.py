import pytest

from helpers.common.access_data_helper import edited_quest
from helpers.common.multiple_choice_data import CORRECT, MC_FIELDS, MISS_MESSAGE, WRONG
from helpers.web import HomepageHelper, QuestHelper
from helpers.web.quest_test_data import ACTIVITY_QUEST_ID, BASE_URL, ORG_ID, TEST_USER_EMAIL


@pytest.mark.scenario("ACT-011")
@pytest.mark.usefixtures("fresh_web_backend")
@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_multiple_choice_wrong_pick_persists(desktop_safari_driver):
    """A wrong pick stays disabled after a page reload, so it can't be retried for free; the other options stay open."""
    driver = desktop_safari_driver
    with edited_quest(ORG_ID, ACTIVITY_QUEST_ID, **MC_FIELDS):  # restored even if the test fails
        driver.get(BASE_URL)
        HomepageHelper(driver).sign_in_and_find_quest(ACTIVITY_QUEST_ID)
        quest = QuestHelper(driver)
        quest.open_trivia_complete_form()
        quest.pick_choice(WRONG)
        assert quest.is_text_visible(MISS_MESSAGE), "A wrong pick should show the gentle miss message"
        quest.close_dialog()

        driver.refresh()
        quest.open_trivia_complete_form()
        assert quest.is_choice_disabled(WRONG), "The wrong pick should still be disabled after a reload"
        assert not quest.is_choice_disabled(CORRECT), "Options not yet picked should stay enabled"
