from __future__ import annotations

import asyncio
import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.alerts import process_alerts, snapshot_opps
from app.config import DEFAULT_DB, ROOT, production_config_errors, settings
from app.database import Base, SessionLocal, engine
from app.ingest import run_ingest_cycle
from app.models import AlertPreference, AppLog, Bookmaker, User
from app.providers import get_provider
from app.routers import account, admin, public
from app.runtime import ws_clients
from app import runtime
from app.security import hash_password, verify_password

ADMIN_CREDENTIALS_FILE = ROOT / "data" / "admin-credentials.txt"


def _uses_demo_sqlite() -> bool:
    url = settings.database_url.replace("\\", "/").lower()
    demo = DEFAULT_DB.resolve().as_posix().replace("\\", "/").lower()
    return demo in url


def _write_admin_credentials(email: str, password: str) -> Path:
    ADMIN_CREDENTIALS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ADMIN_CREDENTIALS_FILE.write_text(
        "# Local administrator account for this machine.\n"
        "# This file is not served by the API or the web UI. Do not commit it.\n"
        f"email={email}\n"
        f"password={password}\n",
        encoding="utf-8",
    )
    try:
        os.chmod(ADMIN_CREDENTIALS_FILE, 0o600)
    except OSError:
        pass
    return ADMIN_CREDENTIALS_FILE


def seed(db: Session) -> None:
    books = json.loads(settings.bookmakers_json)
    for i, row in enumerate(books):
        existing = db.query(Bookmaker).filter(Bookmaker.slug == row["slug"]).one_or_none()
        if existing is None:
            db.add(
                Bookmaker(
                    slug=row["slug"],
                    name=row["name"],
                    country=row.get("country", "NG"),
                    website_url=row.get("website_url", ""),
                    enabled=True,
                    sort_order=i,
                )
            )
    email = (settings.admin_email or "admin@localhost").strip().lower()
    env_password = (settings.admin_password or "").strip()
    admin = db.query(User).filter(User.email == email).one_or_none()
    if admin is None:
        password = env_password or secrets.token_urlsafe(18)
        admin = User(
            email=email,
            password_hash=hash_password(password),
            is_admin=True,
            email_verified=True,
        )
        db.add(admin)
        db.flush()
        db.add(AlertPreference(user_id=admin.id))
        if _uses_demo_sqlite():
            path = _write_admin_credentials(email, password)
            print(f"Local admin account created. Credentials written to {path}", flush=True)
    else:
        admin.is_admin = True
        if env_password and not verify_password(env_password, admin.password_hash):
            admin.password_hash = hash_password(env_password)
            if _uses_demo_sqlite():
                path = _write_admin_credentials(email, env_password)
                print(f"Local admin password updated from ADMIN_PASSWORD. Credentials written to {path}", flush=True)
    seed_demo_user(db)
    db.commit()


def seed_demo_user(db: Session) -> None:
    """Create or refresh the optional non-admin demo login (DEMO_EMAIL / DEMO_PASSWORD)."""
    email = (settings.demo_email or "").strip().lower()
    password = (settings.demo_password or "").strip()
    if not email or not password:
        return
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is None:
        user = User(email=email, password_hash=hash_password(password), is_admin=False, email_verified=True)
        db.add(user)
        db.flush()
        db.add(AlertPreference(user_id=user.id))
        print(f"Demo account {email} created.", flush=True)
        return
    if user.is_admin:
        # Never let the shared demo login become (or stay) an administrator.
        print("DEMO_EMAIL matches an administrator account; demo login not applied.", flush=True)
        return
    if not verify_password(password, user.password_hash):
        user.password_hash = hash_password(password)


async def ingest_loop() -> None:
    await asyncio.sleep(0.2)
    while True:
        db = SessionLocal()
        try:
            prev = snapshot_opps(db)
            runtime.previous_opps = prev
            run = run_ingest_cycle(db, runtime.provider)
            alert_db = SessionLocal()
            try:
                process_alerts(alert_db, prev)
            finally:
                alert_db.close()
            if run.status == "ok" and run.message:
                try:
                    runtime.last_engine_stats = json.loads(run.message).get("engine", {})
                except Exception:
                    runtime.last_engine_stats = {}
            payload = json.dumps({"type": "tick", "ingest": run.status, "simulated": True})
            dead = []
            for ws in list(ws_clients):
                try:
                    await ws.send_text(payload)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                if ws in ws_clients:
                    ws_clients.remove(ws)
        except Exception as exc:
            runtime.last_ingest_error = str(exc)
            err_db = SessionLocal()
            try:
                err_db.add(AppLog(level="error", source="loop", message=str(exc)[:2000]))
                err_db.commit()
            finally:
                err_db.close()
        finally:
            db.close()
        await asyncio.sleep(settings.poll_interval_seconds)


@asynccontextmanager
async def lifespan(app: FastAPI):
    problems = production_config_errors(settings)
    if problems:
        raise RuntimeError("Unsafe production configuration:\n- " + "\n- ".join(problems))
    Base.metadata.create_all(bind=engine)
    runtime.provider = get_provider()
    db = SessionLocal()
    try:
        seed(db)
        prev = snapshot_opps(db)
        runtime.previous_opps = prev
        run_ingest_cycle(db, runtime.provider)
        db2 = SessionLocal()
        try:
            process_alerts(db2, prev)
        finally:
            db2.close()
    finally:
        db.close()
    task = asyncio.create_task(ingest_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(public.router)
app.include_router(account.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "simulated": True,
        "message": f"This is the API. Open the web UI at {settings.web_ui_url}",
        "web_ui": settings.web_ui_url,
        "health": "/api/health",
        "docs": "/docs",
    }


@app.websocket("/ws/live")
async def ws_live(ws: WebSocket):
    await ws.accept()
    ws_clients.append(ws)
    try:
        await ws.send_text(json.dumps({"type": "hello", "simulated": True}))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        if ws in ws_clients:
            ws_clients.remove(ws)
