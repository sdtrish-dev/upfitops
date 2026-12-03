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


@lru_cache
def get_settings() -> Settings:
    return Settings()
