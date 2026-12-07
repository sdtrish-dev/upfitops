import pytest
from factories import add_order
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from upfitops_api.config import Settings
from upfitops_api.models import BuildOrder
from upfitops_api.ratelimit import admin_limit
from upfitops_api.routers import admin
from upfitops_api.seed import BUILDS

TOKEN = "t" * 40


@pytest.fixture
def configured(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(admin_token=TOKEN)
    monkeypatch.setattr(admin, "get_settings", lambda: settings)


def reset(client: TestClient, token: str | None = TOKEN):  # type: ignore[no-untyped-def]
    headers = {"X-Admin-Token": token} if token is not None else {}
    return client.post("/api/admin/reset", headers=headers)


@pytest.mark.usefixtures("configured")
def test_reset_replaces_the_board_with_the_seed_data(client: TestClient, session: Session) -> None:
    add_order(session, vehicle_title="2020 Leftover Test Truck")
    session.commit()  # add_order's refresh holds a read lock TRUNCATE would wait on

    response = reset(client)

    assert response.status_code == 200
    assert response.json()["builds"] == len(BUILDS)
    titles = {o.vehicle_title for o in session.exec(select(BuildOrder)).all()}
    assert "2020 Leftover Test Truck" not in titles
    assert len(titles) == len(BUILDS)


@pytest.mark.usefixtures("configured")
def test_reset_tells_every_open_board(client: TestClient, session: Session) -> None:
    with client.websocket_connect("/ws/board") as board:
        reset(client)
        assert board.receive_json() == {"type": "board_reset"}


@pytest.mark.usefixtures("configured")
@pytest.mark.parametrize("token", [None, "", "wrong", TOKEN + "x"])
def test_a_missing_or_wrong_token_is_refused(
    client: TestClient, session: Session, token: str | None
) -> None:
    add_order(session)
    session.commit()

    response = reset(client, token)

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"
    assert len(session.exec(select(BuildOrder)).all()) == 1


def test_off_unless_configured(client: TestClient, session: Session) -> None:
    # The local default: no ADMIN_TOKEN, so the route acts as if it didn't exist.
    assert reset(client).status_code == 404


def test_a_demo_session_is_not_enough(client: TestClient, session: Session) -> None:
    # The client fixture is signed in as a manager; that's no admin token.
    assert reset(client, None).status_code in (403, 404)


def test_a_short_token_is_a_setup_error(
    client: TestClient, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = Settings(admin_token="short")
    monkeypatch.setattr(admin, "get_settings", lambda: settings)

    with pytest.raises(RuntimeError, match="at least 32"):
        reset(client)


@pytest.mark.usefixtures("configured")
def test_guessing_is_rate_limited(client: TestClient, session: Session) -> None:
    for _ in range(admin_limit.counter.limit):
        reset(client, "guess")

    assert reset(client).status_code == 429


def test_hidden_from_the_api_docs(client: TestClient) -> None:
    assert "/api/admin/reset" not in client.get("/openapi.json").json()["paths"]
