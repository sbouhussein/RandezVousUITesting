import pytest

from helpers.ios import QuestHelper, QuestOnboardingHelper
from helpers.ios.ios_test_data import GUEST_USERNAME
from helpers.web.quest_test_data import REQUIRE_ACCOUNT_QUEST_ID


@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_guest_cannot_join_require_account_quest(rv_driver):
    """A guest entering a requireAccount quest's code is asked to create an account instead of joining."""
    app, access = QuestHelper(rv_driver), QuestOnboardingHelper(rv_driver)
    app.open_guest_dashboard()
    app.click_enter_quest_code()
    access.submit_code(REQUIRE_ACCOUNT_QUEST_ID)

    assert access.wait_for_text("Account Required", timeout=30), "A guest should be stopped at Account Required"
    assert access.wait_for_text("Create an account to join", timeout=5), "The step should ask for an account"
    assert access.wait_for_text("with Apple", timeout=5), "The step should offer Apple sign-in"
    assert access.wait_for_text("Continue with Email", timeout=5), "The step should offer email sign-up"
    assert not access.is_username_step_displayed(custom_timeout=2), "A guest must not reach the username step"
    assert not access.is_joined(timeout=2), "A guest must not join a requireAccount quest"
