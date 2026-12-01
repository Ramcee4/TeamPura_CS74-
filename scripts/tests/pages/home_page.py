"""Page Object for HomeScreen.jsx and AdminPinModal.jsx."""
from __future__ import annotations

from selenium.webdriver.common.by import By

from config import FRONTEND_URL
from kiosk_helpers import click_el, type_text, wait_invisible, wait_visible


class HomePage:
    # Verified HomeScreen selectors
    ROOT = (By.CSS_SELECTOR, ".home-screen")
    MAIN_TITLE = (By.CSS_SELECTOR, "h1.main-title")
    BTN_START_ORDER = (By.ID, "btn-start-order")
    BTN_STAFF_ADMIN = (By.ID, "btn-home-admin")

    # Verified AdminPinModal selectors
    PIN_MODAL_CARD = (By.CSS_SELECTOR, ".pin-modal-card")
    PIN_MODAL_TITLE = (By.CSS_SELECTOR, ".pin-modal-card .custom-modal-title")
    PIN_MODAL_ERROR = (By.CSS_SELECTOR, ".pin-modal-card .modal-error-box")
    INPUT_ADMIN_PIN = (By.ID, "input-modal-admin-pin")
    BTN_PIN_SUBMIT = (By.ID, "btn-modal-pin-submit")
    BTN_PIN_CANCEL = (By.ID, "btn-modal-pin-cancel")
    BTN_PIN_CLOSE = (By.ID, "btn-modal-pin-close")

    def __init__(self, driver) -> None:
        self.driver = driver

    def open(self, url: str = FRONTEND_URL) -> "HomePage":
        self.driver.get(url)
        wait_visible(self.driver, *self.BTN_START_ORDER)
        return self

    def wait_loaded(self) -> "HomePage":
        wait_visible(self.driver, *self.ROOT)
        wait_visible(self.driver, *self.BTN_START_ORDER)
        return self

    def get_title_text(self) -> str:
        return wait_visible(self.driver, *self.MAIN_TITLE).text.strip()

    def click_start_order(self) -> None:
        click_el(self.driver, *self.BTN_START_ORDER)

    def open_admin_pin_modal(self) -> None:
        click_el(self.driver, *self.BTN_STAFF_ADMIN)
        wait_visible(self.driver, *self.PIN_MODAL_CARD)

    def is_pin_modal_visible(self) -> bool:
        els = self.driver.find_elements(*self.PIN_MODAL_CARD)
        return any(el.is_displayed() for el in els)

    def enter_admin_pin_and_submit(self, pin: str) -> None:
        type_text(self.driver, *self.INPUT_ADMIN_PIN, pin)
        click_el(self.driver, *self.BTN_PIN_SUBMIT)

    def get_pin_error(self) -> str:
        return wait_visible(self.driver, *self.PIN_MODAL_ERROR).text.strip()

    def cancel_admin_pin_modal(self) -> None:
        click_el(self.driver, *self.BTN_PIN_CANCEL)
        wait_invisible(self.driver, *self.PIN_MODAL_CARD)

    def close_admin_pin_modal(self) -> None:
        click_el(self.driver, *self.BTN_PIN_CLOSE)
        wait_invisible(self.driver, *self.PIN_MODAL_CARD)
