from fastapi import APIRouter

from upfitops_api.auth import issue_token
from upfitops_api.errors import error_responses
from upfitops_api.schemas import DemoLogin, DemoSession

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/demo",
    summary="Start a demo session as a manager or a technician",
    response_model=DemoSession,
    responses=error_responses(422),
)
def demo_login(body: DemoLogin) -> DemoSession:
    """Returns a bearer token valid for 2 hours. Send it as
    `Authorization: Bearer <token>` on every request that changes something.

    Managers can do everything. Technicians can update parts and add notes,
    but can't create builds, move them between stages or look up VINs.
    """
    return issue_token(body.role)
