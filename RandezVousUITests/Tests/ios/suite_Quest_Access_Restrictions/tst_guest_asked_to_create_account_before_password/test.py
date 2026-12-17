import pytest

from helpers.common.access_data_helper import join_password
from helpers.ios import AccessHelper, GuestJoinHelper
from helpers.ios.ios_test_data import GUEST_USERNAME
from helpers.web.quest_test_data import OPEN_QUEST_ID, ORG_ID, QUEST_JOIN_PASSWORD


@pytest.mark.scenario("DOM-014")
@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_guest_asked_to_create_account_before_password(rv_driver):
    """A guest entering a password-protected quest's code (no domain restriction) is asked for an account, with no password prompt yet."""
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        guest = GuestJoinHelper(rv_driver)
        guest.open_dashboard()
        guest.enter_code(OPEN_QUEST_ID)
        access = AccessHelper(rv_driver)

        assert access.wait_for_text("Account Required"), "A guest should be stopped at the Account Required step"
        assert not access.is_password_prompt_visible(timeout=3), "The password comes after creating an account, not before"
