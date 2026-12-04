import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import Session

from upfitops_api.db import get_session
from upfitops_api.enums import Role
from upfitops_api.errors import error_responses
from upfitops_api.schemas import OrderRead, TransitionRequest
from upfitops_api.transitions import transition_order

router = APIRouter(prefix="/api/orders", tags=["orders"])

SessionDep = Annotated[Session, Depends(get_session)]

# Demo auth arrives in a later phase; until then every request acts as a manager.
ACTOR = Role.MANAGER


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
