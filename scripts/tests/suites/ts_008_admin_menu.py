"""TS-008: Admin Portal — Authentication & Menu CRUD (TC-032 to TC-034)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import (  # noqa: E402
    ADMIN_PIN,
    FRONTEND_URL,
    SYNTHETIC_STUDENT_PRIMARY,
    WRONG_ADMIN_PIN,
)
from db_helpers import (  # noqa: E402
    create_temp_sample_image,
    get_menu_items,
    seed_default_test_data,
)
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.admin_page import AdminPage  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402

TS_ID = "TS-008"
TS_DESC = "Admin Portal: Authentication & Menu CRUD"


def _unlock_admin(driver) -> AdminPage:
    home = HomePage(driver).open()
    home.open_admin_pin_modal()
    home.enter_admin_pin_and_submit(ADMIN_PIN)
    return AdminPage(driver).wait_loaded()


def tc_032() -> bool:
    def action(driver):
        home = HomePage(driver).open()
        home.open_admin_pin_modal()
        home.enter_admin_pin_and_submit(WRONG_ADMIN_PIN)
        err = home.get_pin_error()
        assert "Incorrect PIN" in err, f"Expected incorrect PIN error, got: {err}"

        home.enter_admin_pin_and_submit(ADMIN_PIN)
        admin = AdminPage(driver).wait_loaded()
        assert "Current Menu Items" in admin.driver.page_source
        return f'Rejected wrong PIN "{WRONG_ADMIN_PIN}" with "{err}"; accepted valid PIN "{ADMIN_PIN}" and unlocked Admin Portal.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-032",
        tc_desc="Enter wrong Admin PIN (0000) to verify error, then enter valid PIN (1234) to unlock Admin Portal",
        location=f"{FRONTEND_URL} (Home -> Admin PIN -> Admin Portal)",
        preconditions="User is on Home screen.",
        test_data=f"Wrong PIN = {WRONG_ADMIN_PIN}; Valid PIN = {ADMIN_PIN}",
        post_conditions="Admin Portal opens on Menu Products tab.",
        expected='Wrong PIN shows "Incorrect PIN. Default is 1234."; valid PIN 1234 opens Admin Portal.',
        steps=[
            {"step": "1. Click Staff Admin, enter wrong PIN 0000, and submit.", "expected": 'Modal shows "Incorrect PIN. Default is 1234.". '},
            {"step": "2. Enter valid PIN 1234 and click Unlock Admin Portal.", "expected": "Admin Portal loads."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_033() -> bool:
    def action(driver):
        img_path = create_temp_sample_image("synthetic_dish.png")
        admin = _unlock_admin(driver)
        admin.add_menu_product(
            name="Test Matcha Milk Tea",
            chinese_name="抹茶奶茶",
            category="Drinks & Desserts",
            price="95.50",
            description="Synthetic admin test beverage",
            tag="CHEF PICK",
            image_path=img_path,
        )
        alert = admin.get_status_alert()
        assert "Test Matcha Milk Tea" in alert and "added to SQLite" in alert, f"Unexpected alert: {alert}"
        assert "Test Matcha Milk Tea" in admin.get_table_text()

        db_items = get_menu_items()
        created = next((it for it in db_items if it["name"] == "Test Matcha Milk Tea"), None)
        assert created is not None, "Added dish not persisted in isolated SQLite menu table!"
        assert abs(float(created["price"]) - 95.50) < 0.01 and created["category"] == "Drinks & Desserts"
        assert created["image"].startswith("data:image/png;base64,")

        # Exit Admin and verify visibility on customer MenuScreen
        admin.click_exit_admin()
        admin.confirm_exit_admin()
        home = HomePage(driver).wait_loaded()
        home.click_start_order()
        keypad = KeypadPage(driver).wait_loaded()
        keypad.enter_student_id(SYNTHETIC_STUDENT_PRIMARY["id"])
        keypad.click_continue()
        menu = MenuPage(driver).wait_loaded()
        menu.select_category("Drinks & Desserts")
        visible = menu.get_visible_dish_names()
        assert "Test Matcha Milk Tea" in visible, f"Added dish missing on MenuScreen: {visible}"
        return f'Added "Test Matcha Milk Tea" (₱95.50, Drinks & Desserts, PNG upload) via Admin; verified table, SQLite row #{created["id"]}, and visibility on customer MenuScreen.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-033",
        tc_desc="Add new synthetic menu product with PNG upload and verify Admin table, SQLite row, and MenuScreen visibility",
        location=f"{FRONTEND_URL} (Admin Menu -> Customer Menu)",
        preconditions="Admin Portal unlocked with PIN 1234; Drinks & Desserts category starts empty.",
        test_data='Name="Test Matcha Milk Tea", CN="抹茶奶茶", Category="Drinks & Desserts", Price=95.50, Tag="CHEF PICK", File=synthetic_dish.png',
        post_conditions="New synthetic dish persisted in isolated DB and visible under Drinks & Desserts on MenuScreen.",
        expected="Dish saves to SQLite with base64 PNG, appears in Admin table, and renders on customer MenuScreen.",
        steps=[
            {"step": "1. Unlock Admin Portal, fill Add New Product form including PNG image upload, and submit.", "expected": "Success alert appears and item is listed in Admin table & SQLite."},
            {"step": "2. Exit Admin, log in as student 9000001, and filter by Drinks & Desserts.", "expected": '"Test Matcha Milk Tea" appears on the customer MenuScreen.'},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_034() -> bool:
    def action(driver):
        admin = _unlock_admin(driver)
        items = {it["name"]: it["id"] for it in get_menu_items()}
        target_name = "Test Crispy Spring Rolls"
        target_id = items[target_name]

        # Test Cancel first
        admin.click_delete_product(target_id)
        admin.cancel_delete_product()
        assert target_name in admin.get_table_text(), "Cancel should keep the menu item."
        assert any(it["id"] == target_id for it in get_menu_items())

        # Now Confirm delete
        admin.click_delete_product(target_id)
        admin.confirm_delete_product()
        alert = admin.get_status_alert()
        assert target_name in alert and "deleted" in alert.lower()
        assert target_name not in admin.get_table_text()
        assert not any(it["id"] == target_id for it in get_menu_items())

        # Verify removed from customer MenuScreen too
        admin.click_exit_admin()
        admin.confirm_exit_admin()
        home = HomePage(driver).wait_loaded()
        home.click_start_order()
        keypad = KeypadPage(driver).wait_loaded()
        keypad.enter_student_id(SYNTHETIC_STUDENT_PRIMARY["id"])
        keypad.click_continue()
        menu = MenuPage(driver).wait_loaded()
        assert target_name not in menu.get_visible_dish_names()
        return f'Tested Delete modal Cancel (kept "{target_name}") and Confirm (removed item #{target_id} from Admin table, isolated SQLite, and customer MenuScreen).'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-034",
        tc_desc="Delete synthetic test product via confirmation modal (Cancel then Confirm) and verify removal across Admin, SQLite, and MenuScreen",
        location=f"{FRONTEND_URL} (Admin Menu -> Delete Modal -> Customer Menu)",
        preconditions='Admin Portal unlocked; synthetic product "Test Crispy Spring Rolls" seeded in isolated DB.',
        test_data='Target synthetic dish = "Test Crispy Spring Rolls"',
        post_conditions="Only the targeted synthetic dish is removed from isolated DB; other dishes remain.",
        expected="Cancel retains product; Confirm removes it from Admin table, SQLite, and customer MenuScreen.",
        steps=[
            {"step": '1. Unlock Admin Portal, click Delete on "Test Crispy Spring Rolls", then click Cancel.', "expected": "Product remains in Admin table and SQLite."},
            {"step": '2. Click Delete again and click "Yes, Delete Item", then check customer MenuScreen.', "expected": "Product is removed from Admin table, SQLite, and MenuScreen."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-032": tc_032,
    "TC-033": tc_033,
    "TC-034": tc_034,
}


def run_all(only_tcs: Optional[set[str]] = None) -> list[tuple[str, bool]]:
    results: list[tuple[str, bool]] = []
    for tc_id, fn in TEST_CASES.items():
        if only_tcs and tc_id not in only_tcs:
            continue
        results.append((tc_id, fn()))
    return results


if __name__ == "__main__":
    with DualServerManager():
        outcomes = run_all()
    sys.exit(0 if all(ok for _, ok in outcomes) else 1)
