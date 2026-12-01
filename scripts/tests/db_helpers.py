"""Isolated SQLite database helpers with strict production-database safety guards."""
from __future__ import annotations

import json
import sqlite3
import time
import urllib.request
from pathlib import Path
from typing import Any, Optional

from PIL import Image

from config import (
    BACKEND_URL,
    PROD_DB_PATH,
    SYNTHETIC_MENU_ITEMS,
    SYNTHETIC_STUDENT_LOW,
    SYNTHETIC_STUDENT_PRIMARY,
    TEST_DB_PATH,
    TMP_DIR,
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT,
  contact_number TEXT NOT NULL,
  points INTEGER DEFAULT 50,
  balance REAL DEFAULT 0.00,
  lifetime_points INTEGER DEFAULT 50,
  orders_count INTEGER DEFAULT 0,
  member_tier TEXT DEFAULT 'Silver',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS menu (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  chinese_name TEXT,
  category TEXT NOT NULL,
  price REAL NOT NULL,
  description TEXT,
  image TEXT NOT NULL,
  tag TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id TEXT NOT NULL,
  items TEXT NOT NULL,
  dining_option TEXT NOT NULL DEFAULT 'dine-in',
  payment_method TEXT NOT NULL DEFAULT 'cash',
  subtotal REAL NOT NULL,
  service_fee REAL NOT NULL,
  total REAL NOT NULL,
  points_earned INTEGER DEFAULT 0,
  status TEXT DEFAULT 'Confirmed',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS treats (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  subtitle TEXT NOT NULL,
  cost_points INTEGER NOT NULL,
  icon_type TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS redemptions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id TEXT NOT NULL,
  treat_title TEXT NOT NULL,
  points_spent INTEGER NOT NULL,
  redeemed_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS topup_requests (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  student_id TEXT NOT NULL,
  student_name TEXT NOT NULL,
  amount REAL NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  processed_at DATETIME
);
"""


def assert_isolated_db_path(db_path: Path = TEST_DB_PATH) -> Path:
    """Hard safety guard: abort immediately if db_path resolves to production restaurant.db."""
    resolved = Path(db_path).resolve()
    if resolved == PROD_DB_PATH.resolve() or resolved.name.lower() == "restaurant.db":
        raise RuntimeError(
            f"SAFETY ABORT: Refusing to operate on production database path ({resolved}). "
            "Tests must ONLY run against an isolated temporary SQLite database."
        )
    return resolved


def _connect(db_path: Path = TEST_DB_PATH) -> sqlite3.Connection:
    resolved = assert_isolated_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_isolated_db(db_path: Path = TEST_DB_PATH) -> Path:
    """Create and initialize the isolated SQLite test database with TeamPura's exact schema."""
    resolved = assert_isolated_db_path(db_path)
    conn = _connect(resolved)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
    return resolved


def clear_isolated_db(db_path: Path = TEST_DB_PATH) -> None:
    """Remove all rows from the isolated test database (NEVER touches restaurant.db)."""
    resolved = assert_isolated_db_path(db_path)
    if not resolved.exists():
        init_isolated_db(resolved)
        return
    conn = _connect(resolved)
    try:
        cur = conn.cursor()
        for table in ("orders", "redemptions", "topup_requests", "treats", "menu", "students"):
            cur.execute(f"DELETE FROM {table}")
        cur.execute("DELETE FROM sqlite_sequence")
        conn.commit()
    finally:
        conn.close()


def seed_student(student: dict[str, Any], db_path: Path = TEST_DB_PATH) -> None:
    conn = _connect(db_path)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO students
              (id, name, email, contact_number, points, balance, lifetime_points, orders_count, member_tier)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(student["id"]),
                student["name"],
                student.get("email", ""),
                student["contact_number"],
                int(student.get("points", 50)),
                float(student.get("balance", 0.0)),
                int(student.get("lifetime_points", student.get("points", 50))),
                int(student.get("orders_count", 0)),
                student.get("member_tier", "Silver"),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def seed_menu_item(item: dict[str, Any], db_path: Path = TEST_DB_PATH) -> int:
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO menu (name, chinese_name, category, price, description, image, tag)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["name"],
                item.get("chinese_name", ""),
                item["category"],
                float(item["price"]),
                item.get("description", ""),
                item.get("image", "/assets/food/dumplings.webp"),
                item.get("tag", ""),
            ),
        )
        conn.commit()
        assert cur.lastrowid is not None
        return cur.lastrowid
    finally:
        conn.close()


def seed_topup_request(
    student_id: str,
    student_name: str,
    amount: float,
    status: str = "pending",
    db_path: Path = TEST_DB_PATH,
) -> int:
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO topup_requests (student_id, student_name, amount, status)
            VALUES (?, ?, ?, ?)
            """,
            (student_id, student_name, float(amount), status),
        )
        conn.commit()
        assert cur.lastrowid is not None
        return cur.lastrowid
    finally:
        conn.close()


def seed_default_test_data(
    *,
    include_students: bool = True,
    include_menu: bool = True,
    db_path: Path = TEST_DB_PATH,
) -> dict[str, Any]:
    """Reset the isolated test DB and seed deterministic synthetic students & menu items."""
    init_isolated_db(db_path)
    clear_isolated_db(db_path)
    seeded_menu_ids: list[int] = []
    if include_students:
        seed_student(SYNTHETIC_STUDENT_PRIMARY, db_path)
        seed_student(SYNTHETIC_STUDENT_LOW, db_path)
    if include_menu:
        for item in SYNTHETIC_MENU_ITEMS:
            seeded_menu_ids.append(seed_menu_item(item, db_path))
    return {"menu_ids": seeded_menu_ids}


def get_student(student_id: str, db_path: Path = TEST_DB_PATH) -> Optional[dict[str, Any]]:
    conn = _connect(db_path)
    try:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_menu_items(db_path: Path = TEST_DB_PATH) -> list[dict[str, Any]]:
    conn = _connect(db_path)
    try:
        rows = conn.execute("SELECT * FROM menu ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_orders(student_id: Optional[str] = None, db_path: Path = TEST_DB_PATH) -> list[dict[str, Any]]:
    conn = _connect(db_path)
    try:
        if student_id:
            rows = conn.execute(
                "SELECT * FROM orders WHERE student_id = ? ORDER BY id DESC", (student_id,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_topup_requests(
    student_id: Optional[str] = None, db_path: Path = TEST_DB_PATH
) -> list[dict[str, Any]]:
    conn = _connect(db_path)
    try:
        if student_id:
            rows = conn.execute(
                "SELECT * FROM topup_requests WHERE student_id = ? ORDER BY id DESC",
                (student_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM topup_requests ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_redemptions(
    student_id: Optional[str] = None, db_path: Path = TEST_DB_PATH
) -> list[dict[str, Any]]:
    conn = _connect(db_path)
    try:
        if student_id:
            rows = conn.execute(
                "SELECT * FROM redemptions WHERE student_id = ? ORDER BY id DESC",
                (student_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM redemptions ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def verify_backend_isolated(
    backend_url: str = BACKEND_URL,
    expected_db_path: Path = TEST_DB_PATH,
) -> Path:
    """Verify the running Express backend is connected strictly to the isolated test DB."""
    expected = assert_isolated_db_path(expected_db_path)
    health_url = f"{backend_url.rstrip('/')}/api/health"
    try:
        with urllib.request.urlopen(health_url, timeout=4) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(
            f"SAFETY ABORT: Unable to verify backend database isolation at {health_url}: {exc}"
        ) from exc

    active_db_raw = payload.get("dbPath")
    if not active_db_raw:
        raise RuntimeError(
            f"SAFETY ABORT: Backend at {health_url} did not report dbPath. "
            "Refusing to run automated tests."
        )

    active_db = Path(active_db_raw).resolve()
    if active_db == PROD_DB_PATH.resolve() or active_db.name.lower() == "restaurant.db":
        raise RuntimeError(
            f"SAFETY ABORT: Backend at {backend_url} is connected to PRODUCTION database "
            f"({active_db}). Stop the production server before running Selenium tests."
        )

    if active_db != expected:
        raise RuntimeError(
            f"SAFETY ABORT: Backend dbPath ({active_db}) does not match expected isolated "
            f"test DB ({expected})."
        )
    return active_db


def create_temp_sample_image(filename: str = "synthetic_dish.png") -> Path:
    """Create a tiny synthetic PNG image inside scripts/tests/.tmp/ for upload tests."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    img_path = TMP_DIR / filename
    img = Image.new("RGB", (64, 64), color=(180, 40, 40))
    img.save(img_path, format="PNG")
    return img_path


def cleanup_temp_files(db_path: Path = TEST_DB_PATH) -> None:
    """Delete temporary isolated DB files (-db, -wal, -shm) and temp uploads after backend stops."""
    resolved = assert_isolated_db_path(db_path)
    candidates = [
        resolved,
        Path(f"{resolved}-wal"),
        Path(f"{resolved}-shm"),
        TMP_DIR / "synthetic_dish.png",
    ]
    for p in candidates:
        for _ in range(5):
            if not p.exists():
                break
            try:
                p.unlink()
                break
            except PermissionError:
                time.sleep(0.25)
    try:
        if TMP_DIR.exists() and not any(TMP_DIR.iterdir()):
            TMP_DIR.rmdir()
    except OSError:
        pass


def read_prod_db_fingerprint() -> dict[str, Any]:
    """Read-only snapshot of production restaurant.db row counts to prove zero modification."""
    if not PROD_DB_PATH.exists():
        return {"exists": False}
    uri = f"file:{PROD_DB_PATH.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        cur = conn.cursor()
        counts = {}
        for tbl in ("students", "menu", "orders", "topup_requests", "redemptions", "treats"):
            counts[tbl] = cur.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        students = [
            dict(zip(("id", "points", "balance", "orders_count"), row))
            for row in cur.execute(
                "SELECT id, points, balance, orders_count FROM students ORDER BY id"
            ).fetchall()
        ]
        return {"exists": True, "counts": counts, "students": students}
    finally:
        conn.close()
