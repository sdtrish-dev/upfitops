import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import Session

from upfitops_api.auth import CurrentRole, ManagerRole
from upfitops_api.db import get_session
from upfitops_api.errors import error_responses
from upfitops_api.live import NotifierDep
from upfitops_api.orders import create_order, list_events, update_order
from upfitops_api.ratelimit import write_limit
from upfitops_api.schemas import EventRead, OrderCreate, OrderRead, OrderUpdate, TransitionRequest
from upfitops_api.transitions import transition_order

router = APIRouter(prefix="/api/orders", tags=["orders"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.post(
    "",
    summary="Create a build order",
    response_model=OrderRead,
    status_code=201,
    responses=error_responses(401, 403, 409, 422, 429),
    dependencies=[Depends(write_limit)],
)
def create_build_order(
    body: OrderCreate, session: SessionDep, role: ManagerRole, notify: NotifierDep
) -> OrderRead:
    """Starts the build at `intake` with no bay and assigns the next RO number.

    Managers only. Writes a `created` event. The demo board holds at most
    100 builds until the nightly reset.

    Errors: `not_signed_in` / `session_expired` (401), `forbidden` (403),
    `order_limit_reached` (409), `validation_error` (422), `rate_limited` (429).
    """
    order = create_order(session, body, role)
    notify.order_changed("order_created", order, role)
    return OrderRead.model_validate(order)


@router.patch(
    "/{order_id}",
    summary="Update parts, estimate or add a note",
    response_model=OrderRead,
    responses=error_responses(401, 404, 422, 429),
    dependencies=[Depends(write_limit)],
)
def update_build_order(
    order_id: uuid.UUID,
    body: OrderUpdate,
    session: SessionDep,
    role: CurrentRole,
    notify: NotifierDep,
) -> OrderRead:
    """Send only the fields that change. Each real change writes an audit event
    (`parts_update` or `note`). Stages change through the transition endpoint.

    Managers and technicians. Errors: `not_signed_in` / `session_expired` (401),
    `order_not_found` (404), `validation_error` (422), `rate_limited` (429).
    """
    order, changed = update_order(session, order_id, body, role)
    if changed:
        notify.order_changed("order_updated", order, role)
    return OrderRead.model_validate(order)


@router.patch(
    "/{order_id}/transition",
    summary="Move a build to another stage",
    response_model=OrderRead,
    responses=error_responses(401, 403, 404, 409, 422, 429),
    dependencies=[Depends(write_limit)],
)
def transition_build_order(
    order_id: uuid.UUID,
    body: TransitionRequest,
    session: SessionDep,
    role: ManagerRole,
    notify: NotifierDep,
) -> OrderRead:
    """Managers only. Allowed moves: intake → in_bay → qa_alignment → ready_pickup, and
    qa_alignment → in_bay when QA fails. Leaving a bay frees it.

    A move into a bay needs `bay_id` and is checked in this order:
    `bay_required`, `parts_not_ready`, `bay_not_found`, `bay_full` (all 422),
    then `specialty_mismatch` (409). After a 409, resend with `override: true`
    to move anyway; that also writes an `override` event.

    Other errors: `invalid_transition`, `bay_not_allowed`, `validation_error`
    (422), `order_not_found` (404), `not_signed_in` / `session_expired` (401),
    `forbidden` (403), `rate_limited` (429).
    """
    order = transition_order(session, order_id, body, role)
    notify.order_changed("order_moved", order, role)
    return OrderRead.model_validate(order)


@router.get(
    "/{order_id}/events",
    summary="Audit trail for a build",
    response_model=list[EventRead],
    responses=error_responses(404, 422),
)
def list_build_order_events(order_id: uuid.UUID, session: SessionDep) -> list[EventRead]:
    """Every event for the build, oldest first. Errors: `order_not_found` (404)."""
    return [EventRead.model_validate(e) for e in list_events(session, order_id)]
