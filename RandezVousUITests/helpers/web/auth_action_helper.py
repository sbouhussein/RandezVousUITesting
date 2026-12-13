from urllib.parse import urlparse

from selenium.webdriver.common.by import By

from helpers.web.base_helper import BaseHelper
from helpers.web.quest_test_data import BASE_URL


class AuthActionHelper(BaseHelper):
    """AuthActionPage (/auth/action): the email action handler for verifyEmail and resetPassword links."""

    confirm_heading = (By.XPATH, "//h1[normalize-space()='Is this your account?']")
    confirm_body = (By.XPATH, "//h1[normalize-space()='Is this your account?']/following-sibling::p")
    confirm_button = (By.XPATH, "//button[normalize-space()='Yes, I created this account']")
    verified_heading = (By.XPATH, "//h1[normalize-space()='Email verified.']")

    def open_link(self, link):
        """Opens an emailed link against the local app, keeping its path and query."""
        parsed = urlparse(link)
        self.driver.get(f"{BASE_URL}{parsed.path}?{parsed.query}")

    def is_confirm_screen_visible(self, custom_timeout=30):
        return self.is_visible(self.confirm_heading, custom_timeout)

    def get_confirm_body(self):
        return self.driver.find_element(*self.confirm_body).text

    def click_confirm(self):
        self.click(self.confirm_button)

    def is_verified_visible(self, custom_timeout=15):
        return self.is_visible(self.verified_heading, custom_timeout)
