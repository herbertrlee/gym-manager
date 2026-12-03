# Gym Manager

A small web app for the coaches at a BJJ gym: class schedule, first-come-first-served cover requests, monthly themes, and quick class logs. It's built to be as fast to use as sending a message.

It's a portfolio and learning project. The design, its decisions and their trade-offs are in [`docs/design.md`](docs/design.md).

## Stack

- **Backend:** Python 3.15, FastAPI, SQLAlchemy 2, Alembic, Postgres
- **Frontend:** React + TypeScript SPA (Vite), TanStack Query, Tailwind. The typed API client is generated from FastAPI's OpenAPI spec.
- **Infra (planned):** AWS Lambda + CloudFront + Cognito, Neon Postgres, Terraform, GitHub Actions. The target is $0/month on free tiers.

## Local development

Prerequisites: [just](https://github.com/casey/just) (`brew install just`), [uv](https://docs.astral.sh/uv/), Node 22+, and a Docker runtime (e.g. OrbStack).

```sh
just setup     # install backend + frontend deps
just db        # start Postgres in Docker
just migrate   # apply migrations
just api       # FastAPI on http://localhost:8000  (docs at /docs)
just web       # Vite on http://localhost:5173 (in a second terminal)
```

Open http://localhost:5173. The home page calls `/api/health` through the Vite proxy, which mirrors how CloudFront routes `/api/*` in production.

Other commands: `just test`, `just lint`, `just check` (everything CI runs), and `just openapi`. Run `just openapi` after changing the API, then commit `frontend/openapi.json`.

## Repo layout

```
backend/    FastAPI app (src/gym_manager), Alembic migrations, tests
frontend/   React SPA; src/client is generated from openapi.json (git-ignored)
docs/       design doc
infra/      Terraform (coming with the AWS work)
```
