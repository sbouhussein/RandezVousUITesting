from helpers.common.access_data_helper import has_quest_grant
from helpers.ios import CustomQuestPage, QuestOnboardingHelper
from helpers.ios.ios_test_data import OTHER_EMAIL, OTHER_PASSWORD
from helpers.web.quest_test_data import RESTRICTED_QUEST_ID


def test_verified_domain_email_user_joins_domain_quest(rv_driver):
    """An email/password account with a verified email on the allowed domain joins without Google."""
    quest, access = CustomQuestPage(rv_driver), QuestOnboardingHelper(rv_driver)
    quest.try_join(RESTRICTED_QUEST_ID, OTHER_EMAIL, OTHER_PASSWORD)

    assert access.is_joined(timeout=30), "A verified school-email account should land on the quest"
    assert has_quest_grant(OTHER_EMAIL, RESTRICTED_QUEST_ID), "Expected a grant after joining"
