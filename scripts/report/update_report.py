"""Automated Excel Test Execution Report Generator & Updater for TeamPura_CS74 – MING 24 Kiosk.

Uses the supplied `test-resources-backup/test-execution-report.xlsx` as the source template
(never modifying the reference file) to generate and incrementally update:
  1. `Test Execution Result` — Summary of executed Test Scenarios & Test Cases with hyperlinks
  2. `TC-Template`           — Clean reusable Test Case template preserved from the supplied workbook
  3. `TC-001`..`TC-036`      — Individual Test Case detail sheets with step-by-step details
                               and embedded PNG screenshots as Attached Evidence of Actual Result.

CLI usage example:
    python scripts/report/update_report.py --reset
    python scripts/report/update_report.py --ts TS-001 --ts-desc "Home Screen & Navigation" ^
        --tc TC-001 --tc-desc "Launch kiosk home screen and navigate to Keypad login." --status Pass ^
        --actual "Home screen loaded and navigated to Keypad screen." ^
        --location "http://localhost:5173/ (Home -> Keypad)"
"""
from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from PIL import Image as PILImage

REPORT_DIR = Path(__file__).resolve().parent
ROOT_DIR = REPORT_DIR.parents[1]
REFERENCE_DIR = ROOT_DIR / "test-resources-backup"
REFERENCE_TEMPLATE_PATH = REFERENCE_DIR / "test-execution-report.xlsx"
REPORT_PATH = REPORT_DIR / "test-execution-report.xlsx"
EVIDENCE_DIR = REPORT_DIR / "evidence"

SUMMARY_SHEET = "Test Execution Result"
TEMPLATE_SHEET = "TC-Template"
SUMMARY_HEADER_ROW = 5
TC_HEADER_ROW = 9

DEFAULT_PROJECT_NAME = "TeamPura_CS74 – MING 24 Chinese Kitchen Kiosk"
DEFAULT_MODULE_NAME = "http://localhost:5173/"
DEFAULT_CREATED_BY = "TeamPura"

# Palette matching the supplied Excel template
FILL_ROW_TINT = PatternFill("solid", fgColor="E2EFDA")
FILL_ROW_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_PASS = PatternFill("solid", fgColor="C6EFCE")
FILL_FAIL = PatternFill("solid", fgColor="FFC7CE")
FILL_BLOCKED = PatternFill("solid", fgColor="FFEB9C")

FONT_CELL = Font(name="Calibri", size=10, bold=False, color="000000")
FONT_PASS = Font(name="Calibri", size=10, bold=True, color="006100")
FONT_FAIL = Font(name="Calibri", size=10, bold=True, color="9C0006")
FONT_BLOCKED = Font(name="Calibri", size=10, bold=True, color="9C6500")
FONT_LINK = Font(name="Calibri", size=10, bold=True, color="0563C1", underline="single")

THIN_SIDE = Side(border_style="thin", color="000000")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

ALIGN_LEFT_WRAP = Alignment(horizontal="left", vertical="top", wrap_text=True)
ALIGN_CENTER_WRAP = Alignment(horizontal="center", vertical="center", wrap_text=True)

SUMMARY_COL_WIDTHS = {
    1: 18,
    2: 32,
    3: 16,
    4: 38,
    5: 44,
    6: 18,
    7: 16,
    8: 36,
    9: 22,
    10: 26,
}

TC_COL_WIDTHS = {
    1: 36,
    2: 26,
    3: 24,
    4: 26,
    5: 34,
    6: 36,
    7: 4,
    8: 26,
    9: 26,
    10: 26,
}


def _style_box_range(ws, min_row: int, max_row: int, min_col: int, max_col: int, fill=None):
    for r in range(min_row, max_row + 1):
        for c in range(min_col, max_col + 1):
            cell = ws.cell(r, c)
            cell.border = CELL_BORDER
            if fill is not None:
                cell.fill = fill


def _status_style(status: str):
    norm = status.strip().lower()
    if norm == "pass":
        return FILL_PASS, FONT_PASS
    if norm == "fail":
        return FILL_FAIL, FONT_FAIL
    return FILL_BLOCKED, FONT_BLOCKED


def _sanitize_sheet_name(name: str) -> str:
    invalid = set('[]:*?/\\')
    cleaned = "".join("_" if ch in invalid else ch for ch in name.strip())
    return cleaned[:31] or "TC-Case"


def _tc_sort_key(sheet_name: str) -> tuple[int, int, str]:
    if sheet_name == SUMMARY_SHEET:
        return (0, 0, sheet_name)
    if sheet_name == TEMPLATE_SHEET:
        return (1, 0, sheet_name)
    m = re.match(r"^TC-(\d+)$", sheet_name, re.IGNORECASE)
    if m:
        return (2, int(m.group(1)), sheet_name)
    return (3, 0, sheet_name)


def init_report(
    path: Path = REPORT_PATH,
    project_name: str = DEFAULT_PROJECT_NAME,
    module_name: str = DEFAULT_MODULE_NAME,
    created_by: str = DEFAULT_CREATED_BY,
    overwrite: bool = False,
    template_path: Path = REFERENCE_TEMPLATE_PATH,
) -> Path:
    """Initialize a clean working report workbook directly from the supplied Excel template.

    Never modifies `template_path`. Raises FileNotFoundError if the supplied workbook is missing.
    """
    path = Path(path)
    template_path = Path(template_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if path.exists() and not overwrite:
        return path

    if not template_path.exists():
        raise FileNotFoundError(
            f"Supplied reference Excel template not found at: {template_path}. "
            "Provide test-execution-report.xlsx in test-resources-backup/ before running."
        )

    wb = load_workbook(template_path)
    if SUMMARY_SHEET not in wb.sheetnames or TEMPLATE_SHEET not in wb.sheetnames:
        raise ValueError(
            f"Reference template must contain '{SUMMARY_SHEET}' and '{TEMPLATE_SHEET}'. "
            f"Found: {wb.sheetnames}"
        )

    # Remove all sample TC-* detail sheets from the working copy
    for sheet_name in list(wb.sheetnames):
        if sheet_name not in (SUMMARY_SHEET, TEMPLATE_SHEET):
            del wb[sheet_name]

    # Clean summary sheet rows below header while preserving original formatting, widths, and metadata layout
    ws_summary = wb[SUMMARY_SHEET]
    ws_summary.cell(1, 2, project_name)
    ws_summary.cell(2, 2, module_name)
    ws_summary.cell(3, 2, created_by)
    if ws_summary.max_row > SUMMARY_HEADER_ROW:
        ws_summary.delete_rows(SUMMARY_HEADER_ROW + 1, ws_summary.max_row - SUMMARY_HEADER_ROW)

    # Update metadata on TC-Template while keeping all styles, merges, and borders intact
    ws_template = wb[TEMPLATE_SHEET]
    ws_template.cell(1, 2, project_name)
    ws_template.cell(2, 2, module_name)
    ws_template.cell(3, 2, "")
    ws_template.cell(4, 2, "")
    ws_template.cell(5, 2, "")

    try:
        wb.save(path)
    except PermissionError:
        raise SystemExit(f"Cannot save {path}: close it in Excel and run again.")
    return path


def _write_tc_detail_sheet(
    wb,
    *,
    tc: str,
    tc_desc: str,
    module_name: str,
    status: str,
    steps: Optional[Iterable[dict]],
    actual: str,
    expected: str = "",
    preconditions: str = "",
    test_data: str = "",
    post_conditions: str = "",
    screenshot_path: Optional[Path] = None,
    project_name: str = DEFAULT_PROJECT_NAME,
) -> str:
    sheet_name = _sanitize_sheet_name(tc)
    if sheet_name in wb.sheetnames:
        del wb[sheet_name]

    ws = wb.copy_worksheet(wb[TEMPLATE_SHEET])
    ws.title = sheet_name
    ws.views.sheetView[0].showGridLines = True

    ws.cell(1, 2, project_name)
    ws.cell(2, 2, module_name)
    ws.cell(3, 2, tc)
    ws.cell(4, 2, tc_desc)

    res_cell = ws.cell(5, 2, status)
    s_fill, s_font = _status_style(status)
    res_cell.font = s_font
    _style_box_range(ws, 5, 5, 2, 6, s_fill)

    step_rows = list(steps) if steps else [
        {
            "step": "1. Execute automated test case",
            "preconditions": preconditions,
            "test_data": test_data,
            "post_conditions": post_conditions,
            "expected": expected,
            "actual": actual,
        }
    ]

    # Clear template blank rows and populate actual steps
    max_clear = max(ws.max_row, TC_HEADER_ROW + len(step_rows) + 5)
    for r in range(TC_HEADER_ROW + 1, max_clear + 1):
        for c in range(1, 7):
            ws.cell(r, c).value = None

    for idx, row_data in enumerate(step_rows):
        r = TC_HEADER_ROW + 1 + idx
        fill = FILL_ROW_WHITE if idx % 2 == 0 else FILL_ROW_TINT
        values = [
            row_data.get("step", ""),
            row_data.get("preconditions", preconditions if idx == 0 else ""),
            row_data.get("test_data", test_data if idx == 0 else ""),
            row_data.get("post_conditions", post_conditions if idx == len(step_rows) - 1 else ""),
            row_data.get("expected", expected if idx == len(step_rows) - 1 else ""),
            row_data.get("actual", actual if idx == len(step_rows) - 1 else ""),
        ]
        max_lines = 1
        for c, val in enumerate(values, start=1):
            cell = ws.cell(r, c, val)
            cell.font = FONT_CELL
            cell.fill = fill
            cell.alignment = ALIGN_LEFT_WRAP
            cell.border = CELL_BORDER
            if val:
                text = str(val)
                width = TC_COL_WIDTHS.get(c, 25)
                est_lines = sum(
                    max(1, (len(line) // max(width - 3, 10)) + 1)
                    for line in text.splitlines()
                )
                max_lines = max(max_lines, est_lines)
        ws.row_dimensions[r].height = max(24, min(140, max_lines * 15 + 6))

    # Keep tidy blank bordered rows below if fewer than 12 rows
    for r in range(TC_HEADER_ROW + 1 + len(step_rows), TC_HEADER_ROW + 13):
        ws.row_dimensions[r].height = 20
        _style_box_range(ws, r, r, 1, 6, FILL_ROW_WHITE)

    # Embed screenshot evidence anchored at H10 (columns H:J)
    if screenshot_path and Path(screenshot_path).exists():
        img_path = Path(screenshot_path)
        with PILImage.open(img_path) as pil_img:
            orig_w, orig_h = pil_img.size
        # Scale proportionally for desktop widescreen kiosk captures (1440x900) under H:J
        target_w = 540
        scale = min(1.0, target_w / float(orig_w)) if orig_w > 0 else 1.0
        xl_img = XLImage(str(img_path))
        xl_img.width = int(orig_w * scale)
        xl_img.height = int(orig_h * scale)
        ws.add_image(xl_img, f"H{TC_HEADER_ROW + 1}")

    return sheet_name


def update_report(
    ts: str,
    tc: str,
    actual: str,
    status: str,
    location: str,
    executed_by: str = "Automation (Selenium)",
    path: Path = REPORT_PATH,
    *,
    ts_desc: str = "",
    tc_desc: str = "",
    comments: str = "",
    module_name: str = "",
    steps: Optional[Iterable[dict]] = None,
    preconditions: str = "",
    test_data: str = "",
    post_conditions: str = "",
    expected: str = "",
    screenshot_path: Optional[Path] = None,
    create_detail_sheet: bool = True,
) -> int:
    """Update an existing TC row or append a new one, preserving all other test results."""
    path = init_report(Path(path), overwrite=False)
    wb = load_workbook(path)
    ws = wb[SUMMARY_SHEET]

    cols: dict[str, int] = {
        str(c.value).strip(): c.column
        for c in ws[SUMMARY_HEADER_ROW]
        if c.value and c.column is not None
    }
    col = lambda prefix: next(i for name, i in cols.items() if name.startswith(prefix))

    # Match existing row by TC ID (preventing duplicate rows on single-TC reruns)
    target_row = None
    for row in range(SUMMARY_HEADER_ROW + 1, ws.max_row + 1):
        tc_val = ws.cell(row, col("Test Case ID")).value
        if tc_val and str(tc_val).strip().upper() == tc.strip().upper():
            target_row = row
            break

    if target_row is None:
        target_row = SUMMARY_HEADER_ROW + 1
        while (
            target_row <= ws.max_row
            and (
                ws.cell(target_row, col("Test Scenario ID")).value is not None
                or ws.cell(target_row, col("Test Case ID")).value is not None
            )
        ):
            target_row += 1

    row_fill = FILL_ROW_TINT if (target_row - SUMMARY_HEADER_ROW) % 2 == 1 else FILL_ROW_WHITE

    ws.cell(target_row, col("Test Scenario ID"), ts)
    ts_desc_cell = ws.cell(
        target_row,
        col("Test Scenario Description"),
        ts_desc or ws.cell(target_row, col("Test Scenario Description")).value or "",
    )
    tc_cell = ws.cell(target_row, col("Test Case ID"), tc)
    tc_desc_cell = ws.cell(
        target_row,
        col("Test Case Description"),
        tc_desc or ws.cell(target_row, col("Test Case Description")).value or "",
    )
    ws.cell(target_row, col("Actual Result"), actual)
    status_cell = ws.cell(target_row, col("Status"), status)
    ws.cell(target_row, col("Executed by"), executed_by)
    ws.cell(target_row, col("Location"), location)
    ws.cell(
        target_row,
        col("Executed Date"),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    ws.cell(target_row, col("Comments"), comments)

    num_cols = max(cols.values())
    for c_idx in range(1, num_cols + 1):
        cell = ws.cell(target_row, c_idx)
        cell.font = FONT_CELL
        cell.fill = row_fill
        cell.border = CELL_BORDER
        cell.alignment = ALIGN_CENTER_WRAP if c_idx in (1, 3, 6, 7, 9) else ALIGN_LEFT_WRAP

    # Semantic Pass/Fail/Blocked highlight
    s_fill, s_font = _status_style(status)
    status_cell.fill = s_fill
    status_cell.font = s_font

    # Auto-fit row height for wrapped cells
    max_lines = 1
    for c_idx in (2, 4, 5, 8, 10):
        val = ws.cell(target_row, c_idx).value
        if val:
            w = SUMMARY_COL_WIDTHS.get(c_idx, 24)
            lines = sum(
                max(1, (len(line) // max(w - 3, 10)) + 1)
                for line in str(val).splitlines()
            )
            max_lines = max(max_lines, lines)
    ws.row_dimensions[target_row].height = max(24, min(110, max_lines * 15 + 6))

    # Generate or refresh the individual TC-XXX detail sheet from TC-Template
    if create_detail_sheet and TEMPLATE_SHEET in wb.sheetnames:
        effective_tc_desc = str(tc_desc_cell.value or tc)
        effective_module = module_name or str(ts_desc_cell.value or DEFAULT_MODULE_NAME)
        detail_sheet = _write_tc_detail_sheet(
            wb,
            tc=tc,
            tc_desc=effective_tc_desc,
            module_name=effective_module,
            status=status,
            steps=steps,
            actual=actual,
            expected=expected,
            preconditions=preconditions,
            test_data=test_data,
            post_conditions=post_conditions,
            screenshot_path=screenshot_path,
        )
        tc_cell.hyperlink = f"#'{detail_sheet}'!A1"
        tc_cell.font = FONT_LINK

        # Keep sheets neatly ordered: Test Execution Result, TC-Template, TC-001..TC-036
        sheets = getattr(wb, "_sheets", None)
        if isinstance(sheets, list):
            sheets.sort(key=lambda s: _tc_sort_key(s.title))

    try:
        wb.save(path)
    except PermissionError:
        raise SystemExit(f"Cannot save {path}: close it in Excel and run again.")
    return target_row


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Create or update TeamPura test-execution-report.xlsx")
    p.add_argument("--reset", action="store_true", help="Initialize clean report from reference template")
    p.add_argument("--ts", default="TS-001")
    p.add_argument("--ts-desc", default="")
    p.add_argument("--tc", default="TC-001")
    p.add_argument("--tc-desc", default="")
    p.add_argument("--status", default="Pass", choices=["Pass", "Fail", "Blocked"])
    p.add_argument("--actual", default="")
    p.add_argument("--location", default=DEFAULT_MODULE_NAME)
    p.add_argument("--executed-by", default="Automation (Selenium)")
    p.add_argument("--comments", default="")
    p.add_argument("--module", default="")
    p.add_argument("--screenshot", default="")
    args = p.parse_args()

    if args.reset:
        out = init_report(overwrite=True)
        print(f"Initialized clean TeamPura report from template at {out}")
    else:
        row_num = update_report(
            args.ts,
            args.tc,
            args.actual,
            args.status,
            args.location,
            args.executed_by,
            ts_desc=args.ts_desc,
            tc_desc=args.tc_desc,
            comments=args.comments,
            module_name=args.module,
            screenshot_path=Path(args.screenshot) if args.screenshot else None,
        )
        print(f"Updated row {row_num} for {args.ts}/{args.tc} in {REPORT_PATH}")
