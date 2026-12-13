from selenium.webdriver.support.ui import WebDriverWait

from helpers.common.access_data_helper import (
    has_quest_grant, is_email_verified, unverified_domain_user, verify_mails, wait_for_verify_mails,
)
from helpers.web import AccessControlHelper, AuthActionHelper, HomepageHelper, OnboardingPageHelper
from helpers.web.quest_test_data import (
    AUTOMATION_EMAIL_DOMAIN, AUTOMATION_RESTRICTED_QUEST_ID as QUEST_ID, onboarding_url, quest_path,
)


def test_verify_school_email_then_join_domain_quest(desktop_safari_driver):
    """An unverified school-email account gets the inbox step and one email; the link verifies only on Confirm, then the join succeeds."""
    driver = desktop_safari_driver
    with unverified_domain_user() as (email, password):
        HomepageHelper(driver).sign_in_and_open(onboarding_url(QUEST_ID), email, password)
        OnboardingPageHelper(driver).click_start_quest()
        access = AccessControlHelper(driver)

        assert access.is_inbox_step_visible(custom_timeout=30), "Expected the 'Check your inbox' step"
        mails = wait_for_verify_mails(email)
        assert len(mails) == 1, f"Expected one verification email, got {len(mails)}"
        link = mails[0].get("data")["link"]
        assert "/auth/action?" in link and "mode=verifyEmail" in link and "oobCode=" in link, f"Unexpected link: {link}"
        assert not has_quest_grant(email, QUEST_ID), "An unverified account must not get a grant"

        quest_tab = driver.current_window_handle
        driver.switch_to.new_window("tab")
        action = AuthActionHelper(driver)
        action.open_link(link)
        assert action.is_confirm_screen_visible(), "Expected the 'Is this your account?' screen"
        body = action.get_confirm_body()
        assert email in body and f"@{AUTOMATION_EMAIL_DOMAIN}" in body, f"The page should name the email and domain: {body!r}"
        # Link scanners load the page too, so only the click may verify
        assert not is_email_verified(email), "Opening the link must not verify the email"
        action.click_confirm()
        assert action.is_verified_visible(), "Expected 'Email verified.'"
        assert is_email_verified(email), "Confirming should verify the email"
        driver.close()
        driver.switch_to.window(quest_tab)

        # Coming back can already retry the join on focus
        if access.is_visible(access.verified_button, custom_timeout=3):
            access.click_verified()
        WebDriverWait(driver, 30).until(
            lambda d: quest_path(QUEST_ID) in d.current_url and "/onboarding" not in d.current_url,
            message="Expected to land on the quest page after verifying",
        )
        assert has_quest_grant(email, QUEST_ID), "Expected a grant after verifying"
        assert len(verify_mails(email)) == 1, "Rechecks must not send another email"
