import pytest

from helpers.common.access_data_helper import grant_quest_access, join_password, set_join_password
from helpers.ios import AccessHelper
from helpers.ios.ios_test_data import TEST_EMAIL
from helpers.web.quest_test_data import CHANGED_QUEST_JOIN_PASSWORD, ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD


@pytest.mark.scenario("DOM-011")
def test_member_not_asked_for_password_again(rv_driver):
    """A member who joined before the admin changed the password goes straight into the quest, with no password prompt."""
    with join_password(ORG_ID, OPEN_QUEST_ID, QUEST_JOIN_PASSWORD):
        grant_quest_access(TEST_EMAIL, ORG_ID, OPEN_QUEST_ID)  # joined under the old password
        set_join_password(ORG_ID, OPEN_QUEST_ID, CHANGED_QUEST_JOIN_PASSWORD)
        access = AccessHelper(rv_driver)
        access.try_join(OPEN_QUEST_ID)

        assert access.is_joined(timeout=20), "A member should go straight into the quest"
        assert not access.is_password_prompt_visible(timeout=2), "A member must not be asked for the password again"
