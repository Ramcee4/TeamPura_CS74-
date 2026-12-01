"""Page Object for PaymentScreen.jsx."""
from __future__ import annotations

from selenium.webdriver.common.by import By

from kiosk_helpers import click_el, wait_visible


class PaymentPage:
    # Verified PaymentScreen selectors
    ROOT = (By.CSS_SELECTOR, ".payment-page-container")
    HEADING = (By.CSS_SELECTOR, ".payment-heading")
    BTN_BACK = (By.ID, "btn-checkout-back")
    ERROR_ALERT = (By.CSS_SELECTOR, ".payment-left-col .kiosk-error-alert")

    BTN_DINE_IN = (By.ID, "btn-option-dine-in")
    BTN_TAKE_OUT = (By.ID, "btn-option-take-out")

    BTN_PAY_BALANCE = (By.ID, "btn-pay-method-balance")
    BTN_PAY_CASH = (By.ID, "btn-pay-method-cash")
    INSUFFICIENT_TAG = (By.CSS_SELECTOR, ".insufficient-tag")

    PRICING_ROWS = (By.CSS_SELECTOR, ".summary-pricing-table .pricing-row")
    GRAND_TOTAL = (By.CSS_SELECTOR, ".grand-total")
    REWARD_NOTICE = (By.CSS_SELECTOR, ".reward-notice-pill")
    BTN_PAY_NOW = (By.ID, "btn-pay-now")

    def __init__(self, driver) -> None:
        self.driver = driver

    def wait_loaded(self) -> "PaymentPage":
        wait_visible(self.driver, *self.ROOT)
        wait_visible(self.driver, *self.BTN_PAY_NOW)
        return self

    def select_dine_in(self) -> None:
        click_el(self.driver, *self.BTN_DINE_IN)

    def select_take_out(self) -> None:
        click_el(self.driver, *self.BTN_TAKE_OUT)

    def is_take_out_selected(self) -> bool:
        cls = wait_visible(self.driver, *self.BTN_TAKE_OUT).get_attribute("class") or ""
        return "selected" in cls.split()

    def is_dine_in_selected(self) -> bool:
        cls = wait_visible(self.driver, *self.BTN_DINE_IN).get_attribute("class") or ""
        return "selected" in cls.split()

    def select_student_balance(self) -> None:
        click_el(self.driver, *self.BTN_PAY_BALANCE)

    def select_cash(self) -> None:
        click_el(self.driver, *self.BTN_PAY_CASH)

    def has_insufficient_balance_tag(self) -> bool:
        els = self.driver.find_elements(*self.INSUFFICIENT_TAG)
        return any(el.is_displayed() for el in els)

    def is_pay_now_enabled(self) -> bool:
        return wait_visible(self.driver, *self.BTN_PAY_NOW).is_enabled()

    def click_pay_now(self) -> None:
        click_el(self.driver, *self.BTN_PAY_NOW)

    def click_back_to_menu(self) -> None:
        click_el(self.driver, *self.BTN_BACK)

    def get_pricing_summary(self) -> dict[str, str]:
        rows = self.driver.find_elements(*self.PRICING_ROWS)
        summary: dict[str, str] = {}
        for r in rows:
            spans = r.find_elements(By.TAG_NAME, "span")
            if len(spans) >= 2:
                summary[spans[0].text.strip()] = spans[1].text.strip()
        summary["grand_total"] = wait_visible(self.driver, *self.GRAND_TOTAL).text.strip()
        summary["reward_notice"] = wait_visible(self.driver, *self.REWARD_NOTICE).text.strip()
        return summary
