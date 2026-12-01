"""Page Object for MenuScreen.jsx (menu browsing, tray, top-up modal, logout modal)."""
from __future__ import annotations

import re

from selenium.webdriver.common.by import By

from kiosk_helpers import click_el, type_text, wait_invisible, wait_visible


class MenuPage:
    # Verified MenuScreen navbar selectors
    ROOT = (By.CSS_SELECTOR, ".menu-screen")
    LOGO_HOME = (By.CSS_SELECTOR, ".menu-navbar .logo-group.clickable")
    GREETING = (By.CSS_SELECTOR, ".nav-center-greeting")
    BALANCE_PILL = (By.CSS_SELECTOR, ".balance-pill")
    REWARDS_BADGE = (By.CSS_SELECTOR, ".rewards-badge")
    TRAY_COUNTER = (By.CSS_SELECTOR, ".tray-counter-pill")
    BTN_TOPUP = (By.ID, "btn-menu-topup")
    BTN_LOGOUT = (By.ID, "btn-menu-logout")

    # Search & Category selectors
    INPUT_SEARCH = (By.ID, "input-menu-search")
    FOOD_GRID = (By.CSS_SELECTOR, ".food-grid")
    FOOD_CARDS = (By.CSS_SELECTOR, ".food-card")
    EMPTY_MENU_ALERT = (By.CSS_SELECTOR, ".empty-menu-alert")

    # Tray Sidebar selectors
    TRAY_SIDEBAR = (By.CSS_SELECTOR, ".tray-sidebar")
    EMPTY_TRAY_STATE = (By.CSS_SELECTOR, ".empty-tray-state")
    TRAY_ITEM_ROWS = (By.CSS_SELECTOR, ".tray-item-row")
    TRAY_TOTAL_SUM = (By.CSS_SELECTOR, ".tray-total-sum")
    BTN_CHECKOUT = (By.ID, "btn-confirm-checkout")

    # Top-Up Modal selectors
    TOPUP_MODAL = (By.CSS_SELECTOR, ".topup-modal-card")
    BTN_TOPUP_CLOSE = (By.ID, "btn-modal-topup-close")
    BTN_TOPUP_CANCEL = (By.ID, "btn-modal-topup-cancel")
    BTN_TOPUP_SUBMIT = (By.ID, "btn-modal-topup-submit")
    BTN_TOPUP_REFRESH = (By.ID, "btn-topup-refresh")
    INPUT_TOPUP_AMOUNT = (By.ID, "input-topup-amount")
    TOPUP_ERROR = (By.CSS_SELECTOR, ".topup-modal-card .modal-error-box")
    TOPUP_SUCCESS = (By.CSS_SELECTOR, ".topup-modal-card .admin-status-alert")
    TOPUP_HISTORY_ROWS = (By.CSS_SELECTOR, ".topup-history-row")

    # Logout Modal selectors
    BTN_LOGOUT_CANCEL = (By.ID, "btn-modal-logout-cancel")
    BTN_LOGOUT_CONFIRM = (By.ID, "btn-modal-logout-confirm")

    def __init__(self, driver) -> None:
        self.driver = driver

    def wait_loaded(self) -> "MenuPage":
        wait_visible(self.driver, *self.ROOT)
        wait_visible(self.driver, *self.GREETING)
        return self

    def get_greeting(self) -> str:
        return wait_visible(self.driver, *self.GREETING).text.strip()

    def get_balance_text(self) -> str:
        return wait_visible(self.driver, *self.BALANCE_PILL).text.strip()

    def get_points_text(self) -> str:
        return wait_visible(self.driver, *self.REWARDS_BADGE).text.strip()

    def get_tray_counter_text(self) -> str:
        return wait_visible(self.driver, *self.TRAY_COUNTER).text.strip()

    @staticmethod
    def category_button_id(category_name: str) -> str:
        slug = re.sub(r"[^a-z0-9]", "-", category_name.lower())
        return f"btn-category-{slug}"

    def select_category(self, category_name: str) -> None:
        click_el(self.driver, By.ID, self.category_button_id(category_name))

    def search(self, query: str) -> None:
        el = wait_visible(self.driver, *self.INPUT_SEARCH)
        el.clear()
        if query:
            el.send_keys(query)

    def clear_search(self) -> None:
        el = wait_visible(self.driver, *self.INPUT_SEARCH)
        el.clear()
        # Trigger React onChange reliably when clearing
        self.driver.execute_script(
            "const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;"
            "setter.call(arguments[0], '');"
            "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));",
            el,
        )

    def get_visible_dish_names(self) -> list[str]:
        cards = self.driver.find_elements(*self.FOOD_CARDS)
        return [c.find_element(By.CSS_SELECTOR, ".food-name").text.strip() for c in cards]

    def has_empty_menu_alert(self) -> bool:
        els = self.driver.find_elements(*self.EMPTY_MENU_ALERT)
        return any(el.is_displayed() for el in els)

    def add_item_by_id(self, item_id: int) -> None:
        click_el(self.driver, By.ID, f"btn-add-tray-{item_id}")

    def increment_tray_item(self, item_id: int) -> None:
        click_el(self.driver, By.ID, f"btn-tray-plus-{item_id}")

    def decrement_tray_item(self, item_id: int) -> None:
        click_el(self.driver, By.ID, f"btn-tray-minus-{item_id}")

    def get_tray_total_text(self) -> str:
        return wait_visible(self.driver, *self.TRAY_TOTAL_SUM).text.strip()

    def is_tray_empty(self) -> bool:
        els = self.driver.find_elements(*self.EMPTY_TRAY_STATE)
        return any(el.is_displayed() for el in els)

    def is_checkout_visible(self) -> bool:
        els = self.driver.find_elements(*self.BTN_CHECKOUT)
        return any(el.is_displayed() for el in els)

    def click_checkout(self) -> None:
        click_el(self.driver, *self.BTN_CHECKOUT)

    # Top-Up Modal actions
    def open_topup_modal(self) -> None:
        click_el(self.driver, *self.BTN_TOPUP)
        wait_visible(self.driver, *self.TOPUP_MODAL)

    def click_topup_preset(self, amount: int) -> None:
        click_el(self.driver, By.ID, f"btn-topup-preset-{amount}")

    def enter_topup_amount(self, amount: str) -> None:
        type_text(self.driver, *self.INPUT_TOPUP_AMOUNT, amount)

    def submit_topup(self) -> None:
        click_el(self.driver, *self.BTN_TOPUP_SUBMIT)

    def get_topup_success_text(self) -> str:
        return wait_visible(self.driver, *self.TOPUP_SUCCESS).text.strip()

    def get_topup_validation_message(self) -> str:
        el = wait_visible(self.driver, *self.INPUT_TOPUP_AMOUNT)
        return el.get_attribute("validationMessage") or ""

    def get_topup_history_rows(self) -> list[str]:
        rows = self.driver.find_elements(*self.TOPUP_HISTORY_ROWS)
        return [r.text.strip() for r in rows]

    def close_topup_modal(self) -> None:
        click_el(self.driver, *self.BTN_TOPUP_CANCEL)
        wait_invisible(self.driver, *self.TOPUP_MODAL)

    # Logout Modal actions
    def click_logout(self) -> None:
        click_el(self.driver, *self.BTN_LOGOUT)
        wait_visible(self.driver, *self.BTN_LOGOUT_CONFIRM)

    def cancel_logout(self) -> None:
        click_el(self.driver, *self.BTN_LOGOUT_CANCEL)
        wait_invisible(self.driver, *self.BTN_LOGOUT_CONFIRM)

    def confirm_logout(self) -> None:
        click_el(self.driver, *self.BTN_LOGOUT_CONFIRM)
