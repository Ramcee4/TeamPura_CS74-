"""Page Object for AdminScreen.jsx (Menu CRUD + Top-Up Approvals + Exit Modal)."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from kiosk_helpers import click_el, type_text, wait_invisible, wait_present, wait_visible


class AdminPage:
    # Verified AdminScreen Header & Tabs
    ROOT = (By.CSS_SELECTOR, ".admin-page-container")
    BTN_TAB_MENU = (By.ID, "btn-admin-tab-menu")
    BTN_TAB_TOPUPS = (By.ID, "btn-admin-tab-topups")
    BTN_EXIT_ADMIN = (By.ID, "btn-admin-back")
    PENDING_COUNT_PILL = (By.CSS_SELECTOR, ".pending-count-pill")

    # Tab 1: Add Product Form & Table
    STATUS_ALERT = (By.CSS_SELECTOR, ".admin-status-alert")
    INPUT_NAME = (By.ID, "input-admin-name")
    INPUT_CHINESE_NAME = (By.ID, "input-admin-chinese-name")
    SELECT_CATEGORY = (By.ID, "select-admin-category")
    INPUT_PRICE = (By.ID, "input-admin-price")
    INPUT_DESCRIPTION = (By.ID, "input-admin-description")
    INPUT_FILE_UPLOAD = (By.ID, "input-admin-file-upload")
    UPLOAD_PREVIEW = (By.CSS_SELECTOR, ".upload-preview-box")
    SELECT_TAG = (By.ID, "select-admin-tag")
    BTN_SUBMIT_ITEM = (By.ID, "btn-admin-submit-item")
    ADMIN_TABLE = (By.CSS_SELECTOR, "table.admin-table")
    TABLE_ROWS = (By.CSS_SELECTOR, "table.admin-table tbody tr")

    # Delete Confirmation Modal
    BTN_DELETE_CANCEL = (By.ID, "btn-modal-delete-cancel")
    BTN_DELETE_CONFIRM = (By.ID, "btn-modal-delete-confirm")

    # Tab 2: Top-Up Requests
    TOPUPS_CONTAINER = (By.CSS_SELECTOR, ".admin-topups-container")
    BTN_TOPUP_REFRESH = (By.ID, "btn-admin-topup-refresh")
    BTN_TOPUP_ACTION_CANCEL = (By.ID, "btn-modal-topup-action-cancel")
    BTN_TOPUP_ACTION_CONFIRM = (By.ID, "btn-modal-topup-action-confirm")

    # Exit Admin Modal
    BTN_EXIT_CANCEL = (By.ID, "btn-modal-admin-exit-cancel")
    BTN_EXIT_CONFIRM = (By.ID, "btn-modal-admin-exit-confirm")

    def __init__(self, driver) -> None:
        self.driver = driver

    def wait_loaded(self) -> "AdminPage":
        wait_visible(self.driver, *self.ROOT)
        wait_visible(self.driver, *self.BTN_TAB_MENU)
        return self

    def switch_to_menu_tab(self) -> None:
        click_el(self.driver, *self.BTN_TAB_MENU)
        wait_visible(self.driver, *self.INPUT_NAME)

    def switch_to_topups_tab(self) -> None:
        click_el(self.driver, *self.BTN_TAB_TOPUPS)
        wait_visible(self.driver, *self.TOPUPS_CONTAINER)

    def add_menu_product(
        self,
        *,
        name: str,
        chinese_name: str = "",
        category: str = "Dim Sum & Bao",
        price: str = "100",
        description: str = "",
        tag: str = "NEW",
        image_path: Optional[Path] = None,
    ) -> None:
        type_text(self.driver, *self.INPUT_NAME, name)
        type_text(self.driver, *self.INPUT_CHINESE_NAME, chinese_name)
        Select(wait_visible(self.driver, *self.SELECT_CATEGORY)).select_by_visible_text(category)
        type_text(self.driver, *self.INPUT_PRICE, price)
        type_text(self.driver, *self.INPUT_DESCRIPTION, description)
        if image_path is not None:
            file_input = wait_present(self.driver, *self.INPUT_FILE_UPLOAD)
            file_input.send_keys(str(Path(image_path).resolve()))
            wait_visible(self.driver, *self.UPLOAD_PREVIEW)
        Select(wait_visible(self.driver, *self.SELECT_TAG)).select_by_value(tag)
        click_el(self.driver, *self.BTN_SUBMIT_ITEM)

    def get_status_alert(self) -> str:
        return wait_visible(self.driver, *self.STATUS_ALERT).text.strip()

    def get_table_text(self) -> str:
        return wait_visible(self.driver, *self.ADMIN_TABLE).text.strip()

    def click_delete_product(self, item_id: int) -> None:
        click_el(self.driver, By.ID, f"btn-admin-delete-{item_id}")
        wait_visible(self.driver, *self.BTN_DELETE_CONFIRM)

    def cancel_delete_product(self) -> None:
        click_el(self.driver, *self.BTN_DELETE_CANCEL)
        wait_invisible(self.driver, *self.BTN_DELETE_CONFIRM)

    def confirm_delete_product(self) -> None:
        click_el(self.driver, *self.BTN_DELETE_CONFIRM)
        wait_invisible(self.driver, *self.BTN_DELETE_CONFIRM)

    # Top-Up Request Actions
    def refresh_topups(self) -> None:
        click_el(self.driver, *self.BTN_TOPUP_REFRESH)

    def click_approve_topup(self, req_id: int) -> None:
        click_el(self.driver, By.ID, f"btn-admin-topup-approve-{req_id}")
        wait_visible(self.driver, *self.BTN_TOPUP_ACTION_CONFIRM)

    def click_decline_topup(self, req_id: int) -> None:
        click_el(self.driver, By.ID, f"btn-admin-topup-decline-{req_id}")
        wait_visible(self.driver, *self.BTN_TOPUP_ACTION_CONFIRM)

    def confirm_topup_action(self) -> None:
        click_el(self.driver, *self.BTN_TOPUP_ACTION_CONFIRM)
        wait_invisible(self.driver, *self.BTN_TOPUP_ACTION_CONFIRM)

    def cancel_topup_action(self) -> None:
        click_el(self.driver, *self.BTN_TOPUP_ACTION_CANCEL)
        wait_invisible(self.driver, *self.BTN_TOPUP_ACTION_CONFIRM)

    # Exit Admin Modal
    def click_exit_admin(self) -> None:
        click_el(self.driver, *self.BTN_EXIT_ADMIN)
        wait_visible(self.driver, *self.BTN_EXIT_CONFIRM)

    def cancel_exit_admin(self) -> None:
        click_el(self.driver, *self.BTN_EXIT_CANCEL)
        wait_invisible(self.driver, *self.BTN_EXIT_CONFIRM)

    def confirm_exit_admin(self) -> None:
        click_el(self.driver, *self.BTN_EXIT_CONFIRM)
