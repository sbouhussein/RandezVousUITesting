import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID


@pytest.mark.scenario("DOM-008", partial="fabricated Google-provider account; consent screen not driven")
def test_join_domain_password_quest_with_right_domain_and_password(rv_driver, domain_user):
    """An account on the allowed domain passes the domain check, is then asked for the password, and joins."""
    email, password = domain_user
    clear_stale_grant(email, RESTRICTED_QUEST_ID)  # the fixture's uid is fixed, so a grant can outlive the account
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(RESTRICTED_QUEST_ID, email, password)
        assert access.is_password_prompt_visible(), "After the domain check passes, the password should be asked for"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert access.is_joined(timeout=20), "The right domain and password should open the quest"
        assert has_quest_grant(email, RESTRICTED_QUEST_ID), "Joining should write a questGrants doc"
