from helpers.common.access_data_helper import has_quest_grant
from helpers.ios import CustomQuestPage, QuestOnboardingHelper
from helpers.ios.ios_test_data import TEST_EMAIL, TEST_PASSWORD
from helpers.web.quest_test_data import RESTRICTED_QUEST_ID


def test_wrong_domain_email_user_cannot_join_domain_quest(rv_driver):
    """A verified email/password account off the allowed domain is refused and offered Google sign-in (not driven)."""
    quest, access = CustomQuestPage(rv_driver), QuestOnboardingHelper(rv_driver)
    quest.try_join(RESTRICTED_QUEST_ID, TEST_EMAIL, TEST_PASSWORD)

    assert access.wait_for_text("Access Required", timeout=30), "Expected the Access Required step"
    assert access.wait_for_text("requires a verified @randezvous.com email", timeout=5), "Expected the requirement"
    assert access.wait_for_text("doesn't have access", timeout=5), "Expected to be told the account lacks access"
    assert access.wait_for_text("Continue with Google", timeout=5), "Expected Google sign-in to be offered"
    assert not access.is_joined(timeout=3), "A wrong-domain account must not reach the quest"
    assert not has_quest_grant(TEST_EMAIL, RESTRICTED_QUEST_ID), "A wrong-domain account must not get a grant"
