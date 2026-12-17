import pytest

from helpers.common.access_data_helper import join_password
from helpers.ios import AccessHelper, GuestJoinHelper
from helpers.ios.ios_test_data import GUEST_USERNAME
from helpers.web.quest_test_data import ORG_ID, QUEST_JOIN_PASSWORD, RESTRICTED_QUEST_ID


@pytest.mark.scenario("DOM-013", partial="checks sign-in comes before the password; signing in from the Access Required step isn't driven")
@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_guest_asked_to_sign_in_before_password(rv_driver):
    """A guest entering a domain-restricted, password-protected quest's code is asked to sign in first, with no password prompt yet."""
    with join_password(ORG_ID, RESTRICTED_QUEST_ID, QUEST_JOIN_PASSWORD):
        guest = GuestJoinHelper(rv_driver)
        guest.open_dashboard()
        guest.enter_code(RESTRICTED_QUEST_ID)
        access = AccessHelper(rv_driver)

        assert access.wait_for_text("Access Required"), "A guest should be stopped at the Access Required step"
        assert access.wait_for_text("@randezvous.com", timeout=5), "The step should name the allowed domain"
        assert not access.is_password_prompt_visible(timeout=3), "The password comes after signing in, not before"
