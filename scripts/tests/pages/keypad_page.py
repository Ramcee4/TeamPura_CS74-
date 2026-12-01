"""Page Object for KeypadScreen.jsx."""
from __future__ import annotations

from selenium.webdriver.common.by import By

from kiosk_helpers import click_el, wait_visible


class KeypadPage:
    # Verified KeypadScreen selectors
    ROOT = (By.CSS_SELECTOR, ".keypad-split-screen")
    IDENTIFY_TITLE = (By.CSS_SELECTOR, ".identify-title")
    ERROR_ALERT = (By.CSS_SELECTOR, ".kiosk-error-alert")
    INPUT_LABEL = (By.CSS_SELECTOR, ".student-id-display-box .input-label")
    DIGITS_DISPLAY = (By.CSS_SELECTOR, ".digits-display")
    PLACEHOLDER_DIGITS = (By.CSS_SELECTOR, ".placeholder-digits")

    BTN_BACK = (By.ID, "btn-keypad-back")
    BTN_CLEAR = (By.ID, "btn-keypad-clear")
    BTN_DEL = (By.ID, "btn-keypad-del")
    BTN_CONTINUE = (By.ID, "btn-keypad-continue")
    BTN_REGISTER = (By.ID, "btn-keypad-register")

    def __init__(self, driver) -> None:
        self.driver = driver

    def wait_loaded(self) -> "KeypadPage":
        wait_visible(self.driver, *self.ROOT)
        wait_visible(self.driver, *self.BTN_CONTINUE)
        return self

    def get_heading(self) -> str:
        return wait_visible(self.driver, *self.IDENTIFY_TITLE).text.strip()

    def tap_digit(self, digit: str) -> None:
        click_el(self.driver, By.ID, f"btn-keypad-{digit}")

    def enter_student_id(self, digits: str) -> None:
        for ch in digits:
            self.tap_digit(ch)

    def click_clear(self) -> None:
        click_el(self.driver, *self.BTN_CLEAR)

    def click_delete(self) -> None:
        click_el(self.driver, *self.BTN_DEL)

    def click_back(self) -> None:
        click_el(self.driver, *self.BTN_BACK)

    def click_register(self) -> None:
        click_el(self.driver, *self.BTN_REGISTER)

    def click_continue(self) -> None:
        click_el(self.driver, *self.BTN_CONTINUE)

    def is_continue_enabled(self) -> bool:
        btn = wait_visible(self.driver, *self.BTN_CONTINUE)
        return btn.is_enabled()

    def get_continue_text(self) -> str:
        return wait_visible(self.driver, *self.BTN_CONTINUE).text.strip()

    def get_digits_text(self) -> str:
        return wait_visible(self.driver, *self.DIGITS_DISPLAY).text.strip()

    def has_placeholder(self) -> bool:
        els = self.driver.find_elements(*self.PLACEHOLDER_DIGITS)
        return any(el.is_displayed() for el in els)

    def get_digit_counter_label(self) -> str:
        return wait_visible(self.driver, *self.INPUT_LABEL).text.strip()

    def get_error_text(self) -> str:
        return wait_visible(self.driver, *self.ERROR_ALERT).text.strip()
