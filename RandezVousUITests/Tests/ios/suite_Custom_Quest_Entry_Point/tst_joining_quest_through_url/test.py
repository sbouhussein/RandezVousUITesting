import pytest

from helpers.ios import CustomQuestPage, QuestHelper, QuestOnboardingHelper
from helpers.ios.device_helper import RV_BUNDLE_ID
from helpers.ios.firebase_cleanup_helper import cleanup_user_data
from helpers.ios.ios_test_data import GUEST_USERNAME, TEST_EMAIL

QUEST_URL = "https://www.randezvous.com/quest/organization/test-org/test-automation-quest/onboarding"


def open_link(driver):
    driver.execute_script("mobile: deepLink", {"url": QUEST_URL, "bundleId": RV_BUNDLE_ID})


@pytest.mark.cleanup(type="username", value=GUEST_USERNAME)
def test_joining_quest_through_url(rv_driver):
    """The quest link joins a guest (after picking a username), then a signed-in user straight into the quest."""
    quest, onboarding = CustomQuestPage(rv_driver), QuestOnboardingHelper(rv_driver)
    QuestHelper(rv_driver).sign_out_if_signed_in()  # a login left in the keychain would skip the guest username step
    open_link(rv_driver)
    onboarding.finish_as_new_user()
    quest.click_exit_quest()

    cleanup_user_data(target_email=TEST_EMAIL)
    quest.sign_in()
    open_link(rv_driver)

    assert onboarding.is_joined(timeout=20), "A signed-in user should land in the quest"
    assert not onboarding.is_username_step_displayed(custom_timeout=2), "A signed-in user needs no new username"
