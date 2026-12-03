from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine
from sqlmodel import Session, create_engine

from upfitops_api.config import get_settings


def normalize_url(url: str) -> str:
    # Neon hands out "postgresql://" URLs. SQLAlchemy reads that as psycopg2,
    # so point it at the psycopg 3 driver we actually install.
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


def make_engine(url: str) -> Engine:
    # pool_pre_ping: Neon suspends idle compute, so stale pooled connections
    # are common. Pinging first swaps a dead connection for a fresh one.
    return create_engine(normalize_url(url), pool_pre_ping=True)


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Copy api/.env.example to api/.env.")
    return make_engine(url)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request."""
    with Session(get_engine()) as session:
        yield session
