"""Request and response bodies. Kept apart from the table models so the public
API (and the TypeScript types generated from it) doesn't change every time a
column does."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

from upfitops_api.enums import PartsStatus, Specialty, Stage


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
