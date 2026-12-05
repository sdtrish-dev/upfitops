from datetime import timedelta

from factories import add_bay, add_order
from fastapi.testclient import TestClient
from sqlmodel import Session

from upfitops_api.enums import PartsStatus, Specialty, Stage
from upfitops_api.models import utcnow
from upfitops_api.seed import BAYS, BUILDS, seed


def test_board_shows_bays_with_their_load(client: TestClient, session: Session) -> None:
    busy = add_bay(session, Specialty.SUSPENSION, max_concurrent=2)
    empty = add_bay(session)
    add_order(session, stage=Stage.IN_BAY, bay_id=busy.id, est_hours=10)
    add_order(session, stage=Stage.IN_BAY, bay_id=busy.id, est_hours=4.5)
    add_order(session)  # at intake, holds no bay

    body = client.get("/api/board").json()

    bays = {b["id"]: b for b in body["bays"]}
    assert (bays[busy.id]["active_count"], bays[busy.id]["committed_hours"]) == (2, 14.5)
    assert (bays[empty.id]["active_count"], bays[empty.id]["committed_hours"]) == (0, 0)
    assert len(body["orders"]) == 3


def test_board_filters_cards_but_not_bay_counts(client: TestClient, session: Session) -> None:
    bay = add_bay(session)
    add_order(session, stage=Stage.IN_BAY, bay_id=bay.id, parts_status=PartsStatus.ON_SHELF)
    waiting = add_order(session, parts_status=PartsStatus.ORDERED)

    body = client.get("/api/board", params={"stage": "intake", "parts_status": "ordered"}).json()

    assert [o["id"] for o in body["orders"]] == [str(waiting.id)]
    assert body["bays"][0]["active_count"] == 1


def test_board_rejects_unknown_filter_values(client: TestClient, session: Session) -> None:
    response = client.get("/api/board", params={"stage": "paint_booth"})

    assert response.status_code == 422
    assert response.json()["field"] == "stage"


def test_board_with_seed_data(client: TestClient, session: Session) -> None:
    seed(session)
    session.commit()

    body = client.get("/api/board").json()

    assert len(body["bays"]) == len(BAYS)
    assert len(body["orders"]) == len(BUILDS)
    # Oldest in stage first: the Gladiator has been waiting on parts for 30 hours.
    assert body["orders"][0]["vehicle_title"] == "2022 Jeep Gladiator Rubicon"


def test_metrics(client: TestClient, session: Session) -> None:
    now = utcnow()
    bay = add_bay(session, max_concurrent=3)
    add_bay(session, max_concurrent=1)  # 4 slots in all
    add_order(session, stage=Stage.IN_BAY, bay_id=bay.id, est_hours=8)
    add_order(session, stage=Stage.INTAKE, parts_status=PartsStatus.ORDERED)
    add_order(session, stage=Stage.INTAKE, parts_status=PartsStatus.PARTIAL)
    add_order(session, stage=Stage.INTAKE, parts_status=PartsStatus.ON_SHELF)
    add_order(session, stage=Stage.QA_ALIGNMENT, stage_entered_at=now - timedelta(hours=2))
    add_order(session, stage=Stage.QA_ALIGNMENT, stage_entered_at=now - timedelta(hours=4))

    body = client.get("/api/metrics").json()

    assert body["bay_utilization_pct"] == 25.0
    assert body["builds_blocked_by_parts"] == 2
    assert body["quoted_hours_on_floor"] == 8
    assert body["avg_hours_in_stage"]["qa_alignment"] == 3.0
    assert body["avg_hours_in_stage"]["ready_pickup"] is None


def test_metrics_with_no_bays(client: TestClient, session: Session) -> None:
    body = client.get("/api/metrics").json()

    assert body["bay_utilization_pct"] == 0
    assert body["avg_hours_in_stage"] == {stage: None for stage in Stage}
