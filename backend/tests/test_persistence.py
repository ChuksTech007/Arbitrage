"""SQLite round-trip: user and market data survive closing the engine (app restart)."""

from __future__ import annotations

import json
import os
import tempfile

from tests.isolate_db import ensure_isolated

ensure_isolated()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.alerts import process_alerts, snapshot_opps
from app.database import Base
from app.models import (
    AlertPreference,
    Bet,
    Bookmaker,
    Event,
    FavouriteTeam,
    Notification,
    OddsQuote,
    OddsSnapshot,
    Opportunity,
    OpportunityLeg,
    SavedCalculation,
    User,
    Watchlist,
    utcnow,
)
from app.security import hash_password, verify_password


def _engine(path: str):
    url = "sqlite:///" + path.replace("\\", "/")
    eng = create_engine(url, connect_args={"check_same_thread": False}, future=True)
    return eng


def test_user_and_market_rows_survive_sqlite_reopen():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        eng = _engine(path)
        Base.metadata.create_all(eng)
        Session = sessionmaker(bind=eng, autoflush=False, future=True)
        db = Session()
        book = Bookmaker(slug="demo-ng-alpha", name="Demo NG Alpha", website_url="https://example.com")
        db.add(book)
        db.flush()
        ev = Event(
            canonical_key="npfl-rangers-enyimba",
            competition="NPFL",
            home="Rangers",
            away="Enyimba",
            kickoff=utcnow(),
            match_state="prematch",
        )
        db.add(ev)
        db.flush()
        user = User(
            email="persist@example.com",
            password_hash=hash_password("password1"),
            preferred_theme="light",
            preferred_bookmakers=json.dumps(["demo-ng-alpha"]),
        )
        db.add(user)
        db.flush()
        db.add(AlertPreference(user_id=user.id, min_surebet_roi=0.0, quiet_hours_start="22:00", quiet_hours_end="07:00"))
        db.add(Watchlist(user_id=user.id, event_id=ev.id))
        db.add(FavouriteTeam(user_id=user.id, team="Rangers"))
        db.add(SavedCalculation(user_id=user.id, title="Test arb", payload=json.dumps({"bankroll": 10000})))
        db.add(
            Bet(
                user_id=user.id,
                event_label="Rangers vs Enyimba",
                bookmaker="Demo NG Alpha",
                market="1X2",
                selection="Home",
                odds=2.10,
                stake=500,
                status="open",
                notes="manual",
            )
        )
        snap_time = utcnow()
        db.add(OddsSnapshot(outcome_id=1, bookmaker_id=book.id, decimal_odds=2.15, captured_at=snap_time))
        db.add(OddsQuote(outcome_id=1, bookmaker_id=book.id, decimal_odds=2.15, captured_at=snap_time))
        opp = Opportunity(
            fingerprint="surebet:1:1x2:90::home@demo-ng-alpha",
            type="surebet",
            event_id=ev.id,
            market_label="1X2",
            market_type="1x2",
            period="90",
            status="active",
            theoretical_roi=0.04,
            realistic_roi=0.03,
        )
        db.add(opp)
        db.flush()
        db.add(
            OpportunityLeg(
                opportunity_id=opp.id,
                bookmaker_id=book.id,
                label="Home",
                odds=3.55,
                stake_pct=40.0,
                selection_key="home",
            )
        )
        db.add(
            Notification(
                user_id=user.id,
                category="new_surebet",
                title="New surebet",
                body="Rangers vs Enyimba",
                fingerprint=f"{user.id}:{opp.fingerprint}:new:0.03",
                opportunity_id=opp.id,
            )
        )
        db.commit()
        user_id, event_id, opp_id, book_id = user.id, ev.id, opp.id, book.id
        db.close()
        eng.dispose()

        eng2 = _engine(path)
        Session2 = sessionmaker(bind=eng2, autoflush=False, future=True)
        db2 = Session2()
        u = db2.query(User).filter(User.email == "persist@example.com").one()
        assert u.id == user_id
        assert u.preferred_theme == "light"
        assert json.loads(u.preferred_bookmakers) == ["demo-ng-alpha"]
        assert verify_password("password1", u.password_hash)
        prefs = db2.query(AlertPreference).filter(AlertPreference.user_id == user_id).one()
        assert prefs.quiet_hours_start == "22:00"
        assert prefs.min_surebet_roi == 0.0
        assert db2.query(Watchlist).filter(Watchlist.user_id == user_id, Watchlist.event_id == event_id).one()
        assert db2.query(FavouriteTeam).filter(FavouriteTeam.user_id == user_id, FavouriteTeam.team == "Rangers").one()
        calc = db2.query(SavedCalculation).filter(SavedCalculation.user_id == user_id).one()
        assert calc.title == "Test arb"
        assert json.loads(calc.payload)["bankroll"] == 10000
        bet = db2.query(Bet).filter(Bet.user_id == user_id).one()
        assert bet.stake == 500
        assert bet.status == "open"
        assert db2.query(Notification).filter(Notification.user_id == user_id).count() == 1
        assert db2.query(OddsSnapshot).filter(OddsSnapshot.bookmaker_id == book_id).one().decimal_odds == 2.15
        assert db2.query(OddsQuote).filter(OddsQuote.bookmaker_id == book_id).one().decimal_odds == 2.15
        stored = db2.query(Opportunity).filter(Opportunity.id == opp_id).one()
        assert stored.fingerprint == "surebet:1:1x2:90::home@demo-ng-alpha"
        assert stored.status == "active"
        assert len(stored.legs) == 1
        db2.close()
        eng2.dispose()
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def test_process_alerts_skips_known_opportunities_after_snapshot():
    """Restart must snapshot existing rows before ingest, otherwise every opp is 'new'."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        eng = _engine(path)
        Base.metadata.create_all(eng)
        Session = sessionmaker(bind=eng, autoflush=False, future=True)
        db = Session()
        book = Bookmaker(slug="alpha", name="Alpha")
        db.add(book)
        db.flush()
        ev = Event(
            canonical_key="alert-match",
            competition="NPFL",
            home="Home",
            away="Away",
            kickoff=utcnow(),
        )
        db.add(ev)
        db.flush()
        user = User(email="alerts@example.com", password_hash=hash_password("password1"))
        db.add(user)
        db.flush()
        db.add(AlertPreference(user_id=user.id, min_surebet_roi=0.0, min_value_edge=0.0))
        opp = Opportunity(
            fingerprint="surebet:alert:1x2:90::x",
            type="surebet",
            event_id=ev.id,
            market_label="1X2",
            market_type="1x2",
            period="90",
            status="active",
            theoretical_roi=0.05,
            realistic_roi=0.04,
        )
        db.add(opp)
        db.flush()
        db.add(
            OpportunityLeg(
                opportunity_id=opp.id,
                bookmaker_id=book.id,
                label="Home",
                odds=3.55,
                stake_pct=50.0,
                selection_key="home",
            )
        )
        db.commit()

        empty_prev_count = process_alerts(db, {})
        assert empty_prev_count >= 1
        after_flood = db.query(Notification).count()

        prev = snapshot_opps(db)
        skipped = process_alerts(db, prev)
        assert skipped == 0
        assert db.query(Notification).count() == after_flood

        db.close()
        eng.dispose()
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
