"""Intelligence engine: scan canonical DB rows, not provider JSON."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.intelligence.fair import consensus_fair
from app.intelligence.middles import detect_ou_middle, lambda_from_over_25
from app.intelligence.surebets import detect_surebet
from app.intelligence.value import detect_value
from app.models import Bookmaker, Event, Market, OddsQuote, Opportunity, OpportunityLeg, Outcome, utcnow


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _is_stale(captured_at: datetime, is_live: bool, now: datetime) -> bool:
    captured = _aware(captured_at)
    if captured is None:
        return True
    age = (now - captured).total_seconds()
    limit = settings.live_stale_seconds if is_live else settings.prematch_stale_seconds
    return age > limit


def _fingerprint(kind: str, event_id: int, market_type: str, period: str, line, extra: str) -> str:
    line_s = "" if line is None else str(line)
    return f"{kind}:{event_id}:{market_type}:{period}:{line_s}:{extra}"


def scan_opportunities(db: Session) -> dict:
    now = utcnow()
    stats = {
        "surebets": 0,
        "value": 0,
        "middles": 0,
        "stale_rejected": 0,
        "invalid_odds_rejected": 0,
        "suspended_skipped": 0,
        "active": 0,
        "expired": 0,
        "errors": 0,
    }
    books = {b.id: b for b in db.query(Bookmaker).all()}
    slug_of = {b.id: b.slug for b in books.values()}
    events = db.query(Event).all()
    seen_fps: set[str] = set()

    for event in events:
        is_live = event.match_state == "live"
        if event.match_state == "ended":
            continue
        markets = db.query(Market).filter(Market.event_id == event.id).all()
        by_key: dict[tuple, Market] = {}
        for m in markets:
            by_key[(m.market_type, m.period, m.line)] = m

        open_markets = []
        for m in markets:
            if m.status != "open":
                stats["suspended_skipped"] += 1
                continue
            open_markets.append(m)

        packed = []
        for m in open_markets:
            outcomes = db.query(Outcome).filter(Outcome.market_id == m.id).all()
            rows = []
            complete = True
            for out in outcomes:
                quotes = (
                    db.query(OddsQuote)
                    .options(joinedload(OddsQuote.bookmaker))
                    .filter(OddsQuote.outcome_id == out.id)
                    .all()
                )
                fresh = []
                for q in quotes:
                    if _is_stale(q.captured_at, is_live, now):
                        stats["stale_rejected"] += 1
                        continue
                    try:
                        odds = float(q.decimal_odds)
                    except (TypeError, ValueError):
                        stats["invalid_odds_rejected"] += 1
                        continue
                    if not math.isfinite(odds) or odds <= 1.0:
                        stats["invalid_odds_rejected"] += 1
                        continue
                    fresh.append(
                        {
                            "slug": slug_of.get(q.bookmaker_id, ""),
                            "odds": odds,
                            "max_stake": q.max_stake,
                            "label": out.label,
                        }
                    )
                if not fresh:
                    complete = False
                rows.append({"selection_key": out.selection_key, "label": out.label, "quotes": fresh})
            if complete and rows:
                packed.append((m, rows))

        for m, rows in packed:
            try:
                sb = detect_surebet(rows, settings.min_surebet_roi, increment=settings.stake_increment_ngn)
            except Exception:
                stats["errors"] += 1
                sb = None
            if sb:
                extra = "|".join(sorted(f"{leg.selection_key}@{leg.bookmaker_slug}" for leg in sb.legs))
                fp = _fingerprint("surebet", event.id, m.market_type, m.period, m.line, extra)
                seen_fps.add(fp)
                _upsert(
                    db,
                    fp,
                    "surebet",
                    event,
                    m.market_type,
                    m.period,
                    m.label,
                    is_live,
                    sb.theoretical_roi,
                    sb.realistic_roi,
                    0.0,
                    sb.payload,
                    [
                        {
                            "slug": leg.bookmaker_slug,
                            "label": leg.label,
                            "odds": leg.odds,
                            "stake_pct": pct,
                            "selection_key": leg.selection_key,
                        }
                        for leg, pct in zip(sb.legs, sb.payload["allocation"]["stake_pcts"])
                    ],
                    books,
                )
                stats["surebets"] += 1

            try:
                values = detect_value(rows, settings.min_value_edge)
            except Exception:
                stats["errors"] += 1
                values = []
            for vb in values:
                extra = f"{vb.selection_key}@{vb.bookmaker_slug}"
                fp = _fingerprint("value", event.id, m.market_type, m.period, m.line, extra)
                seen_fps.add(fp)
                _upsert(
                    db,
                    fp,
                    "value",
                    event,
                    m.market_type,
                    m.period,
                    m.label,
                    is_live,
                    0.0,
                    0.0,
                    vb.edge,
                    {"fair_p": vb.fair_p, "odds": vb.odds},
                    [
                        {
                            "slug": vb.bookmaker_slug,
                            "label": vb.label,
                            "odds": vb.odds,
                            "stake_pct": 100.0,
                            "selection_key": vb.selection_key,
                        }
                    ],
                    books,
                )
                stats["value"] += 1

        ou_markets = [(m, rows) for m, rows in packed if m.market_type == "ou" and m.line is not None]
        lam = 2.55
        for m, rows in ou_markets:
            if m.line == 2.5:
                try:
                    book_odds = []
                    slugs = sorted({q["slug"] for r in rows for q in r["quotes"]})
                    for slug in slugs:
                        pair = []
                        ok = True
                        for sel in ("over", "under"):
                            out = next((r for r in rows if r["selection_key"] == sel), None)
                            if not out:
                                ok = False
                                break
                            q = next((x for x in out["quotes"] if x["slug"] == slug), None)
                            if not q:
                                ok = False
                                break
                            pair.append(q["odds"])
                        if ok:
                            book_odds.append(pair)
                    if book_odds:
                        fair = consensus_fair(book_odds)
                        lam = lambda_from_over_25(fair[0])
                except Exception:
                    pass
        overs = []
        unders = []
        for m, rows in ou_markets:
            over = next((r for r in rows if r["selection_key"] == "over"), None)
            under = next((r for r in rows if r["selection_key"] == "under"), None)
            if over:
                for q in over["quotes"]:
                    overs.append({**q, "line": m.line, "market": m})
            if under:
                for q in under["quotes"]:
                    unders.append({**q, "line": m.line, "market": m})
        try:
            mids = []
            for oq in overs:
                for uq in unders:
                    mids.extend(
                        detect_ou_middle(
                            [oq],
                            [uq],
                            float(oq["line"]),
                            float(uq["line"]),
                            lam,
                            settings.min_middle_ev,
                        )
                    )
        except Exception:
            stats["errors"] += 1
            mids = []
        best_by = {}
        for mid in mids:
            key = (mid.over_book, mid.under_book, mid.over_line, mid.under_line)
            if key not in best_by or mid.ev > best_by[key].ev:
                best_by[key] = mid
        for mid in best_by.values():
            extra = f"{mid.over_book}:{mid.over_line}|{mid.under_book}:{mid.under_line}"
            fp = _fingerprint("middle", event.id, "ou", "90", f"{mid.over_line}-{mid.under_line}", extra)
            seen_fps.add(fp)
            _upsert(
                db,
                fp,
                "middle",
                event,
                "ou",
                "90",
                mid.market_label,
                is_live,
                0.0,
                0.0,
                mid.ev,
                {
                    "win_goals": mid.win_goals,
                    "both_win_p": mid.both_win_p,
                    "lambda": lam,
                    "ev": mid.ev,
                },
                [
                    {
                        "slug": mid.over_book,
                        "label": mid.over_label,
                        "odds": mid.over_odds,
                        "stake_pct": 50.0,
                        "selection_key": "over",
                    },
                    {
                        "slug": mid.under_book,
                        "label": mid.under_label,
                        "odds": mid.under_odds,
                        "stake_pct": 50.0,
                        "selection_key": "under",
                    },
                ],
                books,
            )
            stats["middles"] += 1

    active = db.query(Opportunity).filter(Opportunity.status == "active").all()
    for opp in active:
        if opp.fingerprint not in seen_fps:
            opp.status = "expired"
            opp.expired_at = now
            stats["expired"] += 1
        else:
            stats["active"] += 1
    db.flush()
    return stats


def _upsert(
    db: Session,
    fp: str,
    kind: str,
    event: Event,
    market_type: str,
    period: str,
    market_label: str,
    is_live: bool,
    theoretical_roi: float,
    realistic_roi: float,
    edge: float,
    payload: dict,
    legs: list[dict],
    books: dict,
) -> Opportunity:
    now = utcnow()
    slug_to_id = {b.slug: b.id for b in books.values()}
    fallback_book = next(iter(books))
    existing = db.query(Opportunity).filter(Opportunity.fingerprint == fp).one_or_none()
    if existing:
        existing.status = "active"
        existing.theoretical_roi = theoretical_roi
        existing.realistic_roi = realistic_roi
        existing.edge = edge
        existing.payload = json.dumps(payload)
        existing.last_seen_at = now
        existing.expired_at = None
        existing.is_live = is_live
        existing.market_label = market_label
        existing.market_type = market_type
        existing.period = period
        db.query(OpportunityLeg).filter(OpportunityLeg.opportunity_id == existing.id).delete(synchronize_session=False)
        for leg in legs:
            db.add(
                OpportunityLeg(
                    opportunity_id=existing.id,
                    bookmaker_id=slug_to_id.get(leg["slug"], fallback_book),
                    label=leg["label"],
                    odds=leg["odds"],
                    stake_pct=leg["stake_pct"],
                    selection_key=leg["selection_key"],
                )
            )
        return existing
    opp = Opportunity(
        fingerprint=fp,
        type=kind,
        event_id=event.id,
        market_label=market_label,
        market_type=market_type,
        period=period,
        is_live=is_live,
        status="active",
        theoretical_roi=theoretical_roi,
        realistic_roi=realistic_roi,
        edge=edge,
        payload=json.dumps(payload),
        first_seen_at=now,
        last_seen_at=now,
    )
    db.add(opp)
    db.flush()
    for leg in legs:
        db.add(
            OpportunityLeg(
                opportunity_id=opp.id,
                bookmaker_id=slug_to_id.get(leg["slug"], fallback_book),
                label=leg["label"],
                odds=leg["odds"],
                stake_pct=leg["stake_pct"],
                selection_key=leg["selection_key"],
            )
        )
    return opp
