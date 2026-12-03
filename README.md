# UpfitOps

A shop-floor dispatch board for **Backcountry Build Co.**, a fictional shop that builds overland rigs, lifted trucks and fleet vans. Builds move through intake → bay → QA/alignment → pickup, with business rules (parts gate, bay capacity, specialty match) enforced by the API.

> Work in progress.

## Stack

- **API** (`api/`): Python, FastAPI, SQLModel, Alembic, Postgres (Neon). Managed with [uv](https://docs.astral.sh/uv/). Hosted on Render.
- **Web** (`web/`): React, TypeScript, Vite, Tailwind CSS, GSAP. Hosted on Cloudflare Workers static assets.

## Getting started

```sh
git config core.hooksPath .githooks   # enable the repo's git hooks

cd api && cp .env.example .env        # fill in DATABASE_URL
uv sync && uv run uvicorn upfitops_api.main:app --reload

cd ../web && npm install && npm run dev
```

See `api/README.md` and `web/README.md` for lint, type-check and test commands.
