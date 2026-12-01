"""Automated Excel Test Execution Report Generator & Updater for WalaBalo - Siomai Ni Bai.

Matches the instructor's official two-sheet template:
  1. `Test Execution Result` — Summary of all Test Scenarios & Test Cases (auto-adds new TCs or updates existing rows)
  2. `TC-Template`           — Clean reusable Test Case template
  3. `TC-001`, `TC-002`, ... — Auto-generated individual Test Case detail sheets with step-by-step details
                               and embedded PNG screenshots as Attached Evidence of Actual Result.

CLI usage example:
    python scripts/report/update_report.py --ts TS-001 --ts-desc "Welcome & Dining Option" ^
        --tc TC-001 --tc-desc "Start order from welcome screen" --status Pass ^
        --actual "Navigated to Dining Option screen." --location "http://localhost:5173/ (Welcome -> Dining)"
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import Iterable, Optional

from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

REPORT_DIR = Path(__file__).resolve().parent
REPORT_PATH = REPORT_DIR / "test-execution-report.xlsx"
EVIDENCE_DIR = REPORT_DIR / "evidence"

SUMMARY_SHEET = "Test Execution Result"
TEMPLATE_SHEET = "TC-Template"
SUMMARY_HEADER_ROW = 5
TC_HEADER_ROW = 9

DEFAULT_PROJECT_NAME = "MING24"
DEFAULT_MODULE_NAME = "http://localhost:5173/"
DEFAULT_CREATED_BY = "Teampura"

# Palette matching the instructor's PDF / Excel template
FILL_META_LABEL = PatternFill("solid", fgColor="F4B084")  # Peach label cells
FILL_META_VALUE = PatternFill("solid", fgColor="FFFFFF")
FILL_SUMMARY_HEADER = PatternFill("solid", fgColor="A9D08E")  # Soft green header
FILL_ROW_TINT = PatternFill("solid", fgColor="E2EFDA")        # Light green alternating row
FILL_ROW_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_TC_HEADER = PatternFill("solid", fgColor="D9E1F2")       # Clean header for TC-Template
FILL_PASS = PatternFill("solid", fgColor="C6EFCE")
FILL_FAIL = PatternFill("solid", fgColor="FFC7CE")
FILL_BLOCKED = PatternFill("solid", fgColor="FFEB9C")

FONT_META_LABEL = Font(name="Calibri", size=11, bold=True, color="000000")
FONT_META_VALUE = Font(name="Calibri", size=11, bold=False, color="000000")
FONT_HEADER = Font(name="Calibri", size=11, bold=True, color="000000")
FONT_CELL = Font(name="Calibri", size=10, bold=False, color="000000")
FONT_PASS = Font(name="Calibri", size=10, bold=True, color="006100")
FONT_FAIL = Font(name="Calibri", size=10, bold=True, color="9C0006")
FONT_BLOCKED = Font(name="Calibri", size=10, bold=True, color="9C6500")

THIN_SIDE = Side(border_style="thin", color="000000")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

ALIGN_LEFT_WRAP = Alignment(horizontal="left", vertical="top", wrap_text=True)
ALIGN_CENTER_WRAP = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_META = Alignment(horizontal="left", vertical="center", wrap_text=True)

SUMMARY_HEADERS = [
    "Test Scenario ID",
    "Test Scenario Description",
    "Test Case ID",
    "Test Case Description",
    "Actual Result",
    "Status (pass/fail/blocked)",
    "Executed by",
    "Location",
    "Executed Date",
    "Comments ( if any )",
]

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

TC_HEADERS = [
    "Test Steps",
    "Pre-conditions",
    "Test Data",
    "Post Conditions",
    "Expected Result",
    "Actual Result",
]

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


def _build_summary_sheet(
    ws,
    project_name: str = DEFAULT_PROJECT_NAME,
    module_name: str = DEFAULT_MODULE_NAME,
    created_by: str = DEFAULT_CREATED_BY,
) -> None:
    ws.title = SUMMARY_SHEET
    ws.views.sheetView[0].showGridLines = True

    meta_rows = [
        (1, "Project Name:", project_name),
        (2, "Module Name:", module_name),
        (3, "Created By:", created_by),
    ]
    for row_idx, label, value in meta_rows:
        ws.merge_cells(start_row=row_idx, start_column=2, end_row=row_idx, end_column=4)
        lbl = ws.cell(row_idx, 1, label)
        lbl.font = FONT_META_LABEL
        lbl.fill = FILL_META_LABEL
        lbl.alignment = ALIGN_META
        lbl.border = CELL_BORDER

        val = ws.cell(row_idx, 2, value)
        val.font = FONT_META_VALUE
        val.alignment = ALIGN_META
        _style_box_range(ws, row_idx, row_idx, 2, 4, FILL_META_VALUE)
        ws.row_dimensions[row_idx].height = 20

    ws.row_dimensions[4].height = 10

    ws.row_dimensions[SUMMARY_HEADER_ROW].height = 28
    for col_idx, title in enumerate(SUMMARY_HEADERS, start=1):
        cell = ws.cell(SUMMARY_HEADER_ROW, col_idx, title)
        cell.font = FONT_HEADER
        cell.fill = FILL_SUMMARY_HEADER
        cell.alignment = ALIGN_CENTER_WRAP
        cell.border = CELL_BORDER

    for col_idx, width in SUMMARY_COL_WIDTHS.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.freeze_panes = f"A{SUMMARY_HEADER_ROW + 1}"


def _build_tc_template_sheet(
    ws,
    project_name: str = DEFAULT_PROJECT_NAME,
    module_name: str = DEFAULT_MODULE_NAME,
) -> None:
    ws.title = TEMPLATE_SHEET
    ws.views.sheetView[0].showGridLines = True

    meta_rows = [
        (1, "Project Name:", project_name),
        (2, "Module Name:", module_name),
        (3, "Test Case Id:", ""),
        (4, "Test Case Description:", ""),
        (5, "Test Result:", ""),
    ]
    for row_idx, label, value in meta_rows:
        ws.merge_cells(start_row=row_idx, start_column=2, end_row=row_idx, end_column=6)
        lbl = ws.cell(row_idx, 1, label)
        lbl.font = FONT_META_LABEL
        lbl.fill = FILL_META_LABEL
        lbl.alignment = ALIGN_META
        lbl.border = CELL_BORDER

        val = ws.cell(row_idx, 2, value)
        val.font = FONT_META_VALUE
        val.alignment = ALIGN_META
        _style_box_range(ws, row_idx, row_idx, 2, 6, FILL_META_VALUE)
        ws.row_dimensions[row_idx].height = 20

    ws.row_dimensions[6].height = 8
    ws.row_dimensions[7].height = 8
    ws.row_dimensions[8].height = 8

    ws.row_dimensions[TC_HEADER_ROW].height = 26
    for col_idx, title in enumerate(TC_HEADERS, start=1):
        cell = ws.cell(TC_HEADER_ROW, col_idx, title)
        cell.font = FONT_HEADER
        cell.fill = FILL_TC_HEADER
        cell.alignment = ALIGN_CENTER_WRAP
        cell.border = CELL_BORDER

    # Evidence heading to the right of column F (columns H:J)
    ws.merge_cells(start_row=TC_HEADER_ROW, start_column=8, end_row=TC_HEADER_ROW, end_column=10)
    ev = ws.cell(TC_HEADER_ROW, 8, "Attached Evidence of Actual Result")
    ev.font = FONT_HEADER
    ev.alignment = ALIGN_CENTER_WRAP

    # Pre-formatted blank rows on TC-Template so it looks clean when opened
    for r in range(TC_HEADER_ROW + 1, TC_HEADER_ROW + 16):
        ws.row_dimensions[r].height = 20
        _style_box_range(ws, r, r, 1, 6, FILL_ROW_WHITE)

    for col_idx, width in TC_COL_WIDTHS.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def init_report(
    path: Path = REPORT_PATH,
    project_name: str = DEFAULT_PROJECT_NAME,
    module_name: str = DEFAULT_MODULE_NAME,
    created_by: str = DEFAULT_CREATED_BY,
    overwrite: bool = False,
) -> Path:
    """Create a fresh workbook matching the instructor's two-sheet template."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        return path

    wb = Workbook()
    ws_summary = wb.active
    _build_summary_sheet(ws_summary, project_name, module_name, created_by)

    ws_template = wb.create_sheet(title=TEMPLATE_SHEET)
    _build_tc_template_sheet(ws_template, project_name, module_name)

    try:
        wb.save(path)
    except PermissionError:
        raise SystemExit(f"Cannot save {path}: close it in Excel and run again.")
    return path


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
                est_lines = sum(max(1, (len(line) // max(width - 3, 10)) + 1) for line in text.splitlines())
                max_lines = max(max_lines, est_lines)
        ws.row_dimensions[r].height = max(24, min(140, max_lines * 15 + 6))

    # Keep tidy blank bordered rows below if fewer than 12 rows
    for r in range(TC_HEADER_ROW + 1 + len(step_rows), TC_HEADER_ROW + 13):
        ws.row_dimensions[r].height = 20
        _style_box_range(ws, r, r, 1, 6, FILL_ROW_WHITE)

    # Embed screenshot evidence if available
    if screenshot_path and Path(screenshot_path).exists():
        img_path = Path(screenshot_path)
        with PILImage.open(img_path) as pil_img:
            orig_w, orig_h = pil_img.size
        # Scale proportionally to fit nicely (~360px wide) under columns H:J
        target_w = 340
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
    """Update an existing (TS, TC) row or auto-append a new one, and generate its TC detail sheet."""
    path = init_report(Path(path))
    wb = load_workbook(path)
    ws = wb[SUMMARY_SHEET]

    cols = {str(c.value).strip(): c.column for c in ws[SUMMARY_HEADER_ROW] if c.value}
    col = lambda prefix: next(i for name, i in cols.items() if name.startswith(prefix))

    target_row = None
    for row in range(SUMMARY_HEADER_ROW + 1, ws.max_row + 1):
        ts_val = ws.cell(row, col("Test Scenario ID")).value
        tc_val = ws.cell(row, col("Test Case ID")).value
        if ts_val == ts and tc_val == tc:
            target_row = row
            break

    if target_row is None:
        # Find first truly empty row after header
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

    ts_cell = ws.cell(target_row, col("Test Scenario ID"), ts)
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
    actual_cell = ws.cell(target_row, col("Actual Result"), actual)
    status_cell = ws.cell(target_row, col("Status"), status)
    exec_cell = ws.cell(target_row, col("Executed by"), executed_by)
    loc_cell = ws.cell(target_row, col("Location"), location)
    date_cell = ws.cell(
        target_row,
        col("Executed Date"),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )
    comments_cell = ws.cell(target_row, col("Comments"), comments)

    for c_idx in range(1, len(SUMMARY_HEADERS) + 1):
        cell = ws.cell(target_row, c_idx)
        cell.font = FONT_CELL
        cell.fill = row_fill
        cell.border = CELL_BORDER
        cell.alignment = ALIGN_CENTER_WRAP if c_idx in (1, 3, 6, 7, 9) else ALIGN_LEFT_WRAP

    # Highlight status cell with semantic color
    s_fill, s_font = _status_style(status)
    status_cell.fill = s_fill
    status_cell.font = s_font

    # Estimate row height cleanly for wrapped text
    max_lines = 1
    for c_idx in (2, 4, 5, 8, 10):
        val = ws.cell(target_row, c_idx).value
        if val:
            w = SUMMARY_COL_WIDTHS.get(c_idx, 24)
            lines = sum(max(1, (len(line) // max(w - 3, 10)) + 1) for line in str(val).splitlines())
            max_lines = max(max_lines, lines)
    ws.row_dimensions[target_row].height = max(24, min(110, max_lines * 15 + 6))

    # Generate or refresh the individual TC-xxx sheet from TC-Template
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
        # Hyperlink TC ID cell in summary directly to its detail tab!
        tc_cell.hyperlink = f"#'{detail_sheet}'!A1"
        tc_cell.font = Font(name="Calibri", size=10, bold=True, color="0563C1", underline="single")

    try:
        wb.save(path)
    except PermissionError:
        raise SystemExit(f"Cannot save {path}: close it in Excel and run again.")
    return target_row


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Create or update test-execution-report.xlsx")
    p.add_argument("--reset", action="store_true", help="Recreate a clean report workbook from template")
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
        print(f"Initialized clean report at {out}")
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
