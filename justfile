# List available recipes
default:
    @just --list

# Install backend + frontend dependencies exactly as locked
setup:
    cd backend && uv sync
    cd frontend && npm ci

# Run the whole app in Docker (Postgres, API on :8000, web on :5173) with hot reload
dev:
    docker compose watch

# Stop the Docker stack (Postgres data is kept in a volume)
down:
    docker compose down

# Start local Postgres (docker compose) and wait until it's healthy
db:
    docker compose up -d --wait db

# Stop local Postgres (data is kept in a volume)
db-stop:
    docker compose stop db

# Apply database migrations to local Postgres
[working-directory: 'backend']
migrate:
    uv run alembic upgrade head

# Run the FastAPI dev server on :8000 with auto-reload
[working-directory: 'backend']
api:
    uv run uvicorn --factory gym_manager.main:create_app --reload --port 8000

# Run the Vite dev server on :5173 (proxies /api to :8000)
[working-directory: 'frontend']
web:
    npm run dev

# Re-export the OpenAPI spec for the frontend client generator
[working-directory: 'backend']
openapi:
    uv run gym-manager openapi ../frontend/openapi.json

# Fail if the committed OpenAPI spec is stale
[working-directory: 'backend']
openapi-check:
    #!/usr/bin/env bash
    set -euo pipefail
    fresh=$(mktemp)
    trap 'rm -f "$fresh"' EXIT
    uv run gym-manager openapi "$fresh"
    if ! diff -u ../frontend/openapi.json "$fresh"; then
        echo "error: frontend/openapi.json is stale. Run 'just openapi' and commit it." >&2
        exit 1
    fi

# Run backend tests (needs Docker for testcontainers)
[working-directory: 'backend']
test:
    uv run pytest

# Lint + typecheck backend and frontend
lint: lint-backend lint-frontend

# Check backend formatting, lint and types
[working-directory: 'backend']
lint-backend:
    uv run ruff format --check .
    uv run ruff check .
    uv run pyrefly check

# Lint + typecheck the frontend
[working-directory: 'frontend']
lint-frontend:
    npm run lint
    npm run typecheck

# Build the frontend for production
[working-directory: 'frontend']
build:
    npm run build

# Everything CI runs
check: lint openapi-check test build
