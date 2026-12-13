from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from helpers.ios.system_prompt_helper import SystemPromptHelper


class LoginPageHelper:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(self.driver, 15)

    logo_image = (AppiumBy.ACCESSIBILITY_ID, "rvLogoGreen")
    welcome_slogan_text = (AppiumBy.ACCESSIBILITY_ID, "Your date with destiny awaits")
    create_new_account_button = (AppiumBy.ACCESSIBILITY_ID, "Create new account")
    already_have_account_button = (AppiumBy.ACCESSIBILITY_ID, "I already have an account")
    continue_with_apple_button = (AppiumBy.ACCESSIBILITY_ID, "Continue with Apple")
    continue_with_google_button = (AppiumBy.ACCESSIBILITY_ID, "Continue with Google")
    login_with_code_button = (AppiumBy.ACCESSIBILITY_ID, "Log in with code")
    skip_authentication_button = (AppiumBy.ACCESSIBILITY_ID, "Skip")
    email_input_field = (AppiumBy.XPATH, "//XCUIElementTypeTextField[@placeholderValue='Email']")
    password_input_field = (AppiumBy.CLASS_NAME, "XCUIElementTypeSecureTextField")
    sign_in_button = (AppiumBy.ACCESSIBILITY_ID, "Sign In")
    tab_bar = (AppiumBy.XPATH, '//XCUIElementTypeTabBar[@name="Tab Bar"]/XCUIElementTypeOther/XCUIElementTypeOther[2]')

    def verify_login_page_is_displayed(self):
        try:
            return self.wait.until(EC.visibility_of_element_located(self.logo_image)).is_displayed()
        except Exception:
            return False

    def click_create_new_account(self):
        self.wait.until(EC.element_to_be_clickable(self.create_new_account_button)).click()

    def click_i_already_have_an_account(self):
        self.wait.until(EC.element_to_be_clickable(self.already_have_account_button)).click()

    def click_continue_with_google(self):
        google_button = self.wait.until(EC.element_to_be_clickable(self.continue_with_google_button))
        self.driver.execute_script('mobile: tap', {'element': google_button.id, 'x': 10, 'y': 10})

    def click_login_with_code(self):
        self.wait.until(EC.element_to_be_clickable(self.login_with_code_button)).click()

    def click_skip_authentication(self):
        self.wait.until(EC.element_to_be_clickable(self.skip_authentication_button)).click()

    def verify_sign_in_page_is_displayed(self):
        try:
            return self.wait.until(EC.visibility_of_element_located(self.sign_in_button)).is_displayed()
        except Exception:
            return False

    def enter_email(self, email_text):
        field = self.wait.until(EC.element_to_be_clickable(self.email_input_field))
        field.click()
        field.clear()
        field.send_keys(email_text)

    def enter_password(self, password_text):
        field = self.wait.until(EC.element_to_be_clickable(self.password_input_field))
        field.click()
        field.clear()
        field.send_keys(password_text)

    def click_sign_in(self):
        sign_in = self.wait.until(EC.element_to_be_clickable(self.sign_in_button))
        sign_in.click()

    def login_with_credentials(self, email_text, password_text):
        print("Logging in with credentials")
        self.click_i_already_have_an_account()
        self.verify_sign_in_page_is_displayed()
        self.enter_email(email_text)
        self.enter_password(password_text + "\n")
        if self.driver.is_keyboard_shown():
            self.driver.hide_keyboard()

        # iOS 27's "Save Password?" can appear just before or after the tab bar.
        prompts = SystemPromptHelper(self.driver)
        WebDriverWait(self.driver, 20).until(EC.any_of(
            EC.presence_of_element_located(self.tab_bar),
            EC.presence_of_element_located(prompts.save_password_dismiss_button)))
        prompts.dismiss_save_password_prompt(timeout=5)
        prompts.ensure_app_in_foreground()
        WebDriverWait(self.driver, 20).until(EC.presence_of_element_located(self.tab_bar))

