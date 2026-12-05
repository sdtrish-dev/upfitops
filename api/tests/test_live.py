from conftest import sign_in
from factories import add_bay, add_order
from fastapi.testclient import TestClient
from sqlmodel import Session

from upfitops_api.enums import PartsStatus, Role
from upfitops_api.live import manager

NEW_ORDER = {
    "vehicle_title": "2023 Placeholder Van",
    "customer_name": "Placeholder Customer",
    "upfit_package": "Placeholder shelving",
    "specialty_required": "general",
    "est_hours": 3,
}


def test_a_move_reaches_every_open_board(client: TestClient, session: Session) -> None:
    bay = add_bay(session)
    order = add_order(session, parts_status=PartsStatus.ON_SHELF)

    with (
        client.websocket_connect("/ws/board") as first,
        client.websocket_connect("/ws/board") as second,
    ):
        client.patch(
            f"/api/orders/{order.id}/transition",
            json={"to_stage": "in_bay", "bay_id": bay.id},
            headers={"X-Client-Id": "tab-a"},
        )

        for board in (first, second):
            message = board.receive_json()
            assert message["type"] == "order_moved"
            assert message["order"]["ro_number"] == order.ro_number
            assert message["order"]["stage"] == "in_bay"
            assert message["order"]["bay_id"] == bay.id
            assert message["actor_role"] == "manager"
            assert message["client_id"] == "tab-a"


def test_creates_and_updates_are_pushed(client: TestClient, session: Session) -> None:
    with client.websocket_connect("/ws/board") as board:
        created = client.post("/api/orders", json=NEW_ORDER).json()
        assert board.receive_json()["type"] == "order_created"

        sign_in(client, Role.TECHNICIAN)
        client.patch(f"/api/orders/{created['id']}", json={"note": "Started"})
        message = board.receive_json()

    assert message["type"] == "order_updated"
    assert message["actor_role"] == "technician"
    assert message["client_id"] is None  # no header sent


def test_failed_changes_push_nothing(client: TestClient, session: Session) -> None:
    order = add_order(session)  # parts not on the shelf

    with client.websocket_connect("/ws/board") as board:
        response = client.patch(
            f"/api/orders/{order.id}/transition",
            json={"to_stage": "in_bay", "bay_id": add_bay(session).id},
        )
        assert response.status_code == 422
        # The next thing the socket sees is this later change, not the failed move.
        client.patch(f"/api/orders/{order.id}", json={"note": "Waiting on parts"})
        assert board.receive_json()["type"] == "order_updated"


def test_updates_that_change_nothing_push_nothing(client: TestClient, session: Session) -> None:
    order = add_order(session, parts_status=PartsStatus.PARTIAL)

    with client.websocket_connect("/ws/board") as board:
        client.patch(f"/api/orders/{order.id}", json={"parts_status": "partial"})
        client.patch(f"/api/orders/{order.id}", json={"parts_status": "on_shelf"})
        message = board.receive_json()

    assert message["order"]["parts_status"] == "on_shelf"


def test_closed_boards_are_forgotten(client: TestClient, session: Session) -> None:
    with client.websocket_connect("/ws/board") as board:
        board.send_text("ping")
        assert len(manager.connections) == 1

    order = add_order(session)
    client.patch(f"/api/orders/{order.id}", json={"note": "Nobody is listening"})

    assert manager.connections == set()
