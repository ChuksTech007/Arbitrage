"""In-memory simulated Nigerian football odds feed.

Produces canonical snapshots. Odds drift each tick so the intelligence engine
has changing markets. This is demo data, never live bookmaker prices.
"""

from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import settings
from app.providers.base import (
    CanonicalBookmaker,
    CanonicalEvent,
    CanonicalMarket,
    CanonicalOutcome,
    CanonicalQuote,
    CanonicalBookmaker as Book,
    OddsProvider,
    ProviderSnapshot,
    utcnow,
)


def _books() -> list[CanonicalBookmaker]:
    raw = json.loads(settings.bookmakers_json)
    return [
        CanonicalBookmaker(
            slug=row["slug"],
            name=row["name"],
            country=row.get("country", "NG"),
            website_url=row.get("website_url", ""),
        )
        for row in raw
    ]


def _dt(hours: float) -> datetime:
    return utcnow() + timedelta(hours=hours)


def _clamp_odds(x: float) -> float:
    return round(max(1.05, min(25.0, x)), 2)


def _margin_odds(probs: list[float], margin: float, noise: list[float]) -> list[float]:
    scaled = [max(0.02, p * n) for p, n in zip(probs, noise)]
    total = sum(scaled)
    vigged = [p / total * (1.0 + margin) for p in scaled]
    return [_clamp_odds(1.0 / p) for p in vigged]


class SimulatedProvider(OddsProvider):
    name = "simulated"
    simulated = True

    def __init__(self) -> None:
        self.tick = 0
        self.started = utcnow()
        self.rng = random.Random(20261128)
        self.books = _books()
        if len(self.books) < 2:
            self.books = [
                Book("demo-ng-alpha", "Demo NG Alpha", "NG", "https://example.com/demo-alpha"),
                Book("demo-ng-beta", "Demo NG Beta", "NG", "https://example.com/demo-beta"),
            ]
        self._state: list[dict[str, Any]] = self._seed_events()

    def _seed_events(self) -> list[dict[str, Any]]:
        # True 1X2 probabilities (home, draw, away) used as a hidden generative model.
        return [
            {
                "key": "npfl:enyimba:rangers:live",
                "competition": "NPFL",
                "home": "Enyimba",
                "away": "Rangers International",
                "kickoff": _dt(-0.6),
                "state": "live",
                "minute": 34,
                "hs": 1,
                "as_": 0,
                "p1x2": [0.52, 0.26, 0.22],
                "lambda": 2.4,
                "events": [{"minute": 12, "type": "goal", "team": "home", "player": "Olumide"}],
            },
            {
                "key": "epl:liverpool:mancity:live",
                "competition": "Premier League",
                "home": "Liverpool",
                "away": "Manchester City",
                "kickoff": _dt(-1.1),
                "state": "live",
                "minute": 67,
                "hs": 2,
                "as_": 1,
                "p1x2": [0.40, 0.26, 0.34],
                "lambda": 3.1,
                "events": [
                    {"minute": 9, "type": "goal", "team": "home", "player": "Salah"},
                    {"minute": 41, "type": "goal", "team": "away", "player": "Haaland"},
                    {"minute": 58, "type": "goal", "team": "home", "player": "Diaz"},
                ],
            },
            {
                "key": "ligue1:psg:marseille:live",
                "competition": "Ligue 1",
                "home": "Paris Saint-Germain",
                "away": "Marseille",
                "kickoff": _dt(-0.75),
                "state": "live",
                "minute": 45,
                "hs": 0,
                "as_": 0,
                "p1x2": [0.61, 0.23, 0.16],
                "lambda": 2.8,
                "events": [{"minute": 38, "type": "yellow", "team": "away", "player": "Rabiot"}],
            },
            {
                "key": "npfl:plateau:remo:pre",
                "competition": "NPFL",
                "home": "Plateau United",
                "away": "Remo Stars",
                "kickoff": _dt(3.5),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.38, 0.30, 0.32],
                "lambda": 2.3,
                "events": [],
                "force_arb": True,
            },
            {
                "key": "npfl:kano:shooting:pre",
                "competition": "NPFL",
                "home": "Kano Pillars",
                "away": "Shooting Stars",
                "kickoff": _dt(6.0),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.44, 0.29, 0.27],
                "lambda": 2.2,
                "events": [],
            },
            {
                "key": "epl:arsenal:chelsea:pre",
                "competition": "Premier League",
                "home": "Arsenal",
                "away": "Chelsea",
                "kickoff": _dt(22.0),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.48, 0.27, 0.25],
                "lambda": 2.7,
                "events": [],
                "force_value": True,
            },
            {
                "key": "ucl:madrid:bayern:pre",
                "competition": "UEFA Champions League",
                "home": "Real Madrid",
                "away": "Bayern Munich",
                "kickoff": _dt(46.0),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.42, 0.26, 0.32],
                "lambda": 3.0,
                "events": [],
                "force_middle": True,
            },
            {
                "key": "afcon:nigeria:ghana:pre",
                "competition": "AFCON Qualifier",
                "home": "Nigeria",
                "away": "Ghana",
                "kickoff": _dt(28.0),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.47, 0.28, 0.25],
                "lambda": 2.5,
                "events": [],
            },
            {
                "key": "seriea:inter:juve:pre",
                "competition": "Serie A",
                "home": "Inter",
                "away": "Juventus",
                "kickoff": _dt(18.0),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.45, 0.28, 0.27],
                "lambda": 2.4,
                "events": [],
            },
            {
                "key": "npfl:rivers:akwa:pre",
                "competition": "NPFL",
                "home": "Rivers United",
                "away": "Akwa United",
                "kickoff": _dt(5.0),
                "state": "prematch",
                "minute": None,
                "hs": None,
                "as_": None,
                "p1x2": [0.50, 0.28, 0.22],
                "lambda": 2.1,
                "events": [],
            },
        ]

    def _advance_live(self) -> None:
        self.tick += 1
        for ev in self._state:
            if ev["state"] != "live":
                continue
            if self.tick % 2 == 0:
                ev["minute"] = min(90, int(ev["minute"] or 0) + 1)
            if ev["minute"] >= 90:
                # Recycle so a long-running demo still has live fixtures.
                ev["minute"] = 8 + (self.tick % 15)
                ev["hs"] = 0
                ev["as_"] = 0
                ev["events"] = []
                ev["state"] = "live"
                continue
            # Goal chance per tick from the match's expected goals (~180 ticks per 90 minutes).
            if self.rng.random() < ev["lambda"] / 180:
                team = "home" if self.rng.random() < ev["p1x2"][0] else "away"
                if team == "home":
                    ev["hs"] += 1
                else:
                    ev["as_"] += 1
                ev["events"].append(
                    {
                        "minute": ev["minute"],
                        "type": "goal",
                        "team": team,
                        "player": "Simulated",
                    }
                )

    def _quotes_1x2(self, ev: dict, now: datetime) -> list[CanonicalOutcome]:
        a, b = self.books[0], self.books[1]
        wave = 0.03 * math.sin(self.tick / 4.0)
        noise_a = [1.0 + wave, 1.0, 1.0 - wave]
        noise_b = [1.0 - wave * 0.6, 1.0 + 0.01, 1.0 + wave * 0.5]
        odds_a = _margin_odds(ev["p1x2"], 0.06, noise_a)
        odds_b = _margin_odds(ev["p1x2"], 0.07, noise_b)
        # Forced surebet with a realistic edge: A is long on home, B long on draw/away.
        # Each book keeps a normal ~2.5-3% margin; best-price ROI drifts ~1.3-3.2%.
        if ev.get("force_arb"):
            pulse = 0.06 * math.sin(self.tick / 3.0)
            odds_a = [_clamp_odds(2.60 + pulse), _clamp_odds(3.20), _clamp_odds(2.95)]
            odds_b = [_clamp_odds(2.30), _clamp_odds(3.45), _clamp_odds(3.30)]
        labels = [
            ("home", ev["home"]),
            ("draw", "Draw"),
            ("away", ev["away"]),
        ]
        outcomes = []
        for i, (key, label) in enumerate(labels):
            outcomes.append(
                CanonicalOutcome(
                    selection_key=key,
                    label=label,
                    quotes=[
                        CanonicalQuote(a.slug, odds_a[i], now, max_stake=250_000),
                        CanonicalQuote(b.slug, odds_b[i], now, max_stake=150_000),
                    ],
                )
            )
        return outcomes

    def _quotes_btts(self, ev: dict, now: datetime) -> list[CanonicalOutcome]:
        a, b = self.books[0], self.books[1]
        p_yes = min(0.72, max(0.28, 0.35 + ev["lambda"] / 10))
        odds_a = _margin_odds([p_yes, 1 - p_yes], 0.06, [1.02, 0.98])
        odds_b = _margin_odds([p_yes, 1 - p_yes], 0.065, [0.97, 1.03])
        if ev.get("force_value"):
            # A overprices Yes (~4% consensus edge); also a small (~3-4%) cross-book arb.
            odds_a = [_clamp_odds(2.25), _clamp_odds(1.56)]
            odds_b = [_clamp_odds(1.82), _clamp_odds(1.92)]
        return [
            CanonicalOutcome(
                "yes",
                "Yes",
                [
                    CanonicalQuote(a.slug, odds_a[0], now, max_stake=100_000),
                    CanonicalQuote(b.slug, odds_b[0], now, max_stake=80_000),
                ],
            ),
            CanonicalOutcome(
                "no",
                "No",
                [
                    CanonicalQuote(a.slug, odds_a[1], now, max_stake=100_000),
                    CanonicalQuote(b.slug, odds_b[1], now, max_stake=80_000),
                ],
            ),
        ]

    def _quotes_ou(self, ev: dict, now: datetime, line: float, force_middle: bool) -> list[CanonicalOutcome]:
        a, b = self.books[0], self.books[1]
        lam = ev["lambda"]
        # P(over line) via Poisson tail
        p_over = 1.0 - sum(math.exp(-lam) * lam**k / math.factorial(k) for k in range(int(math.floor(line)) + 1))
        p_over = min(0.85, max(0.15, p_over))
        odds_a = _margin_odds([p_over, 1 - p_over], 0.055, [1.0, 1.0])
        odds_b = _margin_odds([p_over, 1 - p_over], 0.06, [1.04, 0.96])
        if force_middle and abs(line - 2.5) < 0.01:
            # Over 2.5 priced attractively on A; complementary Under 3.5 is built separately.
            odds_a = [_clamp_odds(2.05), _clamp_odds(1.78)]
            odds_b = [_clamp_odds(1.82), _clamp_odds(1.95)]
        if force_middle and abs(line - 3.5) < 0.01:
            # Normal margins on the 3.5 line (no arb on its own); B's Under 3.5
            # pairs with A's Over 2.5 to form the 3-goal middle.
            odds_a = [_clamp_odds(2.70), _clamp_odds(1.45)]
            odds_b = [_clamp_odds(2.62), _clamp_odds(1.50)]
        return [
            CanonicalOutcome(
                "over",
                f"Over {line}",
                [
                    CanonicalQuote(a.slug, odds_a[0], now, max_stake=200_000),
                    CanonicalQuote(b.slug, odds_b[0], now, max_stake=120_000),
                ],
            ),
            CanonicalOutcome(
                "under",
                f"Under {line}",
                [
                    CanonicalQuote(a.slug, odds_a[1], now, max_stake=200_000),
                    CanonicalQuote(b.slug, odds_b[1], now, max_stake=120_000),
                ],
            ),
        ]

    def _quotes_ah(self, ev: dict, now: datetime, line: float) -> list[CanonicalOutcome]:
        a, b = self.books[0], self.books[1]
        p_home = ev["p1x2"][0] + ev["p1x2"][1] * 0.35
        p_home = min(0.78, max(0.22, p_home))
        odds_a = _margin_odds([p_home, 1 - p_home], 0.05, [1.0, 1.0])
        odds_b = _margin_odds([p_home, 1 - p_home], 0.055, [0.97, 1.03])
        return [
            CanonicalOutcome(
                "home",
                f"{ev['home']} {line}",
                [
                    CanonicalQuote(a.slug, odds_a[0], now, max_stake=180_000),
                    CanonicalQuote(b.slug, odds_b[0], now, max_stake=110_000),
                ],
            ),
            CanonicalOutcome(
                "away",
                f"{ev['away']} {+line * -1}",
                [
                    CanonicalQuote(a.slug, odds_a[1], now, max_stake=180_000),
                    CanonicalQuote(b.slug, odds_b[1], now, max_stake=110_000),
                ],
            ),
        ]

    def fetch(self) -> ProviderSnapshot:
        self._advance_live()
        now = utcnow()
        events: list[CanonicalEvent] = []
        for ev in self._state:
            force_middle = bool(ev.get("force_middle"))
            markets = [
                CanonicalMarket("1x2", "90", None, "Match Result (90 min)", "open", self._quotes_1x2(ev, now)),
                CanonicalMarket("btts", "90", None, "Both Teams To Score", "open", self._quotes_btts(ev, now)),
                CanonicalMarket("ou", "90", 2.5, "Total Goals 2.5", "open", self._quotes_ou(ev, now, 2.5, force_middle)),
                CanonicalMarket("ah", "90", -0.5, "Asian Handicap -0.5", "open", self._quotes_ah(ev, now, -0.5)),
            ]
            if force_middle:
                markets.append(
                    CanonicalMarket(
                        "ou", "90", 3.5, "Total Goals 3.5", "open", self._quotes_ou(ev, now, 3.5, True)
                    )
                )
            else:
                markets.append(
                    CanonicalMarket(
                        "ou", "90", 1.5, "Total Goals 1.5", "open", self._quotes_ou(ev, now, 1.5, False)
                    )
                )
            # Periodically suspend one live market to exercise the validator.
            if ev["state"] == "live" and self.tick % 11 == 0:
                markets[1].status = "suspended"
            events.append(
                CanonicalEvent(
                    canonical_key=ev["key"],
                    sport="football",
                    competition=ev["competition"],
                    home=ev["home"],
                    away=ev["away"],
                    kickoff=ev["kickoff"],
                    match_state=ev["state"],
                    minute=ev["minute"],
                    home_score=ev["hs"],
                    away_score=ev["as_"],
                    last_events=list(ev["events"][-8:]),
                    markets=markets,
                )
            )
        return ProviderSnapshot(
            provider=self.name,
            simulated=True,
            generated_at=now,
            bookmakers=list(self.books),
            events=events,
            health={
                "provider": self.name,
                "simulated": True,
                "status": "ok",
                "tick": self.tick,
                "events": len(events),
                "bookmakers": [b.slug for b in self.books],
                "message": "Simulated Nigerian football feed. Not live bookmaker prices.",
            },
        )

    def health(self) -> dict:
        return {
            "provider": self.name,
            "simulated": True,
            "status": "ok",
            "tick": self.tick,
            "uptime_seconds": int((utcnow() - self.started).total_seconds()),
            "bookmakers": [b.slug for b in self.books],
            "message": "Simulated data source is running.",
        }
