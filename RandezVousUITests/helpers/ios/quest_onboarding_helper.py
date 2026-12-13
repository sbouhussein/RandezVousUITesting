from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from helpers.ios.base_helper import BaseHelper
from helpers.ios.ios_test_data import GUEST_USERNAME


class QuestOnboardingHelper(BaseHelper):
    """CustomCodeOnboardingView: the one join flow behind Find, Enter Quest Code, Log in with code and quest links.
    Code -> (ended | Access Required | password | username) -> join -> Start Adventure (new usernames only)."""

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(self.driver, 15)

    # Code and username steps each show a single text field.
    text_field = (AppiumBy.CLASS_NAME, "XCUIElementTypeTextField")
    find_quest_button = (AppiumBy.ACCESSIBILITY_ID, "Find Quest")
    # Username step title: "Welcome to {quest name}!"
    username_step_title = (AppiumBy.IOS_PREDICATE, "label BEGINSWITH 'Welcome to'")
    join_quest_button = (AppiumBy.ACCESSIBILITY_ID, "Join Quest")
    start_adventure_button = (AppiumBy.ACCESSIBILITY_ID, "Start Adventure!")
    close_button = (AppiumBy.ACCESSIBILITY_ID, "Cancel")
    # Inbox step (an unverified email on the allowed domain)
    verified_button = (AppiumBy.ACCESSIBILITY_ID, "I've Verified")
    # Quest detail header, shown once the flow hands over to the joined quest.
    exit_quest_button = (AppiumBy.ACCESSIBILITY_ID, "Exit Quest")

    def is_code_step_displayed(self, custom_timeout=15):
        return self.is_visible(self.find_quest_button, custom_timeout=custom_timeout)

    def submit_code(self, code):
        field = self.wait.until(EC.element_to_be_clickable(self.text_field))
        field.clear()
        field.send_keys(code)
        self.click(self.find_quest_button)

    def is_username_step_displayed(self, custom_timeout=15):
        return self.is_visible(self.username_step_title, custom_timeout=custom_timeout)

    def enter_username(self, username):
        # The code step's field lingers while the quest loads, so wait for the username step itself.
        self.wait.until(EC.visibility_of_element_located(self.username_step_title))
        # No return key yet: it submits, and tests check the button state first.
        field = self.wait.until(EC.element_to_be_clickable(self.text_field))
        field.click()
        field.send_keys(username)

    def is_join_enabled(self):
        return self.wait.until(EC.presence_of_element_located(self.join_quest_button)).is_enabled()

    def submit_username(self):
        # The step ignores the keyboard safe area, so the keyboard covers Join Quest and can't be dismissed;
        # the field's return key runs the same submit.
        self.wait.until(EC.presence_of_element_located(self.text_field)).send_keys("\n")

    def click_start_adventure(self):
        self.click(self.start_adventure_button)

    def finish_as_new_user(self, username=GUEST_USERNAME):
        """Username step -> Join Quest -> Start Adventure, for an account with no username yet (e.g. a guest)."""
        self.enter_username(username)
        self.submit_username()
        self.click_start_adventure()
        self.wait.until(EC.visibility_of_element_located(self.exit_quest_button))

    def click_verified(self):
        self.click(self.verified_button)

    def close(self):
        self.click(self.close_button)

    def wait_for_text(self, fragment, timeout=15):
        """The first on-screen text containing `fragment`, or None if it doesn't appear in time."""
        locator = (AppiumBy.IOS_PREDICATE, f'label CONTAINS "{fragment}"')
        try:
            return WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located(locator)).get_attribute("label")
        except TimeoutException:
            return None

    def is_joined(self, timeout=5):
        return self.is_visible(self.exit_quest_button, custom_timeout=timeout)
