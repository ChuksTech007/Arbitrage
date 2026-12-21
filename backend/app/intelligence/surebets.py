"""Surebet detector on canonical quotes. Best odds per selection across books."""

from __future__ import annotations

from dataclasses import dataclass

from app.intelligence.calculator import allocate_stakes, surebet_roi


@dataclass
class DetectedLeg:
    bookmaker_slug: str
    selection_key: str
    label: str
    odds: float
    max_stake: float | None


@dataclass
class DetectedSurebet:
    market_type: str
    period: str
    line: float | None
    market_label: str
    theoretical_roi: float
    realistic_roi: float
    legs: list[DetectedLeg]
    payload: dict


def detect_surebet(
    outcomes: list[dict],
    min_roi: float,
    bankroll: float = 10_000.0,
    increment: float = 1.0,
) -> DetectedSurebet | None:
    """outcomes: [{selection_key, label, quotes: [{slug, odds, max_stake}]}] complete market."""
    if len(outcomes) < 2:
        return None
    best_legs: list[DetectedLeg] = []
    books_used: set[str] = set()
    for out in outcomes:
        quotes = [q for q in out["quotes"] if q["odds"] > 1.0]
        if not quotes:
            return None
        q = max(quotes, key=lambda x: x["odds"])
        best_legs.append(
            DetectedLeg(q["slug"], out["selection_key"], out["label"], q["odds"], q.get("max_stake"))
        )
        books_used.add(q["slug"])
    if len(books_used) < 2:
        return None
    odds = [leg.odds for leg in best_legs]
    roi = surebet_roi(odds)
    if roi < min_roi:
        return None
    alloc = allocate_stakes(odds, bankroll, increment, [leg.max_stake for leg in best_legs])
    if alloc["theoretical_roi"] < min_roi:
        return None
    return DetectedSurebet(
        market_type="",
        period="",
        line=None,
        market_label="",
        theoretical_roi=alloc["theoretical_roi"],
        realistic_roi=alloc["roi"],
        legs=best_legs,
        payload={"allocation_bankroll": bankroll, "allocation": alloc},
    )
