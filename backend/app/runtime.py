from __future__ import annotations

from app.providers.base import OddsProvider
from app.providers.simulated import SimulatedProvider

provider: OddsProvider = SimulatedProvider()
previous_opps: dict[str, dict] = {}
ws_clients: list = []
last_engine_stats: dict = {}
last_ingest_error: str = ""
