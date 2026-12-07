from enum import StrEnum

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorCode(StrEnum):
    INVALID_TRANSITION = "invalid_transition"
    PARTS_NOT_READY = "parts_not_ready"
    BAY_REQUIRED = "bay_required"
    BAY_NOT_ALLOWED = "bay_not_allowed"
    BAY_NOT_FOUND = "bay_not_found"
    BAY_FULL = "bay_full"
    SPECIALTY_MISMATCH = "specialty_mismatch"
    ORDER_NOT_FOUND = "order_not_found"
    VIN_NOT_DECODED = "vin_not_decoded"
    VIN_LOOKUP_FAILED = "vin_lookup_failed"
    NOT_SIGNED_IN = "not_signed_in"
    SESSION_EXPIRED = "session_expired"
    FORBIDDEN = "forbidden"
    ORDER_LIMIT_REACHED = "order_limit_reached"
    RATE_LIMITED = "rate_limited"
    VALIDATION_ERROR = "validation_error"
    HTTP_ERROR = "http_error"


class ErrorBody(BaseModel):
    """Every error the API returns has this shape, so the UI needs one toast handler.

    `code` is for code (switch on it), `message` is for people (show it as is),
    `field` points at the input to highlight, when there is one.
    """

    code: ErrorCode
    message: str
    field: str | None = None


class ApiError(Exception):
    def __init__(
        self,
        status_code: int,
        code: ErrorCode,
        message: str,
        field: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = ErrorBody(code=code, message=message, field=field)
        self.headers = headers


def error_response(
    status_code: int, body: ErrorBody, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content=body.model_dump(exclude_none=True), headers=headers
    )


# Documents the error shape in OpenAPI for a route's possible error statuses.
def error_responses(*statuses: int) -> dict[int | str, dict[str, object]]:
    return {status: {"model": ErrorBody} for status in statuses}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return error_response(exc.status_code, exc.body, exc.headers)

    # FastAPI's own validation errors ({"detail": [...]}) are rewritten into the
    # same shape, reporting the first problem found.
    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0]
        path = [str(part) for part in first["loc"] if part not in ("body", "query", "path")]
        body = ErrorBody(
            code=ErrorCode.VALIDATION_ERROR,
            # Our own validators raise ValueError("..."), which Pydantic reports
            # as "Value error, ...". The prefix means nothing to a user.
            message=str(first["msg"]).removeprefix("Value error, "),
            field=".".join(path) or None,
        )
        return error_response(422, body)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        body = ErrorBody(code=ErrorCode.HTTP_ERROR, message=str(exc.detail))
        return error_response(exc.status_code, body)
