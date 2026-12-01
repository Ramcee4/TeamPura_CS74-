"""TS-003: Student Registration & Validation (TC-008 to TC-014)."""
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
    SYNTHETIC_STUDENT_REGISTER,
)
from db_helpers import get_student, seed_default_test_data  # noqa: E402
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402
from pages.register_page import RegisterPage  # noqa: E402

TS_ID = "TS-003"
TS_DESC = "Student Registration & Validation"


def _open_register(driver) -> RegisterPage:
    home = HomePage(driver).open()
    home.click_start_order()
    keypad = KeypadPage(driver).wait_loaded()
    keypad.click_register()
    return RegisterPage(driver).wait_loaded()


def tc_008() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id=SYNTHETIC_STUDENT_REGISTER["id"],
            name=SYNTHETIC_STUDENT_REGISTER["name"],
            contact=SYNTHETIC_STUDENT_REGISTER["contact_number"],
            email=SYNTHETIC_STUDENT_REGISTER["email"],
        )
        reg.click_submit()
        menu = MenuPage(driver).wait_loaded()
        assert SYNTHETIC_STUDENT_REGISTER["name"].upper() in menu.get_greeting()
        assert "0.00" in menu.get_balance_text()
        assert "50" in menu.get_points_text()
        db_row = get_student(SYNTHETIC_STUDENT_REGISTER["id"])
        assert db_row is not None, "Newly registered student was NOT persisted to isolated SQLite DB!"
        assert db_row["points"] == 50 and float(db_row["balance"]) == 0.0 and db_row["member_tier"] == "Silver"
        return (
            f'Registered synthetic student {SYNTHETIC_STUDENT_REGISTER["id"]}; auto-logged into Menu '
            f'(50 Points, ₱0.00) and verified SQLite row (points=50, balance=0.0, tier=Silver).'
        )

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-008",
        tc_desc="Register a valid synthetic student and verify Menu auto-login and SQLite persistence",
        location=f"{FRONTEND_URL} (Register -> Menu)",
        preconditions=f'Synthetic ID {SYNTHETIC_STUDENT_REGISTER["id"]} does not exist in isolated DB.',
        test_data=f'ID={SYNTHETIC_STUDENT_REGISTER["id"]}, Name={SYNTHETIC_STUDENT_REGISTER["name"]}, Contact={SYNTHETIC_STUDENT_REGISTER["contact_number"]}, Email={SYNTHETIC_STUDENT_REGISTER["email"]}',
        post_conditions="Student record exists in isolated SQLite DB with 50 welcome points, ₱0.00 balance, Silver tier.",
        expected="Submitting valid registration creates SQLite row and navigates to Menu showing 50 Points and ₱0.00.",
        steps=[
            {"step": '1. Navigate Home -> Keypad -> "Register Here".', "expected": 'Register screen opens ("Join MING 24").'},
            {"step": "2. Fill valid 7-digit ID, full name, 11-digit contact, and @gmail.com email, then click Submit.", "expected": "Student is persisted in isolated DB and Menu loads with 50 Points and ₱0.00."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_009() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id=SYNTHETIC_STUDENT_PRIMARY["id"],
            name="Duplicate Student",
            contact="09171234567",
            email="duplicate.student@gmail.com",
        )
        reg.click_submit()
        err = reg.get_error_text()
        assert "already registered" in err.lower(), f"Expected duplicate ID error, got: {err}"
        return f'Duplicate ID "{SYNTHETIC_STUDENT_PRIMARY["id"]}" rejected by server with alert: "{err}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-009",
        tc_desc="Attempt registration with duplicate Student ID and verify backend error",
        location=f"{FRONTEND_URL} (Register)",
        preconditions=f'Synthetic student {SYNTHETIC_STUDENT_PRIMARY["id"]} already exists in isolated DB.',
        test_data=f'Duplicate ID={SYNTHETIC_STUDENT_PRIMARY["id"]}',
        post_conditions="Registration is rejected; original student record remains unchanged.",
        expected='Backend returns HTTP 400 and UI shows "This Student ID is already registered!".',
        steps=[
            {"step": "1. Open Register screen and fill form using existing synthetic ID 9000001.", "expected": "Form accepts inputs."},
            {"step": "2. Click Complete & Start Ordering.", "expected": 'Error alert displays "This Student ID is already registered!".'},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_010() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id="90aB12!3456789",
            name="Sanitization Check",
            contact="09-17abc000009999",
            email="  Test.Upper @GMAIL.COM  ",
        )
        vals = reg.get_field_values()
        assert vals["id"] == "9012345", f"Expected sanitized 7-digit ID '9012345', got '{vals['id']}'"
        assert vals["contact_number"] == "09170000099", f"Expected sanitized 11-digit contact '09170000099', got '{vals['contact_number']}'"
        assert vals["email"] == "test.upper@gmail.com", f"Expected lowercased space-free email, got '{vals['email']}'"
        return (
            f'Verified real-time input sanitization: ID="{vals["id"]}" (7 digits), '
            f'Contact="{vals["contact_number"]}" (11 digits), Email="{vals["email"]}" (trimmed & lowercased).'
        )

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-010",
        tc_desc="Verify real-time input sanitization strips non-digits, enforces max lengths, and lowercases/strips spaces in email",
        location=f"{FRONTEND_URL} (Register)",
        preconditions="User is on Register screen.",
        test_data='Raw ID="90aB12!3456789", Contact="09-17abc000009999", Email="  Test.Upper @GMAIL.COM  "',
        post_conditions="Inputs hold strictly sanitized values before submission.",
        expected='ID becomes "9012345", Contact becomes "09170000099", and Email becomes "test.upper@gmail.com".',
        steps=[
            {"step": "1. Open Register screen.", "expected": "Registration form is visible."},
            {"step": "2. Type mixed alphanumeric/symbols into ID & Contact and uppercase/spaces into Email.", "expected": "React handleChange sanitizes all 3 fields in real time."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_011() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id="12345",
            name="Short ID Student",
            contact="09170000011",
            email="shortid@gmail.com",
        )
        reg.click_submit()
        err = reg.get_error_text()
        assert err == "Student ID must be exactly 7 digits.", f"Unexpected error: {err}"
        assert get_student("12345") is None
        return f'Rejected 5-digit Student ID "12345" with validation alert: "{err}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-011",
        tc_desc="Submit registration with <7 digit Student ID and verify validation alert",
        location=f"{FRONTEND_URL} (Register)",
        preconditions="User is on Register screen.",
        test_data="ID=12345 (5 digits), valid Name/Contact/Gmail",
        post_conditions="No student record is created in isolated DB.",
        expected='Form displays custom alert "Student ID must be exactly 7 digits.".',
        steps=[
            {"step": "1. Enter 5-digit ID (12345) along with valid Name, 11-digit Contact, and Gmail.", "expected": "Fields populated."},
            {"step": "2. Click Complete & Start Ordering.", "expected": 'Custom error alert shows "Student ID must be exactly 7 digits.". '},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_012() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id="9000012",
            name="Short Contact Student",
            contact="0912345",
            email="shortcontact@gmail.com",
        )
        reg.click_submit()
        err = reg.get_error_text()
        assert err == "Contact number must be exactly 11 digits.", f"Unexpected error: {err}"
        assert get_student("9000012") is None
        return f'Rejected 7-digit Contact Number "0912345" with validation alert: "{err}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-012",
        tc_desc="Submit registration with <11 digit Contact Number and verify validation alert",
        location=f"{FRONTEND_URL} (Register)",
        preconditions="User is on Register screen.",
        test_data="ID=9000012, Contact=0912345 (7 digits), valid Name & Gmail",
        post_conditions="No student record is created in isolated DB.",
        expected='Form displays custom alert "Contact number must be exactly 11 digits.".',
        steps=[
            {"step": "1. Enter valid 7-digit ID, Name, Gmail, and 7-digit contact (0912345).", "expected": "Fields populated."},
            {"step": "2. Click Complete & Start Ordering.", "expected": 'Custom error alert shows "Contact number must be exactly 11 digits.". '},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_013() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id="9000013",
            name="Non Gmail Student",
            contact="09170000013",
            email="student@yahoo.com",
        )
        reg.click_submit()
        err = reg.get_error_text()
        assert err == "Email must be a valid address ending with @gmail.com.", f"Unexpected error: {err}"
        assert get_student("9000013") is None
        return f'Rejected non-Gmail address "student@yahoo.com" with validation alert: "{err}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-013",
        tc_desc="Submit registration with non-Gmail email and verify validation alert",
        location=f"{FRONTEND_URL} (Register)",
        preconditions="User is on Register screen.",
        test_data="ID=9000013, Email=student@yahoo.com",
        post_conditions="No student record is created in isolated DB.",
        expected='Form displays "Email must be a valid address ending with @gmail.com.".',
        steps=[
            {"step": "1. Enter valid 7-digit ID, Name, 11-digit Contact, and non-Gmail (student@yahoo.com).", "expected": "Fields populated."},
            {"step": "2. Click Complete & Start Ordering.", "expected": 'Error alert displays "Email must be a valid address ending with @gmail.com.". '},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_014() -> bool:
    def action(driver):
        reg = _open_register(driver)
        reg.fill_form(
            student_id="9000014",
            name="   ",
            contact="09170000014",
            email="blankname@gmail.com",
        )
        reg.click_submit()
        err = reg.get_error_text()
        assert err == "Please enter your full name.", f"Unexpected error: {err}"
        assert get_student("9000014") is None
        return f'Rejected whitespace-only Full Name ("   ") with validation alert: "{err}".'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-014",
        tc_desc="Submit registration with whitespace-only Full Name and verify validation alert",
        location=f"{FRONTEND_URL} (Register)",
        preconditions="User is on Register screen.",
        test_data='ID=9000014, Name="   ", Contact=09170000014, Email=blankname@gmail.com',
        post_conditions="No student record is created in isolated DB.",
        expected='Form trims name and displays "Please enter your full name.".',
        steps=[
            {"step": '1. Enter valid ID, Contact, Gmail, and whitespace-only Name ("   ").', "expected": "Passes HTML5 required check."},
            {"step": "2. Click Complete & Start Ordering.", "expected": 'Custom error alert displays "Please enter your full name.". '},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-008": tc_008,
    "TC-009": tc_009,
    "TC-010": tc_010,
    "TC-011": tc_011,
    "TC-012": tc_012,
    "TC-013": tc_013,
    "TC-014": tc_014,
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
