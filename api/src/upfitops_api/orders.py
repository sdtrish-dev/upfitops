"""Creating and editing build orders. Moving them between stages lives in transitions.py."""

import uuid
from typing import Any

from sqlmodel import Session, func, select

from upfitops_api.enums import EventKind, Role, Stage
from upfitops_api.errors import ApiError, ErrorCode
from upfitops_api.models import BuildOrder, OrderEvent, utcnow
from upfitops_api.schemas import OrderCreate, OrderUpdate


def get_order(session: Session, order_id: uuid.UUID, *, lock: bool = False) -> BuildOrder:
    query = select(BuildOrder).where(BuildOrder.id == order_id)
    if lock:
        # Held until commit: concurrent edits to the same build queue up
        # instead of silently overwriting each other.
        query = query.with_for_update()
    order = session.exec(query).first()
    if order is None:
        raise ApiError(404, ErrorCode.ORDER_NOT_FOUND, "That build order doesn't exist.")
    return order


# The board is public and shared, so a cap keeps one visitor from filling the
# database (and everyone's board) before the nightly reset clears it.
MAX_ORDERS = 100


def create_order(session: Session, data: OrderCreate, actor_role: Role) -> BuildOrder:
    # Two creates at the very same moment could both pass and land at 101.
    # That's fine for a soft cap, so no table lock.
    total = session.exec(select(func.count()).select_from(BuildOrder)).one()
    if total >= MAX_ORDERS:
        raise ApiError(
            409,
            ErrorCode.ORDER_LIMIT_REACHED,
            f"The demo board is full ({MAX_ORDERS} builds). It resets to the demo data "
            "every night.",
        )
    # Every new build starts at intake with no bay; the database assigns the RO number.
    order = BuildOrder.model_validate({**data.model_dump(), "stage": Stage.INTAKE})
    session.add(order)
    session.flush()
    session.add(
        OrderEvent(
            order_id=order.id, kind=EventKind.CREATED, to_stage=Stage.INTAKE, actor_role=actor_role
        )
    )
    session.commit()
    session.refresh(order)
    return order


def _words(value: str) -> str:
    return value.replace("_", " ")


def _hours(value: float) -> str:
    return f"{value:g} h"


def update_order(
    session: Session, order_id: uuid.UUID, data: OrderUpdate, actor_role: Role
) -> tuple[BuildOrder, bool]:
    """Applies the changes and returns the order and whether anything changed."""
    order = get_order(session, order_id, lock=True)
    changes = data.model_dump(exclude_unset=True)
    events: list[tuple[EventKind, str]] = []

    if "parts_status" in changes and changes["parts_status"] != order.parts_status:
        events.append(
            (
                EventKind.PARTS_UPDATE,
                f"Parts: {_words(order.parts_status)} → {_words(changes['parts_status'])}.",
            )
        )
        order.parts_status = changes["parts_status"]

    if "parts_checklist" in changes and changes["parts_checklist"] != order.parts_checklist:
        checklist: list[dict[str, Any]] = changes["parts_checklist"]
        received = sum(item["received"] for item in checklist)
        events.append(
            (EventKind.PARTS_UPDATE, f"Checklist: {received} of {len(checklist)} received.")
        )
        order.parts_checklist = checklist

    # There's no event kind for estimates, and a new kind would need a
    # migration for little gain, so a changed estimate is logged as a note.
    if "est_hours" in changes and changes["est_hours"] != order.est_hours:
        events.append(
            (
                EventKind.NOTE,
                f"Estimate: {_hours(order.est_hours)} → {_hours(changes['est_hours'])}.",
            )
        )
        order.est_hours = changes["est_hours"]

    if "note" in changes:
        events.append((EventKind.NOTE, changes["note"]))

    if events:
        order.updated_at = utcnow()
        session.add(order)
        for kind, note in events:
            session.add(OrderEvent(order_id=order.id, kind=kind, note=note, actor_role=actor_role))
        session.commit()
        session.refresh(order)
    return order, bool(events)


def list_events(session: Session, order_id: uuid.UUID) -> list[OrderEvent]:
    get_order(session, order_id)
    # Oldest first, the order the drawer's timeline reads in. id breaks ties
    # between events written in the same transaction (same timestamp).
    query = (
        select(OrderEvent)
        .where(OrderEvent.order_id == order_id)
        .order_by(OrderEvent.created_at, OrderEvent.id)  # type: ignore[arg-type]
    )
    return list(session.exec(query).all())
