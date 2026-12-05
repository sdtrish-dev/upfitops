"""Read-only views of the whole shop: the board and its KPI numbers."""

from sqlmodel import Session, col, func, select

from upfitops_api.enums import PartsStatus, Stage
from upfitops_api.models import BuildOrder, ShopBay
from upfitops_api.schemas import BayRead, Board, Metrics, OrderRead


def _bays(session: Session) -> list[BayRead]:
    # One query: each bay with how many builds it holds and their quoted hours.
    # Only in_bay builds have a bay_id (a CHECK constraint makes sure).
    query = (
        select(
            ShopBay,
            func.count(col(BuildOrder.id)),
            func.coalesce(func.sum(BuildOrder.est_hours), 0),
        )
        .join(BuildOrder, col(BuildOrder.bay_id) == ShopBay.id, isouter=True)
        .group_by(col(ShopBay.id))
        .order_by(col(ShopBay.id))
    )
    return [
        BayRead(
            **bay.model_dump(),
            active_count=active,
            committed_hours=float(hours),
        )
        for bay, active, hours in session.exec(query).all()
    ]


def get_board(
    session: Session, stage: Stage | None = None, parts_status: PartsStatus | None = None
) -> Board:
    # Filters narrow the cards only. Bay counts always describe the whole shop.
    query = select(BuildOrder).order_by(col(BuildOrder.stage_entered_at), col(BuildOrder.id))
    if stage is not None:
        query = query.where(BuildOrder.stage == stage)
    if parts_status is not None:
        query = query.where(BuildOrder.parts_status == parts_status)
    orders = [OrderRead.model_validate(o) for o in session.exec(query).all()]
    return Board(bays=_bays(session), orders=orders)


def get_metrics(session: Session) -> Metrics:
    bays = _bays(session)
    capacity = sum(b.max_concurrent for b in bays)
    active = sum(b.active_count for b in bays)

    # Only a build waiting at intake can be held up by parts; anything further
    # along already passed the parts gate.
    blocked = session.exec(
        select(func.count())
        .select_from(BuildOrder)
        .where(BuildOrder.stage == Stage.INTAKE, BuildOrder.parts_status != PartsStatus.ON_SHELF)
    ).one()

    # Time in stage so far for the builds sitting in each stage right now,
    # measured with the database clock so every request agrees.
    hours_in_stage = func.extract("epoch", func.now() - BuildOrder.stage_entered_at) / 3600
    averages = dict(
        session.exec(
            select(BuildOrder.stage, func.avg(hours_in_stage)).group_by(col(BuildOrder.stage))
        ).all()
    )

    return Metrics(
        bay_utilization_pct=round(100 * active / capacity, 1) if capacity else 0.0,
        builds_blocked_by_parts=blocked,
        quoted_hours_on_floor=sum(b.committed_hours for b in bays),
        avg_hours_in_stage={
            stage: round(float(averages[stage]), 1) if stage in averages else None
            for stage in Stage
        },
    )
