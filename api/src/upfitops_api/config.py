from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# api/.env, found from this file rather than the current directory, so the
# app, Alembic and scripts behave the same wherever they are launched from.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """App settings, read from environment variables (and api/.env locally)."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str = ""
    environment: str = "development"
    # Signs the demo login tokens. Required in production; locally a random
    # one is made at startup if it's missing (tokens then end on restart).
    jwt_secret: str = ""
    # Front-end origins allowed to call the API from a browser, comma-separated.
    cors_origins: str = "http://localhost:5173"
    # The header the hosting edge puts the caller's IP in (CF-Connecting-IP on
    # Render, whose edge is Cloudflare). Empty means requests come straight in,
    # as in local dev, and the connection's own address is used.
    client_ip_header: str = ""
    # Lets the nightly GitHub Action reset the demo (POST /api/admin/reset).
    # Empty turns the endpoint off, which is the default locally.
    admin_token: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
