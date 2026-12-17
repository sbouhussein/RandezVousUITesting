import pytest

from helpers.common.access_data_helper import has_quest_grant
from helpers.ios import AccessHelper
from helpers.web.quest_test_data import RESTRICTED_QUEST_ID


@pytest.mark.scenario("DOM-001", "DOM-004")
def test_join_domain_quest_blocked_for_wrong_google_domain(rv_driver, wrong_domain_user):
    """An account on another domain is refused by the app before any join: told the quest needs the allowed domain, offered Google sign-in, and never joins."""
    email, password = wrong_domain_user
    access = AccessHelper(rv_driver)
    access.try_join(RESTRICTED_QUEST_ID, email, password)

    assert access.wait_for_text("requires a verified @randezvous.com email"), "The access step should name the allowed domain"
    assert access.wait_for_text("doesn't have access", timeout=5), "The step should say the current account has no access"
    assert access.wait_for_text("Continue with Google", timeout=5), "A wrong-domain account should be offered Google sign-in"
    assert access.wait_for_text("sign you out", timeout=5), "It should warn that continuing signs the current account out"
    assert not access.is_joined(timeout=3), "A wrong-domain account must not reach the quest"
    assert not has_quest_grant(email, RESTRICTED_QUEST_ID), "A wrong-domain account must not get a quest grant"
