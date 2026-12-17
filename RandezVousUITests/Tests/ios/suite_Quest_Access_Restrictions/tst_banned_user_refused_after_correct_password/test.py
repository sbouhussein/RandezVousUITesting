import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID

REASON = "Automated test restriction: password quest ban"


@pytest.mark.scenario("DOM-012", partial="fabricated Google-provider account; consent screen not driven")
def test_banned_user_refused_after_correct_password(rv_driver, domain_user, restrict):
    """A banned user on the allowed domain is still shown the password prompt (no client-side ban check), and the
    correct password gets the ban's reason, not a password error."""
    email, password = domain_user
    clear_stale_grant(email, RESTRICTED_QUEST_ID)
    restrict(email, level="quest", qid=RESTRICTED_QUEST_ID, reason=REASON)
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(RESTRICTED_QUEST_ID, email, password)
        assert access.is_password_prompt_visible(), "A banned user should still get the password prompt first"
        access.submit_quest_password(QUEST_JOIN_PASSWORD)

        assert access.wait_for_text(REASON, timeout=20), "The correct password should end in the ban's reason"
        assert not access.wait_for_text("doesn't match", timeout=2), "The refusal is the ban, not a password error"
        assert not access.is_joined(timeout=2), "A banned user must not reach the quest"
        assert not has_quest_grant(email, RESTRICTED_QUEST_ID), "A banned user must not get a quest grant"
