from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = ROOT / "data" / "app.db"

# Configurable demo books. Not SportyBet/Bet9ja — those names are unconfirmed.
DEFAULT_BOOKMAKERS_JSON = (
    '[{"slug":"demo-ng-alpha","name":"Demo NG Alpha","country":"NG",'
    '"website_url":"https://example.com/demo-alpha"},'
    '{"slug":"demo-ng-beta","name":"Demo NG Beta","country":"NG",'
    '"website_url":"https://example.com/demo-beta"}]'
)


DEV_SECRET_KEY = "dev-secret-change-me"
MIN_SECRET_KEY_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    app_name: str = "Odds Intelligence"
    secret_key: str = DEV_SECRET_KEY
    database_url: str = f"sqlite:///{DEFAULT_DB.as_posix()}"
    poll_interval_seconds: float = 8.0
    data_source: str = "simulated"
    prematch_stale_seconds: int = 120
    live_stale_seconds: int = 20
    admin_email: str = "admin@localhost"
    admin_password: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    stake_increment_ngn: float = 1.0
    min_surebet_roi: float = 0.003
    min_value_edge: float = 0.02
    min_middle_ev: float = 0.0
    bookmakers_json: str = DEFAULT_BOOKMAKERS_JSON
    sportalon_api_key: str = ""
    sportalon_base_url: str = ""
    quiet_hours_timezone: str = "Africa/Lagos"
    # "development" (default, local) or "production" (hosted). Production refuses
    # to start with the built-in secret key or without an admin password.
    environment: str = "development"
    # Optional non-admin demo login for client previews. Created/updated on startup.
    demo_email: str = ""
    demo_password: str = ""
    web_ui_url: str = "http://localhost:3000"

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        # Browsers send Origin without a trailing slash; tolerate one pasted into the setting.
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip().rstrip("/")]


settings = Settings()


def production_config_errors(cfg: Settings) -> list[str]:
    """Problems that make a hosted (production) deployment unsafe. Empty list = OK."""
    if not cfg.is_production:
        return []
    errors = []
    key = (cfg.secret_key or "").strip()
    if key == DEV_SECRET_KEY or len(key) < MIN_SECRET_KEY_LENGTH:
        errors.append(
            f"SECRET_KEY must be set to a random value of at least {MIN_SECRET_KEY_LENGTH} characters "
            "(login tokens are signed with it)."
        )
    if not (cfg.admin_password or "").strip():
        errors.append("ADMIN_PASSWORD must be set (no credentials file is readable on a hosted server).")
    if bool((cfg.demo_email or "").strip()) != bool((cfg.demo_password or "").strip()):
        errors.append("Set both DEMO_EMAIL and DEMO_PASSWORD, or neither.")
    return errors
