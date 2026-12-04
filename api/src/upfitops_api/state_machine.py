from upfitops_api.enums import Stage

# The one place that says how a build moves through the shop. The API, the
# tests and (through OpenAPI) the board's action buttons all read from here.
#
#   intake ──► in_bay ──► qa_alignment ──► ready_pickup
#                 ▲            │
#                 └────────────┘  (QA fail → back to a bay)
TRANSITIONS: dict[Stage, frozenset[Stage]] = {
    Stage.INTAKE: frozenset({Stage.IN_BAY}),
    Stage.IN_BAY: frozenset({Stage.QA_ALIGNMENT}),
    Stage.QA_ALIGNMENT: frozenset({Stage.READY_PICKUP, Stage.IN_BAY}),
    Stage.READY_PICKUP: frozenset(),
}


def can_transition(from_stage: Stage, to_stage: Stage) -> bool:
    return to_stage in TRANSITIONS[from_stage]


def stage_label(stage: Stage) -> str:
    """Human wording for error messages: Stage.QA_ALIGNMENT → "QA / alignment"."""
    return {
        Stage.INTAKE: "intake",
        Stage.IN_BAY: "a bay",
        Stage.QA_ALIGNMENT: "QA / alignment",
        Stage.READY_PICKUP: "ready for pickup",
    }[stage]
