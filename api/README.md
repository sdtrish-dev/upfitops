# UpfitOps API

FastAPI + SQLModel service backed by Neon Postgres.

```sh
cp .env.example .env      # then fill in DATABASE_URL
uv sync
uv run uvicorn upfitops_api.main:app --reload   # http://127.0.0.1:8000/docs

# database
uv run alembic upgrade head                      # apply migrations to DATABASE_URL (Neon dev)
uv run alembic revision --autogenerate -m "..."  # new migration after changing models.py
uv run python -m upfitops_api.seed               # wipe and reload the demo shop

# tests need the throwaway Postgres (from the repo root: docker compose up -d)
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy src
```
