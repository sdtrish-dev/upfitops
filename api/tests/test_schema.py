import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, func, select

from upfitops_api.enums import PartsStatus, Specialty, Stage
from upfitops_api.models import BuildOrder, OrderEvent, ShopBay
from upfitops_api.seed import BAYS, BUILDS, seed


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


def test_ro_numbers_come_from_the_sequence(session: Session) -> None:
    first, second = make_order(), make_order()
    session.add_all([first, second])
    session.commit()

    assert [first.ro_number, second.ro_number] == ["RO-1042", "RO-1043"]


def test_seed_loads_the_demo_shop(session: Session) -> None:
    seed(session)
    session.commit()

    assert session.exec(select(func.count()).select_from(ShopBay)).one() == len(BAYS)
    orders = session.exec(select(BuildOrder)).all()
    assert len(orders) == len(BUILDS)
    # Only builds that are physically in a bay hold one.
    assert all((o.bay_id is not None) == (o.stage == Stage.IN_BAY) for o in orders)
    # Every build has at least its "created" event.
    assert session.exec(select(func.count(func.distinct(OrderEvent.order_id)))).one() == len(BUILDS)


@pytest.mark.parametrize(
    "overrides",
    [
        {"est_hours": -1},
        {"vin": "TOOSHORT"},
        {"bay_id": 1},  # intake orders can't hold a bay
    ],
    ids=["negative-hours", "short-vin", "bay-outside-in_bay"],
)
def test_database_rejects_invalid_orders(session: Session, overrides: dict[str, object]) -> None:
    session.add(ShopBay(name="Bay X", specialty=Specialty.GENERAL, max_concurrent=1))
    session.commit()

    order = make_order()
    for key, value in overrides.items():
        setattr(order, key, value)
    session.add(order)
    with pytest.raises(IntegrityError):
        session.commit()
