from datetime import timedelta
from typing import Any

import jwt
import pytest
from conftest import sign_in
from factories import add_bay, add_order
from fastapi.testclient import TestClient
from sqlmodel import Session

from upfitops_api.auth import ALGORITHM, get_jwt_secret
from upfitops_api.enums import PartsStatus, Role
from upfitops_api.models import utcnow

NEW_ORDER = {
    "vehicle_title": "2023 Placeholder Van",
    "customer_name": "Placeholder Customer",
    "upfit_package": "Placeholder shelving",
    "specialty_required": "general",
    "est_hours": 3,
}


def token(**claims: Any) -> str:
    now = utcnow()
    expires = now + timedelta(hours=1)
    payload = {"sub": "demo-manager", "role": "manager", "iat": now, "exp": expires}
    payload.update(claims)
    return jwt.encode(payload, get_jwt_secret(), algorithm=ALGORITHM)


@pytest.mark.parametrize("role", ["manager", "technician"])
def test_demo_login_issues_a_two_hour_token(client: TestClient, role: str) -> None:
    response = client.post("/api/auth/demo", json={"role": role})

    assert response.status_code == 200
    body = response.json()
    assert body["role"] == role
    assert body["token_type"] == "bearer"
    claims = jwt.decode(body["access_token"], get_jwt_secret(), algorithms=[ALGORITHM])
    assert claims["role"] == role
    assert timedelta(hours=1, minutes=59) < timedelta(seconds=claims["exp"] - claims["iat"])


def test_demo_login_rejects_unknown_roles(client: TestClient) -> None:
    response = client.post("/api/auth/demo", json={"role": "owner"})

    assert response.status_code == 422


def test_reading_the_board_needs_no_sign_in(client: TestClient, session: Session) -> None:
    del client.headers["Authorization"]

    assert client.get("/api/board").status_code == 200
    assert client.get("/api/metrics").status_code == 200


def test_changes_need_a_sign_in(client: TestClient, session: Session) -> None:
    del client.headers["Authorization"]
    order = add_order(session)

    responses = [
        client.post("/api/orders", json=NEW_ORDER),
        client.patch(f"/api/orders/{order.id}", json={"note": "Hi"}),
        client.patch(f"/api/orders/{order.id}/transition", json={"to_stage": "in_bay"}),
        client.get("/api/vin/1FTFW1E50PFA00001"),
    ]

    assert {(r.status_code, r.json()["code"]) for r in responses} == {(401, "not_signed_in")}


def test_expired_session(client: TestClient, session: Session) -> None:
    client.headers["Authorization"] = f"Bearer {token(exp=utcnow() - timedelta(minutes=1))}"

    response = client.post("/api/orders", json=NEW_ORDER)

    assert (response.status_code, response.json()["code"]) == (401, "session_expired")


@pytest.mark.parametrize(
    "bad_token",
    [
        jwt.encode(
            {"role": "manager"},
            "a-different-secret-that-is-long-enough-for-hs256",
            algorithm=ALGORITHM,
        ),
        token(role="owner"),
        token(role=None),
        "not-a-token",
    ],
    ids=["wrong-secret", "unknown-role", "no-role", "garbage"],
)
def test_invalid_tokens(client: TestClient, session: Session, bad_token: str) -> None:
    client.headers["Authorization"] = f"Bearer {bad_token}"

    response = client.post("/api/orders", json=NEW_ORDER)

    assert (response.status_code, response.json()["code"]) == (401, "not_signed_in")


def test_unsigned_tokens_are_refused(client: TestClient, session: Session) -> None:
    # The classic JWT trick: alg "none" and no signature. The pinned algorithm stops it.
    forged = jwt.encode({"role": "manager"}, key=None, algorithm="none")
    client.headers["Authorization"] = f"Bearer {forged}"

    assert client.post("/api/orders", json=NEW_ORDER).status_code == 401


def test_technician_can_update_parts_and_notes(client: TestClient, session: Session) -> None:
    sign_in(client, Role.TECHNICIAN)
    order = add_order(session)

    response = client.patch(
        f"/api/orders/{order.id}", json={"parts_status": "on_shelf", "note": "All in."}
    )

    assert response.status_code == 200
    events = client.get(f"/api/orders/{order.id}/events").json()
    assert {e["actor_role"] for e in events} == {"technician"}


def test_technician_cannot_create_move_or_look_up(client: TestClient, session: Session) -> None:
    sign_in(client, Role.TECHNICIAN)
    bay = add_bay(session)
    order = add_order(session, parts_status=PartsStatus.ON_SHELF)

    responses = [
        client.post("/api/orders", json=NEW_ORDER),
        client.patch(
            f"/api/orders/{order.id}/transition", json={"to_stage": "in_bay", "bay_id": bay.id}
        ),
        client.get("/api/vin/1FTFW1E50PFA00001"),
    ]

    assert {(r.status_code, r.json()["code"]) for r in responses} == {(403, "forbidden")}


def test_manager_actions_are_logged_as_manager(client: TestClient, session: Session) -> None:
    created = client.post("/api/orders", json=NEW_ORDER).json()

    [event] = client.get(f"/api/orders/{created['id']}/events").json()
    assert event["actor_role"] == "manager"
