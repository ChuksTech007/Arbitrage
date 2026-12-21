from app.intelligence.calculator import allocate_stakes, evaluate_stakes, surebet_roi
from app.intelligence.fair import consensus_fair, de_vig, value_edge
from app.intelligence.middles import detect_ou_middle
from app.intelligence.surebets import detect_surebet
from app.intelligence.value import detect_value


def test_surebet_zero_at_even_book():
    assert abs(surebet_roi([2.0, 3.0, 6.0])) < 1e-9


def test_surebet_positive():
    roi = surebet_roi([2.05, 3.10, 6.20])
    assert roi > 0.02


def test_allocate_theoretical_vs_realistic():
    result = allocate_stakes([3.55, 3.70, 3.80], 10_000, increment=1.0)
    assert result["is_arbitrage"] is True
    assert result["total_staked"] > 0
    assert abs(sum(result["stakes"]) - result["total_staked"]) < 1e-6
    assert result["theoretical_roi"] != result["roi"] or result["increment"] == 1.0
    for stake in result["stakes"]:
        assert abs(stake - round(stake)) < 1e-9


def test_evaluate_manual_stakes_differs_from_auto():
    auto = allocate_stakes([3.55, 3.70, 3.80], 10_000, increment=1.0)
    manual = evaluate_stakes([3.55, 3.70, 3.80], [4000, 3000, 3000], increment=1.0)
    assert manual["manual"] is True
    assert abs(manual["total_staked"] - 10_000) < 1e-6
    assert manual["stakes"] == [4000.0, 3000.0, 3000.0]
    assert auto["stakes"] != manual["stakes"]


def test_allocate_respects_limits():
    result = allocate_stakes([2.0, 2.0], 10_000, increment=1.0, limits=[100.0, None])
    assert result["stakes"][0] <= 100.0
    assert result["limited"] is True


def test_devig_sums_to_one():
    fair = de_vig([1.90, 2.10, 4.00])
    assert abs(sum(fair) - 1.0) < 1e-9


def test_consensus_fair_average():
    fair = consensus_fair([[1.80, 2.20], [1.85, 2.10]])
    assert abs(sum(fair) - 1.0) < 1e-9


def test_value_edge_positive_when_odds_long():
    assert abs(value_edge(0.5, 2.20) - 0.10) < 1e-9


def test_detect_surebet_requires_two_books():
    outcomes = [
        {"selection_key": "home", "label": "Home", "quotes": [{"slug": "a", "odds": 3.6, "max_stake": None}]},
        {"selection_key": "draw", "label": "Draw", "quotes": [{"slug": "b", "odds": 3.7, "max_stake": None}]},
        {"selection_key": "away", "label": "Away", "quotes": [{"slug": "a", "odds": 3.8, "max_stake": None}]},
    ]
    found = detect_surebet(outcomes, min_roi=0.003)
    assert found is not None
    assert found.theoretical_roi > 0


def test_detect_surebet_rejects_single_book():
    outcomes = [
        {"selection_key": "home", "label": "Home", "quotes": [{"slug": "a", "odds": 2.1}]},
        {"selection_key": "away", "label": "Away", "quotes": [{"slug": "a", "odds": 2.1}]},
    ]
    assert detect_surebet(outcomes, min_roi=0.0) is None


def test_detect_value():
    outcomes = [
        {
            "selection_key": "yes",
            "label": "Yes",
            "quotes": [{"slug": "a", "odds": 2.40}, {"slug": "b", "odds": 1.80}],
        },
        {
            "selection_key": "no",
            "label": "No",
            "quotes": [{"slug": "a", "odds": 1.55}, {"slug": "b", "odds": 1.95}],
        },
    ]
    found = detect_value(outcomes, min_edge=0.02)
    assert found
    assert any(v.bookmaker_slug == "a" and v.selection_key == "yes" for v in found)


def test_middle_over_under_window():
    found = detect_ou_middle(
        [{"slug": "a", "odds": 2.05, "label": "Over 2.5"}],
        [{"slug": "b", "odds": 1.92, "label": "Under 3.5"}],
        2.5,
        3.5,
        lam=2.7,
        min_ev=-1.0,
    )
    assert found
    assert found[0].win_goals == [3]
