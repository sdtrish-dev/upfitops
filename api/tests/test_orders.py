import uuid
from typing import Any

import pytest
from factories import add_order, make_order
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from upfitops_api.enums import EventKind, PartsStatus, Specialty, Stage
from upfitops_api.models import BuildOrder
from upfitops_api.orders import MAX_ORDERS

NEW_ORDER = {
    "vehicle_title": "2023 Placeholder Pickup",
    "customer_name": "Placeholder Customer",
    "upfit_package": "Placeholder lift kit",
    "specialty_required": "suspension",
    "est_hours": 6,
}


# --- POST /api/orders ----------------------------------------------------


def test_create_starts_at_intake_with_the_next_ro(client: TestClient, session: Session) -> None:
    response = client.post("/api/orders", json=NEW_ORDER)

    assert response.status_code == 201
    body = response.json()
    assert body["ro_number"] == "RO-1042"
    assert body["stage"] == "intake"
    assert body["bay_id"] is None
    assert body["parts_status"] == "ordered"
    assert body["parts_checklist"] == []

    [event] = client.get(f"/api/orders/{body['id']}/events").json()
    assert (event["kind"], event["to_stage"]) == ("created", "intake")


def test_create_rejects_a_requested_stage(client: TestClient, session: Session) -> None:
    # Unknown fields are rejected outright, so nobody can create a build already in a bay.
    response = client.post("/api/orders", json={**NEW_ORDER, "stage": "in_bay"})

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["field"] == "stage"


def test_create_normalizes_the_vin(client: TestClient, session: Session) -> None:
    response = client.post("/api/orders", json={**NEW_ORDER, "vin": " 1ftbw2cm5pka12345 "})

    assert response.status_code == 201
    assert response.json()["vin"] == "1FTBW2CM5PKA12345"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vin", "1FTBW2CM5PKA1234"),  # 16 characters
        ("vin", "1FTBW2CM5PKA1234O"),  # O is never used in a VIN
        ("vehicle_title", "   "),
        ("customer_name", "x" * 121),
        ("est_hours", -1),
        ("est_hours", 501),
        ("specialty_required", "paint"),
        ("parts_checklist", [{"label": "", "received": False}]),
    ],
)
def test_create_validates_input(
    client: TestClient, session: Session, field: str, value: Any
) -> None:
    response = client.post("/api/orders", json={**NEW_ORDER, field: value})

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert response.json()["field"].startswith(field)


def test_create_stops_at_the_order_cap(client: TestClient, session: Session) -> None:
    session.add_all(make_order() for _ in range(MAX_ORDERS))
    session.commit()

    response = client.post("/api/orders", json=NEW_ORDER)

    assert response.status_code == 409
    assert response.json()["code"] == "order_limit_reached"
    assert len(session.exec(select(BuildOrder)).all()) == MAX_ORDERS


# --- PATCH /api/orders/{id} ----------------------------------------------


def event_kinds(client: TestClient, order: BuildOrder) -> list[tuple[str, str | None]]:
    return [(e["kind"], e["note"]) for e in client.get(f"/api/orders/{order.id}/events").json()]


def test_update_parts_status_logs_it(client: TestClient, session: Session) -> None:
    order = add_order(session)

    response = client.patch(f"/api/orders/{order.id}", json={"parts_status": "on_shelf"})

    assert response.status_code == 200
    assert response.json()["parts_status"] == "on_shelf"
    assert event_kinds(client, order) == [("parts_update", "Parts: ordered → on shelf.")]


def test_update_checklist(client: TestClient, session: Session) -> None:
    order = add_order(session)
    checklist = [{"label": "Lift kit", "received": True}, {"label": "Tires", "received": False}]

    response = client.patch(f"/api/orders/{order.id}", json={"parts_checklist": checklist})

    assert response.json()["parts_checklist"] == checklist
    assert event_kinds(client, order) == [("parts_update", "Checklist: 1 of 2 received.")]


def test_update_estimate_and_note(client: TestClient, session: Session) -> None:
    order = add_order(session, est_hours=4)

    response = client.patch(
        f"/api/orders/{order.id}", json={"est_hours": 6.5, "note": "  Customer added a winch.  "}
    )

    assert response.json()["est_hours"] == 6.5
    assert event_kinds(client, order) == [
        ("note", "Estimate: 4 h → 6.5 h."),
        ("note", "Customer added a winch."),
    ]


def test_update_with_no_real_change_logs_nothing(client: TestClient, session: Session) -> None:
    order = add_order(session, parts_status=PartsStatus.PARTIAL)

    response = client.patch(f"/api/orders/{order.id}", json={"parts_status": "partial"})

    assert response.status_code == 200
    assert event_kinds(client, order) == []


@pytest.mark.parametrize(
    "body",
    [{}, {"parts_status": None}, {"stage": "ready_pickup"}, {"note": ""}],
    ids=["empty", "null", "stage-is-not-editable", "blank-note"],
)
def test_update_rejects_bad_bodies(client: TestClient, session: Session, body: Any) -> None:
    order = add_order(session)

    response = client.patch(f"/api/orders/{order.id}", json=body)

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    session.expire_all()
    assert session.exec(select(BuildOrder)).one().stage == Stage.INTAKE


def test_update_unknown_order(client: TestClient, session: Session) -> None:
    response = client.patch(f"/api/orders/{uuid.uuid4()}", json={"note": "Hello"})

    assert response.status_code == 404
    assert response.json()["code"] == "order_not_found"


# --- GET /api/orders/{id}/events -----------------------------------------


def test_events_read_oldest_first(client: TestClient, session: Session) -> None:
    created = client.post(
        "/api/orders", json={**NEW_ORDER, "specialty_required": Specialty.GENERAL}
    ).json()
    client.patch(f"/api/orders/{created['id']}", json={"note": "First note"})
    client.patch(f"/api/orders/{created['id']}", json={"note": "Second note"})

    events = client.get(f"/api/orders/{created['id']}/events").json()

    assert [e["kind"] for e in events] == [EventKind.CREATED, EventKind.NOTE, EventKind.NOTE]
    assert [e["note"] for e in events[1:]] == ["First note", "Second note"]


def test_events_unknown_order(client: TestClient, session: Session) -> None:
    response = client.get(f"/api/orders/{uuid.uuid4()}/events")

    assert response.status_code == 404


def test_bad_vin_gets_a_plain_message(client: TestClient, session: Session) -> None:
    response = client.post("/api/orders", json={**NEW_ORDER, "vin": "1FTBW2CM5PKA1234O"})

    assert response.json()["message"] == (
        "A VIN is 17 letters and numbers, and never uses I, O or Q."
    )
