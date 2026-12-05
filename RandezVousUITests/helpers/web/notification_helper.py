import time
from datetime import datetime, timezone

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from helpers.common.notification_data_helper import sent_item, wait_for_web_token
from helpers.web.base_helper import BaseHelper
from helpers.web.homepage_helper import HomepageHelper
from helpers.web.quest_test_data import BASE_URL


class NotificationSettingHelper(BaseHelper):
    """The quest page's "Notifications" dropdown."""

    toggle = (By.XPATH, "//button[starts-with(@aria-label, 'Notifications:')]")
    LABELS = {0: "None", 1: "Announcements only", 2: "All activity"}

    @classmethod
    def open(cls, driver, quest_id):
        """Signs in, opens the quest and returns the helper with notifications allowed."""
        driver.get(BASE_URL)
        HomepageHelper(driver).sign_in_and_find_quest(quest_id)
        setting = cls(driver)
        setting.grant_browser_permission()
        return setting

    def grant_browser_permission(self):
        """Grants the permission the prompt would; turning a setting on needs it."""
        self.driver.execute_cdp_cmd("Browser.grantPermissions", {"origin": BASE_URL, "permissions": ["notifications"]})
        self.opened_at = datetime.now(timezone.utc)
        self.token_ready = False

    def current_label(self):
        self.wait.until(EC.visibility_of_element_located(self.toggle))
        return self.driver.find_element(*self.toggle).get_attribute("aria-label").split(": ", 1)[1]

    def choose_setting(self, setting, on_prompt=None):
        """Picks 0 (none), 1 (announcements only) or 2 (all). `on_prompt` handles a native permission prompt (Android Chrome)."""
        self.current_label()  # page may still be loading
        for _ in range(3):  # toggle re-renders once quest data loads
            try:
                self.click(self.toggle, custom_timeout=30)
                break
            except StaleElementReferenceException:
                time.sleep(1)
        self.click((By.XPATH, f"//button[@role='option'][contains(., '{self.LABELS[setting]}')]"))
        if on_prompt:
            on_prompt()
        WebDriverWait(self.driver, 45).until(lambda d: self.current_label() == self.LABELS[setting])  # first pick also registers a push token

    def allow_android_prompt(self):
        """Taps Allow on Android Chrome's native prompt, then goes back to the page."""
        page_context = self.driver.current_context
        self.driver.switch_to.context("NATIVE_APP")
        try:
            WebDriverWait(self.driver, 15).until(EC.element_to_be_clickable((AppiumBy.XPATH, '//*[@text="Allow"]'))).click()
        except TimeoutException:  # already allowed
            pass
        finally:
            self.driver.switch_to.context(page_context)

    def shown_notifications(self):
        """(title, body) of the notifications the service worker is showing."""
        return [tuple(n) for n in self.driver.execute_async_script(
            "const done = arguments[arguments.length - 1];"
            "navigator.serviceWorker.ready.then(r => r.getNotifications())"
            ".then(list => done(list.map(n => [n.title, n.body]))).catch(() => done([]));")]

    def hide_page(self):
        """Opens a blank tab: FCM gives pushes to a visible page instead of the service worker, so nothing shows."""
        self.page_tab = self.driver.current_window_handle
        self.driver.switch_to.new_window("tab")
        self.driver.get("about:blank")

    def wait_for_notification(self, title, body, timeout=60):
        """After hide_page(): True once this notification shows, False on timeout."""
        blank_tab = self.driver.current_window_handle
        deadline = time.monotonic() + timeout
        while True:
            time.sleep(5)
            self.driver.switch_to.window(self.page_tab)
            found = (title, body) in self.shown_notifications()
            if found or time.monotonic() > deadline:
                return found
            self.driver.switch_to.window(blank_tab)

    def push_arrives(self, org_id, qid, email, kind, expected):
        """Sends an "announcement" or "post"; True if the browser shows the push (60 s if expected, else 10 s)."""
        if not self.token_ready:  # token registers shortly after the setting saves
            self.token_ready = wait_for_web_token(email, self.opened_at)
        self.hide_page()
        blank_tab = self.driver.current_window_handle
        try:
            with sent_item(org_id, qid, kind) as item:
                item.wait_processed()
                return self.wait_for_notification(item.title, item.body, timeout=60 if expected else 10)
        finally:
            self.driver.switch_to.window(blank_tab)
            self.driver.close()
            self.driver.switch_to.window(self.page_tab)

    def error_text(self):
        els = self.driver.find_elements(By.XPATH, "//button[starts-with(@aria-label, 'Notifications:')]/following-sibling::p")
        return els[0].text if els else None
