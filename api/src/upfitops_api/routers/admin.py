"""The nightly reset, called by a scheduled GitHub Action.

The board is public and shared, so it drifts during the day. Every night it
goes back to the seed data, which also clears the order cap. The Action only
holds ADMIN_TOKEN, which can do exactly this, rather than the production
database password.
"""

import secrets
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Header
from pydantic import BaseModel
from sqlalchemy import text
from sqlmodel import Session

from upfitops_api.config import get_settings
from upfitops_api.db import get_session
from upfitops_api.errors import ApiError, ErrorCode
from upfitops_api.live import BoardReset, manager
from upfitops_api.ratelimit import admin_limit
from upfitops_api.seed import BAYS, BUILDS, reset, seed

# Left out of the OpenAPI docs: it's for the Action, not the front end.
router = APIRouter(prefix="/api/admin", tags=["admin"], include_in_schema=False)


def require_admin(
    x_admin_token: Annotated[str | None, Header(max_length=256)] = None,
) -> None:
    expected = get_settings().admin_token
    if not expected:
        # Not configured (local dev): act as if the route didn't exist.
        raise ApiError(404, ErrorCode.HTTP_ERROR, "Not Found")
    if len(expected) < 32:
        raise RuntimeError("ADMIN_TOKEN must be at least 32 characters.")
    # compare_digest takes the same time however much of the token matches,
    # so response times give nothing away.
    if x_admin_token is None or not secrets.compare_digest(x_admin_token, expected):
        raise ApiError(403, ErrorCode.FORBIDDEN, "That admin token isn't valid.")


class ResetResult(BaseModel):
    bays: int
    builds: int


@router.post("/reset", dependencies=[Depends(admin_limit), Depends(require_admin)])
def reset_demo(
    session: Annotated[Session, Depends(get_session)], background_tasks: BackgroundTasks
) -> ResetResult:
    """Wipes the board and reloads the seed data, then tells every open board."""
    # TRUNCATE waits for every open transaction on these tables, and every
    # other request queues up behind it. Give up after a few seconds instead
    # of freezing the board; the Action retries.
    session.execute(text("SET LOCAL lock_timeout = '5s'"))
    reset(session)
    seed(session)
    session.commit()
    background_tasks.add_task(manager.broadcast, BoardReset())
    return ResetResult(bays=len(BAYS), builds=len(BUILDS))
