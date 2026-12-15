import html
import re
import time

from appium.webdriver.common.appiumby import AppiumBy

from helpers.common.notification_data_helper import sent_item
from helpers.ios.base_helper import BaseHelper


class NotificationHelper(BaseHelper):
    """Quest Feed bell menu, plus lock-screen reads (iOS shows no banners while the app is open)."""

    menu_button = (AppiumBy.ACCESSIBILITY_ID, "Notification settings")
    SETTINGS = {0: "No Notifications", 1: "Announcements Only", 2: "All Notifications"}

    def _option(self, name):
        return (AppiumBy.IOS_PREDICATE, f"label == '{name}' AND type IN {{'XCUIElementTypeButton', 'XCUIElementTypeMenuItem'}}")

    def choose_setting(self, setting):
        self.click(self.menu_button)
        self.click(self._option(self.SETTINGS[setting]))

    def lock_device(self):
        self.driver.execute_script("mobile: pressButton", {"name": "home"})
        self.driver.lock()
        time.sleep(2)

    def unlock_device(self):
        self.driver.unlock()
        self.driver.activate_app(self.driver.capabilities["bundleId"])

    def _lock_screen_label(self, tag):
        # page source only: element queries can't see SpringBoard's list. Label: "RANDEZVOUS, now, <title>, <message>"
        for label in re.findall(r'label="([^"]*)"', self.driver.page_source):
            label = html.unescape(label)
            if tag in label and label.startswith(("RANDEZVOUS", "now")):
                return label
        return None

    def lock_screen_notification(self, org_id, qid, kind, expected, shown_wait=40, absent_wait=15):
        """Sends while locked; returns (item, label), label None if nothing arrived. Waits `shown_wait` s if expected, else `absent_wait` s."""
        with sent_item(org_id, qid, kind) as item:
            item.wait_processed()
            tag = item.body.split("(")[-1].rstrip(")")  # time stamp
            deadline = time.monotonic() + (shown_wait if expected else absent_wait)
            while time.monotonic() < deadline:
                label = self._lock_screen_label(tag)
                if label:
                    return item, label
                time.sleep(2)
            return item, None

    def arrives(self, org_id, qid, kind, expected):
        """True if the right notification (title and text) reached the lock screen."""
        item, label = self.lock_screen_notification(org_id, qid, kind, expected)
        return bool(label) and f"{item.title}, {item.body}" in label
