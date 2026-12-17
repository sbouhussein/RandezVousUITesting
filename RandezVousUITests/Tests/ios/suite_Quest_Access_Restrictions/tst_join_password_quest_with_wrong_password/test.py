import pytest

from helpers.common.access_data_helper import has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.ios.ios_test_data import TEST_EMAIL
from helpers.web.quest_test_data import ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD, WRONG_QUEST_JOIN_PASSWORD


@pytest.mark.scenario("DOM-007")
def test_join_password_quest_with_wrong_password(rv_driver):
    """A wrong password is refused by the server with no grant; the prompt comes back, and a retry with the right one joins."""
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(OPEN_QUEST_ID)
        access.submit_quest_password(WRONG_QUEST_JOIN_PASSWORD)

        assert access.wait_for_text("doesn't match", timeout=20), "Expected the server's wrong-password message"
        assert access.is_password_prompt_visible(timeout=5), "The password prompt should come back for a retry"
        assert not access.is_joined(timeout=2), "A wrong password must not open the quest"
        assert not has_quest_grant(TEST_EMAIL, OPEN_QUEST_ID), "A wrong password must not write a questGrants doc"

        access.submit_quest_password(QUEST_JOIN_PASSWORD)
        assert access.is_joined(timeout=20), "Retrying with the right password should join"
