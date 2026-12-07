import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from upfitops_api.auth import issue_token
from upfitops_api.db import get_session, make_engine
from upfitops_api.enums import Role
from upfitops_api.main import app
from upfitops_api.ratelimit import ALL_LIMITS
from upfitops_api.seed import reset

# The throwaway Postgres from docker-compose.yml (CI provides the same one).
# Never point this at Neon: every test wipes the tables.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5433/upfitops_test"
)
ALEMBIC_INI = os.path.join(os.path.dirname(__file__), "..", "alembic.ini")


@pytest.fixture(autouse=True)
def fresh_rate_limits() -> Iterator[None]:
    # Every TestClient request comes from the same address, so counts would
    # otherwise carry over from test to test.
    for limit in ALL_LIMITS:
        limit.counter.clear()
    yield


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    # Fail in seconds with a hint, instead of every test waiting on a dead port.
    probe = create_engine(TEST_DATABASE_URL, connect_args={"connect_timeout": 3})
    try:
        with probe.connect():
            pass
    except OperationalError:
        pytest.exit("Test database isn't reachable. Start it with: docker compose up -d", 2)
    finally:
        probe.dispose()

    config = Config(ALEMBIC_INI)
    config.attributes["url"] = TEST_DATABASE_URL
    # Down to nothing and back up: the migrations themselves get tested on
    # every run, including their downgrade path.
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = make_engine(TEST_DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        reset(session)
        session.commit()
        yield session


@pytest.fixture
def client(engine: Engine, session: Session) -> Iterator[TestClient]:
    def test_session() -> Iterator[Session]:
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = test_session
    with TestClient(app) as c:
        # Signed in as a manager unless a test says otherwise (see sign_in).
        sign_in(c, Role.MANAGER)
        yield c
    app.dependency_overrides.clear()


def sign_in(client: TestClient, role: Role) -> None:
    client.headers["Authorization"] = f"Bearer {issue_token(role).access_token}"
