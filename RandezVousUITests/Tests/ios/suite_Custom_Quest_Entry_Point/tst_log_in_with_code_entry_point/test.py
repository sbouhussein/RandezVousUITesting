import pytest

from helpers.ios import QuestHelper, QuestOnboardingHelper
from helpers.ios.ios_test_data import GUEST_USERNAME, QUEST_ID


@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_log_in_with_code_entry_point(rv_driver):
    app, onboarding = QuestHelper(rv_driver), QuestOnboardingHelper(rv_driver)
    app.sign_out_if_signed_in()
    app.click_login_with_code()
    onboarding.submit_code(QUEST_ID)
    onboarding.finish_as_new_user()
