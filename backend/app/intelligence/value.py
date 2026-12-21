"""Value-bet detector using consensus de-vig fair probabilities."""

from __future__ import annotations

from dataclasses import dataclass

from app.intelligence.fair import consensus_fair, value_edge


@dataclass
class DetectedValue:
    bookmaker_slug: str
    selection_key: str
    label: str
    odds: float
    fair_p: float
    edge: float
    market_type: str
    period: str
    line: float | None
    market_label: str
    max_stake: float | None


def detect_value(
    outcomes: list[dict],
    min_edge: float,
) -> list[DetectedValue]:
    """Each outcome has quotes from one or more books. Needs at least two complete books."""
    slugs: list[str] = []
    for out in outcomes:
        for q in out["quotes"]:
            if q["slug"] not in slugs:
                slugs.append(q["slug"])
    complete: list[list[float]] = []
    for slug in slugs:
        row = []
        ok = True
        for out in outcomes:
            match = next((q for q in out["quotes"] if q["slug"] == slug), None)
            if not match:
                ok = False
                break
            row.append(match["odds"])
        if ok:
            complete.append(row)
    if len(complete) < 2:
        return []
    try:
        fair = consensus_fair(complete)
    except ValueError:
        return []
    found: list[DetectedValue] = []
    for i, out in enumerate(outcomes):
        for q in out["quotes"]:
            edge = value_edge(fair[i], q["odds"])
            if edge >= min_edge:
                found.append(
                    DetectedValue(
                        bookmaker_slug=q["slug"],
                        selection_key=out["selection_key"],
                        label=out["label"],
                        odds=q["odds"],
                        fair_p=fair[i],
                        edge=edge,
                        market_type="",
                        period="",
                        line=None,
                        market_label="",
                        max_stake=q.get("max_stake"),
                    )
                )
    return found
