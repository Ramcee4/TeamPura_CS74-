"""TS-002: Student Keypad Login (TC-004 to TC-007)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import (  # noqa: E402
    FRONTEND_URL,
    SYNTHETIC_STUDENT_PRIMARY,
    UNREGISTERED_STUDENT_ID,
)
from db_helpers import seed_default_test_data  # noqa: E402
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402

TS_ID = "TS-002"
TS_DESC = "Student Keypad Login"


def _open_keypad(driver) -> KeypadPage:
    home = HomePage(driver).open()
    home.click_start_order()
    return KeypadPage(driver).wait_loaded()


def tc_004() -> bool:
    def action(driver):
        keypad = _open_keypad(driver)
        assert not keypad.is_continue_enabled(), "Continue should start disabled."
        keypad.enter_student_id("123456")
        assert not keypad.is_continue_enabled(), "Continue must remain disabled at 6 digits."
        assert "1 more digits" in keypad.get_continue_text()
        keypad.tap_digit("7")
        assert keypad.is_continue_enabled(), "Continue must be enabled at 7 digits."
        assert "Verify & Continue" in keypad.get_continue_text()
        keypad.tap_digit("8")  # 8th digit must be ignored
        displayed = keypad.get_digits_text()
        assert displayed == "1234567", f"Expected 7-digit cap '1234567', got '{displayed}'"
        return 'Verified Continue button stays disabled below 7 digits, enables at 7 digits ("Verify & Continue →"), and ignores 8th digit tap (display remains "1234567").'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-004",
        tc_desc="Verify Continue button stays disabled for <7 digits and keypad caps input at 7 digits",
        location=f"{FRONTEND_URL} (Keypad Login)",
        preconditions="User is on the Keypad login screen.",
        test_data="Keypad taps = 1, 2, 3, 4, 5, 6, 7, 8",
        post_conditions='Display holds exactly "1234567" and Continue button is active.',
        expected="Continue button is disabled for 0–6 digits, enabled at 7 digits, and 8th digit tap is ignored.",
        steps=[
            {"step": "1. Navigate to Keypad login screen and tap 6 digits (123456).", "expected": "Continue button remains disabled showing 'Enter 1 more digits'."},
            {"step": "2. Tap 7th digit (7), then tap an 8th digit (8).", "expected": "Continue enables at 7 digits and 8th digit is ignored (display remains 1234567)."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_005() -> bool:
    def action(driver):
        keypad = _open_keypad(driver)
        keypad.enter_student_id("9012")
        assert keypad.get_digits_text() == "9012"
        keypad.click_delete()
        after_del = keypad.get_digits_text()
        assert after_del == "901", f"Expected '901' after DEL, got '{after_del}'"
        keypad.click_clear()
        assert keypad.has_placeholder(), "Expected placeholder '0000000' after CLR."
        assert keypad.get_digits_text() == "0000000"
        assert "(0/7 DIGITS)" in keypad.get_digit_counter_label()
        return 'Entered "9012", DEL trimmed to "901", and CLR reset display to placeholder "0000000" (0/7 DIGITS).'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-005",
        tc_desc="Verify DEL removes last digit and CLR resets Student ID display to placeholder 0000000",
        location=f"{FRONTEND_URL} (Keypad Login)",
        preconditions="User is on the Keypad login screen.",
        test_data="Digits = 9012 -> DEL -> CLR",
        post_conditions="Student ID state is empty and placeholder 0000000 is displayed.",
        expected='DEL removes trailing digit ("901") and CLR resets display to "0000000" (0/7 DIGITS).',
        steps=[
            {"step": "1. Open Keypad screen and tap digits 9, 0, 1, 2.", "expected": 'Display shows "9012".'},
            {"step": "2. Tap DEL (#btn-keypad-del), then tap CLR (#btn-keypad-clear).", "expected": 'Display changes to "901", then resets to placeholder "0000000".'},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_006() -> bool:
    def action(driver):
        keypad = _open_keypad(driver)
        keypad.enter_student_id(UNREGISTERED_STUDENT_ID)
        keypad.click_continue()
        err = keypad.get_error_text()
        assert "not registered" in err.lower() or "not found" in err.lower(), f"Unexpected error: {err}"
        return f'Submitted unregistered ID "{UNREGISTERED_STUDENT_ID}"; login blocked with alert: "{err}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-006",
        tc_desc="Submit unregistered 7-digit Student ID and verify error alert blocks login",
        location=f"{FRONTEND_URL} (Keypad Login)",
        preconditions="Isolated DB does not contain Student ID 9999999.",
        test_data=f"Unregistered Student ID = {UNREGISTERED_STUDENT_ID}",
        post_conditions="User remains on Keypad screen with error message displayed.",
        expected='Submitting unregistered ID returns 404 and displays "Student ID not registered. Please register first."',
        steps=[
            {"step": f"1. Open Keypad screen and tap unregistered ID {UNREGISTERED_STUDENT_ID}.", "expected": "Continue button becomes enabled."},
            {"step": '2. Click "Verify & Continue →" (#btn-keypad-continue).', "expected": "Error alert blocks login on Keypad screen."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_007() -> bool:
    def action(driver):
        keypad = _open_keypad(driver)
        keypad.enter_student_id(SYNTHETIC_STUDENT_PRIMARY["id"])
        keypad.click_continue()
        menu = MenuPage(driver).wait_loaded()
        greeting = menu.get_greeting()
        balance = menu.get_balance_text()
        points = menu.get_points_text()
        assert SYNTHETIC_STUDENT_PRIMARY["name"].upper() in greeting, f"Unexpected greeting: {greeting}"
        assert "500.00" in balance, f"Unexpected balance pill: {balance}"
        assert "120" in points, f"Unexpected points badge: {points}"
        return f'Logged in as synthetic student {SYNTHETIC_STUDENT_PRIMARY["id"]}; Menu loaded with greeting "{greeting}", balance "{balance}", and "{points}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-007",
        tc_desc="Submit registered 7-digit synthetic Student ID and verify Menu screen loads with student info",
        location=f"{FRONTEND_URL} (Keypad -> Menu)",
        preconditions=f'Synthetic student {SYNTHETIC_STUDENT_PRIMARY["id"]} seeded in isolated test DB (₱500.00, 120 PTS).',
        test_data=f'Student ID = {SYNTHETIC_STUDENT_PRIMARY["id"]}',
        post_conditions="Menu screen displays student greeting, balance ₱500.00, and 120 Points.",
        expected="Valid synthetic Student ID logs in and loads Menu screen with matching SQLite balance and points.",
        steps=[
            {"step": f'1. Open Keypad screen and tap registered synthetic ID {SYNTHETIC_STUDENT_PRIMARY["id"]}.', "expected": "Continue button enables."},
            {"step": '2. Click "Verify & Continue →".', "expected": "Menu loads displaying GOOD DAY, TEST STUDENT ALPHA!, ₱500.00, and ★ 120 Points."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-004": tc_004,
    "TC-005": tc_005,
    "TC-006": tc_006,
    "TC-007": tc_007,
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
