"""Minimal test runner so we can execute tests without pytest if pip is blocked."""

from __future__ import annotations

import importlib
import traceback
from pathlib import Path

from tests.isolate_db import DEMO_DB, TEST_DB_PATH, demo_user_rows, ensure_isolated

ensure_isolated()

MODULES = [
    "tests.test_calculator",
    "tests.test_engine_ingest",
    "tests.test_engine_validation",
    "tests.test_persistence",
    "tests.test_api",
    "tests.test_deploy_config",
]


def main() -> int:
    before_users = demo_user_rows()
    failed = 0
    ran = 0
    for modname in MODULES:
        mod = importlib.import_module(modname)
        for name in sorted(dir(mod)):
            if not name.startswith("test_"):
                continue
            fn = getattr(mod, name)
            if not callable(fn):
                continue
            ran += 1
            try:
                fn()
                print(f"PASS {modname}.{name}")
            except Exception:
                failed += 1
                print(f"FAIL {modname}.{name}")
                traceback.print_exc()
    after_users = demo_user_rows()
    isolation_ok = True
    if TEST_DB_PATH and Path(TEST_DB_PATH).resolve() == DEMO_DB.resolve():
        isolation_ok = False
        print("FAIL tests targeted data/app.db")
    elif before_users is not None and after_users != before_users:
        isolation_ok = False
        print("FAIL demo database users changed during tests")
        print(f"  before={before_users}")
        print(f"  after={after_users}")
    else:
        n = 0 if before_users is None else len(before_users)
        print(f"Demo DB users unchanged ({n} accounts); tests used {TEST_DB_PATH}")
    print(f"{ran - failed}/{ran} passed")
    return 1 if failed or not isolation_ok else 0


if __name__ == "__main__":
    raise SystemExit(main())
