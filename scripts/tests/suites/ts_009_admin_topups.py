"""TS-009: Admin Portal — Top-Up Approvals & Exit (TC-035 to TC-036)."""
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
    SYNTHETIC_STUDENT_LOW,
    SYNTHETIC_STUDENT_PRIMARY,
)
from db_helpers import (  # noqa: E402
    get_student,
    get_topup_requests,
    seed_default_test_data,
    seed_topup_request,
)
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.admin_page import AdminPage  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402

TS_ID = "TS-009"
TS_DESC = "Admin Portal: Top-Up Approvals & Exit"


def _unlock_admin(driver) -> AdminPage:
    home = HomePage(driver).open()
    home.open_admin_pin_modal()
    home.enter_admin_pin_and_submit(ADMIN_PIN)
    return AdminPage(driver).wait_loaded()


def tc_035() -> bool:
    req_holder: dict[str, int] = {}

    def setup():
        seed_default_test_data()
        req_holder["req_id"] = seed_topup_request(
            SYNTHETIC_STUDENT_LOW["id"],
            SYNTHETIC_STUDENT_LOW["name"],
            250.00,
            status="pending",
        )

    def action(driver):
        req_id = req_holder["req_id"]
        student_before = get_student(SYNTHETIC_STUDENT_LOW["id"])
        assert student_before is not None
        before_bal = float(student_before["balance"])  # ₱20.00
        admin = _unlock_admin(driver)
        admin.switch_to_topups_tab()
        admin.click_approve_topup(req_id)
        admin.confirm_topup_action()

        alert = admin.get_status_alert()
        assert "Approved" in alert and "250.00" in alert, f"Unexpected alert: {alert}"
        assert "APPROVED" in admin.get_table_text()

        db_req = get_topup_requests(SYNTHETIC_STUDENT_LOW["id"])[0]
        assert db_req["status"] == "approved" and db_req["processed_at"] is not None
        student_after = get_student(SYNTHETIC_STUDENT_LOW["id"])
        assert student_after is not None
        after_bal = float(student_after["balance"])
        assert abs(after_bal - (before_bal + 250.00)) < 0.01

        # Verify credited balance shows on customer MenuScreen
        admin.click_exit_admin()
        admin.confirm_exit_admin()
        home = HomePage(driver).wait_loaded()
        home.click_start_order()
        keypad = KeypadPage(driver).wait_loaded()
        keypad.enter_student_id(SYNTHETIC_STUDENT_LOW["id"])
        keypad.click_continue()
        menu = MenuPage(driver).wait_loaded()
        assert "270.00" in menu.get_balance_text(), f"Expected ₱270.00 on Menu, got {menu.get_balance_text()}"
        return f'Approved synthetic top-up request #{req_id} (₱250.00): status updated to APPROVED with processed_at, DB balance credited (₱{before_bal:.2f} -> ₱{after_bal:.2f}), and MenuScreen showed "{menu.get_balance_text()}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-035",
        tc_desc="Approve a synthetic pending top-up request and verify status, processed_at, and student balance credit in SQLite & MenuScreen",
        location=f"{FRONTEND_URL} (Admin Top-Ups -> Customer Menu)",
        preconditions="Synthetic student 9000002 (₱20.00) has pending ₱250.00 top-up request in isolated DB.",
        test_data="Student = 9000002 (₱20.00), Pending Top-Up = ₱250.00",
        post_conditions="Request status = approved with processed_at timestamp; student balance = ₱270.00.",
        expected="Approving request credits ₱250.00 to student 9000002 (total ₱270.00) in SQLite and MenuScreen.",
        steps=[
            {"step": "1. Unlock Admin Portal, switch to Top-Up Requests tab, click Approve, and confirm.", "expected": "Status changes to APPROVED and DB balance increments by ₱250.00."},
            {"step": "2. Exit Admin and log in as student 9000002.", "expected": "MenuScreen balance pill displays ₱270.00."},
        ],
        setup=setup,
        action=action,
    )


def tc_036() -> bool:
    req_holder: dict[str, int] = {}

    def setup():
        seed_default_test_data()
        req_holder["req_id"] = seed_topup_request(
            SYNTHETIC_STUDENT_PRIMARY["id"],
            SYNTHETIC_STUDENT_PRIMARY["name"],
            300.00,
            status="pending",
        )

    def action(driver):
        req_id = req_holder["req_id"]
        student_before = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert student_before is not None
        before_bal = float(student_before["balance"])  # ₱500.00
        admin = _unlock_admin(driver)
        admin.switch_to_topups_tab()
        admin.click_decline_topup(req_id)
        admin.confirm_topup_action()

        alert = admin.get_status_alert()
        assert "Declined" in alert and "300.00" in alert, f"Unexpected alert: {alert}"
        assert "DECLINED" in admin.get_table_text()

        db_req = get_topup_requests(SYNTHETIC_STUDENT_PRIMARY["id"])[0]
        assert db_req["status"] == "declined" and db_req["processed_at"] is not None
        student_after = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert student_after is not None
        after_bal = float(student_after["balance"])
        assert abs(after_bal - before_bal) < 0.01, "Declining top-up must NOT modify student balance."

        # Test Admin Exit confirmation modal: Cancel first, then Confirm
        admin.click_exit_admin()
        admin.cancel_exit_admin()
        admin.wait_loaded()
        admin.click_exit_admin()
        admin.confirm_exit_admin()
        home = HomePage(driver).wait_loaded()
        assert "Good food." in home.get_title_text()
        return f'Declined pending top-up #{req_id} (₱300.00): status set to DECLINED, balance unchanged (₱{after_bal:.2f}); verified Admin Exit modal Cancel stayed in Admin and Confirm returned to Home.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-036",
        tc_desc="Decline a synthetic pending top-up request (balance unchanged) and verify Admin Exit modal Cancel & Confirm",
        location=f"{FRONTEND_URL} (Admin Top-Ups -> Exit Modal -> Home)",
        preconditions="Synthetic student 9000001 (₱500.00) has pending ₱300.00 top-up request in isolated DB.",
        test_data="Student = 9000001 (₱500.00), Pending Top-Up = ₱300.00; Exit Modal Cancel -> Confirm",
        post_conditions="Request status = declined, student balance remains ₱500.00, and app returns to Home.",
        expected="Declining marks request DECLINED without changing balance; Exit modal Cancel stays in Admin and Confirm returns to Home.",
        steps=[
            {"step": "1. Unlock Admin Portal, open Top-Up Requests, click Decline on pending ₱300.00 request, and confirm.", "expected": "Request status becomes DECLINED and student balance stays ₱500.00."},
            {"step": "2. Click Exit to Kiosk -> Cancel, then click Exit to Kiosk -> Yes, Exit.", "expected": "Cancel keeps Admin open; Yes, Exit returns cleanly to Home screen."},
        ],
        setup=setup,
        action=action,
    )


TEST_CASES = {
    "TC-035": tc_035,
    "TC-036": tc_036,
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
