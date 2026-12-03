# UpfitOps API

FastAPI + SQLModel service backed by Neon Postgres.

```sh
cp .env.example .env      # then fill in DATABASE_URL
uv sync
uv run fastapi dev src/upfitops_api/main.py   # or: uv run uvicorn upfitops_api.main:app --reload
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy src
```
