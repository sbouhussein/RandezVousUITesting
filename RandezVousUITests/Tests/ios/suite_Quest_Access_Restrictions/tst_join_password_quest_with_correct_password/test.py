import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.ios.ios_test_data import TEST_EMAIL
from helpers.web.quest_test_data import ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD


@pytest.mark.scenario("DOM-006")
def test_join_password_quest_with_correct_password(rv_driver):
    """A signed-in user starting a password-protected quest is asked for the password and joins with the right one."""
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(OPEN_QUEST_ID)
        assert access.is_password_prompt_visible(), "Starting the quest should ask for its password"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert access.is_joined(timeout=20), "The right password should open the quest"
        assert has_quest_grant(TEST_EMAIL, OPEN_QUEST_ID), "Joining should write a questGrants doc"
