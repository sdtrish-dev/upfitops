import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import Session

from upfitops_api.db import get_session
from upfitops_api.enums import Role
from upfitops_api.errors import error_responses
from upfitops_api.orders import create_order, list_events, update_order
from upfitops_api.schemas import EventRead, OrderCreate, OrderRead, OrderUpdate, TransitionRequest
from upfitops_api.transitions import transition_order

router = APIRouter(prefix="/api/orders", tags=["orders"])

SessionDep = Annotated[Session, Depends(get_session)]

# Demo auth arrives in a later phase; until then every request acts as a manager.
ACTOR = Role.MANAGER


@router.post(
    "",
    summary="Create a build order",
    response_model=OrderRead,
    status_code=201,
    responses=error_responses(422),
)
def create_build_order(body: OrderCreate, session: SessionDep) -> OrderRead:
    """Starts the build at `intake` with no bay and assigns the next RO number.

    Writes a `created` event. Errors: `validation_error`.
    """
    return OrderRead.model_validate(create_order(session, body, ACTOR))


@router.patch(
    "/{order_id}",
    summary="Update parts, estimate or add a note",
    response_model=OrderRead,
    responses=error_responses(404, 422),
)
def update_build_order(order_id: uuid.UUID, body: OrderUpdate, session: SessionDep) -> OrderRead:
    """Send only the fields that change. Each real change writes an audit event
    (`parts_update` or `note`). Stages change through the transition endpoint.

    Errors: `order_not_found` (404), `validation_error` (422).
    """
    return OrderRead.model_validate(update_order(session, order_id, body, ACTOR))


@router.patch(
    "/{order_id}/transition",
    summary="Move a build to another stage",
    response_model=OrderRead,
    responses=error_responses(404, 409, 422),
)
def transition_build_order(
    order_id: uuid.UUID, body: TransitionRequest, session: SessionDep
) -> OrderRead:
    """Allowed moves: intake → in_bay → qa_alignment → ready_pickup, and
    qa_alignment → in_bay when QA fails. Leaving a bay frees it.

    A move into a bay needs `bay_id` and is checked in this order:
    `bay_required`, `parts_not_ready`, `bay_not_found`, `bay_full` (all 422),
    then `specialty_mismatch` (409). After a 409, resend with `override: true`
    to move anyway; that also writes an `override` event.

    Other errors: `invalid_transition`, `bay_not_allowed`, `validation_error`
    (422), `order_not_found` (404).
    """
    return OrderRead.model_validate(transition_order(session, order_id, body, ACTOR))


@router.get(
    "/{order_id}/events",
    summary="Audit trail for a build",
    response_model=list[EventRead],
    responses=error_responses(404, 422),
)
def list_build_order_events(order_id: uuid.UUID, session: SessionDep) -> list[EventRead]:
    """Every event for the build, oldest first. Errors: `order_not_found` (404)."""
    return [EventRead.model_validate(e) for e in list_events(session, order_id)]
