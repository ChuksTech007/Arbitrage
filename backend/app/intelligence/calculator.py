"""Stake allocation and ROI. Theoretical vs realistic (after NGN rounding and limits)."""

from __future__ import annotations


def implied_probs(odds: list[float]) -> list[float]:
    return [1.0 / o for o in odds]


def surebet_roi(odds: list[float]) -> float:
    total = sum(implied_probs(odds))
    if total <= 0:
        return -1.0
    return (1.0 / total) - 1.0


def allocate_stakes(
    odds: list[float],
    bankroll: float,
    increment: float = 1.0,
    limits: list[float | None] | None = None,
) -> dict:
    if bankroll <= 0 or not odds or any(o <= 1.0 for o in odds):
        raise ValueError("Bankroll must be positive and all odds must be greater than 1.0")
    inv = implied_probs(odds)
    total_imp = sum(inv)
    theoretical_stakes = [bankroll * p / total_imp for p in inv]
    theoretical_payouts = [s * o for s, o in zip(theoretical_stakes, odds)]
    theoretical_payout = min(theoretical_payouts) if theoretical_payouts else 0.0
    theoretical_profit = theoretical_payout - bankroll
    theoretical_roi = theoretical_profit / bankroll

    rounded = []
    for i, raw in enumerate(theoretical_stakes):
        if increment > 0:
            stake = round(raw / increment) * increment
        else:
            stake = raw
        if limits and limits[i] is not None:
            stake = min(stake, float(limits[i]))
        rounded.append(max(stake, 0.0))

    staked = sum(rounded)
    if staked <= 0:
        raise ValueError("Rounded stakes sum to zero")
    realistic_payouts = [s * o for s, o in zip(rounded, odds)]
    realistic_payout = min(realistic_payouts)
    realistic_profit = realistic_payout - staked
    realistic_roi = realistic_profit / staked if staked else 0.0
    stake_pcts = [100.0 * s / staked for s in rounded]
    return {
        "odds": odds,
        "bankroll": bankroll,
        "increment": increment,
        "theoretical_stakes": theoretical_stakes,
        "theoretical_payout": theoretical_payout,
        "theoretical_profit": theoretical_profit,
        "theoretical_roi": theoretical_roi,
        "stakes": rounded,
        "stake_pcts": stake_pcts,
        "total_staked": staked,
        "payouts": realistic_payouts,
        "expected_payout": realistic_payout,
        "net_profit": realistic_profit,
        "roi": realistic_roi,
        "is_arbitrage": theoretical_roi > 0,
        "limited": bool(limits and any(x is not None for x in limits)),
        "manual": False,
    }


def evaluate_stakes(
    odds: list[float],
    stakes: list[float],
    increment: float = 1.0,
    limits: list[float | None] | None = None,
) -> dict:
    """Recalculate payout/profit/ROI from user-adjusted stakes."""
    if not odds or len(odds) != len(stakes) or any(o <= 1.0 for o in odds):
        raise ValueError("Odds and stakes must align, and odds must be greater than 1.0")
    if any(s < 0 for s in stakes):
        raise ValueError("Stakes cannot be negative")
    rounded = []
    for i, raw in enumerate(stakes):
        stake = round(raw / increment) * increment if increment > 0 else raw
        if limits and limits[i] is not None:
            stake = min(stake, float(limits[i]))
        rounded.append(max(stake, 0.0))
    staked = sum(rounded)
    if staked <= 0:
        raise ValueError("Rounded stakes sum to zero")
    payouts = [s * o for s, o in zip(rounded, odds)]
    expected = min(payouts)
    profit = expected - staked
    theo = allocate_stakes(odds, staked, increment, limits)
    return {
        "odds": odds,
        "increment": increment,
        "theoretical_stakes": theo["theoretical_stakes"],
        "theoretical_payout": theo["theoretical_payout"],
        "theoretical_profit": theo["theoretical_profit"],
        "theoretical_roi": theo["theoretical_roi"],
        "stakes": rounded,
        "stake_pcts": [100.0 * s / staked for s in rounded],
        "total_staked": staked,
        "payouts": payouts,
        "expected_payout": expected,
        "net_profit": profit,
        "roi": profit / staked,
        "is_arbitrage": theo["theoretical_roi"] > 0,
        "limited": bool(limits and any(x is not None for x in limits)),
        "manual": True,
        "bankroll": staked,
    }
