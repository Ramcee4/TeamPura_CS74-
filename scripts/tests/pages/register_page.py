"""Page Object for RegisterScreen.jsx."""
from __future__ import annotations

from selenium.webdriver.common.by import By

from kiosk_helpers import click_el, type_text, wait_visible


class RegisterPage:
    # Verified RegisterScreen selectors
    PANEL = (By.CSS_SELECTOR, ".register-panel")
    TITLE = (By.CSS_SELECTOR, ".register-panel .identify-title")
    ERROR_ALERT = (By.CSS_SELECTOR, ".register-panel .kiosk-error-alert")

    INPUT_ID = (By.ID, "input-register-id")
    INPUT_NAME = (By.ID, "input-register-name")
    INPUT_CONTACT = (By.ID, "input-register-contact")
    INPUT_EMAIL = (By.ID, "input-register-email")

    BTN_BACK = (By.ID, "btn-register-back")
    BTN_SUBMIT = (By.ID, "btn-register-submit")

    def __init__(self, driver) -> None:
        self.driver = driver

    def wait_loaded(self) -> "RegisterPage":
        wait_visible(self.driver, *self.PANEL)
        wait_visible(self.driver, *self.INPUT_ID)
        return self

    def fill_form(self, *, student_id: str, name: str, contact: str, email: str) -> None:
        type_text(self.driver, *self.INPUT_ID, student_id)
        type_text(self.driver, *self.INPUT_NAME, name)
        type_text(self.driver, *self.INPUT_CONTACT, contact)
        type_text(self.driver, *self.INPUT_EMAIL, email)

    def get_field_values(self) -> dict[str, str]:
        return {
            "id": wait_visible(self.driver, *self.INPUT_ID).get_attribute("value") or "",
            "name": wait_visible(self.driver, *self.INPUT_NAME).get_attribute("value") or "",
            "contact_number": wait_visible(self.driver, *self.INPUT_CONTACT).get_attribute("value") or "",
            "email": wait_visible(self.driver, *self.INPUT_EMAIL).get_attribute("value") or "",
        }

    def click_submit(self) -> None:
        click_el(self.driver, *self.BTN_SUBMIT)

    def click_back(self) -> None:
        click_el(self.driver, *self.BTN_BACK)

    def get_error_text(self) -> str:
        return wait_visible(self.driver, *self.ERROR_ALERT).text.strip()
