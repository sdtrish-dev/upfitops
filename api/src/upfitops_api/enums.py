from enum import StrEnum


class Specialty(StrEnum):
    SUSPENSION = "suspension"
    ELECTRICAL = "electrical"
    BODY_WRAP = "body_wrap"
    GENERAL = "general"


class PartsStatus(StrEnum):
    ORDERED = "ordered"
    PARTIAL = "partial"
    ON_SHELF = "on_shelf"


class Stage(StrEnum):
    INTAKE = "intake"
    IN_BAY = "in_bay"
    QA_ALIGNMENT = "qa_alignment"
    READY_PICKUP = "ready_pickup"


class EventKind(StrEnum):
    CREATED = "created"
    TRANSITION = "transition"
    PARTS_UPDATE = "parts_update"
    NOTE = "note"
    OVERRIDE = "override"


class Role(StrEnum):
    MANAGER = "manager"
    TECHNICIAN = "technician"
