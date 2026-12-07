import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from upfitops_api import ratelimit
from upfitops_api.config import Settings
from upfitops_api.ratelimit import SlidingWindow, client_ip, demo_login_limit, write_limit


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


# --- the counter ---------------------------------------------------------


def test_allows_the_limit_then_says_how_long_to_wait() -> None:
    clock = FakeClock()
    window = SlidingWindow(limit=3, window=60, clock=clock)

    assert [window.hit("a") for _ in range(3)] == [0, 0, 0]
    clock.now += 20
    assert window.hit("a") == pytest.approx(40)


def test_the_window_slides_instead_of_resetting() -> None:
    clock = FakeClock()
    window = SlidingWindow(limit=2, window=60, clock=clock)
    window.hit("a")
    clock.now += 30
    window.hit("a")

    # The first hit has aged out, the second hasn't: room for exactly one more.
    clock.now += 31
    assert window.hit("a") == 0
    assert window.hit("a") > 0


def test_each_address_has_its_own_budget() -> None:
    window = SlidingWindow(limit=1, window=60, clock=FakeClock())

    assert window.hit("a") == 0
    assert window.hit("b") == 0
    assert window.hit("a") > 0


def test_refused_hits_dont_count() -> None:
    clock = FakeClock()
    window = SlidingWindow(limit=1, window=60, clock=clock)
    window.hit("a")
    for _ in range(5):
        window.hit("a")

    # Hammering while blocked doesn't push the wait further out.
    clock.now += 60
    assert window.hit("a") == 0


# --- whose address -------------------------------------------------------


def request_with(headers: dict[str, str], peer: str = "10.0.0.1") -> Request:
    raw = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
    return Request({"type": "http", "headers": raw, "client": (peer, 1234)})


@pytest.fixture
def behind_cloudflare(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(client_ip_header="CF-Connecting-IP")
    monkeypatch.setattr(ratelimit, "get_settings", lambda: settings)


def test_without_an_edge_the_header_is_ignored() -> None:
    # Locally anyone could send it, so it's only read when configured.
    assert client_ip(request_with({"CF-Connecting-IP": "203.0.113.9"})) == "10.0.0.1"


@pytest.mark.usefixtures("behind_cloudflare")
def test_behind_the_edge_its_header_is_used() -> None:
    assert client_ip(request_with({"CF-Connecting-IP": "203.0.113.9"})) == "203.0.113.9"


@pytest.mark.usefixtures("behind_cloudflare")
def test_x_forwarded_for_is_never_trusted() -> None:
    assert client_ip(request_with({"X-Forwarded-For": "1.2.3.4"})) == "10.0.0.1"


@pytest.mark.usefixtures("behind_cloudflare")
def test_falls_back_to_the_peer_when_the_header_is_missing() -> None:
    assert client_ip(request_with({})) == "10.0.0.1"


# --- on the routes -------------------------------------------------------


def test_demo_login_answers_429_with_retry_after(client: TestClient) -> None:
    for _ in range(demo_login_limit.counter.limit):
        assert client.post("/api/auth/demo", json={"role": "manager"}).status_code == 200

    response = client.post("/api/auth/demo", json={"role": "manager"})

    assert response.status_code == 429
    assert response.json()["code"] == "rate_limited"
    assert 1 <= int(response.headers["Retry-After"]) <= 60


def test_the_limit_runs_before_anything_else(client: TestClient) -> None:
    # Even requests that would fail validation or auth use up the budget, so a
    # flood of bad requests never reaches the database.
    for _ in range(write_limit.counter.limit):
        client.post("/api/orders", json={})

    response = client.post("/api/orders", json={})
    assert response.json()["code"] == "rate_limited"


def test_reads_are_not_limited(client: TestClient) -> None:
    for _ in range(write_limit.counter.limit + 5):
        assert client.get("/api/board").status_code == 200
