from selenium.webdriver.common.by import By
from helpers.web.base_helper import BaseHelper


class AccessControlHelper(BaseHelper):
    """Access-denied UI: QuestAccessGate (QuestOnboarding, QuestDetail) and the ban banner."""

    restricted_banner_title = (By.XPATH, "//p[normalize-space()=\"You're restricted from this quest\"]")
    back_to_quest_link = (By.XPATH, "//a[contains(normalize-space(), 'Back to Quest')]")
    switch_accounts_button = (By.XPATH, "//button[normalize-space()='Switch accounts']")
    sign_in_with_google_button = (By.XPATH, "//button[contains(normalize-space(), 'Sign in with Google')]")

    # QuestAccessGate's wrong_domain step: "You're signed in as <email>." then "This quest requires a @<domain> email..."
    wrong_domain_message = (By.XPATH, "//div[p[starts-with(normalize-space(), \"You're signed in as \")]]")

    # QuestAccessGate's email_unverified (inbox) step
    inbox_heading = (By.XPATH, "//p[starts-with(normalize-space(), 'Check your inbox at ')]")
    verified_button = (By.XPATH, "//button[normalize-space()=\"I've verified\"]")

    # QuestAccessGate's signed-out step on a requireAccount-only quest
    create_account_prompt = (By.XPATH, "//p[normalize-space()='Create an account to join.']")
    sign_in_or_create_link = (By.XPATH, "//a[normalize-space()='Sign in or create an account']")

    ended_banner = (By.XPATH, "//span[contains(normalize-space(), 'This quest ended')]")

    # QuestDetail's restricted-quest preview (TeamView and FeedPage redirect there)
    restricted_quest_heading = (By.XPATH, "//p[normalize-space()='Restricted Quest']")
    # "Requires a @<domain> email" on the onboarding badge, the preview and the signed-out gate
    domain_requirement_text = (By.XPATH, "//*[starts-with(normalize-space(), 'Requires a @')]")

    def is_wrong_domain_message_visible(self, custom_timeout=None):
        """QuestAccessGate's wrong-domain step, which names the signed-in email and the required domain."""
        return self.is_visible(self.wrong_domain_message, custom_timeout)

    def get_wrong_domain_message(self):
        return self.driver.find_element(*self.wrong_domain_message).text

    def is_quest_ended_banner_visible(self, custom_timeout=None):
        """QuestOnboarding's 'This quest ended on <date>' banner (ended quests are viewable, not joinable)."""
        return self.is_visible(self.ended_banner, custom_timeout)

    def is_restricted_banner_visible(self, custom_timeout=None):
        """The banned-user RestrictedBanner, regardless of which page rendered it."""
        return self.is_visible(self.restricted_banner_title, custom_timeout)

    def is_restricted_quest_screen_visible(self, custom_timeout=None):
        """QuestDetail's preview for a signed-in user without access (not banned)."""
        return self.is_visible(self.restricted_quest_heading, custom_timeout)

    def is_inbox_step_visible(self, custom_timeout=None):
        return self.is_visible(self.inbox_heading, custom_timeout)

    def click_verified(self):
        self.click(self.verified_button)

    def click_back_to_quest(self):
        self.click(self.back_to_quest_link)

    def click_switch_accounts(self):
        self.click(self.switch_accounts_button)
