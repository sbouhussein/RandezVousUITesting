import pytest

from helpers.common.access_data_helper import has_quest_grant
from helpers.ios import AccessHelper
from helpers.ios.ios_test_data import TEST_EMAIL, TEST_PASSWORD
from helpers.web.quest_test_data import RESTRICTED_QUEST_ID


@pytest.mark.scenario("DOM-001", partial="email/password account only")
@pytest.mark.scenario("DOM-004", partial="checks Google sign-in is offered; the switch is not driven")
def test_email_password_user_must_use_google_for_domain_quest(rv_driver):
    """An email/password account off the allowed domain is refused by the app before any join, and offered Google sign-in
    (which signs it out; not driven). A verified email/password account on the domain would join, so it isn't used here."""
    access = AccessHelper(rv_driver)
    access.try_join(RESTRICTED_QUEST_ID, TEST_EMAIL, TEST_PASSWORD)

    assert access.wait_for_text("requires a verified @randezvous.com email"), "The access step should name the allowed domain"
    assert access.wait_for_text("doesn't have access", timeout=5), "The account should be told it lacks access"
    assert access.wait_for_text("Continue with Google", timeout=5), "The account should be offered Google sign-in"
    assert access.wait_for_text("sign you out", timeout=5), "It should warn that continuing signs the current account out"
    assert not access.is_joined(timeout=3), "A wrong-domain account must not reach the restricted quest"
    assert not has_quest_grant(TEST_EMAIL, RESTRICTED_QUEST_ID), "A wrong-domain account must not get a quest grant"
