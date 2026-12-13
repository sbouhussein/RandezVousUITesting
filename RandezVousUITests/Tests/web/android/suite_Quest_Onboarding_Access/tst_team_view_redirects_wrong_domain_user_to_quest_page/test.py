import pytest
from selenium.webdriver.support.ui import WebDriverWait

from helpers.common.access_data_helper import clear_stale_grant
from helpers.web import AccessControlHelper, HomepageHelper
from helpers.web.quest_test_data import (
    DOMAIN_RESTRICTED_TEAM_QUEST_ID, WRONG_DOMAIN_EMAIL, WRONG_DOMAIN_PASSWORD, quest_path, team_url,
)


@pytest.mark.cleanup(type="email", value=WRONG_DOMAIN_EMAIL)
def test_team_view_redirects_wrong_domain_user_to_quest_page(desktop_safari_driver):
    """TeamView sends a wrong-domain user to the quest page, which shows the wrong-domain step."""
    driver = desktop_safari_driver
    clear_stale_grant(WRONG_DOMAIN_EMAIL, DOMAIN_RESTRICTED_TEAM_QUEST_ID)  # a stale grant skips the domain check
    HomepageHelper(driver).sign_in_and_open(
        team_url(DOMAIN_RESTRICTED_TEAM_QUEST_ID), WRONG_DOMAIN_EMAIL, WRONG_DOMAIN_PASSWORD)
    WebDriverWait(driver, 30).until(
        lambda d: d.current_url.rstrip("/").endswith(quest_path(DOMAIN_RESTRICTED_TEAM_QUEST_ID)),
        message="Expected TeamView to redirect to the quest page",
    )

    access = AccessControlHelper(driver)
    assert access.is_restricted_quest_screen_visible(custom_timeout=30), "Expected the restricted-quest preview"
    assert access.is_wrong_domain_message_visible(custom_timeout=30), "Expected the wrong-domain step"
    assert access.is_visible(access.switch_accounts_button), "Expected a 'Switch accounts' button"
