from __future__ import annotations

import json
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.alerts import default_prefs
from app.database import get_db
from app.deps import require_user
from app.models import (
    AlertPreference,
    Bet,
    Event,
    FavouriteTeam,
    Notification,
    SavedCalculation,
    User,
    Watchlist,
)
from app.security import create_token, hash_password, verify_password
from app.serialize import event_brief, iso

router = APIRouter(prefix="/api")


class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8)


class LoginIn(BaseModel):
    email: str
    password: str


class PrefsIn(BaseModel):
    in_app: bool | None = None
    immediate: bool | None = None
    telegram: bool | None = None
    email: bool | None = None
    grouped_summaries: bool | None = None
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    min_surebet_roi: float | None = None
    min_value_edge: float | None = None
    min_middle_ev: float | None = None
    types: list[str] | None = None
    categories: list[str] | None = None
    timing: str | None = None
    bookmaker_slugs: list[str] | None = None


class SettingsIn(BaseModel):
    preferred_theme: str | None = None
    preferred_bookmakers: list[str] | None = None
    telegram_connected: bool | None = None
    email_verified: bool | None = None


class BetIn(BaseModel):
    event_label: str
    bookmaker: str
    market: str
    selection: str
    odds: float = Field(gt=1.0)
    stake: float = Field(gt=0)
    notes: str = ""


class CalcSaveIn(BaseModel):
    title: str
    payload: dict


def _email_ok(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip(), re.I))


@router.post("/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if not _email_ok(email):
        raise HTTPException(400, "Enter a valid email")
    if db.query(User).filter(User.email == email).one_or_none():
        raise HTTPException(400, "Email already registered")
    user = User(email=email, password_hash=hash_password(body.password), is_admin=False)
    db.add(user)
    db.flush()
    db.add(default_prefs(user.id))
    db.commit()
    token = create_token(user.id, user.is_admin)
    return {"token": token, "user": _user_out(user)}


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    user = db.query(User).filter(User.email == email).one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"token": create_token(user.id, user.is_admin), "user": _user_out(user, db)}


@router.get("/auth/me")
def me(user: User = Depends(require_user), db: Session = Depends(get_db)):
    return _user_out(user, db)


@router.put("/account/settings")
def update_settings(body: SettingsIn, user: User = Depends(require_user), db: Session = Depends(get_db)):
    if body.preferred_theme in {"dark", "light"}:
        user.preferred_theme = body.preferred_theme
    if body.preferred_bookmakers is not None:
        user.preferred_bookmakers = json.dumps(body.preferred_bookmakers)
    if body.telegram_connected is not None:
        user.telegram_connected = body.telegram_connected
        if not body.telegram_connected:
            prefs = db.query(AlertPreference).filter(AlertPreference.user_id == user.id).one_or_none()
            if prefs:
                prefs.telegram = False
    if body.email_verified is not None:
        # Demo-only self-verify. Real email verification is not wired.
        user.email_verified = body.email_verified
        if not body.email_verified:
            prefs = db.query(AlertPreference).filter(AlertPreference.user_id == user.id).one_or_none()
            if prefs:
                prefs.email = False
    db.commit()
    return _user_out(user, db)


@router.get("/account/alerts")
def get_alerts(user: User = Depends(require_user), db: Session = Depends(get_db)):
    prefs = db.query(AlertPreference).filter(AlertPreference.user_id == user.id).one_or_none()
    if prefs is None:
        prefs = default_prefs(user.id)
        db.add(prefs)
        db.commit()
    notes = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(100)
        .all()
    )
    return {"preferences": _prefs_out(prefs), "notifications": [_note_out(n) for n in notes]}


@router.put("/account/alerts")
def update_alerts(body: PrefsIn, user: User = Depends(require_user), db: Session = Depends(get_db)):
    prefs = db.query(AlertPreference).filter(AlertPreference.user_id == user.id).one_or_none()
    if prefs is None:
        prefs = default_prefs(user.id)
        db.add(prefs)
        db.flush()
    data = body.model_dump(exclude_unset=True)
    if data.get("telegram") and not user.telegram_connected:
        raise HTTPException(400, "Connect Telegram in Settings before enabling Telegram alerts")
    if data.get("email") and not user.email_verified:
        raise HTTPException(400, "Verify your email in Settings before enabling email alerts")
    for key, val in data.items():
        if key in {"types", "categories", "bookmaker_slugs"} and val is not None:
            setattr(prefs, key, json.dumps(val))
        elif val is not None or key in {"quiet_hours_start", "quiet_hours_end"}:
            setattr(prefs, key, val)
    db.commit()
    return _prefs_out(prefs)


@router.post("/account/notifications/{note_id}/read")
def read_note(note_id: int, user: User = Depends(require_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == note_id, Notification.user_id == user.id).one_or_none()
    if not n:
        raise HTTPException(404, "Not found")
    n.read = True
    db.commit()
    return {"ok": True}


@router.post("/account/notifications/read-all")
def read_all(user: User = Depends(require_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.read.is_(False)).update({"read": True})
    db.commit()
    return {"ok": True}


@router.get("/account/watchlist")
def get_watchlist(user: User = Depends(require_user), db: Session = Depends(get_db)):
    rows = db.query(Watchlist).filter(Watchlist.user_id == user.id).all()
    events = []
    for w in rows:
        ev = db.query(Event).filter(Event.id == w.event_id).one_or_none()
        if ev:
            events.append(event_brief(ev))
    favs = db.query(FavouriteTeam).filter(FavouriteTeam.user_id == user.id).all()
    return {"events": events, "teams": [f.team for f in favs]}


@router.post("/account/watchlist/{event_id}")
def add_watch(event_id: int, user: User = Depends(require_user), db: Session = Depends(get_db)):
    if not db.query(Event).filter(Event.id == event_id).one_or_none():
        raise HTTPException(404, "Match not found")
    existing = (
        db.query(Watchlist).filter(Watchlist.user_id == user.id, Watchlist.event_id == event_id).one_or_none()
    )
    if existing is None:
        db.add(Watchlist(user_id=user.id, event_id=event_id))
        db.commit()
    return {"ok": True}


@router.delete("/account/watchlist/{event_id}")
def remove_watch(event_id: int, user: User = Depends(require_user), db: Session = Depends(get_db)):
    db.query(Watchlist).filter(Watchlist.user_id == user.id, Watchlist.event_id == event_id).delete()
    db.commit()
    return {"ok": True}


@router.post("/account/favourites")
def add_fav(body: dict, user: User = Depends(require_user), db: Session = Depends(get_db)):
    team = str(body.get("team") or "").strip()
    if not team:
        raise HTTPException(400, "Team required")
    if db.query(FavouriteTeam).filter(FavouriteTeam.user_id == user.id, FavouriteTeam.team == team).one_or_none() is None:
        db.add(FavouriteTeam(user_id=user.id, team=team))
        db.commit()
    return {"ok": True, "team": team}


@router.delete("/account/favourites/{team}")
def del_fav(team: str, user: User = Depends(require_user), db: Session = Depends(get_db)):
    db.query(FavouriteTeam).filter(FavouriteTeam.user_id == user.id, FavouriteTeam.team == team).delete()
    db.commit()
    return {"ok": True}


@router.get("/account/bets")
def list_bets(user: User = Depends(require_user), db: Session = Depends(get_db)):
    rows = db.query(Bet).filter(Bet.user_id == user.id).order_by(Bet.created_at.desc()).all()
    return {
        "items": [
            {
                "id": b.id,
                "event_label": b.event_label,
                "bookmaker": b.bookmaker,
                "market": b.market,
                "selection": b.selection,
                "odds": b.odds,
                "stake": b.stake,
                "status": b.status,
                "notes": b.notes,
                "created_at": iso(b.created_at),
            }
            for b in rows
        ]
    }


@router.post("/account/bets")
def add_bet(body: BetIn, user: User = Depends(require_user), db: Session = Depends(get_db)):
    b = Bet(user_id=user.id, **body.model_dump())
    db.add(b)
    db.commit()
    return {"ok": True, "id": b.id}


@router.post("/account/bets/{bet_id}/status")
def bet_status(bet_id: int, body: dict, user: User = Depends(require_user), db: Session = Depends(get_db)):
    b = db.query(Bet).filter(Bet.id == bet_id, Bet.user_id == user.id).one_or_none()
    if not b:
        raise HTTPException(404, "Not found")
    status = str(body.get("status") or "")
    if status not in {"open", "won", "lost", "void", "push"}:
        raise HTTPException(400, "Invalid status")
    b.status = status
    db.commit()
    return {"ok": True}


@router.get("/account/calculations")
def list_calcs(user: User = Depends(require_user), db: Session = Depends(get_db)):
    rows = db.query(SavedCalculation).filter(SavedCalculation.user_id == user.id).order_by(SavedCalculation.id.desc()).all()
    return {
        "items": [
            {"id": c.id, "title": c.title, "payload": json.loads(c.payload), "created_at": iso(c.created_at)}
            for c in rows
        ]
    }


@router.post("/account/calculations")
def save_calc(body: CalcSaveIn, user: User = Depends(require_user), db: Session = Depends(get_db)):
    row = SavedCalculation(user_id=user.id, title=body.title[:128], payload=json.dumps(body.payload))
    db.add(row)
    db.commit()
    return {"ok": True, "id": row.id}


def _user_out(user: User, db: Session | None = None) -> dict:
    unread = 0
    if db is not None:
        unread = db.query(Notification).filter(Notification.user_id == user.id, Notification.read.is_(False)).count()
    return {
        "id": user.id,
        "email": user.email,
        "is_admin": user.is_admin,
        "preferred_theme": user.preferred_theme,
        "preferred_bookmakers": json.loads(user.preferred_bookmakers or "[]"),
        "telegram_connected": user.telegram_connected,
        "email_verified": user.email_verified,
        "unread_notifications": unread,
    }


def _prefs_out(p: AlertPreference) -> dict:
    return {
        "in_app": p.in_app,
        "immediate": p.immediate,
        "telegram": p.telegram,
        "email": p.email,
        "grouped_summaries": p.grouped_summaries,
        "quiet_hours_start": p.quiet_hours_start,
        "quiet_hours_end": p.quiet_hours_end,
        "min_surebet_roi": p.min_surebet_roi,
        "min_value_edge": p.min_value_edge,
        "min_middle_ev": p.min_middle_ev,
        "types": json.loads(p.types or "[]"),
        "categories": json.loads(p.categories or "[]"),
        "timing": p.timing,
        "bookmaker_slugs": json.loads(p.bookmaker_slugs or "[]"),
    }


def _note_out(n: Notification) -> dict:
    return {
        "id": n.id,
        "category": n.category,
        "title": n.title,
        "body": n.body,
        "read": n.read,
        "opportunity_id": n.opportunity_id,
        "created_at": iso(n.created_at),
    }
