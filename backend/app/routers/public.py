from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.deps import get_current_user_optional
from app.intelligence.calculator import allocate_stakes, evaluate_stakes
from app.models import (
    Bookmaker,
    Event,
    IngestRun,
    Market,
    Notification,
    OddsQuote,
    OddsSnapshot,
    Opportunity,
    OpportunityLeg,
    Outcome,
    User,
    Watchlist,
)
from app.runtime import last_engine_stats, provider
from app.serialize import bookmaker_out, event_brief, iso, opportunity_out

router = APIRouter(prefix="/api")
SIMULATED = settings.data_source.strip().lower() == "simulated"
DISCLAIMER = "Simulated demo data. These are not live bookmaker prices. Sportalon is not connected."


def _active_opps(db: Session, kind: str | None = None, live: bool | None = None):
    q = (
        db.query(Opportunity)
        .options(
            joinedload(Opportunity.event),
            joinedload(Opportunity.legs).joinedload(OpportunityLeg.bookmaker),
        )
        .filter(Opportunity.status == "active")
    )
    if kind:
        q = q.filter(Opportunity.type == kind)
    if live is True:
        q = q.filter(Opportunity.is_live.is_(True))
    if live is False:
        q = q.filter(Opportunity.is_live.is_(False))
    return q


def _apply_filters(
    rows: list[Opportunity],
    competition: str | None,
    bookmaker: str | None,
    market: str | None,
    date: str | None,
    preferred_slugs: list[str] | None,
) -> list[Opportunity]:
    out = []
    for o in rows:
        if competition and (not o.event or o.event.competition != competition):
            continue
        if market and o.market_type != market:
            continue
        if date and o.event and o.event.kickoff:
            kick = o.event.kickoff
            if kick.tzinfo is None:
                kick = kick.replace(tzinfo=timezone.utc)
            if kick.date().isoformat() != date:
                continue
        slugs = {leg.bookmaker.slug for leg in o.legs if leg.bookmaker}
        if bookmaker and bookmaker not in slugs:
            continue
        if preferred_slugs and not (set(preferred_slugs) & slugs):
            continue
        out.append(o)
    return out


def _preferred_slugs(user: User | None, use_preferred: bool) -> list[str] | None:
    if not use_preferred or user is None:
        return None
    try:
        slugs = json.loads(user.preferred_bookmakers or "[]")
    except Exception:
        slugs = []
    return slugs or None


@router.get("/health")
def health(db: Session = Depends(get_db)):
    last = db.query(IngestRun).order_by(IngestRun.id.desc()).first()
    return {
        "ok": True,
        "simulated": SIMULATED,
        "data_source": settings.data_source,
        "disclaimer": DISCLAIMER if SIMULATED else None,
        "provider": provider.health(),
        "last_ingest": {
            "status": last.status if last else None,
            "finished_at": iso(last.finished_at) if last else None,
            "opportunities_found": last.opportunities_found if last else 0,
        },
    }


@router.get("/meta")
def meta(db: Session = Depends(get_db)):
    books = db.query(Bookmaker).order_by(Bookmaker.sort_order, Bookmaker.id).all()
    return {
        "app": settings.app_name,
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "data_source": settings.data_source,
        "stake_increment_ngn": settings.stake_increment_ngn,
        "bookmakers": [bookmaker_out(b) for b in books],
        "sportalon_connected": False,
    }


@router.get("/dashboard")
def dashboard(
    competition: str | None = None,
    bookmaker: str | None = None,
    market: str | None = None,
    date: str | None = None,
    live: bool | None = Query(default=None),
    preferred: bool = False,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    pref = _preferred_slugs(user, preferred)

    def take(kind: str, metric: str, n: int = 8):
        rows = _active_opps(db, kind, live).all()
        rows = _apply_filters(rows, competition, bookmaker, market, date, pref)
        key = (lambda o: o.realistic_roi) if metric == "roi" else (lambda o: o.edge)
        rows.sort(key=key, reverse=True)
        return rows[:n]

    sure = take("surebet", "roi")
    value = take("value", "edge")
    middle = take("middle", "edge")
    live_events = (
        db.query(Event).filter(Event.match_state == "live").order_by(Event.kickoff.desc()).limit(8).all()
    )
    upcoming = (
        db.query(Event)
        .filter(Event.match_state == "prematch")
        .order_by(Event.kickoff.asc())
        .limit(8)
        .all()
    )
    alerts = []
    if user:
        notes = (
            db.query(Notification)
            .filter(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(8)
            .all()
        )
        alerts = [
            {
                "id": n.id,
                "category": n.category,
                "title": n.title,
                "body": n.body,
                "read": n.read,
                "created_at": iso(n.created_at),
            }
            for n in notes
        ]
    movements = _recent_movements(db, limit=8)
    watch = []
    if user:
        for w in db.query(Watchlist).filter(Watchlist.user_id == user.id).all():
            ev = db.query(Event).filter(Event.id == w.event_id).one_or_none()
            if ev:
                watch.append(event_brief(ev))
    comps = [r[0] for r in db.query(Event.competition).distinct().all()]
    markets = [r[0] for r in db.query(Opportunity.market_type).distinct().all()]
    books = db.query(Bookmaker).order_by(Bookmaker.sort_order, Bookmaker.id).all()
    return {
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "summary": {
            "surebets": len(_apply_filters(_active_opps(db, "surebet", live).all(), competition, bookmaker, market, date, pref)),
            "value": len(_apply_filters(_active_opps(db, "value", live).all(), competition, bookmaker, market, date, pref)),
            "middles": len(_apply_filters(_active_opps(db, "middle", live).all(), competition, bookmaker, market, date, pref)),
            "live_matches": db.query(Event).filter(Event.match_state == "live").count(),
            "upcoming": db.query(Event).filter(Event.match_state == "prematch").count(),
        },
        "filters": {
            "competitions": comps,
            "markets": markets,
            "bookmakers": [bookmaker_out(b) for b in books],
        },
        "top_surebets": [opportunity_out(o, SIMULATED) for o in sure],
        "top_value": [opportunity_out(o, SIMULATED) for o in value],
        "top_middles": [opportunity_out(o, SIMULATED) for o in middle],
        "live": [event_brief(e) for e in live_events],
        "upcoming": [event_brief(e) for e in upcoming],
        "watchlist": watch,
        "movements": movements,
        "recent_alerts": alerts,
        "engine": last_engine_stats,
    }


@router.get("/opportunities")
def opportunities(
    type: str | None = Query(default=None),
    live: bool | None = Query(default=None),
    competition: str | None = None,
    bookmaker: str | None = None,
    market: str | None = None,
    date: str | None = None,
    preferred: bool = False,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
):
    kind = type if type in {"surebet", "value", "middle"} else None
    rows = _active_opps(db, kind, live).all()
    rows = _apply_filters(rows, competition, bookmaker, market, date, _preferred_slugs(user, preferred))
    if kind == "surebet":
        rows.sort(key=lambda o: o.realistic_roi, reverse=True)
    else:
        rows.sort(key=lambda o: o.edge, reverse=True)
    return {
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "count": len(rows),
        "items": [opportunity_out(o, SIMULATED) for o in rows],
    }


@router.get("/events")
def events(
    status: str = Query(default="all"),
    competition: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(Event)
    if status in {"prematch", "live", "ended"}:
        q = q.filter(Event.match_state == status)
    if competition:
        q = q.filter(Event.competition == competition)
    rows = q.order_by(Event.kickoff.asc()).all()
    comps = [r[0] for r in db.query(Event.competition).distinct().all()]
    return {
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "competitions": comps,
        "items": [event_brief(e) for e in rows],
    }


@router.get("/events/{event_id}")
def event_detail(event_id: int, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).one_or_none()
    if not ev:
        raise HTTPException(404, "Match not found")
    opps = (
        _active_opps(db)
        .filter(Opportunity.event_id == event_id)
        .all()
    )
    return {
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "event": event_brief(ev),
        "opportunities": [opportunity_out(o, SIMULATED) for o in opps],
        "odds": _event_odds(db, ev),
        "history": _event_history(db, ev, limit=80),
        "history_series": _history_series(db, ev),
    }


@router.get("/comparison")
def comparison(event_id: int, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).one_or_none()
    if not ev:
        raise HTTPException(404, "Match not found")
    return {
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "event": event_brief(ev),
        "markets": _event_odds(db, ev),
    }


@router.get("/movements")
def movements(db: Session = Depends(get_db)):
    return {"simulated": SIMULATED, "disclaimer": DISCLAIMER, "items": _recent_movements(db, 40)}


@router.get("/history/analytics")
def history_analytics(db: Session = Depends(get_db)):
    total = db.query(Opportunity).count()
    active = db.query(Opportunity).filter(Opportunity.status == "active").count()
    expired = db.query(Opportunity).filter(Opportunity.status == "expired").count()
    by_type = dict(
        db.query(Opportunity.type, func.count(Opportunity.id)).group_by(Opportunity.type).all()
    )
    avg_roi = (
        db.query(func.avg(Opportunity.realistic_roi))
        .filter(Opportunity.type == "surebet")
        .scalar()
        or 0
    )
    durations = []
    for o in db.query(Opportunity).filter(Opportunity.status == "expired").limit(200).all():
        if o.first_seen_at and o.expired_at:
            a, b = o.first_seen_at, o.expired_at
            if a.tzinfo is None:
                a = a.replace(tzinfo=timezone.utc)
            if b.tzinfo is None:
                b = b.replace(tzinfo=timezone.utc)
            durations.append((b - a).total_seconds())
    avg_dur = sum(durations) / len(durations) if durations else 0
    return {
        "simulated": SIMULATED,
        "disclaimer": DISCLAIMER,
        "totals": {"all": total, "active": active, "expired": expired, "by_type": by_type},
        "avg_surebet_realistic_roi": avg_roi,
        "avg_expired_duration_seconds": avg_dur,
        "snapshots": db.query(OddsSnapshot).count(),
        "recent": [
            opportunity_out(o, SIMULATED)
            for o in db.query(Opportunity)
            .options(joinedload(Opportunity.event), joinedload(Opportunity.legs).joinedload(OpportunityLeg.bookmaker))
            .order_by(Opportunity.last_seen_at.desc())
            .limit(25)
            .all()
        ],
        "note": "History is collected from this demo session only. Provider backfill is not available.",
        "by_type": by_type,
        "roi_points": [
            o.realistic_roi
            for o in db.query(Opportunity)
            .filter(Opportunity.type == "surebet")
            .order_by(Opportunity.first_seen_at.asc())
            .limit(40)
            .all()
        ],
    }


class CalcLeg(BaseModel):
    label: str = "Selection"
    odds: float = Field(gt=1.0)
    max_stake: float | None = None
    stake: float | None = None


class CalcIn(BaseModel):
    bankroll: float = Field(gt=0)
    increment: float | None = None
    legs: list[CalcLeg]


def _calc_out(result: dict, legs: list[CalcLeg], increment: float) -> dict:
    result["legs"] = [
        {
            "label": leg.label,
            "odds": leg.odds,
            "max_stake": leg.max_stake,
            "theoretical_stake": result["theoretical_stakes"][i],
            "stake": result["stakes"][i],
            "stake_pct": result["stake_pcts"][i],
            "payout": result["payouts"][i],
        }
        for i, leg in enumerate(legs)
    ]
    result["currency"] = "NGN"
    result["disclaimer"] = (
        "Theoretical ROI uses raw odds math. Realistic ROI applies ₦ rounding "
        f"(increment {increment}) and stake limits when provided. "
        "Manual stakes are re-evaluated after rounding. This does not place bets. "
        "Entered odds are supplied by you or by the simulated feed; they are not live bookmaker prices."
    )
    return result


@router.post("/calculator/allocate")
def calculator_allocate(body: CalcIn):
    increment = body.increment if body.increment is not None else settings.stake_increment_ngn
    result = allocate_stakes(
        [leg.odds for leg in body.legs],
        body.bankroll,
        increment,
        [leg.max_stake for leg in body.legs],
    )
    return _calc_out(result, body.legs, increment)


@router.post("/calculator/evaluate")
def calculator_evaluate(body: CalcIn):
    increment = body.increment if body.increment is not None else settings.stake_increment_ngn
    stakes = [leg.stake if leg.stake is not None else 0.0 for leg in body.legs]
    result = evaluate_stakes(
        [leg.odds for leg in body.legs],
        stakes,
        increment,
        [leg.max_stake for leg in body.legs],
    )
    return _calc_out(result, body.legs, increment)


def _event_odds(db: Session, ev: Event) -> list[dict]:
    books = {b.id: b for b in db.query(Bookmaker).all()}
    markets = db.query(Market).filter(Market.event_id == ev.id).all()
    out = []
    for m in markets:
        outcomes = db.query(Outcome).filter(Outcome.market_id == m.id).all()
        rows = []
        for oc in outcomes:
            quotes = db.query(OddsQuote).filter(OddsQuote.outcome_id == oc.id).all()
            rows.append(
                {
                    "selection_key": oc.selection_key,
                    "label": oc.label,
                    "quotes": [
                        {
                            "bookmaker": books[q.bookmaker_id].name,
                            "slug": books[q.bookmaker_id].slug,
                            "website_url": books[q.bookmaker_id].website_url,
                            "odds": q.decimal_odds,
                            "max_stake": q.max_stake,
                            "captured_at": iso(q.captured_at),
                        }
                        for q in quotes
                        if q.bookmaker_id in books
                    ],
                }
            )
        out.append(
            {
                "id": m.id,
                "market_type": m.market_type,
                "period": m.period,
                "line": m.line,
                "label": m.label,
                "status": m.status,
                "outcomes": rows,
            }
        )
    return out


def _event_history(db: Session, ev: Event, limit: int = 80) -> list[dict]:
    markets = db.query(Market).filter(Market.event_id == ev.id).all()
    outcome_ids = []
    labels = {}
    for m in markets:
        for oc in db.query(Outcome).filter(Outcome.market_id == m.id).all():
            outcome_ids.append(oc.id)
            labels[oc.id] = f"{m.label} · {oc.label}"
    if not outcome_ids:
        return []
    snaps = (
        db.query(OddsSnapshot)
        .filter(OddsSnapshot.outcome_id.in_(outcome_ids))
        .order_by(OddsSnapshot.captured_at.desc())
        .limit(limit)
        .all()
    )
    books = {b.id: b.name for b in db.query(Bookmaker).all()}
    return [
        {
            "outcome": labels.get(s.outcome_id, ""),
            "bookmaker": books.get(s.bookmaker_id, ""),
            "odds": s.decimal_odds,
            "captured_at": iso(s.captured_at),
        }
        for s in snaps
    ]


def _history_series(db: Session, ev: Event) -> list[dict]:
    snaps = list(reversed(_event_history(db, ev, limit=200)))
    grouped: dict[str, list[dict]] = {}
    for s in snaps:
        key = f"{s['bookmaker']}|{s['outcome']}"
        grouped.setdefault(key, []).append(s)
    series = []
    for key, pts in grouped.items():
        odds = [p["odds"] for p in pts]
        if not odds:
            continue
        series.append(
            {
                "key": key,
                "bookmaker": pts[0]["bookmaker"],
                "outcome": pts[0]["outcome"],
                "opening": odds[0],
                "highest": max(odds),
                "lowest": min(odds),
                "latest": odds[-1],
                "points": odds[-40:],
            }
        )
    return series


def _recent_movements(db: Session, limit: int = 8) -> list[dict]:
    books = {b.id: b.name for b in db.query(Bookmaker).all()}
    outcomes = {o.id: o for o in db.query(Outcome).all()}
    markets = {m.id: m for m in db.query(Market).all()}
    events = {e.id: e for e in db.query(Event).all()}
    snaps = db.query(OddsSnapshot).order_by(OddsSnapshot.captured_at.desc()).limit(400).all()
    grouped: dict[tuple, list] = {}
    for s in snaps:
        key = (s.outcome_id, s.bookmaker_id)
        grouped.setdefault(key, []).append(s)
    moves = []
    for (oid, bid), series in grouped.items():
        if len(series) < 2:
            continue
        newest, prev = series[0], series[1]
        delta = newest.decimal_odds - prev.decimal_odds
        if abs(delta) < 0.03:
            continue
        oc = outcomes.get(oid)
        if not oc:
            continue
        m = markets.get(oc.market_id)
        ev = events.get(m.event_id) if m else None
        if not ev:
            continue
        moves.append(
            {
                "event_id": ev.id,
                "match": f"{ev.home} vs {ev.away}",
                "market": m.label if m else "",
                "selection": oc.label,
                "bookmaker": books.get(bid, ""),
                "from_odds": prev.decimal_odds,
                "to_odds": newest.decimal_odds,
                "delta": round(delta, 3),
                "captured_at": iso(newest.captured_at),
            }
        )
    moves.sort(key=lambda x: abs(x["delta"]), reverse=True)
    return moves[:limit]
