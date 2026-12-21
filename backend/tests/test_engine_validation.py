"""Intelligence engine edge cases on canonical rows, isolated from the live app DB."""

from datetime import timedelta

from tests.isolate_db import ensure_isolated

ensure_isolated()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.intelligence.engine import scan_opportunities
from app.intelligence.surebets import detect_surebet
from app.models import Bookmaker, Event, Market, OddsQuote, Opportunity, Outcome, utcnow


def _session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, future=True)()


def _books(db):
    alpha = Bookmaker(slug="alpha", name="Alpha")
    beta = Bookmaker(slug="beta", name="Beta")
    db.add_all([alpha, beta])
    db.flush()
    return alpha, beta


def _event(db, key="npfl-a-b", state="prematch"):
    ev = Event(
        canonical_key=key,
        sport="football",
        competition="NPFL",
        home="Rangers",
        away="Enyimba",
        kickoff=utcnow(),
        match_state=state,
    )
    db.add(ev)
    db.flush()
    return ev


def _market(db, event, market_type="1x2", line=None, label="1X2", status="open", period="90"):
    m = Market(
        event_id=event.id,
        market_type=market_type,
        period=period,
        line=line,
        label=label,
        status=status,
    )
    db.add(m)
    db.flush()
    return m


def _outcomes(db, market, keys):
    rows = {}
    for key, label in keys:
        out = Outcome(market_id=market.id, selection_key=key, label=label)
        db.add(out)
        db.flush()
        rows[key] = out
    return rows


def _quote(db, outcome, book, odds, captured=None):
    q = OddsQuote(
        outcome_id=outcome.id,
        bookmaker_id=book.id,
        decimal_odds=odds,
        captured_at=captured or utcnow(),
    )
    db.add(q)
    db.flush()
    return q


def _arb_1x2(db, event, alpha, beta, captured=None, status="open"):
    m = _market(db, event, status=status)
    outs = _outcomes(db, m, [("home", "Home"), ("draw", "Draw"), ("away", "Away")])
    _quote(db, outs["home"], alpha, 3.55, captured)
    _quote(db, outs["draw"], beta, 3.70, captured)
    _quote(db, outs["away"], alpha, 3.80, captured)
    return m


def test_detect_surebet_rejects_non_arb_example_odds():
    outcomes = [
        {"selection_key": "home", "label": "Home", "quotes": [{"slug": "a", "odds": 2.10}]},
        {"selection_key": "draw", "label": "Draw", "quotes": [{"slug": "b", "odds": 3.40}]},
        {"selection_key": "away", "label": "Away", "quotes": [{"slug": "a", "odds": 3.80}]},
    ]
    assert detect_surebet(outcomes, min_roi=0.0) is None


def test_detect_surebet_skips_non_finite_odds():
    outcomes = [
        {"selection_key": "home", "label": "Home", "quotes": [{"slug": "a", "odds": float("nan")}]},
        {"selection_key": "away", "label": "Away", "quotes": [{"slug": "b", "odds": 2.10}]},
    ]
    assert detect_surebet(outcomes, min_roi=0.0) is None


def test_engine_surebet_from_canonical_quotes():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db)
    _arb_1x2(db, ev, alpha, beta)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    rows = db.query(Opportunity).filter(Opportunity.status == "active", Opportunity.type == "surebet").all()
    assert stats["surebets"] == 1
    assert len(rows) == 1
    assert rows[0].event_id == ev.id
    assert rows[0].theoretical_roi > 0
    assert rows[0].realistic_roi > 0
    assert rows[0].fingerprint.startswith("surebet:")


def test_invalid_odds_are_rejected():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db)
    m = _market(db, ev)
    outs = _outcomes(db, m, [("home", "Home"), ("draw", "Draw"), ("away", "Away")])
    _quote(db, outs["home"], alpha, 1.0)
    _quote(db, outs["home"], beta, 0.95)
    _quote(db, outs["draw"], alpha, -2.0)
    _quote(db, outs["away"], beta, 0.0)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["invalid_odds_rejected"] >= 3
    assert db.query(Opportunity).filter(Opportunity.type == "surebet").count() == 0


def test_invalid_odds_do_not_poison_best_price():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db)
    m = _market(db, ev)
    outs = _outcomes(db, m, [("home", "Home"), ("draw", "Draw"), ("away", "Away")])
    _quote(db, outs["home"], alpha, 1.0)
    _quote(db, outs["home"], beta, 3.55)
    _quote(db, outs["draw"], alpha, 3.70)
    _quote(db, outs["away"], beta, 3.80)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["invalid_odds_rejected"] >= 1
    rows = db.query(Opportunity).filter(Opportunity.type == "surebet", Opportunity.status == "active").all()
    assert len(rows) == 1
    home_leg = next(leg for leg in rows[0].legs if leg.selection_key == "home")
    assert home_leg.odds == 3.55


def test_stale_prematch_odds_are_rejected():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db, state="prematch")
    stale = utcnow() - timedelta(seconds=400)
    _arb_1x2(db, ev, alpha, beta, captured=stale)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["stale_rejected"] >= 1
    assert db.query(Opportunity).filter(Opportunity.type == "surebet", Opportunity.status == "active").count() == 0


def test_stale_live_window_is_tighter_than_prematch():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db, key="live-a-b", state="live")
    aging = utcnow() - timedelta(seconds=30)
    _arb_1x2(db, ev, alpha, beta, captured=aging)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["stale_rejected"] >= 1
    assert db.query(Opportunity).filter(Opportunity.type == "surebet", Opportunity.status == "active").count() == 0


def test_fresh_live_odds_are_accepted():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db, key="live-fresh", state="live")
    _arb_1x2(db, ev, alpha, beta, captured=utcnow() - timedelta(seconds=5))
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["surebets"] == 1
    assert stats["stale_rejected"] == 0


def test_suspended_market_is_skipped():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db)
    _arb_1x2(db, ev, alpha, beta, status="suspended")
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["suspended_skipped"] >= 1
    assert db.query(Opportunity).filter(Opportunity.type == "surebet", Opportunity.status == "active").count() == 0


def test_ended_fixture_is_not_scanned():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db, key="ended-a-b", state="ended")
    _arb_1x2(db, ev, alpha, beta)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    assert stats["surebets"] == 0
    assert db.query(Opportunity).count() == 0


def test_duplicate_fingerprint_upserts_same_row():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db)
    _arb_1x2(db, ev, alpha, beta)
    db.commit()
    scan_opportunities(db)
    db.commit()
    first = db.query(Opportunity).filter(Opportunity.type == "surebet").one()
    fp = first.fingerprint
    oid = first.id
    first_seen = first.first_seen_at
    scan_opportunities(db)
    db.commit()
    rows = db.query(Opportunity).filter(Opportunity.type == "surebet").all()
    assert len(rows) == 1
    assert rows[0].id == oid
    assert rows[0].fingerprint == fp
    assert rows[0].first_seen_at == first_seen
    assert rows[0].status == "active"


def test_opportunities_do_not_cross_fixtures():
    db = _session()
    alpha, beta = _books(db)
    ev_arb = _event(db, key="arb-match")
    ev_plain = _event(db, key="plain-match")
    _arb_1x2(db, ev_arb, alpha, beta)
    m = _market(db, ev_plain)
    outs = _outcomes(db, m, [("home", "Home"), ("draw", "Draw"), ("away", "Away")])
    _quote(db, outs["home"], alpha, 2.10)
    _quote(db, outs["draw"], beta, 3.40)
    _quote(db, outs["away"], alpha, 3.80)
    db.commit()
    scan_opportunities(db)
    db.commit()
    surebets = db.query(Opportunity).filter(Opportunity.type == "surebet", Opportunity.status == "active").all()
    assert len(surebets) == 1
    assert surebets[0].event_id == ev_arb.id
    assert surebets[0].event_id != ev_plain.id


def test_two_arb_fixtures_keep_separate_fingerprints():
    db = _session()
    alpha, beta = _books(db)
    a = _event(db, key="fix-a")
    b = _event(db, key="fix-b")
    _arb_1x2(db, a, alpha, beta)
    _arb_1x2(db, b, alpha, beta)
    db.commit()
    scan_opportunities(db)
    db.commit()
    rows = db.query(Opportunity).filter(Opportunity.type == "surebet", Opportunity.status == "active").all()
    assert len(rows) == 2
    assert {r.event_id for r in rows} == {a.id, b.id}
    assert rows[0].fingerprint != rows[1].fingerprint


def test_value_bet_from_canonical_quotes():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db, key="value-match")
    m = _market(db, ev, market_type="btts", label="Both teams to score")
    outs = _outcomes(db, m, [("yes", "Yes"), ("no", "No")])
    _quote(db, outs["yes"], alpha, 2.40)
    _quote(db, outs["yes"], beta, 1.80)
    _quote(db, outs["no"], alpha, 1.55)
    _quote(db, outs["no"], beta, 1.95)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    rows = db.query(Opportunity).filter(Opportunity.type == "value", Opportunity.status == "active").all()
    assert stats["value"] >= 1
    assert rows
    assert any(leg.odds == 2.40 for row in rows for leg in row.legs)
    assert all(row.event_id == ev.id for row in rows)
    assert all(row.edge >= 0.02 for row in rows)


def test_middle_from_overlapping_ou_lines():
    db = _session()
    alpha, beta = _books(db)
    ev = _event(db, key="ou-match")
    m25 = _market(db, ev, market_type="ou", line=2.5, label="Over/Under 2.5")
    m35 = _market(db, ev, market_type="ou", line=3.5, label="Over/Under 3.5")
    o25 = _outcomes(db, m25, [("over", "Over 2.5"), ("under", "Under 2.5")])
    o35 = _outcomes(db, m35, [("over", "Over 3.5"), ("under", "Under 3.5")])
    _quote(db, o25["over"], alpha, 2.05)
    _quote(db, o25["under"], alpha, 1.80)
    _quote(db, o35["over"], beta, 1.70)
    _quote(db, o35["under"], beta, 1.92)
    db.commit()
    stats = scan_opportunities(db)
    db.commit()
    rows = db.query(Opportunity).filter(Opportunity.type == "middle", Opportunity.status == "active").all()
    assert stats["middles"] >= 1
    assert rows
    assert all(row.event_id == ev.id for row in rows)
    slugs = {leg.bookmaker.slug for row in rows for leg in row.legs}
    assert slugs == {"alpha", "beta"}
