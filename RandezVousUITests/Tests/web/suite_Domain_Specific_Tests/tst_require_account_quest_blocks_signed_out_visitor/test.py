import pytest
from selenium.webdriver.support.ui import WebDriverWait

from helpers.common.access_data_helper import clear_stale_grant, has_quest_grant
from helpers.web import AccessControlHelper, HomepageHelper, OnboardingPageHelper, QuestHelper
from helpers.web.quest_test_data import REQUIRE_ACCOUNT_QUEST_ID, TEST_USER_EMAIL, onboarding_url, quest_path


@pytest.mark.cleanup(type="email", value=TEST_USER_EMAIL)
def test_require_account_quest_blocks_signed_out_visitor(desktop_safari_driver):
    """A requireAccount quest asks signed-out visitors to sign in (no guest option); any signed-in account joins."""
    driver = desktop_safari_driver
    clear_stale_grant(TEST_USER_EMAIL, REQUIRE_ACCOUNT_QUEST_ID)
    driver.get(onboarding_url(REQUIRE_ACCOUNT_QUEST_ID))
    access, nav = AccessControlHelper(driver), HomepageHelper(driver)

    assert access.is_visible(access.create_account_prompt, custom_timeout=30), "Expected 'Create an account to join.'"
    href = driver.find_element(*access.sign_in_or_create_link).get_attribute("href")
    assert "/login?goto=" in href, f"The sign-in link should return to the quest: {href}"
    assert not access.is_visible(nav.guest_button, custom_timeout=2), "Guests must not be offered on this quest"
    assert not access.is_visible(QuestHelper.honor_activity_locator, custom_timeout=2), "Activities must stay hidden"

    nav.sign_in_and_open(onboarding_url(REQUIRE_ACCOUNT_QUEST_ID))
    OnboardingPageHelper(driver).click_start_quest()
    WebDriverWait(driver, 30).until(
        lambda d: quest_path(REQUIRE_ACCOUNT_QUEST_ID) in d.current_url and "/onboarding" not in d.current_url,
        message="Expected a signed-in account to land on the quest page",
    )
    assert has_quest_grant(TEST_USER_EMAIL, REQUIRE_ACCOUNT_QUEST_ID), "Expected a grant for a signed-in account"
