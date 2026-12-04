from itertools import product

import pytest

from upfitops_api.enums import Stage
from upfitops_api.state_machine import TRANSITIONS, can_transition

ALLOWED = {
    (Stage.INTAKE, Stage.IN_BAY),
    (Stage.IN_BAY, Stage.QA_ALIGNMENT),
    (Stage.QA_ALIGNMENT, Stage.READY_PICKUP),
    (Stage.QA_ALIGNMENT, Stage.IN_BAY),  # QA fail goes back to a bay
}


def test_every_stage_has_an_entry() -> None:
    assert set(TRANSITIONS) == set(Stage)


# All 16 pairs, so a new arrow in the dict can't slip in without a test change.
@pytest.mark.parametrize(
    ("from_stage", "to_stage"), list(product(Stage, Stage)), ids=lambda s: str(s)
)
def test_transition_table(from_stage: Stage, to_stage: Stage) -> None:
    assert can_transition(from_stage, to_stage) == ((from_stage, to_stage) in ALLOWED)


def test_ready_pickup_is_final() -> None:
    assert TRANSITIONS[Stage.READY_PICKUP] == frozenset()
