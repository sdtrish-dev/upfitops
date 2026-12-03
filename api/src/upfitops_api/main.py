from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import text

from upfitops_api.db import get_engine

app = FastAPI(title="UpfitOps API", version="0.1.0")


class Health(BaseModel):
    status: Literal["ok"]
    database: Literal["ok", "unavailable"]


@app.get("/api/health", response_model=Health)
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
