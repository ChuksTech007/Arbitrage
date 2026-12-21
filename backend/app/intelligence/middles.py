"""Middle detector for totals: Over L1 vs Under L2 where L1 < integer goals < L2.

Expected value uses a Poisson model with lambda inferred from consensus Over 2.5
fair probability when available, otherwise 2.55.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def poisson_p(k: int, lam: float) -> float:
    return math.exp(-lam) * lam**k / math.factorial(k)


def lambda_from_over_25(p_over_25: float) -> float:
    """Find Poisson lambda whose P(goals >= 3) ~= p_over_25."""
    target = p_over_25
    best_l, best_err = 2.55, 1.0
    lam = 1.2
    while lam <= 4.5:
        p = 1.0 - sum(poisson_p(k, lam) for k in range(0, 3))
        err = abs(p - target)
        if err < best_err:
            best_l, best_err = lam, err
        lam += 0.05
    return best_l


@dataclass
class DetectedMiddle:
    over_book: str
    under_book: str
    over_line: float
    under_line: float
    over_odds: float
    under_odds: float
    over_label: str
    under_label: str
    win_goals: list[int]
    both_win_p: float
    ev: float
    market_label: str
    period: str


def detect_ou_middle(
    over_quotes: list[dict],
    under_quotes: list[dict],
    over_line: float,
    under_line: float,
    lam: float,
    min_ev: float,
) -> list[DetectedMiddle]:
    """over_quotes/under_quotes: [{slug, odds, label}] from possibly different markets."""
    if over_line >= under_line:
        return []
    win_goals = [g for g in range(0, 12) if over_line < g < under_line]
    if not win_goals:
        return []
    both_p = sum(poisson_p(g, lam) for g in win_goals)
    found: list[DetectedMiddle] = []
    for oq in over_quotes:
        for uq in under_quotes:
            if oq["slug"] == uq["slug"]:
                continue
            # Stake 50/50; EV = both_p * (over_odds + under_odds)/2 * 2  wait:
            # Equal stake S on each. Total 2S. If both win: S*o_odds + S*u_odds.
            # If only over: S*o_odds. If only under: S*u_odds. If neither: 0.
            # We report a simple both-win EV vs 2S plus one-sided Poisson terms.
            p_over = sum(poisson_p(g, lam) for g in range(0, 12) if g > over_line)
            p_under = sum(poisson_p(g, lam) for g in range(0, 12) if g < under_line)
            # Outcomes partition is messy when lines differ; use:
            # return = 0.5*over_odds * P(over wins) + 0.5*under_odds * P(under wins) - 1
            ev = 0.5 * oq["odds"] * p_over + 0.5 * uq["odds"] * p_under - 1.0
            if ev < min_ev:
                continue
            found.append(
                DetectedMiddle(
                    over_book=oq["slug"],
                    under_book=uq["slug"],
                    over_line=over_line,
                    under_line=under_line,
                    over_odds=oq["odds"],
                    under_odds=uq["odds"],
                    over_label=oq.get("label", f"Over {over_line}"),
                    under_label=uq.get("label", f"Under {under_line}"),
                    win_goals=win_goals,
                    both_win_p=both_p,
                    ev=ev,
                    market_label=f"Middle Over {over_line} / Under {under_line}",
                    period="90",
                )
            )
    found.sort(key=lambda m: m.ev, reverse=True)
    return found[:3]
