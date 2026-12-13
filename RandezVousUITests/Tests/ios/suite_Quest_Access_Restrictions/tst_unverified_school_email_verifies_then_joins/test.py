from helpers.common.access_data_helper import (
    has_quest_grant, set_email_verified, unverified_domain_user, verify_mails, wait_for_verify_mails,
)
from helpers.ios import CustomQuestPage, DeviceHelper, QuestOnboardingHelper
from helpers.web.quest_test_data import AUTOMATION_RESTRICTED_QUEST_ID as QUEST_ID


def test_unverified_school_email_verifies_then_joins(rv_driver):
    """An unverified school email gets the inbox step and one email; once verified, returning to the app joins."""
    quest, access = CustomQuestPage(rv_driver), QuestOnboardingHelper(rv_driver)
    with unverified_domain_user() as (email, password):
        quest.try_join(QUEST_ID, email, password)

        assert access.wait_for_text("Check Your Inbox", timeout=30), "Expected the inbox step"
        assert access.wait_for_text(email, timeout=5), "The inbox step should name the email"
        assert len(wait_for_verify_mails(email)) == 1, "Expected one verification email"

        access.click_verified()
        assert access.wait_for_text("Not confirmed yet", timeout=15), "An unverified recheck should say so"
        assert not access.is_joined(timeout=2), "An unverified account must not join"

        set_email_verified(email)
        DeviceHelper(rv_driver).background_app(2)
        assert access.is_joined(timeout=30), "Returning to the app should retry the join and land on the quest"
        assert has_quest_grant(email, QUEST_ID), "Expected a grant after verifying"
        assert len(verify_mails(email)) == 1, "Rechecks and foreground retries must not send another email"
