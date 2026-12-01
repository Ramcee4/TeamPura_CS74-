"""TS-007: Order Confirmation, Receipt & Treat Redemption (TC-028 to TC-031)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import FRONTEND_URL, SYNTHETIC_STUDENT_PRIMARY  # noqa: E402
from db_helpers import (  # noqa: E402
    get_menu_items,
    get_redemptions,
    get_student,
    seed_default_test_data,
)
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.confirmation_page import ConfirmationPage  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402
from pages.payment_page import PaymentPage  # noqa: E402

TS_ID = "TS-007"
TS_DESC = "Order Confirmation, Receipt & Treat Redemption"


def _complete_cash_order(driver, student_id: str = SYNTHETIC_STUDENT_PRIMARY["id"]) -> ConfirmationPage:
    home = HomePage(driver).open()
    home.click_start_order()
    keypad = KeypadPage(driver).wait_loaded()
    keypad.enter_student_id(student_id)
    keypad.click_continue()
    menu = MenuPage(driver).wait_loaded()
    items = {it["name"]: it["id"] for it in get_menu_items()}
    menu.add_item_by_id(items["Test Pork Xiao Long Bao"])
    menu.click_checkout()
    pay = PaymentPage(driver).wait_loaded()
    pay.select_cash()
    pay.click_pay_now()
    return ConfirmationPage(driver).wait_loaded()


def tc_028() -> bool:
    def action(driver):
        conf = _complete_cash_order(driver)
        masked_id = conf.get_masked_id()
        assert masked_id == "900 • • 001", f"Unexpected masked ID: {masked_id}"

        conf.open_receipt()
        receipt_txt = conf.get_receipt_text()
        assert "MING 24" in receipt_txt
        assert "ORDER #1" in receipt_txt
        assert "TEST PORK XIAO LONG BAO" in receipt_txt.upper()
        assert "900 • • 001" in receipt_txt
        assert "120.00" in receipt_txt and "6.00" in receipt_txt and "126.00" in receipt_txt
        assert "500.00" in receipt_txt
        conf.close_receipt()
        return f'Opened Thermal Receipt modal: verified ORDER #1, masked ID "{masked_id}", item, ₱120.00 subtotal, ₱6.00 fee, ₱126.00 total, ₱500.00 remaining balance, and closed cleanly.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-028",
        tc_desc="Open Thermal Receipt modal, verify Order ID, masked Student ID, totals & remaining balance, and close modal",
        location=f"{FRONTEND_URL} (Confirmation -> Thermal Receipt Modal)",
        preconditions="Completed Cash order (#1) for synthetic student 9000001 (₱126.00 total).",
        test_data="Student ID = 9000001 (masked: 900 • • 001), Item = Test Pork Xiao Long Bao",
        post_conditions="Receipt modal opens with accurate data and closes back to Confirmation screen.",
        expected="Receipt displays ORDER #1, masked ID 900 • • 001, line item, totals (₱126.00), remaining balance, and closes cleanly.",
        steps=[
            {"step": "1. Complete Cash checkout to reach Order Confirmation screen.", "expected": "Order Confirmation displays digital student card."},
            {"step": '2. Click "View Receipt" (#btn-footer-receipt), verify details, then click "Close" (#btn-close-receipt).', "expected": "All receipt details match order & student data and modal dismisses."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_029() -> bool:
    def action(driver):
        # Student 9000001 starts with 120 PTS + 1 PT earned from order = 121 PTS -> redeem 50 PTS -> 71 PTS
        conf = _complete_cash_order(driver)
        pts_before = conf.get_points_number()
        assert pts_before == 121, f"Expected 121 PTS before redemption, got {pts_before}"

        conf.redeem_milktea()
        title, msg = conf.get_redeem_modal_info()
        assert "redeemed" in title.lower(), f"Expected redemption success title, got: {title}"
        assert "Free Pearl Milk Tea" in msg and "50 PTS" in msg
        conf.close_redeem_modal()

        pts_after = conf.get_points_number()
        assert pts_after == 71, f"Expected 71 PTS after 50-pt redemption, got {pts_after}"

        db_student = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert db_student is not None
        assert db_student["points"] == 71
        redemptions = get_redemptions(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert len(redemptions) == 1
        assert redemptions[0]["treat_title"] == "Free Pearl Milk Tea" and redemptions[0]["points_spent"] == 50
        return f'Redeemed "Free Pearl Milk Tea" (50 PTS): points updated ({pts_before} -> {pts_after}) in UI & SQLite, and redemption row #{redemptions[0]["id"]} recorded.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-029",
        tc_desc="Redeem Free Pearl Milk Tea (50 PTS) when student has >=50 PTS and verify UI & SQLite redemptions",
        location=f"{FRONTEND_URL} (Confirmation -> Redeem Treat)",
        preconditions="Synthetic student 9000001 completed order and holds 121 PTS.",
        test_data="Treat = Free Pearl Milk Tea (50 PTS, #btn-redeem-milktea)",
        post_conditions="Student points reduced to 71 in UI & SQLite; 1 row added to redemptions table.",
        expected="Success modal appears, points drop from 121 to 71, and redemptions table logs Free Pearl Milk Tea (50).",
        steps=[
            {"step": "1. Complete Cash order as student 9000001 (121 PTS).", "expected": "Confirmation shows 121 PTS."},
            {"step": "2. Click Redeem on Free Pearl Milk Tea (#btn-redeem-milktea) and dismiss modal.", "expected": "Success modal confirms redemption; points update to 71 and SQLite redemptions row exists."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_030() -> bool:
    def action(driver):
        conf = _complete_cash_order(driver)
        pts_before = conf.get_points_number()  # 121 PTS (< 800 PTS required)
        conf.redeem_noodles()
        title, msg = conf.get_redeem_modal_info()
        assert title == "Not Enough Points", f"Expected 'Not Enough Points', got '{title}'"
        assert "679 more points" in msg, f"Unexpected shortage message: {msg}"
        conf.close_redeem_modal()

        assert conf.get_points_number() == pts_before
        db_student = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert db_student is not None
        assert db_student["points"] == pts_before
        assert len(get_redemptions(SYNTHETIC_STUDENT_PRIMARY["id"])) == 0
        return f'Attempted 800 PTS treat with {pts_before} PTS: blocked with "{title}" ("{msg}"); points unchanged and 0 redemption rows.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-030",
        tc_desc="Attempt to redeem Free Specialty Noodles (800 PTS) with insufficient points and verify rejection",
        location=f"{FRONTEND_URL} (Confirmation -> Redeem Treat)",
        preconditions="Synthetic student 9000001 has 121 PTS (< 800 PTS).",
        test_data="Treat = Free Specialty Noodles (800 PTS, #btn-redeem-noodles)",
        post_conditions="Student points remain 121 and 0 redemption rows exist in SQLite.",
        expected='Warning modal displays "Not Enough Points" (679 more points needed) and DB remains unchanged.',
        steps=[
            {"step": "1. Reach Order Confirmation screen as student 9000001 (121 PTS).", "expected": "121 PTS displayed."},
            {"step": "2. Click Redeem on Free Specialty Noodles (#btn-redeem-noodles).", "expected": '"Not Enough Points" modal appears; points remain 121 with 0 DB redemptions.'},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_031() -> bool:
    def action(driver):
        conf = _complete_cash_order(driver)
        conf.click_order_more()
        menu = MenuPage(driver).wait_loaded()
        assert "121" in menu.get_points_text(), f"Expected refreshed 121 Points on Menu, got {menu.get_points_text()}"
        assert menu.is_tray_empty()

        # Place second quick order to return to confirmation, then test End session
        items = {it["name"]: it["id"] for it in get_menu_items()}
        menu.add_item_by_id(items["Test Crispy Spring Rolls"])
        menu.click_checkout()
        pay = PaymentPage(driver).wait_loaded()
        pay.select_cash()
        pay.click_pay_now()
        conf2 = ConfirmationPage(driver).wait_loaded()
        conf2.click_end_session()

        home = HomePage(driver).wait_loaded()
        assert "Good food." in home.get_title_text()
        return 'Verified "Order more →" returned to Menu with refreshed 121 Points and empty tray, and "End session" cleared session back to Home screen.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-031",
        tc_desc="Verify Order more returns to Menu with refreshed points and End session returns to Home",
        location=f"{FRONTEND_URL} (Confirmation -> Menu / Home)",
        preconditions="Synthetic student 9000001 is on Order Confirmation screen.",
        test_data="Actions = #btn-order-more, then #btn-end-session",
        post_conditions="Session ends and kiosk returns cleanly to Home screen.",
        expected="Order more loads Menu with updated points and empty tray; End session returns to Home screen.",
        steps=[
            {"step": '1. On Order Confirmation, click "Order more →" (#btn-order-more).', "expected": "Menu loads with refreshed 121 Points and empty tray."},
            {"step": '2. Complete another order and click "End session" (#btn-end-session).', "expected": "Session clears and Home screen is displayed."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


TEST_CASES = {
    "TC-028": tc_028,
    "TC-029": tc_029,
    "TC-030": tc_030,
    "TC-031": tc_031,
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
