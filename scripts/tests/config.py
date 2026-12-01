"""Central configuration for TeamPura_CS74 (MING 24 Kiosk) Selenium automation."""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = ROOT_DIR / "scripts"
REPORT_DIR = SCRIPTS_DIR / "report"
EVIDENCE_DIR = REPORT_DIR / "evidence"
TMP_DIR = SCRIPTS_DIR / "tests" / ".tmp"

# Production database path (MUST NEVER BE MODIFIED BY TESTS)
PROD_DB_PATH = (ROOT_DIR / "restaurant.db").resolve()

# Isolated temporary SQLite database path used exclusively for Selenium testing
TEST_DB_PATH = Path(
    os.environ.get("TEAMPURA_TEST_DB_PATH", str(TMP_DIR / "teampura_selenium_test.db"))
).resolve()

FRONTEND_URL = os.environ.get("KIOSK_URL", "http://localhost:5173/")
BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:5000")

VIEWPORT_WIDTH = 1440
VIEWPORT_HEIGHT = 900
DEFAULT_TIMEOUT = 12

ADMIN_PIN = "1234"
WRONG_ADMIN_PIN = "0000"

# Dedicated synthetic Student IDs (never overlap with real student records)
SYNTHETIC_STUDENT_PRIMARY = {
    "id": "9000001",
    "name": "Test Student Alpha",
    "email": "test.alpha@gmail.com",
    "contact_number": "09170000001",
    "points": 120,
    "balance": 500.00,
    "lifetime_points": 120,
    "orders_count": 2,
    "member_tier": "Silver",
}

SYNTHETIC_STUDENT_LOW = {
    "id": "9000002",
    "name": "Test Student Beta",
    "email": "test.beta@gmail.com",
    "contact_number": "09170000002",
    "points": 30,
    "balance": 20.00,
    "lifetime_points": 30,
    "orders_count": 0,
    "member_tier": "Silver",
}

SYNTHETIC_STUDENT_REGISTER = {
    "id": "9000003",
    "name": "Test Student Gamma",
    "email": "test.gamma@gmail.com",
    "contact_number": "09170000003",
}

UNREGISTERED_STUDENT_ID = "9999999"

# Synthetic menu items (intentionally omits 'Drinks & Desserts' in default seed so empty category can be verified)
SYNTHETIC_MENU_ITEMS = [
    {
        "name": "Test Pork Xiao Long Bao",
        "chinese_name": "小笼包",
        "category": "Dim Sum & Bao",
        "price": 120.00,
        "description": "Synthetic test soup dumplings",
        "image": "/assets/food/dumplings.webp",
        "tag": "BEST SELLER",
    },
    {
        "name": "Test Yangzhou Fried Rice",
        "chinese_name": "扬州炒饭",
        "category": "Rice & Wok",
        "price": 150.00,
        "description": "Synthetic test wok-tossed rice",
        "image": "/assets/food/fried-rice.webp",
        "tag": "POPULAR",
    },
    {
        "name": "Test Crispy Spring Rolls",
        "chinese_name": "春卷",
        "category": "Quick Bites",
        "price": 80.00,
        "description": "Synthetic test golden spring rolls",
        "image": "/assets/food/spring-rolls.webp",
        "tag": "NEW",
    },
]
