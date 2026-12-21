from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class CanonicalQuote:
    bookmaker_slug: str
    decimal_odds: float
    captured_at: datetime
    max_stake: float | None = None
    suspended: bool = False


@dataclass
class CanonicalOutcome:
    selection_key: str
    label: str
    quotes: list[CanonicalQuote]


@dataclass
class CanonicalMarket:
    market_type: str
    period: str
    line: float | None
    label: str
    status: str
    outcomes: list[CanonicalOutcome]


@dataclass
class CanonicalEvent:
    canonical_key: str
    sport: str
    competition: str
    home: str
    away: str
    kickoff: datetime
    match_state: str
    minute: int | None
    home_score: int | None
    away_score: int | None
    last_events: list[dict]
    markets: list[CanonicalMarket]


@dataclass
class CanonicalBookmaker:
    slug: str
    name: str
    country: str = "NG"
    website_url: str = ""


@dataclass
class ProviderSnapshot:
    provider: str
    simulated: bool
    generated_at: datetime
    bookmakers: list[CanonicalBookmaker]
    events: list[CanonicalEvent]
    health: dict = field(default_factory=dict)


class ProviderNotConfigured(RuntimeError):
    pass


class OddsProvider(ABC):
    """Translate a data source into the canonical snapshot. Intelligence never reads provider JSON."""

    name: str
    simulated: bool

    @abstractmethod
    def fetch(self) -> ProviderSnapshot:
        raise NotImplementedError

    def health(self) -> dict:
        return {"provider": self.name, "simulated": self.simulated, "status": "unknown"}
