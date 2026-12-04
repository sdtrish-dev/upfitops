"""Small builders for test data, so each test spells out only what it cares about."""

from itertools import count

from sqlmodel import Session

from upfitops_api.enums import PartsStatus, Specialty, Stage
from upfitops_api.models import BuildOrder, ShopBay

_bay_numbers = count(1)


def make_order(**overrides: object) -> BuildOrder:
    fields: dict[str, object] = {
        "vehicle_title": "2022 Test Truck",
        "customer_name": "Placeholder Customer",
        "upfit_package": "Placeholder package",
        "specialty_required": Specialty.GENERAL,
        "parts_status": PartsStatus.ORDERED,
        "stage": Stage.INTAKE,
        "est_hours": 4,
    }
    fields.update(overrides)
    return BuildOrder.model_validate(fields)


def add_order(session: Session, **overrides: object) -> BuildOrder:
    order = make_order(**overrides)
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


def add_bay(
    session: Session, specialty: Specialty = Specialty.GENERAL, max_concurrent: int = 2
) -> ShopBay:
    bay = ShopBay(
        name=f"Test Bay {next(_bay_numbers)}", specialty=specialty, max_concurrent=max_concurrent
    )
    session.add(bay)
    session.commit()
    session.refresh(bay)
    return bay
