"""TS-004: Menu Browsing, Search & Tray Management (TC-015 to TC-019)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import FRONTEND_URL, SYNTHETIC_STUDENT_PRIMARY  # noqa: E402
from db_helpers import get_menu_items, seed_default_test_data  # noqa: E402
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402

TS_ID = "TS-004"
TS_DESC = "Menu Browsing, Search & Tray Management"


def _login_to_menu(driver, student_id: str = SYNTHETIC_STUDENT_PRIMARY["id"]) -> MenuPage:
    home = HomePage(driver).open()
    home.click_start_order()
    keypad = KeypadPage(driver).wait_loaded()
    keypad.enter_student_id(student_id)
    keypad.click_continue()
    return MenuPage(driver).wait_loaded()


def tc_015() -> bool:
    def action(driver):
        menu = _login_to_menu(driver)
        all_dishes = menu.get_visible_dish_names()
        assert len(all_dishes) == 3, f"Expected 3 seeded dishes in 'All', got {all_dishes}"

        menu.select_category("Dim Sum & Bao")
        assert menu.get_visible_dish_names() == ["Test Pork Xiao Long Bao"]

        menu.select_category("Rice & Wok")
        assert menu.get_visible_dish_names() == ["Test Yangzhou Fried Rice"]

        menu.select_category("Quick Bites")
        assert menu.get_visible_dish_names() == ["Test Crispy Spring Rolls"]

        menu.select_category("Drinks & Desserts")
        assert menu.get_visible_dish_names() == []
        assert menu.has_empty_menu_alert(), "Expected empty-menu-alert on empty category."

        menu.select_category("All")
        assert len(menu.get_visible_dish_names()) == 3
        return 'Verified all 5 category pills: "All" (3), "Dim Sum & Bao" (1), "Rice & Wok" (1), "Quick Bites" (1), and empty "Drinks & Desserts" alert.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-015",
        tc_desc="Filter menu across all 5 category pills and verify empty category state",
        location=f"{FRONTEND_URL} (Menu -> Categories)",
        preconditions="Logged in as synthetic student 9000001; 3 dishes seeded across 3 categories (Drinks & Desserts empty).",
        test_data="Categories = All, Dim Sum & Bao, Rice & Wok, Quick Bites, Drinks & Desserts",
        post_conditions="All category pills filter dishes accurately and empty category renders empty alert.",
        expected="Each category displays only matching items; Drinks & Desserts shows 'No dishes in this category yet.'.",
        steps=[
            {"step": "1. Log in as synthetic student 9000001.", "expected": 'All 3 seeded dishes visible under "All".'},
            {"step": "2. Click each category pill including empty Drinks & Desserts, then return to All.", "expected": "Each category filters accurately and Drinks & Desserts shows empty alert."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_016() -> bool:
    def action(driver):
        menu = _login_to_menu(driver)
        menu.search("fried rice")
        assert menu.get_visible_dish_names() == ["Test Yangzhou Fried Rice"]

        menu.clear_search()
        menu.search("小笼包")
        assert menu.get_visible_dish_names() == ["Test Pork Xiao Long Bao"]

        menu.clear_search()
        menu.search("NonExistentDishXYZ")
        assert menu.get_visible_dish_names() == []
        assert menu.has_empty_menu_alert()
        return 'Verified case-insensitive English search ("fried rice"), Chinese name search ("小笼包"), and unmatched query empty state.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-016",
        tc_desc="Search menu by English name (case-insensitive) and Chinese name, plus unmatched query empty state",
        location=f"{FRONTEND_URL} (Menu -> Search)",
        preconditions="Logged in as synthetic student 9000001 with synthetic dishes seeded.",
        test_data='Queries = "fried rice", "小笼包", "NonExistentDishXYZ"',
        post_conditions="Search filters grid dynamically by English and Chinese names.",
        expected='English query matches Yangzhou Fried Rice, Chinese query matches Xiao Long Bao, unmatched query shows empty alert.',
        steps=[
            {"step": '1. Type "fried rice" into #input-menu-search.', "expected": "Only Test Yangzhou Fried Rice is shown."},
            {"step": '2. Clear search and type "小笼包", then test unmatched query "NonExistentDishXYZ".', "expected": "Chinese search matches Xiao Long Bao; unmatched shows empty state."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_017() -> bool:
    def action(driver):
        menu = _login_to_menu(driver)
        items = {it["name"]: it["id"] for it in get_menu_items()}
        bao_id = items["Test Pork Xiao Long Bao"]  # ₱120
        rolls_id = items["Test Crispy Spring Rolls"]  # ₱80

        menu.add_item_by_id(bao_id)
        menu.increment_tray_item(bao_id)  # qty 2 -> ₱240
        menu.add_item_by_id(rolls_id)     # qty 1 -> ₱80, total ₱320
        assert menu.get_tray_counter_text() == "Tray: 3 items"
        assert menu.get_tray_total_text() == "₱320.00"

        menu.decrement_tray_item(bao_id)  # qty 1 -> ₱120 + ₱80 = ₱200
        counter_after = menu.get_tray_counter_text()
        total_after = menu.get_tray_total_text()
        assert counter_after == "Tray: 2 items", (
            f"Expected 'Tray: 2 items' (₱200.00) after decrementing qty 2->1, "
            f"but got '{counter_after}' ({total_after}). "
            "App defect: MenuScreen.jsx removeFromTray() mutates shallow-copied prev[itemId].qty in place, "
            "causing React StrictMode double-invocation to decrement twice and delete the item."
        )
        assert total_after == "₱200.00", f"Expected '₱200.00', got '{total_after}'."
        return 'Added dishes, incremented/decremented quantities; verified Tray counter ("Tray: 3 items" -> "Tray: 2 items") and tray total ("₱320.00" -> "₱200.00").'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-017",
        tc_desc="Add dish to tray, increment (+) and decrement (-) quantity, and verify counter & tray total",
        location=f"{FRONTEND_URL} (Menu -> My Tray)",
        preconditions="Logged in as synthetic student 9000001; dishes seeded (₱120 and ₱80).",
        test_data="Xiao Long Bao (₱120) x2 + Spring Rolls (₱80) x1 -> decrement Xiao Long Bao to x1",
        post_conditions="Tray displays 2 items totaling ₱200.00 with Checkout button visible.",
        expected="Tray counter and total reflect ₱320.00 (3 items) then ₱200.00 (2 items) after decrement.",
        steps=[
            {"step": "1. Add Xiao Long Bao (₱120), tap +, and add Spring Rolls (₱80).", "expected": 'Counter shows "Tray: 3 items" and total "₱320.00".'},
            {"step": "2. Tap - on Xiao Long Bao.", "expected": 'Counter updates to "Tray: 2 items" and total to "₱200.00".'},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_018() -> bool:
    def action(driver):
        menu = _login_to_menu(driver)
        items = {it["name"]: it["id"] for it in get_menu_items()}
        rolls_id = items["Test Crispy Spring Rolls"]

        menu.add_item_by_id(rolls_id)
        assert menu.is_checkout_visible()
        assert menu.get_tray_counter_text() == "Tray: 1 items"

        menu.decrement_tray_item(rolls_id)
        assert menu.is_tray_empty(), "Empty tray state should be restored."
        assert not menu.is_checkout_visible(), "Checkout button must be hidden when tray is empty."
        assert menu.get_tray_counter_text() == "Tray: 0 items"
        return 'Decremented single item from qty 1 to 0; item removed, "Your tray is empty" restored, and Checkout button hidden.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-018",
        tc_desc="Decrement quantity from 1 to 0 and verify item removal and empty tray state",
        location=f"{FRONTEND_URL} (Menu -> My Tray)",
        preconditions="Logged in as synthetic student 9000001.",
        test_data="Item = Test Crispy Spring Rolls (qty 1 -> 0)",
        post_conditions="Tray is empty (0 items) and Checkout button is hidden.",
        expected='Decrementing qty 1 removes item, restores "Your tray is empty", and hides #btn-confirm-checkout.',
        steps=[
            {"step": "1. Add Test Crispy Spring Rolls to tray.", "expected": "Checkout button appears and Tray counter shows 1 item."},
            {"step": "2. Click minus button (#btn-tray-minus-{id}).", "expected": "Item is removed, empty tray state shows, and Checkout button disappears."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_019() -> bool:
    def action(driver):
        menu = _login_to_menu(driver)
        items = {it["name"]: it["id"] for it in get_menu_items()}
        menu.add_item_by_id(items["Test Crispy Spring Rolls"])
        assert menu.get_tray_counter_text() == "Tray: 1 items"

        menu.click_logout()
        menu.cancel_logout()
        assert menu.get_tray_counter_text() == "Tray: 1 items", "Canceling logout should preserve tray and session."

        menu.click_logout()
        menu.confirm_logout()
        home = HomePage(driver).wait_loaded()
        assert "Good food." in home.get_title_text()
        return 'Tested Logout modal: "Cancel" preserved active session and tray (1 item); "Yes, Log Out" cleared session and returned to Home screen.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-019",
        tc_desc="Verify logout confirmation modal Cancel keeps session/tray and Confirm returns to Home",
        location=f"{FRONTEND_URL} (Menu -> Logout Modal -> Home)",
        preconditions="Logged in as synthetic student 9000001 with 1 item in tray.",
        test_data="Actions = #btn-menu-logout -> #btn-modal-logout-cancel -> #btn-menu-logout -> #btn-modal-logout-confirm",
        post_conditions="Session ends and app returns to Home screen.",
        expected="Cancel keeps user on Menu with tray intact; Yes, Log Out returns to Home screen.",
        steps=[
            {"step": "1. Log in, add 1 dish to tray, click Log out, then click Cancel.", "expected": "User stays on Menu with Tray: 1 items."},
            {"step": '2. Click Log out again and click "Yes, Log Out".', "expected": "Session ends and Home screen loads."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-015": tc_015,
    "TC-016": tc_016,
    "TC-017": tc_017,
    "TC-018": tc_018,
    "TC-019": tc_019,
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
