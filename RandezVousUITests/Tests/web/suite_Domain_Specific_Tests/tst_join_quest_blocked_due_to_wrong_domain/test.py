import pytest

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant
from helpers.web import AccessControlHelper, HomepageHelper, QuestHelper
from helpers.web.quest_test_data import BASE_URL, RESTRICTED_QUEST_ID, WRONG_DOMAIN_EMAIL, WRONG_DOMAIN_PASSWORD


@pytest.mark.cleanup(type="email", value=WRONG_DOMAIN_EMAIL)
def test_join_quest_blocked_wrong_domain(desktop_safari_driver):
    """Finding a restricted quest by code with a wrong-domain email account shows the wrong-domain step."""
    clear_stale_grant(WRONG_DOMAIN_EMAIL, RESTRICTED_QUEST_ID)  # a leftover grant would skip the domain check
    nav, access = HomepageHelper(desktop_safari_driver), AccessControlHelper(desktop_safari_driver)
    nav.login(WRONG_DOMAIN_EMAIL, WRONG_DOMAIN_PASSWORD)
    nav.wait_until_signed_in()
    desktop_safari_driver.get(BASE_URL)
    nav.find_quest(RESTRICTED_QUEST_ID)

    assert access.is_wrong_domain_message_visible(custom_timeout=30), "Expected the wrong-domain step"
    assert WRONG_DOMAIN_EMAIL in access.get_wrong_domain_message(), "The step should name the signed-in email"
    assert not QuestHelper(desktop_safari_driver).is_visible(QuestHelper.honor_activity_locator, custom_timeout=2), \
        "The quest's activities must stay hidden"
    assert not has_quest_grant(WRONG_DOMAIN_EMAIL, RESTRICTED_QUEST_ID), "A wrong-domain join must not create a grant"
