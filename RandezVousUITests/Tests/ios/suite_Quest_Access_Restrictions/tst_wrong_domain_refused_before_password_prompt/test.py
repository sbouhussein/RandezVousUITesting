import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant, join_password
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID


@pytest.mark.scenario("DOM-009")
def test_wrong_domain_refused_before_password_prompt(rv_driver, wrong_domain_user):
    """On a domain-restricted, password-protected quest, the app refuses a wrong-domain account itself, before any password prompt."""
    email, password = wrong_domain_user
    clear_stale_grant(email, RESTRICTED_QUEST_ID)
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        access = AccessHelper(rv_driver)
        access.try_join(RESTRICTED_QUEST_ID, email, password)

        assert access.wait_for_text("doesn't have access", timeout=20), "The account should be refused on the domain"
        assert access.wait_for_text("@randezvous.com", timeout=5), "The refusal should name the allowed domain"
        assert not access.is_password_prompt_visible(timeout=3), "The password prompt must not appear for a wrong-domain account"
        assert not access.is_joined(timeout=2), "A wrong-domain account must not reach the quest"
        assert not has_quest_grant(email, RESTRICTED_QUEST_ID), "A wrong-domain account must not get a quest grant"
