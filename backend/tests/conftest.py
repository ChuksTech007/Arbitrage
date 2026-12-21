"""pytest loads this first; keep the suite off data/app.db."""

from tests.isolate_db import ensure_isolated

ensure_isolated()
