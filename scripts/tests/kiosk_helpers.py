"""Shared Selenium WebDriver setup, dual-server lifecycle manager, explicit waits, and report runner."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = TESTS_DIR.parent
REPORT_DIR = SCRIPTS_DIR / "report"

for p in (str(TESTS_DIR), str(REPORT_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import (  # noqa: E402
    BACKEND_URL,
    DEFAULT_TIMEOUT,
    EVIDENCE_DIR,
    FRONTEND_URL,
    PROD_DB_PATH,
    ROOT_DIR,
    TEST_DB_PATH,
    VIEWPORT_HEIGHT,
    VIEWPORT_WIDTH,
)
from db_helpers import (  # noqa: E402
    assert_isolated_db_path,
    cleanup_temp_files,
    clear_isolated_db,
    init_isolated_db,
    verify_backend_isolated,
)
from update_report import update_report  # noqa: E402


def is_http_ready(url: str, timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def _probe_backend_health(backend_url: str = BACKEND_URL) -> Optional[dict]:
    health_url = f"{backend_url.rstrip('/')}/api/health"
    try:
        with urllib.request.urlopen(health_url, timeout=2.0) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return None


def _terminate_proc(proc: Optional[subprocess.Popen], label: str) -> None:
    if proc is None:
        return
    if proc.poll() is not None:
        return
    print(f"[SERVER] Stopping {label} (PID {proc.pid})...")
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


class DualServerManager:
    """Safely manages both TeamPura processes (Express :5000 with DB_PATH + Vite :5173).

    - Starts only services that are not already running.
    - Refuses to proceed if port 5000 is running against production `restaurant.db`.
    - Terminates ONLY child processes it spawned; never kills unrelated Node processes.
    - Cleans up temporary isolated SQLite files after stopping the test backend.
    """

    def __init__(
        self,
        *,
        frontend_url: str = FRONTEND_URL,
        backend_url: str = BACKEND_URL,
        test_db_path: Path = TEST_DB_PATH,
    ) -> None:
        self.frontend_url = frontend_url
        self.backend_url = backend_url
        self.test_db_path = assert_isolated_db_path(test_db_path)
        self.backend_proc: Optional[subprocess.Popen] = None
        self.frontend_proc: Optional[subprocess.Popen] = None

    def start(self) -> None:
        init_isolated_db(self.test_db_path)
        self._ensure_backend()
        self._ensure_frontend()
        # Final hard isolation verification gate
        active = verify_backend_isolated(self.backend_url, self.test_db_path)
        print(f"[DB-ISO] Verified isolated backend DB: {active}")

    def _ensure_backend(self) -> None:
        health = _probe_backend_health(self.backend_url)
        if health is not None:
            active_db = Path(health.get("dbPath", "")).resolve()
            if active_db == self.test_db_path:
                print(f"[SERVER] Reusing isolated backend at {self.backend_url} (DB: {active_db})")
                return
            raise RuntimeError(
                f"SAFETY ABORT: Port 5000 is already running with DB '{active_db}' "
                f"(expected isolated DB '{self.test_db_path}'). "
                "Stop the running server before starting Selenium tests."
            )

        # Also guard against an older backend on port 5000 lacking /api/health
        if is_http_ready(f"{self.backend_url.rstrip('/')}/api/menu"):
            raise RuntimeError(
                f"SAFETY ABORT: An unrecognized backend is already listening on {self.backend_url} "
                f"without /api/health verification (may be connected to {PROD_DB_PATH}). "
                "Stop it before running automated tests."
            )

        node_cmd = shutil.which("node") or shutil.which("node.exe")
        if not node_cmd:
            raise RuntimeError("Could not locate 'node' on PATH to start server.js.")

        env = os.environ.copy()
        env["DB_PATH"] = str(self.test_db_path)

        print(f"[SERVER] Starting isolated Express backend (node server.js, DB_PATH={self.test_db_path})...")
        self.backend_proc = subprocess.Popen(
            [node_cmd, "server.js"],
            cwd=str(ROOT_DIR),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.time() + 20
        while time.time() < deadline:
            if _probe_backend_health(self.backend_url) is not None:
                print(f"[SERVER] Backend is live at {self.backend_url}")
                return
            if self.backend_proc.poll() is not None:
                raise RuntimeError("Express backend (node server.js) exited unexpectedly.")
            time.sleep(0.3)

        self.stop()
        raise TimeoutError(f"Timed out waiting for Express backend at {self.backend_url}.")

    def _ensure_frontend(self) -> None:
        if is_http_ready(self.frontend_url):
            print(f"[SERVER] Reusing running Vite frontend at {self.frontend_url}")
            return

        # Windows PowerShell blocks npm.ps1; explicitly resolve npm.cmd
        npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
        if not npm_cmd:
            self.stop()
            raise RuntimeError("Could not locate 'npm.cmd' on PATH to start Vite frontend.")

        print("[SERVER] Starting Vite frontend (npm.cmd run dev -- --port 5173 --strictPort)...")
        self.frontend_proc = subprocess.Popen(
            [npm_cmd, "run", "dev", "--", "--port", "5173", "--strictPort"],
            cwd=str(ROOT_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.time() + 30
        while time.time() < deadline:
            if is_http_ready(self.frontend_url):
                print(f"[SERVER] Frontend is live at {self.frontend_url}")
                return
            if self.frontend_proc.poll() is not None:
                self.stop()
                raise RuntimeError("Vite frontend dev server exited unexpectedly.")
            time.sleep(0.4)

        self.stop()
        raise TimeoutError(f"Timed out waiting for Vite frontend at {self.frontend_url}.")

    def stop(self) -> None:
        started_backend = self.backend_proc is not None
        _terminate_proc(self.frontend_proc, "Vite frontend")
        _terminate_proc(self.backend_proc, "Express backend")
        self.frontend_proc = None
        self.backend_proc = None
        if started_backend:
            time.sleep(0.4)
            cleanup_temp_files(self.test_db_path)

    def __enter__(self) -> "DualServerManager":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()


def create_driver() -> webdriver.Chrome:
    """Initialize Google Chrome via Selenium 4 Selenium Manager sized for TeamPura desktop kiosk."""
    headless = os.environ.get("SELENIUM_HEADLESS", "0") == "1"
    options = ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument(f"--window-size={VIEWPORT_WIDTH},{VIEWPORT_HEIGHT}")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--force-device-scale-factor=1")
    driver = webdriver.Chrome(options=options)
    driver.set_window_size(VIEWPORT_WIDTH, VIEWPORT_HEIGHT)
    return driver


def wait_visible(driver, by: str, value: str, timeout: int = DEFAULT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(EC.visibility_of_element_located((by, value)))


def wait_present(driver, by: str, value: str, timeout: int = DEFAULT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(EC.presence_of_element_located((by, value)))


def wait_clickable(driver, by: str, value: str, timeout: int = DEFAULT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(EC.element_to_be_clickable((by, value)))


def wait_invisible(driver, by: str, value: str, timeout: int = DEFAULT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(EC.invisibility_of_element_located((by, value)))


def wait_text_in(driver, by: str, value: str, text: str, timeout: int = DEFAULT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(
        EC.text_to_be_present_in_element((by, value), text)
    )


def click_el(driver, by: str, value: str, timeout: int = DEFAULT_TIMEOUT):
    el = wait_clickable(driver, by, value, timeout)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", el)
    el.click()
    return el


def type_text(driver, by: str, value: str, text: str, clear: bool = True, timeout: int = DEFAULT_TIMEOUT):
    el = wait_visible(driver, by, value, timeout)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", el)
    if clear:
        el.clear()
    el.send_keys(text)
    return el


def capture_evidence(driver, tc_id: str) -> Path:
    """Capture a crisp full-viewport PNG screenshot for the Excel test report."""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    out = EVIDENCE_DIR / f"{tc_id}.png"
    driver.save_screenshot(str(out))
    return out


def run_test_case(
    *,
    ts_id: str,
    ts_desc: str,
    tc_id: str,
    tc_desc: str,
    location: str,
    preconditions: str,
    test_data: str,
    post_conditions: str,
    expected: str,
    steps: Iterable[dict],
    action: Callable,
    setup: Optional[Callable[[], Any]] = None,
    teardown: Optional[Callable[[], Any]] = None,
    comments: str = "",
) -> bool:
    """Execute one completely independent Selenium test case against the isolated DB and update Excel."""
    status = "Blocked"
    actual = ""
    screenshot: Optional[Path] = None
    driver: Optional[webdriver.Chrome] = None

    try:
        # 1. Hard safety check: confirm backend is connected strictly to the isolated test DB
        verify_backend_isolated(BACKEND_URL, TEST_DB_PATH)

        # 2. Initialize clean synthetic state for this single test case
        if setup is not None:
            setup()

        # 3. Open Google Chrome and execute test workflow
        driver = create_driver()
        try:
            actual = action(driver)
            status = "Pass"
            screenshot = capture_evidence(driver, tc_id)
        except Exception as exc:
            status = "Fail"
            actual = f"Assertion/Error: {exc}"
            try:
                screenshot = capture_evidence(driver, tc_id)
            except Exception:
                screenshot = None
    except Exception as setup_exc:
        status = "Blocked"
        actual = f"Environment/Isolation Blocked: {setup_exc}"
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass
        # 4. Clean up synthetic test data after execution (screenshots & Excel preserved)
        try:
            if teardown is not None:
                teardown()
            else:
                clear_isolated_db(TEST_DB_PATH)
        except Exception:
            pass

    enriched_steps = [dict(s) for s in steps]
    if enriched_steps:
        enriched_steps[-1]["actual"] = actual

    update_report(
        ts=ts_id,
        tc=tc_id,
        actual=actual,
        status=status,
        location=location,
        executed_by="Automation (Selenium - Chrome)",
        ts_desc=ts_desc,
        tc_desc=tc_desc,
        comments=comments,
        module_name=ts_desc,
        steps=enriched_steps,
        preconditions=preconditions,
        test_data=test_data,
        post_conditions=post_conditions,
        expected=expected,
        screenshot_path=screenshot,
        create_detail_sheet=True,
    )
    print(f"[{status.upper()}] {ts_id} / {tc_id} - {tc_desc}\n       -> {actual}")
    return status == "Pass"
