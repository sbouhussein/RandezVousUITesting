import pytest

from helpers.common.access_data_helper import has_quest_grant
from helpers.ios import CustomQuestPage, QuestOnboardingHelper
from helpers.ios.ios_test_data import TEST_EMAIL
from helpers.web.quest_test_data import EXPIRED_QUEST_ID


@pytest.mark.cleanup(type="email", value=TEST_EMAIL)
def test_cannot_join_ended_quest(rv_driver):
    """Entering an ended quest's code stops at "Quest Has Ended" and writes no grant."""
    onboarding = QuestOnboardingHelper(rv_driver)
    CustomQuestPage(rv_driver).try_join(EXPIRED_QUEST_ID)

    assert onboarding.wait_for_text("Quest Has Ended"), "The ended-quest step should show"
    assert onboarding.wait_for_text("has ended and can no longer be joined.", timeout=5), "It should explain why"
    assert not onboarding.is_joined(), "An ended quest must not be joined"
    assert not has_quest_grant(TEST_EMAIL, EXPIRED_QUEST_ID), "An ended quest must not write a grant"
