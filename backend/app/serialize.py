from __future__ import annotations

import json
from datetime import datetime, timezone

from app.models import Bookmaker, Event, Opportunity, utcnow


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def event_brief(ev: Event) -> dict:
    return {
        "id": ev.id,
        "canonical_key": ev.canonical_key,
        "competition": ev.competition,
        "home": ev.home,
        "away": ev.away,
        "kickoff": iso(ev.kickoff),
        "match_state": ev.match_state,
        "minute": ev.minute,
        "home_score": ev.home_score,
        "away_score": ev.away_score,
        "last_events": json.loads(ev.last_events or "[]"),
    }


def opportunity_out(opp: Opportunity, simulated: bool = True) -> dict:
    flags = []
    if simulated:
        flags.append("simulated")
    if opp.is_live:
        flags.append("live")
    if opp.status != "active":
        flags.append(opp.status)
    last = opp.last_seen_at
    age = None
    if last is not None:
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        age = max(0, int((utcnow() - last).total_seconds()))
    return {
        "id": opp.id,
        "type": opp.type,
        "status": opp.status,
        "is_live": opp.is_live,
        "market_label": opp.market_label,
        "market_type": opp.market_type,
        "period": opp.period,
        "theoretical_roi": opp.theoretical_roi,
        "realistic_roi": opp.realistic_roi,
        "edge": opp.edge,
        "payload": json.loads(opp.payload or "{}"),
        "first_seen_at": iso(opp.first_seen_at),
        "last_seen_at": iso(opp.last_seen_at),
        "expired_at": iso(opp.expired_at),
        "age_seconds": age,
        "risk_flags": flags,
        "event": event_brief(opp.event) if opp.event else None,
        "legs": [
            {
                "bookmaker": leg.bookmaker.name if leg.bookmaker else "",
                "slug": leg.bookmaker.slug if leg.bookmaker else "",
                "website_url": leg.bookmaker.website_url if leg.bookmaker else "",
                "label": leg.label,
                "odds": leg.odds,
                "stake_pct": leg.stake_pct,
                "selection_key": leg.selection_key,
            }
            for leg in opp.legs
        ],
        "disclaimer": "Simulated demo data. Not live bookmaker prices." if simulated else None,
    }


def bookmaker_out(b: Bookmaker) -> dict:
    return {
        "id": b.id,
        "slug": b.slug,
        "name": b.name,
        "country": b.country,
        "website_url": b.website_url,
        "enabled": b.enabled,
    }
