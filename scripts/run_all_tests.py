"""Master Selenium Test Runner for TeamPura_CS74 – MING 24 Chinese Kitchen Kiosk.

Features:
  1. Uses the supplied `test-resources-backup/test-execution-report.xlsx` as template (untouched)
  2. Launches & verifies isolated dual-server environment:
       - Express backend (`node server.js` with `DB_PATH` pointing to a temporary SQLite DB)
       - Vite frontend (`npm.cmd run dev -- --port 5173 --strictPort`)
  3. Hard safety verification: aborts if backend is not connected to the isolated test DB
     and verifies production `restaurant.db` remains 100% unmodified before & after runs
  4. Runs all 9 scenarios / 36 independent test cases, a single scenario (`--only TS-003`),
     or a single test case (`--tc TC-008`), in headed or `--headless` Google Chrome
  5. Incrementally updates `scripts/report/test-execution-report.xlsx` without erasing
     existing results during targeted scenario/TC reruns
  6. Cleans up temporary SQLite test DB files after stopping spawned servers while preserving
     screenshots (`scripts/report/evidence/`) and Excel reports

Examples:
    python scripts/run_all_tests.py
    python scripts/run_all_tests.py --headless
    python scripts/run_all_tests.py --only TS-003
    python scripts/run_all_tests.py --tc TC-008
    python scripts/run_all_tests.py --tc TC-008 --headless
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional, Protocol


class SuiteModule(Protocol):
    @property
    def TS_DESC(self) -> str: ...
    @property
    def TEST_CASES(self) -> dict[str, Any]: ...

    def run_all(self, only_tcs: Optional[set[str]] = None) -> list[tuple[str, bool]]: ...

SCRIPTS_DIR = Path(__file__).resolve().parent
REPORT_DIR = SCRIPTS_DIR / "report"
TESTS_DIR = SCRIPTS_DIR / "tests"
SUITES_DIR = TESTS_DIR / "suites"

for p in (str(REPORT_DIR), str(TESTS_DIR), str(SUITES_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from db_helpers import read_prod_db_fingerprint  # noqa: E402
from kiosk_helpers import DualServerManager  # noqa: E402
from update_report import EVIDENCE_DIR, REPORT_PATH, init_report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run TeamPura_CS74 (MING 24 Kiosk) Selenium WebDriver tests in Google Chrome"
    )
    parser.add_argument("--url", default="http://localhost:5173/", help="Frontend kiosk URL")
    parser.add_argument("--headless", action="store_true", help="Run Google Chrome in headless mode")
    parser.add_argument(
        "--only",
        nargs="*",
        help="Run only specific Test Scenarios (e.g. --only TS-003 TS-006)",
    )
    parser.add_argument(
        "--tc",
        nargs="*",
        help="Run only specific Test Cases (e.g. --tc TC-008 or --tc TC-008 TC-024)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Force resetting test-execution-report.xlsx from reference template before running",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Preserve existing rows in test-execution-report.xlsx even during a full suite run",
    )
    args = parser.parse_args()

    os.environ["KIOSK_URL"] = args.url
    os.environ["SELENIUM_HEADLESS"] = "1" if args.headless else "0"

    is_filtered = bool(args.only or args.tc)
    should_reset = args.reset or (not is_filtered and not args.no_reset)

    if should_reset:
        init_report(overwrite=True)
        if EVIDENCE_DIR.exists():
            for png in EVIDENCE_DIR.glob("*.png"):
                png.unlink(missing_ok=True)
        print(f"[REPORT] Initialized fresh report from reference template: {REPORT_PATH}")
    else:
        init_report(overwrite=False)
        print(f"[REPORT] Updating existing workbook in-place: {REPORT_PATH}")

    import ts_001_home_navigation
    import ts_002_keypad_login
    import ts_003_registration
    import ts_004_menu_tray
    import ts_005_topup_requests
    import ts_006_checkout_payment
    import ts_007_confirmation_rewards
    import ts_008_admin_menu
    import ts_009_admin_topups

    scenarios = [
        ("TS-001", ts_001_home_navigation),
        ("TS-002", ts_002_keypad_login),
        ("TS-003", ts_003_registration),
        ("TS-004", ts_004_menu_tray),
        ("TS-005", ts_005_topup_requests),
        ("TS-006", ts_006_checkout_payment),
        ("TS-007", ts_007_confirmation_rewards),
        ("TS-008", ts_008_admin_menu),
        ("TS-009", ts_009_admin_topups),
    ]

    wanted_ts = {s.upper() for s in args.only} if args.only else None
    wanted_tc = {t.upper() for t in args.tc} if args.tc else None

    selected: list[tuple[str, SuiteModule]] = []
    for sid, mod in scenarios:
        if wanted_ts and sid not in wanted_ts:
            continue
        if wanted_tc:
            mod_tcs = set(mod.TEST_CASES.keys())
            if not (mod_tcs & wanted_tc):
                continue
        selected.append((sid, mod))

    if not selected:
        print("[ERROR] No matching scenarios or test cases found for given filters.")
        return 2

    # Read-only snapshot of production restaurant.db before running
    prod_before = read_prod_db_fingerprint()

    all_outcomes: list[tuple[str, bool]] = []
    started = time.time()
    try:
        with DualServerManager(frontend_url=args.url):
            for sid, mod in selected:
                print(f"\n==================== {sid}: {mod.TS_DESC} ====================")
                all_outcomes.extend(mod.run_all(only_tcs=wanted_tc))
    except Exception as exc:
        print(f"\n[ABORTED] {exc}")
        return 1

    # Verify production restaurant.db was NEVER touched
    prod_after = read_prod_db_fingerprint()
    if prod_before != prod_after:
        print("[CRITICAL WARNING] Production restaurant.db fingerprint changed!")
        print("  Before:", prod_before)
        print("  After :", prod_after)
        return 1
    else:
        print(f"\n[DB-SAFE] Verified production restaurant.db untouched: {prod_after.get('counts')}")

    elapsed = time.time() - started
    passed = sum(1 for _, ok in all_outcomes if ok)
    failed = len(all_outcomes) - passed
    print("\n============================================================")
    print(
        f"TEAM PURA SELENIUM RUN COMPLETE in {elapsed:.1f}s: "
        f"{passed}/{len(all_outcomes)} PASSED, {failed} FAILED"
    )
    print(f"Excel Report : {REPORT_PATH}")
    print(f"Screenshots  : {EVIDENCE_DIR}")
    print("============================================================")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
