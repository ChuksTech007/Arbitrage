"""Hosting safety: production config checks and the optional demo login."""

from tests.isolate_db import ensure_isolated

ensure_isolated()

from app.config import DEV_SECRET_KEY, Settings, production_config_errors  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import seed_demo_user, settings  # noqa: E402
from app.models import User  # noqa: E402
from app.security import verify_password  # noqa: E402

GOOD_KEY = "k" * 48


def _cfg(**kw) -> Settings:
    base = {"environment": "production", "secret_key": GOOD_KEY, "admin_password": "a-strong-admin-password"}
    base.update(kw)
    return Settings(**base)


def test_development_never_blocks_startup():
    assert production_config_errors(Settings(environment="development", secret_key=DEV_SECRET_KEY, admin_password="")) == []


def test_production_rejects_default_or_short_secret_key():
    assert any("SECRET_KEY" in e for e in production_config_errors(_cfg(secret_key=DEV_SECRET_KEY)))
    assert any("SECRET_KEY" in e for e in production_config_errors(_cfg(secret_key="short")))


def test_production_requires_admin_password():
    assert any("ADMIN_PASSWORD" in e for e in production_config_errors(_cfg(admin_password="")))


def test_production_demo_login_needs_both_fields():
    assert any("DEMO_" in e for e in production_config_errors(_cfg(demo_email="client@example.com", demo_password="")))
    assert production_config_errors(_cfg(demo_email="client@example.com", demo_password="pw-for-client")) == []


def test_cors_origins_tolerate_trailing_slash_and_spaces():
    cfg = Settings(cors_origins=" https://oddsintell.vercel.app/ , http://localhost:3000,, /")
    assert cfg.cors_origin_list == ["https://oddsintell.vercel.app", "http://localhost:3000"]


def test_production_accepts_safe_config():
    assert production_config_errors(_cfg()) == []


def _with_demo(email: str, password: str):
    old = (settings.demo_email, settings.demo_password)
    settings.demo_email, settings.demo_password = email, password
    return old


def test_seed_demo_user_creates_non_admin_and_rotates_password():
    Base.metadata.create_all(bind=engine)
    old = _with_demo("Client.Demo@Example.com", "first-pass-123")
    db = SessionLocal()
    try:
        seed_demo_user(db)
        db.commit()
        user = db.query(User).filter(User.email == "client.demo@example.com").one()
        assert user.is_admin is False
        assert verify_password("first-pass-123", user.password_hash)

        settings.demo_password = "second-pass-456"
        seed_demo_user(db)
        db.commit()
        db.refresh(user)
        assert verify_password("second-pass-456", user.password_hash)
        assert db.query(User).filter(User.email == "client.demo@example.com").count() == 1
    finally:
        settings.demo_email, settings.demo_password = old
        db.close()


def test_seed_demo_user_never_touches_an_admin_account():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    admin = User(email="boss@example.com", password_hash="x$y", is_admin=True, email_verified=True)
    db.add(admin)
    db.commit()
    old = _with_demo("boss@example.com", "takeover-attempt")
    try:
        seed_demo_user(db)
        db.commit()
        db.refresh(admin)
        assert admin.is_admin is True
        assert admin.password_hash == "x$y"
    finally:
        settings.demo_email, settings.demo_password = old
        db.close()
