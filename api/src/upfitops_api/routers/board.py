from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import Session

from upfitops_api.board import get_board, get_metrics
from upfitops_api.db import get_session
from upfitops_api.enums import PartsStatus, Stage
from upfitops_api.errors import error_responses
from upfitops_api.schemas import Board, Metrics

router = APIRouter(prefix="/api", tags=["board"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.get(
    "/board",
    summary="The whole board: bays and build cards",
    response_model=Board,
    responses=error_responses(422),
)
def read_board(
    session: SessionDep, stage: Stage | None = None, parts_status: PartsStatus | None = None
) -> Board:
    """Bays with their current load, and build cards oldest in stage first.

    The filters narrow the cards only; bay counts always cover the whole shop.
    """
    return get_board(session, stage, parts_status)


@router.get("/metrics", summary="KPI numbers for the board header", response_model=Metrics)
def read_metrics(session: SessionDep) -> Metrics:
    return get_metrics(session)
