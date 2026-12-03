from fastapi.testclient import TestClient

from upfitops_api import main


def test_health_reports_ok_when_database_is_down(monkeypatch) -> None:
    def broken_engine():
        raise RuntimeError("no database")

    monkeypatch.setattr(main, "get_engine", broken_engine)
    response = TestClient(main.app).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "unavailable"}
