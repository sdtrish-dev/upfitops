"""Demo auth: a signed token that says "manager" or "technician".

There are no accounts or passwords. Anyone can pick a role, which is the point
of a demo. The token still matters: it's what the API checks before letting a
request change anything, and it's what fills `actor_role` on audit events.
"""

import secrets
from datetime import timedelta
from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from upfitops_api.config import get_settings
from upfitops_api.enums import Role
from upfitops_api.errors import ApiError, ErrorCode
from upfitops_api.models import utcnow
from upfitops_api.schemas import DemoSession

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=2)


@lru_cache
def get_jwt_secret() -> str:
    settings = get_settings()
    if settings.jwt_secret:
        # HS256 keys shorter than the hash (32 bytes) are guessable offline.
        if len(settings.jwt_secret) < 32:
            raise RuntimeError("JWT_SECRET must be at least 32 characters.")
        return settings.jwt_secret
    if settings.environment == "production":
        raise RuntimeError("JWT_SECRET must be set in production.")
    # Local convenience: a fresh secret per process.
    return secrets.token_urlsafe(48)


def issue_token(role: Role) -> DemoSession:
    now = utcnow()
    expires_at = now + TOKEN_LIFETIME
    claims = {"sub": f"demo-{role}", "role": str(role), "iat": now, "exp": expires_at}
    token = jwt.encode(claims, get_jwt_secret(), algorithm=ALGORITHM)
    return DemoSession(access_token=token, role=role, expires_at=expires_at)


# auto_error=False so a missing header gets our error shape, not FastAPI's.
bearer = HTTPBearer(auto_error=False)


def current_role(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Role:
    if credentials is None:
        raise ApiError(401, ErrorCode.NOT_SIGNED_IN, "Pick a demo role to make changes.")
    try:
        # algorithms is pinned: never let the token choose how it's checked.
        claims = jwt.decode(credentials.credentials, get_jwt_secret(), algorithms=[ALGORITHM])
        return Role(claims["role"])
    except jwt.ExpiredSignatureError as error:
        raise ApiError(
            401, ErrorCode.SESSION_EXPIRED, "Your demo session ended. Pick a role again."
        ) from error
    except (jwt.InvalidTokenError, KeyError, ValueError) as error:
        raise ApiError(
            401, ErrorCode.NOT_SIGNED_IN, "That session isn't valid. Pick a role again."
        ) from error


CurrentRole = Annotated[Role, Depends(current_role)]


def require_manager(role: CurrentRole) -> Role:
    if role != Role.MANAGER:
        raise ApiError(
            403,
            ErrorCode.FORBIDDEN,
            "Technicians can update parts and add notes. Ask a shop manager to do this.",
        )
    return role


ManagerRole = Annotated[Role, Depends(require_manager)]
