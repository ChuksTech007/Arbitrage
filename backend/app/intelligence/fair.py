"""Fair probability: multiplicative de-vig of consensus bookmaker odds.

Each book's implied probabilities are divided by that book's overround, then
averaged across books that offer a complete, open, fresh market. Identifiable
and replaceable if a later model is chosen.
"""

from __future__ import annotations


def de_vig(odds: list[float]) -> list[float]:
    implied = [1.0 / o for o in odds]
    total = sum(implied)
    if total <= 0:
        raise ValueError("Invalid odds")
    return [p / total for p in implied]


def consensus_fair(book_odds: list[list[float]]) -> list[float]:
    """book_odds: each inner list is a complete market from one book, same outcome order."""
    if not book_odds:
        raise ValueError("No books")
    n = len(book_odds[0])
    acc = [0.0] * n
    count = 0
    for odds in book_odds:
        if len(odds) != n or any(o <= 1.0 for o in odds):
            continue
        fair = de_vig(odds)
        acc = [a + f for a, f in zip(acc, fair)]
        count += 1
    if count == 0:
        raise ValueError("No complete books")
    return [a / count for a in acc]


def value_edge(fair_p: float, decimal_odds: float) -> float:
    return fair_p * decimal_odds - 1.0
