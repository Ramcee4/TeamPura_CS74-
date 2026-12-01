"""TS-001: Home Screen & Navigation (TC-001 to TC-003)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import FRONTEND_URL  # noqa: E402
from db_helpers import seed_default_test_data  # noqa: E402
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402

TS_ID = "TS-001"
TS_DESC = "Home Screen & Navigation"


def tc_001() -> bool:
    def action(driver):
        home = HomePage(driver).open()
        title = home.get_title_text()
        assert "Good food." in title and "Good mood." in title, f"Unexpected title: {title}"
        home.click_start_order()
        keypad = KeypadPage(driver).wait_loaded()
        heading = keypad.get_heading()
        assert heading == "Hello there!", f"Unexpected keypad heading: {heading}"
        return 'Home screen loaded ("Good food. Good mood.") and "Start your order" navigated to Keypad Login ("Hello there!").'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-001",
        tc_desc="Launch kiosk home screen and click Start your order to open Keypad login",
        location=f"{FRONTEND_URL} (Home -> Keypad)",
        preconditions="Isolated Express backend (:5000) and Vite frontend (:5173) are running.",
        test_data="N/A",
        post_conditions="Keypad login screen is displayed with 7-digit Student ID prompt.",
        expected='Clicking "Start your order" navigates from Home screen to Keypad login ("Hello there!").',
        steps=[
            {"step": "1. Open http://localhost:5173/ in Google Chrome.", "expected": 'Home screen displays "Good food. Good mood." and #btn-start-order.'},
            {"step": '2. Click "Start your order" (#btn-start-order).', "expected": 'Keypad login screen opens with heading "Hello there!".'},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_002() -> bool:
    def action(driver):
        home = HomePage(driver).open()
        home.click_start_order()
        keypad = KeypadPage(driver).wait_loaded()
        keypad.click_back()
        home.wait_loaded()
        title = home.get_title_text()
        assert "Good food." in title
        return 'Clicked "‹ Back" on Keypad screen and returned cleanly to Home screen ("Good food. Good mood.").'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-002",
        tc_desc="Click Back on Keypad screen to return to Home screen",
        location=f"{FRONTEND_URL} (Keypad -> Home)",
        preconditions="User navigated from Home screen to Keypad login screen.",
        test_data="Action = Click #btn-keypad-back",
        post_conditions="Home screen is visible with Start your order button.",
        expected='Clicking "‹ Back" returns to the Home screen.',
        steps=[
            {"step": '1. Open kiosk Home screen and click "Start your order".', "expected": "Keypad login screen opens."},
            {"step": '2. Click "‹ Back" (#btn-keypad-back).', "expected": "App returns to Home screen."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_003() -> bool:
    def action(driver):
        home = HomePage(driver).open()
        home.open_admin_pin_modal()
        assert home.is_pin_modal_visible(), "Admin PIN modal did not open."
        home.cancel_admin_pin_modal()
        assert not home.is_pin_modal_visible(), "Admin PIN modal did not close on Cancel."
        home.open_admin_pin_modal()
        assert home.is_pin_modal_visible(), "Admin PIN modal failed to reopen."
        home.close_admin_pin_modal()
        assert not home.is_pin_modal_visible(), "Admin PIN modal did not close on X button."
        return 'Opened Staff Admin PIN modal via #btn-home-admin and verified dismissal via both "Cancel" and "✕" buttons.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-003",
        tc_desc="Click Staff Admin to open Admin PIN modal and dismiss via Cancel / X",
        location=f"{FRONTEND_URL} (Home -> Admin PIN Modal)",
        preconditions="User is on the Home screen.",
        test_data="Actions = #btn-home-admin, #btn-modal-pin-cancel, #btn-modal-pin-close",
        post_conditions="Admin PIN modal is dismissed and Home screen remains active.",
        expected='Staff Admin button opens the PIN modal, and both "Cancel" and "✕" cleanly close it.',
        steps=[
            {"step": '1. Open Home screen and click "Staff Admin" (#btn-home-admin).', "expected": "Staff Admin Verification modal appears."},
            {"step": '2. Click "Cancel" (#btn-modal-pin-cancel), reopen modal, then click "✕" (#btn-modal-pin-close).', "expected": "Modal closes cleanly both times."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-001": tc_001,
    "TC-002": tc_002,
    "TC-003": tc_003,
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
