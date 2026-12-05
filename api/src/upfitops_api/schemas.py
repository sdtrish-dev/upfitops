"""Request and response bodies. Kept apart from the table models so the public
API (and the TypeScript types generated from it) doesn't change every time a
column does."""

import re
import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
    model_validator,
)

from upfitops_api.enums import EventKind, PartsStatus, Role, Specialty, Stage
from upfitops_api.state_machine import TRANSITIONS

# Trimmed, non-empty, length-capped text for every free-text field.
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
NoteText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
VIN_PATTERN = re.compile(r"[A-HJ-NPR-Z0-9]{17}")


def normalize_vin(value: str) -> str:
    """Trim and uppercase, then check: 17 characters, never I, O or Q (they're
    left out of VINs so they can't be mistaken for 1 and 0)."""
    vin = value.strip().upper()
    if not VIN_PATTERN.fullmatch(vin):
        raise ValueError("A VIN is 17 letters and numbers, and never uses I, O or Q.")
    return vin


Vin = Annotated[str, AfterValidator(normalize_vin)]
Hours = Annotated[float, Field(ge=0, le=500)]


class TransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    to_stage: Stage
    bay_id: int | None = Field(default=None, ge=1)
    # Sent after the user confirms a specialty-mismatch warning.
    override: bool = False


class ChecklistItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    received: bool


Checklist = Annotated[list[ChecklistItem], Field(max_length=30)]


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vin: Vin | None = None
    vehicle_title: ShortText
    customer_name: ShortText
    upfit_package: ShortText
    specialty_required: Specialty
    parts_status: PartsStatus = PartsStatus.ORDERED
    parts_checklist: Checklist = []
    est_hours: Hours


class OrderUpdate(BaseModel):
    """Everything a technician can change without moving the build. All optional."""

    model_config = ConfigDict(extra="forbid")

    parts_status: PartsStatus | None = None
    parts_checklist: Checklist | None = None
    est_hours: Hours | None = None
    note: NoteText | None = None

    @model_validator(mode="after")
    def not_empty(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Send at least one field to update.")
        # Omit a field to leave it alone; null isn't a value any of them can take.
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("Fields can't be null. Leave out the ones that don't change.")
        return self


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ro_number: str
    vin: str | None
    vehicle_title: str
    customer_name: str
    upfit_package: str
    specialty_required: Specialty
    parts_status: PartsStatus
    parts_checklist: list[ChecklistItem]
    stage: Stage
    est_hours: float
    bay_id: int | None
    stage_entered_at: datetime
    created_at: datetime
    updated_at: datetime

    # Lets the board show only the buttons for legal moves without keeping a
    # second copy of the transition table in TypeScript.
    @computed_field  # type: ignore[prop-decorator]
    @property
    def next_stages(self) -> list[Stage]:
        return [stage for stage in Stage if stage in TRANSITIONS[self.stage]]


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: uuid.UUID
    kind: EventKind
    from_stage: Stage | None
    to_stage: Stage | None
    bay_id: int | None
    note: str | None
    actor_role: Role
    created_at: datetime


class BayRead(BaseModel):
    id: int
    name: str
    specialty: Specialty
    max_concurrent: int
    active_count: int = Field(description="Builds in this bay right now.")
    committed_hours: float = Field(description="Quoted hours of the builds in this bay.")


class Board(BaseModel):
    bays: list[BayRead]
    orders: list[OrderRead]


class Metrics(BaseModel):
    bay_utilization_pct: float = Field(description="Builds in bays ÷ total bay slots, as a %.")
    builds_blocked_by_parts: int = Field(
        description="Builds at intake whose parts aren't all on the shelf."
    )
    quoted_hours_on_floor: float = Field(description="Quoted hours of every build in a bay.")
    avg_hours_in_stage: dict[Stage, float | None] = Field(
        description="Average hours the builds in each stage right now have been there. "
        "null when the stage is empty."
    )


class VinDecode(BaseModel):
    vin: str
    year: int | None
    make: str
    model: str
    trim: str | None
    body_class: str | None
    vehicle_title: str = Field(description="Ready to use as the order title (2024 Toyota Tacoma).")


class DemoLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Role


class DemoSession(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    role: Role
    expires_at: datetime
