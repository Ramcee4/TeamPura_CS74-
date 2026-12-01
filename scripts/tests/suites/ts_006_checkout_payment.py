"""TS-006: Checkout, Payment & Order Persistence (TC-023 to TC-027)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

TESTS_DIR = Path(__file__).resolve().parents[1]
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from config import (  # noqa: E402
    FRONTEND_URL,
    SYNTHETIC_STUDENT_LOW,
    SYNTHETIC_STUDENT_PRIMARY,
)
from db_helpers import (  # noqa: E402
    get_menu_items,
    get_orders,
    get_student,
    seed_default_test_data,
)
from kiosk_helpers import DualServerManager, run_test_case  # noqa: E402
from pages.confirmation_page import ConfirmationPage  # noqa: E402
from pages.home_page import HomePage  # noqa: E402
from pages.keypad_page import KeypadPage  # noqa: E402
from pages.menu_page import MenuPage  # noqa: E402
from pages.payment_page import PaymentPage  # noqa: E402

TS_ID = "TS-006"
TS_DESC = "Checkout, Payment & Order Persistence"


def _go_to_payment(driver, *, student_id: str, dish_name: str = "Test Pork Xiao Long Bao", qty: int = 1) -> PaymentPage:
    home = HomePage(driver).open()
    home.click_start_order()
    keypad = KeypadPage(driver).wait_loaded()
    keypad.enter_student_id(student_id)
    keypad.click_continue()
    menu = MenuPage(driver).wait_loaded()
    items = {it["name"]: it["id"] for it in get_menu_items()}
    item_id = items[dish_name]
    menu.add_item_by_id(item_id)
    for _ in range(qty - 1):
        menu.increment_tray_item(item_id)
    menu.click_checkout()
    return PaymentPage(driver).wait_loaded()


def tc_023() -> bool:
    def action(driver):
        # Xiao Long Bao ₱120 x 2 = ₱240 subtotal, 5% fee = ₱12.00, total = ₱252.00, points = floor(252/100) = 2
        pay = _go_to_payment(driver, student_id=SYNTHETIC_STUDENT_PRIMARY["id"], qty=2)
        summary = pay.get_pricing_summary()
        assert summary.get("Subtotal") == "₱240.00", f"Unexpected subtotal: {summary}"
        assert summary.get("Service fee (5%)") == "₱12.00", f"Unexpected service fee: {summary}"
        assert summary["grand_total"] == "₱252.00", f"Unexpected grand total: {summary}"
        assert "+2 Student Points Earned" in summary["reward_notice"], f"Unexpected rewards pill: {summary}"

        assert pay.is_dine_in_selected(), "Dine in should be selected by default."
        pay.select_take_out()
        assert pay.is_take_out_selected() and not pay.is_dine_in_selected()
        pay.select_dine_in()
        assert pay.is_dine_in_selected()
        return 'Verified checkout math: Subtotal ₱240.00 + 5% Service Fee ₱12.00 = ₱252.00 (+2 Student Points Earned), and Dine In / Take Out toggles.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-023",
        tc_desc="Verify pricing math (Subtotal + 5% Service Fee = Grand Total, reward points) and Dine In / Take Out toggle",
        location=f"{FRONTEND_URL} (Menu -> Payment)",
        preconditions="Logged in as synthetic student 9000001; Xiao Long Bao (₱120) x2 in tray.",
        test_data="Item = Test Pork Xiao Long Bao (₱120 x 2 = ₱240.00)",
        post_conditions="Pricing breakdown and dining option selections render accurately.",
        expected="Subtotal ₱240.00, Service fee (5%) ₱12.00, Total ₱252.00, +2 Student Points Earned; Dine In / Take Out toggle works.",
        steps=[
            {"step": "1. Add Xiao Long Bao (₱120) qty 2 and proceed to Payment.", "expected": "Summary displays ₱240.00 subtotal, ₱12.00 fee, ₱252.00 total, and +2 points."},
            {"step": "2. Toggle Take Out (#btn-option-take-out) and back to Dine In (#btn-option-dine-in).", "expected": "Selected state toggles accurately between options."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_024() -> bool:
    def action(driver):
        # Xiao Long Bao ₱120 x 1 -> total ₱126.00 -> +1 pt
        before = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert before is not None
        pay = _go_to_payment(driver, student_id=SYNTHETIC_STUDENT_PRIMARY["id"], qty=1)
        pay.select_take_out()
        pay.select_cash()
        pay.click_pay_now()

        conf = ConfirmationPage(driver).wait_loaded()
        conf.open_receipt()
        assert conf.get_receipt_dining_type() == "TAKE OUT"
        assert conf.get_receipt_payment_method() == "CASH"
        receipt_order_id = conf.get_receipt_order_id()

        orders = get_orders(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert len(orders) == 1
        order = orders[0]
        assert order["dining_option"] == "take-out" and order["payment_method"] == "cash"
        assert abs(float(order["total"]) - 126.0) < 0.01 and order["points_earned"] == 1
        assert f"#{order['id']}" == receipt_order_id.replace("ORDER ", "")

        after = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert after is not None
        assert after["points"] == before["points"] + 1
        assert after["orders_count"] == before["orders_count"] + 1
        assert abs(float(after["balance"]) - float(before["balance"])) < 0.01
        return f'Completed Cash + Take Out order ({receipt_order_id}, ₱126.00); DB updated points ({before["points"]}->{after["points"]}), orders_count ({before["orders_count"]}->{after["orders_count"]}), balance unchanged (₱{after["balance"]:.2f}).'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-024",
        tc_desc="Complete Cash payment with Take Out and verify Confirmation, Receipt, and SQLite persistence",
        location=f"{FRONTEND_URL} (Payment -> Confirmation -> Receipt)",
        preconditions="Synthetic student 9000001 (120 PTS, ₱500.00, 2 orders); Xiao Long Bao (₱120) in tray.",
        test_data="Dining = Take Out, Payment = Cash, Total = ₱126.00 (+1 PT)",
        post_conditions="Order saved in isolated SQLite; student points=121, orders_count=3, balance unchanged.",
        expected="Order completes via Cash/Take Out, receipt displays TAKE OUT & CASH, and SQLite reflects order & points.",
        steps=[
            {"step": "1. Add Xiao Long Bao (₱120) and proceed to Payment.", "expected": "Total is ₱126.00."},
            {"step": "2. Select Take Out and Cash, then click Pay ₱126.00.", "expected": "Confirmation opens, receipt shows TAKE OUT / CASH, and SQLite records order + 1 point."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_025() -> bool:
    def action(driver):
        # Synthetic student 9000002 has ₱20.00 balance; Xiao Long Bao total is ₱126.00
        pay = _go_to_payment(driver, student_id=SYNTHETIC_STUDENT_LOW["id"], qty=1)
        assert pay.has_insufficient_balance_tag(), "Expected insufficient balance warning tag."
        pay.select_student_balance()
        assert not pay.is_pay_now_enabled(), "#btn-pay-now must be disabled when student balance < total."
        assert len(get_orders(SYNTHETIC_STUDENT_LOW["id"])) == 0
        return 'Selected Student Balance for low-balance student 9000002 (₱20.00 < ₱126.00); ".insufficient-tag" displayed and #btn-pay-now remained disabled.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-025",
        tc_desc="Select Student Balance when balance < total and verify insufficient tag & disabled Pay button",
        location=f"{FRONTEND_URL} (Payment)",
        preconditions="Synthetic student 9000002 seeded with ₱20.00 balance; order total is ₱126.00.",
        test_data="Student = 9000002 (₱20.00), Order Total = ₱126.00, Payment = Student Balance",
        post_conditions="No order is created and balance remains ₱20.00.",
        expected='".insufficient-tag" appears on Student Balance card and #btn-pay-now is disabled.',
        steps=[
            {"step": "1. Log in as student 9000002 (₱20.00), add Xiao Long Bao (₱120), proceed to Payment.", "expected": "Insufficient balance tag is visible."},
            {"step": "2. Select Student Balance (#btn-pay-method-balance).", "expected": "#btn-pay-now is disabled and cannot submit payment."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_026() -> bool:
    def action(driver):
        # Student 9000001 has ₱500.00 balance; Xiao Long Bao total = ₱126.00 -> remaining ₱374.00
        before = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert before is not None
        pay = _go_to_payment(driver, student_id=SYNTHETIC_STUDENT_PRIMARY["id"], qty=1)
        pay.select_dine_in()
        pay.select_student_balance()
        assert pay.is_pay_now_enabled(), "Pay button should be enabled when balance >= total."
        pay.click_pay_now()

        conf = ConfirmationPage(driver).wait_loaded()
        card_bal = conf.get_balance_text()
        assert "374.00" in card_bal, f"Expected remaining balance ₱374.00 on card, got {card_bal}"

        after = get_student(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert after is not None
        assert abs(float(after["balance"]) - (float(before["balance"]) - 126.0)) < 0.01
        assert after["points"] == before["points"] + 1
        orders = get_orders(SYNTHETIC_STUDENT_PRIMARY["id"])
        assert len(orders) == 1 and orders[0]["payment_method"] == "balance"
        return f'Paid ₱126.00 using Student Balance; card updated to "{card_bal}", DB balance deducted (₱{before["balance"]:.2f} -> ₱{after["balance"]:.2f}), and +1 point awarded.'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-026",
        tc_desc="Complete Student Balance payment when balance >= total and verify exact balance deduction in SQLite",
        location=f"{FRONTEND_URL} (Payment -> Confirmation)",
        preconditions="Synthetic student 9000001 seeded with ₱500.00 balance and 120 PTS.",
        test_data="Payment = Student Balance, Order Total = ₱126.00",
        post_conditions="Isolated DB balance is ₱374.00, points=121, and balance order row is recorded.",
        expected="Payment succeeds, digital student card shows ₱374.00, and SQLite deducts ₱126.00 + awards 1 point.",
        steps=[
            {"step": "1. Log in as student 9000001 (₱500.00), add Xiao Long Bao (₱120), proceed to Payment.", "expected": "Student Balance shows Available ₱500.00."},
            {"step": "2. Select Student Balance and click Pay ₱126.00.", "expected": "Order completes; balance deducts to ₱374.00 in UI and SQLite."},
        ],
        setup=seed_default_test_data,
        action=action,
    )


def tc_027() -> bool:
    def action(driver):
        pay = _go_to_payment(driver, student_id=SYNTHETIC_STUDENT_PRIMARY["id"], qty=1)
        pay.click_back_to_menu()
        menu = MenuPage(driver).wait_loaded()
        assert SYNTHETIC_STUDENT_PRIMARY["name"].upper() in menu.get_greeting()
        # Verified actual app behavior: MenuScreen holds tray in local state, so remounting resets tray
        assert menu.is_tray_empty(), "Expected local tray state to reset on remounting MenuScreen."
        return 'Clicked "‹ Back to menu" (#btn-checkout-back); returned cleanly to Menu screen with student session active (local tray state reset to empty on remount as implemented).'

    return run_test_case(
        ts_id=TS_ID,
        ts_desc=TS_DESC,
        tc_id="TC-027",
        tc_desc="Click Back to menu from Payment screen and verify navigation back to Menu",
        location=f"{FRONTEND_URL} (Payment -> Menu)",
        preconditions="User navigated to Payment screen with 1 item in tray.",
        test_data="Action = Click #btn-checkout-back",
        post_conditions="User is back on Menu screen with active student session; no order submitted.",
        expected="Clicking Back to menu returns to Menu screen without placing an order.",
        steps=[
            {"step": "1. Add Xiao Long Bao and click Checkout to reach Payment screen.", "expected": "Payment screen loads."},
            {"step": '2. Click "‹ Back to menu" (#btn-checkout-back).', "expected": "App navigates back to Menu screen with student still logged in."},
        ],
        setup=seed_default_test_data,
        action=action,
        comments="Observed behavior: MenuScreen tray is component-local state, so returning from Payment remounts an empty tray.",
    )


TEST_CASES = {
    "TC-023": tc_023,
    "TC-024": tc_024,
    "TC-025": tc_025,
    "TC-026": tc_026,
    "TC-027": tc_027,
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
