import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from upfitops_api.enums import EventKind, PartsStatus, Role, Specialty, Stage

# Predictable constraint names (ck_build_orders_stage, fk_..., ...). Postgres
# needs names to be unique per table, and Alembic needs them to drop/alter later.
SQLModel.metadata.naming_convention = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Postgres sequence behind the human-friendly RO numbers (RO-1042, RO-1043, ...).
RO_START = 1042
RO_SEQUENCE = sa.Sequence("ro_number_seq", start=RO_START, metadata=SQLModel.metadata)


def utcnow() -> datetime:
    return datetime.now(UTC)


def enum_column(
    enum: type[StrEnum], name: str, *, nullable: bool = False, index: bool = False
) -> Any:
    # Stored as VARCHAR + CHECK constraint instead of a native Postgres ENUM type.
    # Native enums need ALTER TYPE migrations for every new value; a CHECK
    # constraint is just dropped and recreated. The Python StrEnum stays the
    # single source of truth either way.
    return sa.Column(
        name,
        sa.Enum(
            enum,
            native_enum=False,
            create_constraint=True,
            length=32,
            name=name,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=nullable,
        index=index,
    )


def timestamp_column(*, index: bool = False) -> Any:
    return sa.Column(
        sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=index
    )


class ShopBay(SQLModel, table=True):
    __tablename__ = "shop_bays"
    # Table models skip Pydantic validation, so the important limits are
    # enforced by the database too.
    __table_args__ = (sa.CheckConstraint("max_concurrent BETWEEN 1 AND 10", name="max_concurrent"),)

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=60, unique=True)
    specialty: Specialty = Field(sa_column=enum_column(Specialty, "specialty"))
    max_concurrent: int = Field(ge=1, le=10)


class BuildOrder(SQLModel, table=True):
    __tablename__ = "build_orders"
    __table_args__ = (
        sa.CheckConstraint("est_hours >= 0 AND est_hours <= 500", name="est_hours"),
        sa.CheckConstraint("vin IS NULL OR char_length(vin) = 17", name="vin_length"),
        # Only a build that is physically in a bay may hold one.
        sa.CheckConstraint("bay_id IS NULL OR stage = 'in_bay'", name="bay_only_in_bay"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    ro_number: str | None = Field(
        default=None,
        sa_column=sa.Column(
            sa.String(16),
            nullable=False,
            unique=True,
            # Numbered by the database, so two simultaneous creates can never
            # get the same RO number.
            server_default=sa.text("'RO-' || nextval('ro_number_seq')"),
        ),
    )
    vin: str | None = Field(default=None, min_length=17, max_length=17)
    vehicle_title: str = Field(max_length=120)
    customer_name: str = Field(max_length=120)
    upfit_package: str = Field(max_length=120)
    specialty_required: Specialty = Field(sa_column=enum_column(Specialty, "specialty_required"))
    parts_status: PartsStatus = Field(sa_column=enum_column(PartsStatus, "parts_status"))
    parts_checklist: list[dict[str, Any]] = Field(
        default_factory=list,
        sa_column=sa.Column(JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
    )
    stage: Stage = Field(sa_column=enum_column(Stage, "stage", index=True))
    est_hours: float = Field(ge=0, le=500)
    bay_id: int | None = Field(default=None, foreign_key="shop_bays.id", index=True)
    stage_entered_at: datetime = Field(default_factory=utcnow, sa_column=timestamp_column())
    created_at: datetime = Field(default_factory=utcnow, sa_column=timestamp_column())
    updated_at: datetime = Field(default_factory=utcnow, sa_column=timestamp_column())


class OrderEvent(SQLModel, table=True):
    __tablename__ = "order_events"

    id: int | None = Field(default=None, primary_key=True)
    order_id: uuid.UUID = Field(
        sa_column=sa.Column(
            sa.Uuid,
            sa.ForeignKey("build_orders.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        )
    )
    kind: EventKind = Field(sa_column=enum_column(EventKind, "kind"))
    from_stage: Stage | None = Field(
        default=None, sa_column=enum_column(Stage, "from_stage", nullable=True)
    )
    to_stage: Stage | None = Field(
        default=None, sa_column=enum_column(Stage, "to_stage", nullable=True)
    )
    bay_id: int | None = Field(default=None, foreign_key="shop_bays.id")
    note: str | None = Field(default=None, max_length=500)
    actor_role: Role = Field(sa_column=enum_column(Role, "actor_role"))
    created_at: datetime = Field(default_factory=utcnow, sa_column=timestamp_column(index=True))
