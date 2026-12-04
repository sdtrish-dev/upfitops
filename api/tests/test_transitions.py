import threading
import uuid
from itertools import product
from typing import Any

import pytest
from factories import add_bay, add_order
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, select

from upfitops_api.enums import EventKind, PartsStatus, Role, Specialty, Stage
from upfitops_api.errors import ApiError
from upfitops_api.models import BuildOrder, OrderEvent
from upfitops_api.schemas import TransitionRequest
from upfitops_api.state_machine import can_transition
from upfitops_api.transitions import transition_order


def move(client: TestClient, order: BuildOrder, to_stage: Stage, **extra: Any) -> Any:
    return client.patch(f"/api/orders/{order.id}/transition", json={"to_stage": to_stage, **extra})


def events(session: Session, order: BuildOrder) -> list[OrderEvent]:
    session.expire_all()
    query = select(OrderEvent).where(OrderEvent.order_id == order.id).order_by("id")
    return list(session.exec(query).all())


def ready_order(session: Session, stage: Stage = Stage.INTAKE, **overrides: Any) -> BuildOrder:
    """An order whose parts are on the shelf, sitting in `stage` (in a bay if needed)."""
    if stage == Stage.IN_BAY and "bay_id" not in overrides:
        overrides["bay_id"] = add_bay(session).id
    return add_order(session, stage=stage, parts_status=PartsStatus.ON_SHELF, **overrides)


# --- Allowed moves -------------------------------------------------------


def test_intake_to_bay(client: TestClient, session: Session) -> None:
    bay = add_bay(session)
    order = ready_order(session)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id)

    assert response.status_code == 200
    body = response.json()
    assert body["stage"] == "in_bay"
    assert body["bay_id"] == bay.id
    assert body["stage_entered_at"] > order.stage_entered_at.isoformat()
    [event] = events(session, order)
    assert (event.kind, event.from_stage, event.to_stage, event.bay_id) == (
        EventKind.TRANSITION,
        Stage.INTAKE,
        Stage.IN_BAY,
        bay.id,
    )
    assert event.actor_role == Role.MANAGER


def test_bay_to_qa_frees_the_bay(client: TestClient, session: Session) -> None:
    order = ready_order(session, Stage.IN_BAY)
    bay_id = order.bay_id

    response = move(client, order, Stage.QA_ALIGNMENT)

    assert response.status_code == 200
    assert response.json()["bay_id"] is None
    # The event remembers which bay the build left.
    assert events(session, order)[0].bay_id == bay_id


def test_qa_to_ready_pickup(client: TestClient, session: Session) -> None:
    order = ready_order(session, Stage.QA_ALIGNMENT)

    response = move(client, order, Stage.READY_PICKUP)

    assert response.status_code == 200
    assert response.json()["stage"] == "ready_pickup"
    assert response.json()["bay_id"] is None


def test_qa_fail_goes_back_to_a_bay(client: TestClient, session: Session) -> None:
    bay = add_bay(session)
    order = ready_order(session, Stage.QA_ALIGNMENT)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id)

    assert response.status_code == 200
    assert response.json()["bay_id"] == bay.id


# --- Disallowed moves ----------------------------------------------------

DISALLOWED = [(a, b) for a, b in product(Stage, Stage) if not can_transition(a, b)]


@pytest.mark.parametrize(("from_stage", "to_stage"), DISALLOWED, ids=lambda s: str(s))
def test_invalid_transition(
    client: TestClient, session: Session, from_stage: Stage, to_stage: Stage
) -> None:
    order = ready_order(session, from_stage)
    extra = {"bay_id": add_bay(session).id} if to_stage == Stage.IN_BAY else {}

    response = move(client, order, to_stage, **extra)

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_transition"
    assert response.json()["field"] == "to_stage"
    assert events(session, order) == []


# --- Gates into a bay ----------------------------------------------------


def test_bay_required(client: TestClient, session: Session) -> None:
    order = ready_order(session)

    response = move(client, order, Stage.IN_BAY)

    assert response.status_code == 422
    assert response.json() == {
        "code": "bay_required",
        "message": "Pick a bay for this build.",
        "field": "bay_id",
    }


@pytest.mark.parametrize("parts_status", [PartsStatus.ORDERED, PartsStatus.PARTIAL])
def test_parts_not_ready(client: TestClient, session: Session, parts_status: PartsStatus) -> None:
    bay = add_bay(session)
    order = add_order(session, parts_status=parts_status)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id)

    assert response.status_code == 422
    assert response.json()["code"] == "parts_not_ready"
    assert order.ro_number in response.json()["message"]


def test_unknown_bay(client: TestClient, session: Session) -> None:
    order = ready_order(session)

    response = move(client, order, Stage.IN_BAY, bay_id=999)

    assert response.status_code == 422
    assert response.json()["code"] == "bay_not_found"


def test_bay_full(client: TestClient, session: Session) -> None:
    bay = add_bay(session, max_concurrent=1)
    ready_order(session, Stage.IN_BAY, bay_id=bay.id)
    order = ready_order(session)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id)

    assert response.status_code == 422
    assert response.json()["code"] == "bay_full"
    assert "1 of 1" in response.json()["message"]


def test_bay_only_allowed_when_entering_a_bay(client: TestClient, session: Session) -> None:
    order = ready_order(session, Stage.IN_BAY)

    response = move(client, order, Stage.QA_ALIGNMENT, bay_id=order.bay_id)

    assert response.status_code == 422
    assert response.json()["code"] == "bay_not_allowed"


# --- Specialty warning and override --------------------------------------


def test_specialty_mismatch_warns(client: TestClient, session: Session) -> None:
    bay = add_bay(session, Specialty.ELECTRICAL)
    order = ready_order(session, specialty_required=Specialty.SUSPENSION)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id)

    assert response.status_code == 409
    assert response.json()["code"] == "specialty_mismatch"
    assert events(session, order) == []


def test_override_moves_and_logs(client: TestClient, session: Session) -> None:
    bay = add_bay(session, Specialty.ELECTRICAL)
    order = ready_order(session, specialty_required=Specialty.SUSPENSION)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id, override=True)

    assert response.status_code == 200
    transition, override = events(session, order)
    assert transition.kind == EventKind.TRANSITION
    assert override.kind == EventKind.OVERRIDE
    assert override.bay_id == bay.id
    assert override.note is not None
    assert "suspension" in override.note


def test_override_does_not_skip_hard_gates(client: TestClient, session: Session) -> None:
    bay = add_bay(session, Specialty.ELECTRICAL, max_concurrent=1)
    ready_order(session, Stage.IN_BAY, bay_id=bay.id)
    order = ready_order(session, specialty_required=Specialty.SUSPENSION)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id, override=True)

    assert response.status_code == 422
    assert response.json()["code"] == "bay_full"


@pytest.mark.parametrize(
    ("bay_specialty", "order_specialty"),
    [
        (Specialty.GENERAL, Specialty.BODY_WRAP),  # general bays take anything
        (Specialty.SUSPENSION, Specialty.SUSPENSION),
    ],
)
def test_matching_specialty_passes_without_override(
    client: TestClient, session: Session, bay_specialty: Specialty, order_specialty: Specialty
) -> None:
    bay = add_bay(session, bay_specialty)
    order = ready_order(session, specialty_required=order_specialty)

    response = move(client, order, Stage.IN_BAY, bay_id=bay.id, override=True)

    assert response.status_code == 200
    # override=True on a move that didn't need it doesn't log an override.
    assert [e.kind for e in events(session, order)] == [EventKind.TRANSITION]


# --- Request errors ------------------------------------------------------


def test_unknown_order(client: TestClient, session: Session) -> None:
    response = client.patch(f"/api/orders/{uuid.uuid4()}/transition", json={"to_stage": "in_bay"})

    assert response.status_code == 404
    assert response.json()["code"] == "order_not_found"


def test_bad_stage_uses_the_error_shape(client: TestClient, session: Session) -> None:
    order = ready_order(session)

    response = move(client, order, "on_the_moon")  # type: ignore[arg-type]

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["field"] == "to_stage"


# --- Concurrency ---------------------------------------------------------


def test_two_requests_cannot_both_take_the_last_slot(engine: Engine, session: Session) -> None:
    bay = add_bay(session, max_concurrent=1)
    orders = [ready_order(session), ready_order(session)]
    start = threading.Barrier(len(orders))
    outcomes: list[str] = []

    def take_slot(order_id: uuid.UUID) -> None:
        with Session(engine) as own_session:
            start.wait()  # both requests reach the database at the same moment
            try:
                request = TransitionRequest(to_stage=Stage.IN_BAY, bay_id=bay.id)
                transition_order(own_session, order_id, request, Role.MANAGER)
                outcomes.append("moved")
            except ApiError as error:
                outcomes.append(error.body.code)

    threads = [threading.Thread(target=take_slot, args=(o.id,)) for o in orders]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert sorted(outcomes) == ["bay_full", "moved"]
    session.expire_all()
    in_bay = session.exec(select(BuildOrder).where(BuildOrder.bay_id == bay.id)).all()
    assert len(in_bay) == 1


def test_orders_list_their_next_stages(client: TestClient, session: Session) -> None:
    bay = add_bay(session)
    order = ready_order(session)

    assert move(client, order, Stage.IN_BAY, bay_id=bay.id).json()["next_stages"] == [
        "qa_alignment"
    ]
    assert move(client, order, Stage.QA_ALIGNMENT).json()["next_stages"] == [
        "in_bay",
        "ready_pickup",
    ]
