import json
import uuid
from pathlib import Path

from tests.isolate_db import DEMO_DB, TEST_DB_PATH, ensure_isolated

ensure_isolated()

from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

ADMIN_PATHS = [
    "/api/admin/overview",
    "/api/admin/provider",
    "/api/admin/ingestion",
    "/api/admin/engine",
    "/api/admin/notifications",
    "/api/admin/logs",
]


def test_api_root_points_to_web_ui():
    with TestClient(app) as client:
        r = client.get("/")
        assert r.status_code == 200
        body = r.json()
        assert "localhost:3000" in body["message"]
        assert body["health"] == "/api/health"
        assert body["simulated"] is True


def test_health_and_meta_mark_simulated():
    with TestClient(app) as client:
        h = client.get("/api/health").json()
        assert h["ok"] is True
        assert h["simulated"] is True
        assert h["provider"]["provider"] == "simulated"
        meta = client.get("/api/meta").json()
        assert meta["sportalon_connected"] is False
        assert len(meta["bookmakers"]) >= 2
        assert "Simulated" in meta["disclaimer"]


def test_opportunities_and_dashboard():
    with TestClient(app) as client:
        d = client.get("/api/dashboard").json()
        assert "top_surebets" in d
        assert d["simulated"] is True
        s = client.get("/api/opportunities?type=surebet").json()
        assert s["count"] >= 1
        assert all("simulated" in o["risk_flags"] for o in s["items"])
        v = client.get("/api/opportunities?type=value").json()
        assert v["count"] >= 1
        m = client.get("/api/opportunities?type=middle").json()
        assert m["count"] >= 1


def test_calculator_evaluate_manual_stakes():
    with TestClient(app) as client:
        r = client.post(
            "/api/calculator/evaluate",
            json={
                "bankroll": 10000,
                "increment": 1,
                "legs": [
                    {"label": "A", "odds": 3.55, "stake": 4000},
                    {"label": "B", "odds": 3.70, "stake": 3000},
                    {"label": "C", "odds": 3.80, "stake": 3000},
                ],
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["manual"] is True
        assert body["stakes"] == [4000.0, 3000.0, 3000.0]


def test_opportunity_filters():
    with TestClient(app) as client:
        all_rows = client.get("/api/opportunities?type=surebet").json()
        assert all_rows["count"] >= 1
        npfl = client.get("/api/opportunities?type=surebet&competition=NPFL").json()
        assert all(i["event"]["competition"] == "NPFL" for i in npfl["items"])
        dash = client.get("/api/dashboard?live=false").json()
        assert all(not i["is_live"] for i in dash["top_surebets"])
        assert "filters" in dash
        assert "watchlist" in dash


def test_calculator_allocate():
    with TestClient(app) as client:
        r = client.post(
            "/api/calculator/allocate",
            json={
                "bankroll": 10000,
                "increment": 1,
                "legs": [
                    {"label": "A", "odds": 3.55},
                    {"label": "B", "odds": 3.70},
                    {"label": "C", "odds": 3.80},
                ],
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["is_arbitrage"] is True
        assert body["currency"] == "NGN"
        assert body["net_profit"] > 0
        assert len(body["legs"]) == 3


def test_register_and_watchlist_and_admin_forbidden():
    with TestClient(app) as client:
        r = client.post("/api/auth/register", json={"email": f"bettor-{uuid.uuid4().hex[:8]}@example.com", "password": "password1"})
        assert r.status_code == 200
        token = r.json()["token"]
        auth = {"Authorization": f"Bearer {token}"}
        events = client.get("/api/events").json()["items"]
        ev_id = events[0]["id"]
        w = client.post(f"/api/account/watchlist/{ev_id}", headers=auth)
        assert w.status_code == 200
        listed = client.get("/api/account/watchlist", headers=auth).json()
        assert listed["events"]
        forbidden = client.get("/api/admin/overview", headers=auth)
        assert forbidden.status_code == 403


def test_admin_login():
    with TestClient(app) as client:
        r = client.post("/api/auth/login", json={"email": settings.admin_email, "password": settings.admin_password})
        assert r.status_code == 200
        token = r.json()["token"]
        ov = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {token}"})
        assert ov.status_code == 200
        body = ov.json()
        assert "sportalon" in body
        assert body["sportalon"]["status"] == "not_configured"
        assert "api_key" not in str(body).lower() or body["sportalon"].get("api_key_present") in {True, False}


def test_admin_unauthenticated_and_non_admin_cannot_read_monitoring():
    with TestClient(app) as client:
        for path in ADMIN_PATHS:
            assert client.get(path).status_code == 401
        r = client.post("/api/auth/register", json={"email": f"plain-{uuid.uuid4().hex[:8]}@example.com", "password": "password1"})
        assert r.status_code == 200
        auth = {"Authorization": f"Bearer {r.json()['token']}"}
        for path in ADMIN_PATHS:
            assert client.get(path, headers=auth).status_code == 403


def _assert_no_secrets(payload: dict) -> None:
    blob = json.dumps(payload)
    assert settings.secret_key not in blob
    if settings.admin_password:
        assert settings.admin_password not in blob
    if settings.sportalon_api_key:
        assert settings.sportalon_api_key not in blob
    assert "password_hash" not in blob
    assert "dev-secret-change-me" not in blob
    lowered = blob.lower()
    if "api_key" in lowered:
        assert payload.get("sportalon", {}).get("api_key_present") in {True, False, None} or payload.get(
            "sportalon_stub", {}
        ).get("api_key_present") in {True, False, None}


def test_admin_and_public_payloads_do_not_expose_secrets():
    with TestClient(app) as client:
        login = client.post("/api/auth/login", json={"email": settings.admin_email, "password": settings.admin_password})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['token']}"}
        for path in ADMIN_PATHS:
            res = client.get(path, headers=headers)
            assert res.status_code == 200, path
            body = res.json()
            _assert_no_secrets(body)
            if path.endswith("/provider"):
                assert body.get("secrets_exposed") is False
                assert isinstance(body.get("sportalon_stub", {}).get("api_key_present"), bool)
        health = client.get("/api/health").json()
        meta = client.get("/api/meta").json()
        _assert_no_secrets(health)
        _assert_no_secrets(meta)
        assert health["simulated"] is True
        assert "not live" in meta["disclaimer"].lower() or "simulated" in meta["disclaimer"].lower()


def test_suite_does_not_use_demo_database():
    url = settings.database_url.replace("\\", "/")
    assert "data/app.db" not in url
    assert TEST_DB_PATH
    assert Path(TEST_DB_PATH).resolve() != DEMO_DB.resolve()
    assert Path(TEST_DB_PATH).resolve().as_posix().lower() in url.lower()
