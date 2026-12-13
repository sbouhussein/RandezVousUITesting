from helpers.common.access_data_helper import has_quest_grant
from helpers.ios import CustomQuestPage, QuestOnboardingHelper
from helpers.ios.ios_test_data import OTHER_EMAIL, OTHER_PASSWORD, TEST_EMAIL, TEST_PASSWORD
from helpers.web.quest_test_data import RESTRICTED_QUEST_ID


def test_email_password_user_must_use_google_for_domain_quest(rv_driver):
    """Email/password accounts can't join a domain-restricted quest, even with an email on the allowed domain
    (spoofed org email): the Access Required step sends them to Google sign-in (not driven)."""
    quest, access = CustomQuestPage(rv_driver), QuestOnboardingHelper(rv_driver)
    for email, password in ((TEST_EMAIL, TEST_PASSWORD), (OTHER_EMAIL, OTHER_PASSWORD)):
        quest.try_join(RESTRICTED_QUEST_ID, email, password)
        assert access.wait_for_text("Access Required"), f"{email} should be stopped at the Access Required step"
        assert access.wait_for_text("open to accounts from @randezvous.com", timeout=5), f"{email} should see the requirement"
        assert access.wait_for_text("doesn't have access", timeout=5), f"{email} should be told it lacks access"
        assert access.wait_for_text("Continue with Google", timeout=5), f"{email} should be offered Google sign-in"
        assert not access.is_joined(timeout=3), f"{email} must not reach the restricted quest"
        assert not has_quest_grant(email, RESTRICTED_QUEST_ID), f"{email} must not get a quest grant"
        # The flow replaces the tab bar, so close it before the next sign-in's sign-out check
        access.close()
