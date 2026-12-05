from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import text

from upfitops_api.db import get_engine
from upfitops_api.errors import install_error_handlers
from upfitops_api.routers import auth, board, live, orders, vin

app = FastAPI(
    title="UpfitOps API",
    version="0.1.0",
    description="Dispatch board API for Backcountry Build Co., a fictional custom vehicle shop. "
    'Every error has the shape `{code, message, field?}`; see "ErrorBody".',
    # Operation ids become function names in the generated TypeScript client,
    # so use the Python function name (read_board) instead of FastAPI's default
    # (read_board_api_board_get).
    generate_unique_id_function=lambda route: route.name,
)
install_error_handlers(app)
app.include_router(auth.router)
app.include_router(board.router)
app.include_router(orders.router)
app.include_router(vin.router)
app.include_router(live.router)


class Health(BaseModel):
    status: Literal["ok"]
    database: Literal["ok", "unavailable"]


@app.get("/api/health", summary="Wake-up check", response_model=Health)
def health() -> Health:
    # The front end polls this while Render wakes up. Touching the database
    # here also wakes the Neon compute, so the first real request is fast.
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        database: Literal["ok", "unavailable"] = "ok"
    except Exception:
        database = "unavailable"
    return Health(status="ok", database=database)
