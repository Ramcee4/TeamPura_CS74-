"""Page Object for OrderConfirmationScreen.jsx."""
from __future__ import annotations

from selenium.webdriver.common.by import By

from kiosk_helpers import click_el, wait_invisible, wait_visible


class ConfirmationPage:
    # Verified OrderConfirmationScreen selectors
    ROOT = (By.CSS_SELECTOR, ".confirmation-page-container")
    SUCCESS_PILL = (By.CSS_SELECTOR, ".success-status-pill")
    CARD_BALANCE = (By.CSS_SELECTOR, ".digital-student-card .card-balance")
    CARD_POINTS_CHIP = (By.CSS_SELECTOR, ".digital-student-card .card-chip-icon")
    MASKED_ID = (By.CSS_SELECTOR, ".digital-student-card .masked-id")
    POINTS_NUMBER = (By.CSS_SELECTOR, ".rewards-card .points-number")

    # Treat Redemption buttons
    BTN_REDEEM_MILKTEA = (By.ID, "btn-redeem-milktea")
    BTN_REDEEM_DUMPLINGS = (By.ID, "btn-redeem-dumplings")
    BTN_REDEEM_DISCOUNT = (By.ID, "btn-redeem-discount")
    BTN_REDEEM_NOODLES = (By.ID, "btn-redeem-noodles")

    # Footer & Header navigation
    BTN_VIEW_RECEIPT = (By.ID, "btn-footer-receipt")
    BTN_ORDER_MORE = (By.ID, "btn-order-more")
    BTN_END_SESSION = (By.ID, "btn-end-session")

    # Redeem Result Modal
    REDEEM_MODAL_TITLE = (By.CSS_SELECTOR, ".custom-modal-card .custom-modal-title")
    REDEEM_MODAL_SUB = (By.CSS_SELECTOR, ".custom-modal-card .custom-modal-sub")
    BTN_REDEEM_MODAL_CLOSE = (By.ID, "btn-modal-redeem-close")

    # Thermal Receipt Modal
    RECEIPT_CONTAINER = (By.CSS_SELECTOR, ".receipt-modal-container")
    RECEIPT_PAPER = (By.CSS_SELECTOR, ".receipt-paper")
    RECEIPT_DINING_TYPE = (By.CSS_SELECTOR, ".receipt-dining-type")
    RECEIPT_ORDER_ID = (By.CSS_SELECTOR, ".receipt-order-id")
    RECEIPT_METHOD = (By.CSS_SELECTOR, ".method-badge-text")
    RECEIPT_GRAND_TOTAL = (By.CSS_SELECTOR, ".grand-total-row")
    BTN_CLOSE_RECEIPT = (By.ID, "btn-close-receipt")

    def __init__(self, driver) -> None:
        self.driver = driver

    def wait_loaded(self) -> "ConfirmationPage":
        wait_visible(self.driver, *self.ROOT)
        wait_visible(self.driver, *self.SUCCESS_PILL)
        return self

    def get_balance_text(self) -> str:
        return wait_visible(self.driver, *self.CARD_BALANCE).text.strip()

    def get_points_number(self) -> int:
        txt = wait_visible(self.driver, *self.POINTS_NUMBER).text.strip()
        return int(txt)

    def get_masked_id(self) -> str:
        return wait_visible(self.driver, *self.MASKED_ID).text.strip()

    def open_receipt(self) -> None:
        click_el(self.driver, *self.BTN_VIEW_RECEIPT)
        wait_visible(self.driver, *self.RECEIPT_PAPER)

    def get_receipt_text(self) -> str:
        return wait_visible(self.driver, *self.RECEIPT_PAPER).text.strip()

    def get_receipt_order_id(self) -> str:
        return wait_visible(self.driver, *self.RECEIPT_ORDER_ID).text.strip()

    def get_receipt_dining_type(self) -> str:
        return wait_visible(self.driver, *self.RECEIPT_DINING_TYPE).text.strip()

    def get_receipt_payment_method(self) -> str:
        return wait_visible(self.driver, *self.RECEIPT_METHOD).text.strip()

    def close_receipt(self) -> None:
        click_el(self.driver, *self.BTN_CLOSE_RECEIPT)
        wait_invisible(self.driver, *self.RECEIPT_CONTAINER)

    def redeem_milktea(self) -> None:
        click_el(self.driver, *self.BTN_REDEEM_MILKTEA)
        wait_visible(self.driver, *self.BTN_REDEEM_MODAL_CLOSE)

    def redeem_noodles(self) -> None:
        click_el(self.driver, *self.BTN_REDEEM_NOODLES)
        wait_visible(self.driver, *self.BTN_REDEEM_MODAL_CLOSE)

    def get_redeem_modal_info(self) -> tuple[str, str]:
        title = wait_visible(self.driver, *self.REDEEM_MODAL_TITLE).text.strip()
        sub = wait_visible(self.driver, *self.REDEEM_MODAL_SUB).text.strip()
        return title, sub

    def close_redeem_modal(self) -> None:
        click_el(self.driver, *self.BTN_REDEEM_MODAL_CLOSE)
        wait_invisible(self.driver, *self.BTN_REDEEM_MODAL_CLOSE)

    def click_order_more(self) -> None:
        click_el(self.driver, *self.BTN_ORDER_MORE)

    def click_end_session(self) -> None:
        click_el(self.driver, *self.BTN_END_SESSION)
