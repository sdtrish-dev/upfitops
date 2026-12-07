import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from upfitops_api import headers
from upfitops_api.config import Settings
from upfitops_api.main import app


def test_json_responses_allow_nothing() -> None:
    response = TestClient(app).get("/api/health")

    assert response.headers["Content-Security-Policy"] == headers.API_CSP
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_errors_get_the_headers_too() -> None:
    response = TestClient(app).get("/api/nowhere")

    assert response.status_code == 404
    assert response.headers["Content-Security-Policy"] == headers.API_CSP


def test_the_docs_page_may_load_swagger_ui() -> None:
    response = TestClient(app).get("/docs")

    csp = response.headers["Content-Security-Policy"]
    assert "script-src https://cdn.jsdelivr.net" in csp
    assert "frame-ancestors 'none'" in csp


def test_redoc_is_off() -> None:
    assert TestClient(app).get("/redoc").status_code == 404


def test_hsts_only_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    def app_in(environment: str) -> TestClient:
        settings = Settings(environment=environment)
        monkeypatch.setattr(headers, "get_settings", lambda: settings)
        demo = FastAPI()
        headers.install_security_headers(demo)
        demo.get("/ping")(lambda: {"ok": True})
        return TestClient(demo)

    assert "Strict-Transport-Security" not in app_in("development").get("/ping").headers
    assert app_in("production").get("/ping").headers["Strict-Transport-Security"] == headers.HSTS
