import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import OPEN_QUEST_ID, ORG_ID, QUEST_JOIN_PASSWORD


@pytest.mark.scenario("DOM-015")
def test_unverified_account_joins_password_quest(rv_driver, unverified_user):
    """An account with an unconfirmed email joins a password-protected quest with no domain restriction: password, then in."""
    email, password = unverified_user
    clear_stale_grant(email, OPEN_QUEST_ID)
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(OPEN_QUEST_ID, email, password)
        assert access.is_password_prompt_visible(), "Starting the quest should ask for its password"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert access.is_joined(timeout=20), "No email confirmation is needed without a domain restriction"
        assert has_quest_grant(email, OPEN_QUEST_ID), "Joining should write a questGrants doc"
