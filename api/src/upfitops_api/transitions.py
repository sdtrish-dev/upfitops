"""Moving a build between stages, with every rule from the plan enforced here."""

import uuid

from sqlmodel import Session, func, select

from upfitops_api.enums import EventKind, PartsStatus, Role, Specialty, Stage
from upfitops_api.errors import ApiError, ErrorCode
from upfitops_api.models import BuildOrder, OrderEvent, ShopBay, utcnow
from upfitops_api.schemas import TransitionRequest
from upfitops_api.state_machine import can_transition, stage_label


def _words(value: str) -> str:
    return value.replace("_", " ")


def _claim_bay(session: Session, order: BuildOrder, request: TransitionRequest) -> ShopBay:
    """Run the gates for a move into a bay. Returns the locked bay if they all pass.

    The hard gates (bay, parts, capacity) run before the specialty warning, so
    the user is only asked to confirm an override for a move that would
    otherwise succeed. No "Override?" prompt followed by "Bay full" anyway.
    """
    if request.bay_id is None:
        raise ApiError(422, ErrorCode.BAY_REQUIRED, "Pick a bay for this build.", "bay_id")

    if order.parts_status != PartsStatus.ON_SHELF:
        raise ApiError(
            422,
            ErrorCode.PARTS_NOT_READY,
            f"{order.ro_number} can't go into a bay until every part is on the shelf "
            f"(parts are {_words(order.parts_status)}).",
            "parts_status",
        )

    # FOR UPDATE locks this bay's row until the transaction ends. A second
    # request for the same bay waits here, and then counts after the first one
    # has committed, so two people can never both take the last slot.
    bay_query = select(ShopBay).where(ShopBay.id == request.bay_id).with_for_update()
    bay = session.exec(bay_query).first()
    if bay is None:
        raise ApiError(422, ErrorCode.BAY_NOT_FOUND, "That bay doesn't exist.", "bay_id")

    # The CHECK constraint guarantees only in_bay builds hold a bay_id.
    active = session.exec(
        select(func.count()).select_from(BuildOrder).where(BuildOrder.bay_id == bay.id)
    ).one()
    if active >= bay.max_concurrent:
        raise ApiError(
            422,
            ErrorCode.BAY_FULL,
            f"{bay.name} is full ({active} of {bay.max_concurrent} slots in use).",
            "bay_id",
        )

    if _specialty_mismatch(order, bay) and not request.override:
        raise ApiError(
            409,
            ErrorCode.SPECIALTY_MISMATCH,
            f"{bay.name} is set up for {_words(bay.specialty)} work, but "
            f"{order.ro_number} needs {_words(order.specialty_required)}. Move it anyway?",
            "bay_id",
        )

    return bay


def _specialty_mismatch(order: BuildOrder, bay: ShopBay) -> bool:
    # General bays take anything; a specialty bay expects its own kind of build.
    return bay.specialty not in (Specialty.GENERAL, order.specialty_required)


def transition_order(
    session: Session, order_id: uuid.UUID, request: TransitionRequest, actor_role: Role
) -> BuildOrder:
    # Lock the order too, so a double-clicked button can't move it twice.
    order = session.exec(
        select(BuildOrder).where(BuildOrder.id == order_id).with_for_update()
    ).first()
    if order is None:
        raise ApiError(404, ErrorCode.ORDER_NOT_FOUND, "That build order doesn't exist.")

    from_stage, to_stage = order.stage, request.to_stage
    if not can_transition(from_stage, to_stage):
        raise ApiError(
            422,
            ErrorCode.INVALID_TRANSITION,
            f"{order.ro_number} can't move from {stage_label(from_stage)} "
            f"to {stage_label(to_stage)}.",
            "to_stage",
        )

    bay: ShopBay | None = None
    if to_stage == Stage.IN_BAY:
        bay = _claim_bay(session, order, request)
    elif request.bay_id is not None:
        raise ApiError(
            422, ErrorCode.BAY_NOT_ALLOWED, "Only a move into a bay takes a bay.", "bay_id"
        )

    # Leaving in_bay frees the slot: the QA / alignment rack is a separate area.
    # The event keeps the bay that was entered or left, for the audit trail.
    event_bay_id = bay.id if bay else order.bay_id
    now = utcnow()
    order.stage = to_stage
    order.bay_id = bay.id if bay else None
    order.stage_entered_at = now
    order.updated_at = now
    session.add(order)
    session.add(
        OrderEvent(
            order_id=order.id,
            kind=EventKind.TRANSITION,
            from_stage=from_stage,
            to_stage=to_stage,
            bay_id=event_bay_id,
            actor_role=actor_role,
        )
    )
    if bay and _specialty_mismatch(order, bay):
        session.add(
            OrderEvent(
                order_id=order.id,
                kind=EventKind.OVERRIDE,
                from_stage=from_stage,
                to_stage=to_stage,
                bay_id=bay.id,
                note=(
                    f"Specialty override: {_words(order.specialty_required)} build "
                    f"placed in {bay.name} ({_words(bay.specialty)})."
                ),
                actor_role=actor_role,
            )
        )
    session.commit()
    session.refresh(order)
    return order
