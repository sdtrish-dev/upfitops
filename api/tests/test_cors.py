from fastapi.testclient import TestClient

from upfitops_api.main import app

ALLOWED = "http://localhost:5173"


def preflight(origin: str) -> dict[str, str]:
    response = TestClient(app).options(
        "/api/board",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "authorization,x-client-id",
        },
    )
    return dict(response.headers)


def test_allowed_origin_passes_preflight() -> None:
    headers = preflight(ALLOWED)
    assert headers["access-control-allow-origin"] == ALLOWED
    assert "x-client-id" in headers["access-control-allow-headers"].lower()


def test_other_origins_get_no_cors_headers() -> None:
    assert "access-control-allow-origin" not in preflight("https://example.com")
