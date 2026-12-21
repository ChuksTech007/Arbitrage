"""Generate in-app notifications from opportunity lifecycle. Duplicate suppression."""

from __future__ import annotations

import json
from datetime import timedelta

from sqlalchemy.orm import Session, joinedload

from app.models import AlertPreference, Notification, Opportunity, OpportunityLeg, User, utcnow

MEANINGFUL_ROI_DELTA = 0.005  # 0.5 percentage points
MEANINGFUL_ODDS_DELTA = 0.05


def default_prefs(user_id: int) -> AlertPreference:
    return AlertPreference(user_id=user_id)


def _in_quiet_hours(prefs: AlertPreference) -> bool:
    if not prefs.quiet_hours_start or not prefs.quiet_hours_end:
        return False
    # Quiet hours are interpreted in Africa/Lagos (UTC+1). Fallback: UTC+1 clock.
    now = utcnow() + timedelta(hours=1)
    hhmm = now.strftime("%H:%M")
    start, end = prefs.quiet_hours_start, prefs.quiet_hours_end
    if start <= end:
        return start <= hhmm < end
    return hhmm >= start or hhmm < end


def _category_for(kind: str, change: str) -> str:
    if change == "new":
        return {"surebet": "new_surebet", "value": "new_value", "middle": "new_middle"}.get(kind, "new_surebet")
    return change


def _passes_prefs(opp: Opportunity, prefs: AlertPreference) -> bool:
    types = json.loads(prefs.types or "[]")
    if opp.type not in types:
        return False
    if prefs.timing == "live" and not opp.is_live:
        return False
    if prefs.timing == "prematch" and opp.is_live:
        return False
    if opp.type == "surebet" and max(opp.theoretical_roi, opp.realistic_roi) < prefs.min_surebet_roi:
        return False
    if opp.type == "value" and opp.edge < prefs.min_value_edge:
        return False
    if opp.type == "middle" and opp.edge < prefs.min_middle_ev:
        return False
    slugs = json.loads(prefs.bookmaker_slugs or "[]")
    if slugs:
        leg_slugs = {leg.bookmaker.slug for leg in opp.legs if leg.bookmaker}
        if not (set(slugs) & leg_slugs):
            return False
    return True


def _notify(db: Session, user: User, prefs: AlertPreference, opp: Opportunity, change: str, body: str) -> None:
    if not prefs.in_app:
        return
    if _in_quiet_hours(prefs):
        return
    categories = json.loads(prefs.categories or "[]")
    cat = _category_for(opp.type, change)
    if cat not in categories:
        return
    fp = f"{user.id}:{opp.fingerprint}:{change}:{round(opp.realistic_roi + opp.edge, 4)}"
    recent = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.fingerprint == fp)
        .order_by(Notification.created_at.desc())
        .first()
    )
    if recent:
        return
    title = {
        "new": f"New {opp.type}",
        "improved": f"Improved {opp.type}",
        "reduced": f"Reduced {opp.type}",
        "expired": f"Expired {opp.type}",
        "reappearing": f"Reappearing {opp.type}",
    }.get(change, f"{opp.type} update")
    db.add(
        Notification(
            user_id=user.id,
            category=cat,
            title=title,
            body=body,
            fingerprint=fp,
            opportunity_id=opp.id,
        )
    )


def process_alerts(db: Session, previous: dict[str, dict]) -> int:
    """previous maps fingerprint -> {status, metric, last_seen} from the prior cycle."""
    created = 0
    users = db.query(User).all()
    if not users:
        return 0
    opps = (
        db.query(Opportunity)
        .options(joinedload(Opportunity.legs).joinedload(OpportunityLeg.bookmaker), joinedload(Opportunity.event))
        .all()
    )
    current = {o.fingerprint: o for o in opps}
    for user in users:
        prefs = db.query(AlertPreference).filter(AlertPreference.user_id == user.id).one_or_none()
        if prefs is None:
            prefs = default_prefs(user.id)
            db.add(prefs)
            db.flush()
        for fp, opp in current.items():
            if not _passes_prefs(opp, prefs):
                continue
            prev = previous.get(fp)
            metric = opp.realistic_roi if opp.type == "surebet" else opp.edge
            event_label = f"{opp.event.home} vs {opp.event.away}" if opp.event else "match"
            if prev is None and opp.status == "active":
                _notify(db, user, prefs, opp, "new", f"{event_label} · {opp.market_label}")
                created += 1
            elif prev and prev.get("status") == "expired" and opp.status == "active":
                _notify(db, user, prefs, opp, "reappearing", f"{event_label} · {opp.market_label}")
                created += 1
            elif prev and opp.status == "active":
                delta = metric - float(prev.get("metric") or 0)
                if delta >= MEANINGFUL_ROI_DELTA:
                    _notify(db, user, prefs, opp, "improved", f"{event_label} moved +{delta:.2%}")
                    created += 1
                elif delta <= -MEANINGFUL_ROI_DELTA:
                    _notify(db, user, prefs, opp, "reduced", f"{event_label} moved {delta:.2%}")
                    created += 1
            elif opp.status == "expired" and prev and prev.get("status") == "active":
                _notify(db, user, prefs, opp, "expired", f"{event_label} is no longer valid")
                created += 1
    db.commit()
    return created


def snapshot_opps(db: Session) -> dict[str, dict]:
    out = {}
    for o in db.query(Opportunity).all():
        metric = o.realistic_roi if o.type == "surebet" else o.edge
        out[o.fingerprint] = {"status": o.status, "metric": metric}
    return out
