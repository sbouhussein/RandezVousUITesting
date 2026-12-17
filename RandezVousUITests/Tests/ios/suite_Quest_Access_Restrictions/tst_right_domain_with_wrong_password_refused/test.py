import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID, WRONG_QUEST_JOIN_PASSWORD


@pytest.mark.scenario("DOM-010", partial="fabricated Google-provider account; consent screen not driven")
def test_right_domain_with_wrong_password_refused(rv_driver, domain_user):
    """An account on the allowed domain reaches the password prompt, and the server refuses a wrong password."""
    email, password = domain_user
    clear_stale_grant(email, RESTRICTED_QUEST_ID)
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(RESTRICTED_QUEST_ID, email, password)
        access.submit_quest_password(WRONG_QUEST_JOIN_PASSWORD)

        assert access.wait_for_text("doesn't match", timeout=20), "Expected the server's wrong-password message"
        assert not access.is_joined(timeout=2), "A wrong password must not open the quest"
        assert not has_quest_grant(email, RESTRICTED_QUEST_ID), "A wrong password must not write a questGrants doc"
