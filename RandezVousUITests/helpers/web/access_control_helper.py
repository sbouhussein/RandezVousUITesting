from selenium.webdriver.common.by import By

from helpers.web.base_helper import BaseHelper


class AccessControlHelper(BaseHelper):
    """Access-denied UI shared by QuestOnboarding, QuestDetail's restricted teaser and FeedPage."""

    restricted_banner_title = (By.XPATH, "//p[normalize-space()=\"You're restricted from this quest\"]")
    back_to_quest_link = (By.XPATH, "//a[contains(normalize-space(), 'Back to Quest')]")
    # AccessButton: "Switch accounts" once signed in, "Sign in with Google" when signed out on a Google Workspace quest
    switch_accounts_button = (By.XPATH, "//button[normalize-space()='Switch accounts']")
    sign_in_with_google_button = (By.XPATH, "//button[contains(normalize-space(), 'Sign in with Google')]")
    ended_banner = (By.XPATH, "//span[contains(normalize-space(), 'This quest ended')]")

    # QuestAccessGate's wrong_domain denial: "This quest requires a @<domain> email." under "You're signed in as <email>."
    wrong_domain_message = (By.XPATH, "//p[contains(normalize-space(), 'This quest requires a')]")
    signed_in_as_text = (By.XPATH, "//p[starts-with(normalize-space(), \"You're signed in as\")]")
    # QuestOnboarding's lock banner: "Requires a @<domain> email[ and the quest password]" or "Requires an account and the quest password"
    access_requirement_banner = (By.XPATH, "//span[starts-with(normalize-space(), 'Requires ')]")
    # The signed-out gate's email sign-in link
    continue_with_email_link = (By.XPATH, "//a[normalize-space()='Continue with email']")
    # The signed-out gate on account-only and password-only quests
    create_account_link = (By.XPATH, "//a[normalize-space()='Sign in or create an account']")
    # QuestDetail's restricted teaser (p) and FeedPage's (h2)
    restricted_quest_heading = (By.XPATH, "//*[self::p or self::h2][normalize-space()='Restricted Quest']")

    # QuestAccessGate's password step, shown after the join is denied with password_required
    quest_password_input = (By.CSS_SELECTOR, "input[aria-label='Quest password']")
    quest_password_submit = (By.XPATH, "//form[.//input[@aria-label='Quest password']]//button[@type='submit']")
    quest_password_error = (By.XPATH, "//form[.//input[@aria-label='Quest password']]//*[@role='alert']")

    def _text(self, locator, custom_timeout):
        """The element's text once visible, or None."""
        if not self.is_visible(locator, custom_timeout):
            return None
        return self.driver.find_element(*locator).text

    def is_wrong_domain_message_visible(self, custom_timeout=None):
        return self.is_visible(self.wrong_domain_message, custom_timeout)

    def get_wrong_domain_message(self, custom_timeout=30):
        return self._text(self.wrong_domain_message, custom_timeout)

    def get_signed_in_as_text(self, custom_timeout=5):
        return self._text(self.signed_in_as_text, custom_timeout)

    def get_access_requirement_banner(self, custom_timeout=30):
        return self._text(self.access_requirement_banner, custom_timeout)

    def is_password_prompt_visible(self, custom_timeout=None):
        return self.is_visible(self.quest_password_input, custom_timeout)

    def submit_quest_password(self, password, custom_timeout=30):
        """Types into the password step and submits; the join is retried with the password."""
        field = self.click(self.quest_password_input, custom_timeout)
        field.clear()
        field.send_keys(password)
        self.click(self.quest_password_submit)

    def get_password_error(self, custom_timeout=15):
        """The server's message under the password field (e.g. a wrong password), or None."""
        return self._text(self.quest_password_error, custom_timeout)

    def is_quest_ended_banner_visible(self, custom_timeout=None):
        """QuestOnboarding's 'This quest ended on <date>' banner (ended quests are viewable, not joinable)."""
        return self.is_visible(self.ended_banner, custom_timeout)

    def is_restricted_banner_visible(self, custom_timeout=None):
        """The banned-user RestrictedBanner, regardless of which page rendered it."""
        return self.is_visible(self.restricted_banner_title, custom_timeout)

    def is_restricted_quest_screen_visible(self, custom_timeout=None):
        """The locked-quest screen for a signed-in user without access (TeamView redirects here)."""
        return self.is_visible(self.restricted_quest_heading, custom_timeout)

    def click_back_to_quest(self):
        self.click(self.back_to_quest_link)

    def click_switch_accounts(self):
        self.click(self.switch_accounts_button)
