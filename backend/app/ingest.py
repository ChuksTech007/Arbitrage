"""Persist a canonical provider snapshot, then run the intelligence engine."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.intelligence.engine import scan_opportunities
from app.models import (
    AppLog,
    Bookmaker,
    Event,
    IngestRun,
    Market,
    OddsQuote,
    OddsSnapshot,
    Outcome,
    utcnow,
)
from app.providers.base import ProviderSnapshot


def _aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def persist_snapshot(db: Session, snap: ProviderSnapshot) -> dict:
    quotes_stored = 0
    for b in snap.bookmakers:
        row = db.query(Bookmaker).filter(Bookmaker.slug == b.slug).one_or_none()
        if row is None:
            row = Bookmaker(slug=b.slug, name=b.name, country=b.country, website_url=b.website_url, enabled=True)
            db.add(row)
            db.flush()
        else:
            row.name = b.name
            row.website_url = b.website_url
            row.enabled = True

    books = {x.slug: x for x in db.query(Bookmaker).all()}

    for ev in snap.events:
        row = db.query(Event).filter(Event.canonical_key == ev.canonical_key).one_or_none()
        if row is None:
            row = Event(
                canonical_key=ev.canonical_key,
                sport=ev.sport,
                competition=ev.competition,
                home=ev.home,
                away=ev.away,
                kickoff=_aware(ev.kickoff),
            )
            db.add(row)
            db.flush()
        row.competition = ev.competition
        row.home = ev.home
        row.away = ev.away
        row.kickoff = _aware(ev.kickoff)
        row.match_state = ev.match_state
        row.minute = ev.minute
        row.home_score = ev.home_score
        row.away_score = ev.away_score
        row.last_events = json.dumps(ev.last_events)
        row.updated_at = utcnow()

        for m in ev.markets:
            market = (
                db.query(Market)
                .filter(
                    Market.event_id == row.id,
                    Market.market_type == m.market_type,
                    Market.period == m.period,
                    Market.line == m.line,
                )
                .one_or_none()
            )
            if market is None:
                market = Market(
                    event_id=row.id,
                    market_type=m.market_type,
                    period=m.period,
                    line=m.line,
                    label=m.label,
                    status=m.status,
                )
                db.add(market)
                db.flush()
            else:
                market.label = m.label
                market.status = m.status

            for out in m.outcomes:
                outcome = (
                    db.query(Outcome)
                    .filter(Outcome.market_id == market.id, Outcome.selection_key == out.selection_key)
                    .one_or_none()
                )
                if outcome is None:
                    outcome = Outcome(market_id=market.id, selection_key=out.selection_key, label=out.label)
                    db.add(outcome)
                    db.flush()
                else:
                    outcome.label = out.label

                for q in out.quotes:
                    book = books.get(q.bookmaker_slug)
                    if book is None:
                        continue
                    existing = (
                        db.query(OddsQuote)
                        .filter(OddsQuote.outcome_id == outcome.id, OddsQuote.bookmaker_id == book.id)
                        .one_or_none()
                    )
                    captured = _aware(q.captured_at)
                    changed = existing is None or abs(existing.decimal_odds - q.decimal_odds) >= 0.001
                    if existing is None:
                        existing = OddsQuote(
                            outcome_id=outcome.id,
                            bookmaker_id=book.id,
                            decimal_odds=q.decimal_odds,
                            captured_at=captured,
                            max_stake=q.max_stake,
                        )
                        db.add(existing)
                    else:
                        existing.decimal_odds = q.decimal_odds
                        existing.captured_at = captured
                        existing.max_stake = q.max_stake
                    quotes_stored += 1
                    if changed:
                        db.add(
                            OddsSnapshot(
                                outcome_id=outcome.id,
                                bookmaker_id=book.id,
                                decimal_odds=q.decimal_odds,
                                captured_at=captured,
                            )
                        )
    return {"quotes_stored": quotes_stored, "events": len(snap.events)}


def run_ingest_cycle(db: Session, provider) -> IngestRun:
    run = IngestRun(provider=provider.name, status="running")
    db.add(run)
    db.flush()
    try:
        snap = provider.fetch()
        persisted = persist_snapshot(db, snap)
        stats = scan_opportunities(db)
        run.finished_at = utcnow()
        run.status = "ok"
        run.records_in = persisted["events"]
        run.quotes_stored = persisted["quotes_stored"]
        run.stale_rejected = stats.get("stale_rejected", 0)
        run.opportunities_found = stats.get("surebets", 0) + stats.get("value", 0) + stats.get("middles", 0)
        run.errors = stats.get("errors", 0)
        run.message = json.dumps({"engine": stats, "simulated": snap.simulated})
        db.commit()
        return run
    except Exception as exc:
        db.rollback()
        run = IngestRun(
            provider=getattr(provider, "name", "unknown"),
            status="error",
            finished_at=utcnow(),
            errors=1,
            message=str(exc)[:2000],
        )
        db.add(run)
        db.add(AppLog(level="error", source="ingest", message=str(exc)[:2000]))
        db.commit()
        return run
