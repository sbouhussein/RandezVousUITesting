import pytest

from helpers.common.access_data_helper import clear_stale_grant, edited_quest, has_quest_grant
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import OPEN_QUEST_ID, ORG_ID


@pytest.mark.scenario("DOM-016")
def test_unverified_account_joins_require_account_quest(rv_driver, unverified_user):
    """An account with an unconfirmed email joins an account-required quest with no domain restriction."""
    email, password = unverified_user
    clear_stale_grant(email, OPEN_QUEST_ID)
    with edited_quest(ORG_ID, OPEN_QUEST_ID, requireAccount=True):
        access = AccessHelper(rv_driver)
        access.try_join(OPEN_QUEST_ID, email, password)

        assert access.is_joined(timeout=20), "No email confirmation is needed without a domain restriction"
        assert has_quest_grant(email, OPEN_QUEST_ID), "Joining should write a questGrants doc"
