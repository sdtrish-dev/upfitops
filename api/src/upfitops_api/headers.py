"""Security headers on every HTTP response.

The API only returns JSON, so its Content Security Policy allows nothing at
all: if a response were ever opened as a page, it couldn't load or run
anything. The exception is the interactive docs at /docs, which load Swagger
UI from a CDN and start it with an inline script.
"""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from upfitops_api.config import get_settings

API_CSP = "default-src 'none'; frame-ancestors 'none'"

# Swagger UI's page (FastAPI's get_swagger_ui_html): CSS and JS from jsDelivr,
# an inline script that starts it, a favicon from fastapi.tiangolo.com, inline
# SVG icons as data: URLs, and a fetch of /openapi.json.
DOCS_CSP = (
    "default-src 'none'; "
    "script-src https://cdn.jsdelivr.net 'unsafe-inline'; "
    "style-src https://cdn.jsdelivr.net 'unsafe-inline'; "
    "img-src https://fastapi.tiangolo.com data:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)
DOCS_PATHS = ("/docs", "/docs/oauth2-redirect")

BASE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    # Old browsers that don't read frame-ancestors.
    "X-Frame-Options": "DENY",
}

# Tells browsers to use HTTPS only, for a year. Production only: there's no
# HTTPS on localhost, and browsers ignore it over plain HTTP anyway.
HSTS = "max-age=31536000; includeSubDomains"


def install_security_headers(app: FastAPI) -> None:
    production = get_settings().environment == "production"

    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers.update(BASE_HEADERS)
        csp = DOCS_CSP if request.url.path in DOCS_PATHS else API_CSP
        response.headers["Content-Security-Policy"] = csp
        if production:
            response.headers["Strict-Transport-Security"] = HSTS
        return response
