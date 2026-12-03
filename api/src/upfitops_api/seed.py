"""Demo data for Backcountry Build Co. (a fictional shop; every name here is made up).

uv run python -m upfitops_api.seed           # wipe and reseed DATABASE_URL
"""

import argparse
import sys
from dataclasses import dataclass, field
from datetime import timedelta

from sqlalchemy import text
from sqlmodel import Session

from upfitops_api.config import get_settings
from upfitops_api.db import get_engine
from upfitops_api.enums import EventKind, PartsStatus, Role, Specialty, Stage
from upfitops_api.models import RO_START, BuildOrder, OrderEvent, ShopBay, utcnow

BAYS = [
    ShopBay(name="Bay 1 · Suspension", specialty=Specialty.SUSPENSION, max_concurrent=2),
    ShopBay(name="Bay 2 · 12V & Lighting", specialty=Specialty.ELECTRICAL, max_concurrent=2),
    ShopBay(name="Bay 3 · Wrap Booth", specialty=Specialty.BODY_WRAP, max_concurrent=1),
    ShopBay(name="Bay 4 · General", specialty=Specialty.GENERAL, max_concurrent=2),
]


@dataclass
class SeedBuild:
    vehicle_title: str
    customer_name: str
    upfit_package: str
    specialty_required: Specialty
    parts_status: PartsStatus
    stage: Stage
    est_hours: float
    hours_in_stage: float
    checklist: list[tuple[str, bool]] = field(default_factory=list)
    bay_name: str | None = None


BUILDS = [
    SeedBuild(
        "2024 Toyota Tacoma TRD Off-Road",
        "Marisol Vega",
        '3" lift, 33" all-terrains',
        Specialty.SUSPENSION,
        PartsStatus.ON_SHELF,
        Stage.IN_BAY,
        est_hours=14,
        hours_in_stage=5,
        checklist=[("Lift kit", True), ("Upper control arms", True), ("33x10.5 tires", True)],
        bay_name="Bay 1 · Suspension",
    ),
    SeedBuild(
        "2023 Ford Transit 250 High Roof",
        "Bramblewood Plumbing (fleet)",
        "Fleet shelving and ladder rack",
        Specialty.GENERAL,
        PartsStatus.ON_SHELF,
        Stage.IN_BAY,
        est_hours=9,
        hours_in_stage=2,
        checklist=[("Shelving units", True), ("Ladder rack", True), ("Partition", True)],
        bay_name="Bay 4 · General",
    ),
    SeedBuild(
        "2022 Jeep Gladiator Rubicon",
        "Theo Nakamura",
        "Overland bed rack and rooftop tent",
        Specialty.GENERAL,
        PartsStatus.ORDERED,
        Stage.INTAKE,
        est_hours=11,
        hours_in_stage=30,
        checklist=[("Bed rack", False), ("Rooftop tent", False), ("Recovery board mounts", True)],
    ),
    SeedBuild(
        "2021 Ram 2500 Power Wagon",
        "Jess Okafor",
        "Leveling kit and steering stabilizer",
        Specialty.SUSPENSION,
        PartsStatus.ON_SHELF,
        Stage.QA_ALIGNMENT,
        est_hours=6,
        hours_in_stage=1.5,
        checklist=[("Leveling kit", True), ("Steering stabilizer", True)],
    ),
    SeedBuild(
        "2024 Ford Bronco Badlands",
        "Ridgeback Trail Tours (fleet)",
        "Full matte olive wrap",
        Specialty.BODY_WRAP,
        PartsStatus.ON_SHELF,
        Stage.IN_BAY,
        est_hours=20,
        hours_in_stage=7,
        checklist=[("Matte olive film", True), ("Door jamb kit", True)],
        bay_name="Bay 3 · Wrap Booth",
    ),
    SeedBuild(
        "2020 Toyota 4Runner TRD Pro",
        "Sam Delgado",
        "Light bar, rock lights, aux switch panel",
        Specialty.ELECTRICAL,
        PartsStatus.PARTIAL,
        Stage.INTAKE,
        est_hours=8,
        hours_in_stage=20,
        checklist=[
            ("40in light bar", True),
            ("Rock light kit", False),
            ("6-gang switch panel", True),
        ],
    ),
    SeedBuild(
        "2023 Mercedes-Benz Sprinter 144 4x4",
        "Ava Lindqvist",
        "Camper electrical: lithium bank and solar",
        Specialty.ELECTRICAL,
        PartsStatus.ON_SHELF,
        Stage.READY_PICKUP,
        est_hours=26,
        hours_in_stage=3,
        checklist=[("200Ah lithium battery", True), ("400W solar kit", True), ("Inverter", True)],
    ),
]

# The stages each seeded build walked through, for a believable audit trail.
PATH_TO = {
    Stage.INTAKE: [],
    Stage.IN_BAY: [Stage.IN_BAY],
    Stage.QA_ALIGNMENT: [Stage.IN_BAY, Stage.QA_ALIGNMENT],
    Stage.READY_PICKUP: [Stage.IN_BAY, Stage.QA_ALIGNMENT, Stage.READY_PICKUP],
}


def reset(session: Session) -> None:
    """Empty every table and restart the RO numbers."""
    session.execute(text("TRUNCATE order_events, build_orders, shop_bays RESTART IDENTITY CASCADE"))
    session.execute(text(f"ALTER SEQUENCE ro_number_seq RESTART WITH {RO_START}"))


def seed(session: Session) -> None:
    bays = {b.name: ShopBay.model_validate(b) for b in BAYS}
    session.add_all(bays.values())
    session.flush()

    now = utcnow()
    for build in BUILDS:
        path = PATH_TO[build.stage]
        stage_entered_at = now - timedelta(hours=build.hours_in_stage)
        # Spread earlier events out before the current stage began.
        created_at = stage_entered_at - timedelta(hours=4 * len(path) + 2)

        bay = bays[build.bay_name] if build.bay_name else None
        order = BuildOrder(
            vehicle_title=build.vehicle_title,
            customer_name=build.customer_name,
            upfit_package=build.upfit_package,
            specialty_required=build.specialty_required,
            parts_status=build.parts_status,
            parts_checklist=[{"label": label, "received": got} for label, got in build.checklist],
            stage=build.stage,
            est_hours=build.est_hours,
            bay_id=bay.id if bay else None,
            stage_entered_at=stage_entered_at,
            created_at=created_at,
            updated_at=stage_entered_at,
        )
        session.add(order)
        session.flush()

        session.add(
            OrderEvent(
                order_id=order.id,
                kind=EventKind.CREATED,
                to_stage=Stage.INTAKE,
                actor_role=Role.MANAGER,
                created_at=created_at,
            )
        )
        previous = Stage.INTAKE
        for i, stage in enumerate(path):
            at = (
                stage_entered_at
                if stage == build.stage
                else created_at + timedelta(hours=4 * i + 2)
            )
            # Builds that have left the bay no longer hold one, so their
            # in_bay event points at a bay that suits the job.
            event_bay = bay or next(
                b for b in bays.values() if b.specialty == build.specialty_required
            )
            session.add(
                OrderEvent(
                    order_id=order.id,
                    kind=EventKind.TRANSITION,
                    from_stage=previous,
                    to_stage=stage,
                    bay_id=event_bay.id if stage == Stage.IN_BAY else None,
                    actor_role=Role.MANAGER,
                    created_at=at,
                )
            )
            previous = stage


def main() -> None:
    parser = argparse.ArgumentParser(description="Wipe the database and load demo data.")
    parser.add_argument(
        "--allow-production",
        action="store_true",
        help="Required when ENVIRONMENT=production (the nightly reset).",
    )
    args = parser.parse_args()

    if get_settings().environment == "production" and not args.allow_production:
        sys.exit("Refusing to wipe a production database without --allow-production.")

    with Session(get_engine()) as session:
        reset(session)
        seed(session)
        session.commit()
    print(f"Seeded {len(BAYS)} bays and {len(BUILDS)} builds.")


if __name__ == "__main__":
    main()
