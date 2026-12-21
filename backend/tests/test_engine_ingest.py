from tests.isolate_db import ensure_isolated

ensure_isolated()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.ingest import persist_snapshot
from app.intelligence.engine import scan_opportunities
from app.models import Event, Opportunity
from app.providers.simulated import SimulatedProvider
from app.providers.sportalon import SportalonProvider
from app.providers.base import ProviderNotConfigured


def _session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, future=True)()


def test_simulated_snapshot_has_two_books_and_live():
    snap = SimulatedProvider().fetch()
    assert snap.simulated is True
    assert len(snap.bookmakers) >= 2
    assert any(e.match_state == "live" for e in snap.events)
    assert any(e.match_state == "prematch" for e in snap.events)
    assert all(e.sport == "football" for e in snap.events)


def test_engine_finds_forced_opportunities():
    db = _session()
    provider = SimulatedProvider()
    snap = provider.fetch()
    persist_snapshot(db, snap)
    stats = scan_opportunities(db)
    db.commit()
    types = {row.type for row in db.query(Opportunity).filter(Opportunity.status == "active").all()}
    assert stats["surebets"] >= 1
    assert stats["value"] >= 1
    assert stats["middles"] >= 1
    assert "surebet" in types
    assert "value" in types
    assert "middle" in types
    live_events = db.query(Event).filter(Event.match_state == "live").count()
    assert live_events >= 1


def test_simulated_live_recycles_after_full_time():
    provider = SimulatedProvider()
    for _ in range(250):
        provider._advance_live()
    live = [ev for ev in provider._state if ev["state"] == "live"]
    assert live, "demo live fixtures must recycle at 90' so the feed stays live"
    assert all(ev["minute"] < 90 for ev in live)


def test_sportalon_stub_is_not_configured():
    p = SportalonProvider()
    health = p.health()
    assert health["status"] == "not_configured"
    assert health["commercially_verified"] is False
    try:
        p.fetch()
        assert False, "Sportalon stub must not fetch"
    except ProviderNotConfigured:
        pass
