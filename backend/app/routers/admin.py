from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import require_admin
from app.models import AppLog, Event, IngestRun, Notification, Opportunity, User, utcnow
from app.providers.sportalon import SportalonProvider
from app.runtime import last_engine_stats, provider
from app.serialize import iso

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
SIMULATED = settings.data_source.strip().lower() == "simulated"


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    last = db.query(IngestRun).order_by(IngestRun.id.desc()).first()
    return {
        "simulated": SIMULATED,
        "disclaimer": "Admin figures are from the simulated provider until Sportalon is connected.",
        "users": db.query(User).count(),
        "events": db.query(Event).count(),
        "live_events": db.query(Event).filter(Event.match_state == "live").count(),
        "active_opportunities": db.query(Opportunity).filter(Opportunity.status == "active").count(),
        "notifications": db.query(Notification).count(),
        "last_ingest": _run_out(last),
        "engine": last_engine_stats,
        "data_source": settings.data_source,
        "sportalon": SportalonProvider().health(),
    }


@router.get("/provider")
def provider_monitor():
    health = provider.health()
    stub = SportalonProvider().health()
    return {
        "simulated": True,
        "disclaimer": "Provider monitoring uses the simulated adapter. Sportalon is a stub.",
        "active_provider": health,
        "sportalon_stub": stub,
        "secrets_exposed": False,
        "note": "API keys are never shown in this panel.",
    }


@router.get("/ingestion")
def ingestion(db: Session = Depends(get_db)):
    runs = db.query(IngestRun).order_by(IngestRun.id.desc()).limit(25).all()
    return {
        "simulated": SIMULATED,
        "disclaimer": "Ingest runs are produced by the simulated poller.",
        "poll_interval_seconds": settings.poll_interval_seconds,
        "prematch_stale_seconds": settings.prematch_stale_seconds,
        "live_stale_seconds": settings.live_stale_seconds,
        "runs": [_run_out(r) for r in runs],
    }


@router.get("/engine")
def engine_monitor(db: Session = Depends(get_db)):
    by_type = dict(
        db.query(Opportunity.type, func.count(Opportunity.id))
        .filter(Opportunity.status == "active")
        .group_by(Opportunity.type)
        .all()
    )
    return {
        "simulated": SIMULATED,
        "disclaimer": "Engine stats come from our detectors on canonical rows, not a provider opportunity feed.",
        "last_scan": last_engine_stats,
        "active_by_type": by_type,
        "expired": db.query(Opportunity).filter(Opportunity.status == "expired").count(),
        "fair_model": "Multiplicative de-vig of consensus bookmaker odds",
        "min_surebet_roi": settings.min_surebet_roi,
        "min_value_edge": settings.min_value_edge,
        "min_middle_ev": settings.min_middle_ev,
    }


@router.get("/notifications")
def notifications_monitor(db: Session = Depends(get_db)):
    total = db.query(Notification).count()
    unread = db.query(Notification).filter(Notification.read.is_(False)).count()
    by_cat = dict(db.query(Notification.category, func.count(Notification.id)).group_by(Notification.category).all())
    return {
        "simulated": SIMULATED,
        "disclaimer": "In-app delivery only. Telegram and email are not sent in this demo.",
        "total": total,
        "unread": unread,
        "by_category": by_cat,
        "channels": {
            "in_app": "implemented",
            "telegram": "optional, not delivered (connect flag only)",
            "email": "optional, not delivered (verify flag only)",
        },
    }


@router.get("/logs")
def logs(db: Session = Depends(get_db)):
    rows = db.query(AppLog).order_by(AppLog.id.desc()).limit(100).all()
    failed = db.query(IngestRun).filter(IngestRun.status == "error").order_by(IngestRun.id.desc()).limit(20).all()
    return {
        "simulated": SIMULATED,
        "items": [
            {"id": r.id, "created_at": iso(r.created_at), "level": r.level, "source": r.source, "message": r.message}
            for r in rows
        ],
        "failed_jobs": [_run_out(r) for r in failed],
    }


def _run_out(r: IngestRun | None) -> dict | None:
    if r is None:
        return None
    return {
        "id": r.id,
        "started_at": iso(r.started_at),
        "finished_at": iso(r.finished_at),
        "status": r.status,
        "provider": r.provider,
        "records_in": r.records_in,
        "quotes_stored": r.quotes_stored,
        "stale_rejected": r.stale_rejected,
        "opportunities_found": r.opportunities_found,
        "errors": r.errors,
        "message": r.message[:500] if r.message else "",
    }
