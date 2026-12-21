"""Force the test process onto a throwaway SQLite file before app modules load.

Import this module (or call ensure_isolated) before `app.config` / `app.database`.
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEMO_DB = _REPO_ROOT / "data" / "app.db"

TEST_DB_PATH: str | None = None
_APPLIED = False

TEST_ADMIN_EMAIL = "admin@localhost"
TEST_ADMIN_PASSWORD = "test-admin-not-for-demo"


def ensure_isolated() -> str:
    global _APPLIED, TEST_DB_PATH
    if _APPLIED:
        return TEST_DB_PATH or ""
    if "app.config" in sys.modules or "app.database" in sys.modules:
        raise RuntimeError(
            "App modules already imported. Import tests.isolate_db before app.config "
            "so tests cannot open data/app.db."
        )
    fd, path = tempfile.mkstemp(prefix="oi-test-", suffix=".db")
    os.close(fd)
    TEST_DB_PATH = path
    os.environ["DATABASE_URL"] = "sqlite:///" + Path(path).as_posix()
    os.environ["ADMIN_EMAIL"] = TEST_ADMIN_EMAIL
    os.environ["ADMIN_PASSWORD"] = TEST_ADMIN_PASSWORD
    _APPLIED = True
    return path


def demo_user_rows() -> list[tuple] | None:
    """Read the live demo users table without going through SQLAlchemy."""
    if not DEMO_DB.exists():
        return None
    con = sqlite3.connect(str(DEMO_DB), timeout=10)
    try:
        try:
            rows = con.execute("SELECT id, email FROM users ORDER BY id, email").fetchall()
        except sqlite3.OperationalError:
            return []
    finally:
        con.close()
    return rows


ensure_isolated()
