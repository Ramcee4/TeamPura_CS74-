"""TS-005: Student Balance Top-Up Workflow (TC-020 to TC-022)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import FRONTEND_URL, SYNTHETIC_STUDENT_PRIMARY  # noqa: E402
from db_helpers import get_topup_requests, seed_default_test_data  # noqa: E402
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402

TS_ID = "TS-005"
TS_DESC = "Student Balance Top-Up Workflow"


def _open_topup_modal(driver) -> MenuPage:
    home = HomePage(driver).open()
    home.click_start_order()
    keypad = KeypadPage(driver).wait_loaded()
    keypad.enter_student_id(SYNTHETIC_STUDENT_PRIMARY["id"])
    keypad.click_continue()
    menu = MenuPage(driver).wait_loaded()
    menu.open_topup_modal()
    return menu


def tc_020() -> bool:
    def action(driver):
        menu = _open_topup_modal(driver)
        menu.click_topup_preset(200)
        menu.submit_topup()
        success = menu.get_topup_success_text()
        assert "200.00" in success and "waiting for admin approval" in success.lower(), f"Unexpected alert: {success}"
        history = menu.get_topup_history_rows()
        assert any("200.00" in row and "PENDING" in row for row in history), f"Missing PENDING row in history: {history}"

        db_rows = get_topup_requests(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert len(db_rows) == 1 and float(db_rows[0]["amount"]) == 200.0 and db_rows[0]["status"] == "pending"
        return f'Submitted ₱200 preset top-up; alert "{success}" displayed, PENDING pill appeared in history, and isolated SQLite recorded pending request #{db_rows[0]["id"]}.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-020",
        tc_desc="Open Top-Up modal, click preset ₱200, submit request, and verify UI history & SQLite row",
        location=f"{FRONTEND_URL} (Menu -> Top-Up Modal)",
        preconditions="Logged in as synthetic student 9000001; no prior top-up requests.",
        test_data="Preset button = #btn-topup-preset-200 (₱200)",
        post_conditions="Pending ₱200.00 top-up request persisted in isolated SQLite topup_requests table.",
        expected="Success alert appears, history shows ₱200.00 PENDING, and SQLite stores pending row.",
        steps=[
            {"step": "1. Log in as synthetic student 9000001 and click + Top Up (#btn-menu-topup).", "expected": "Top-Up modal opens showing current balance."},
            {"step": "2. Click ₱200 preset (#btn-topup-preset-200) and click Request Top Up.", "expected": "Success message displays and ₱200.00 PENDING row appears in UI & SQLite."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_021() -> bool:
    def action(driver):
        menu = _open_topup_modal(driver)
        menu.enter_topup_amount("150.50")
        menu.submit_topup()
        success = menu.get_topup_success_text()
        assert "150.50" in success, f"Unexpected alert: {success}"
        history = menu.get_topup_history_rows()
        assert any("150.50" in row and "PENDING" in row for row in history)

        db_rows = get_topup_requests(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert len(db_rows) == 1 and abs(float(db_rows[0]["amount"]) - 150.50) < 0.001 and db_rows[0]["status"] == "pending"
        return f'Submitted custom decimal top-up ₱150.50; verified PENDING history row and SQLite amount={db_rows[0]["amount"]:.2f}.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-021",
        tc_desc="Submit custom decimal top-up amount (₱150.50) and verify persistence in history & SQLite",
        location=f"{FRONTEND_URL} (Menu -> Top-Up Modal)",
        preconditions="Logged in as synthetic student 9000001.",
        test_data="Custom top-up amount = 150.50",
        post_conditions="Pending ₱150.50 request persisted in isolated SQLite.",
        expected="Decimal top-up submits cleanly, renders ₱150.50 PENDING, and saves exact float in SQLite.",
        steps=[
            {"step": "1. Open Top-Up modal on Menu screen.", "expected": "Amount input (#input-topup-amount) is visible."},
            {"step": '2. Enter "150.50" and click Request Top Up.', "expected": "Request succeeds and persists ₱150.50 in history and SQLite."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_022() -> bool:
    def action(driver):
        menu = _open_topup_modal(driver)
        menu.enter_topup_amount("0")
        menu.submit_topup()
        msg_zero = menu.get_topup_validation_message()
        assert msg_zero != "", "Expected HTML5 min=1 validation message for amount 0."
        assert len(get_topup_requests(SYNTHETIC_STUDENT_PRIMARY["id"])) == 0

        menu.enter_topup_amount("-50")
        menu.submit_topup()
        msg_neg = menu.get_topup_validation_message()
        assert msg_neg != "", "Expected HTML5 min=1 validation message for amount -50."
        assert len(get_topup_requests(SYNTHETIC_STUDENT_PRIMARY["id"])) == 0
        return f'Invalid top-up amounts (0 and -50) blocked by HTML5 min="1" constraint ("{msg_neg}"); 0 rows written to SQLite.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-022",
        tc_desc="Attempt invalid top-up amounts (0 and -50) and verify HTML5 min=1 constraint blocks submission",
        location=f"{FRONTEND_URL} (Menu -> Top-Up Modal)",
        preconditions="Logged in as synthetic student 9000001.",
        test_data="Invalid amounts = 0, -50",
        post_conditions="No top-up request rows are created in isolated SQLite.",
        expected='Browser HTML5 min="1" validation blocks submission for 0 and -50 and no DB row is created.',
        steps=[
            {"step": '1. Open Top-Up modal, enter "0", and click Request Top Up.', "expected": "HTML5 validation blocks submission; 0 DB rows."},
            {"step": '2. Enter "-50" and click Request Top Up.', "expected": "HTML5 validation blocks submission; 0 DB rows."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-020": tc_020,
    "TC-021": tc_021,
    "TC-022": tc_022,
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
