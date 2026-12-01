.PHONY: help setup db db-stop migrate api web openapi test lint check

help: ## Show available commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

setup: ## Install backend + frontend dependencies
	cd backend && uv sync
	cd frontend && npm install

db: ## Start local Postgres (docker compose) and wait until it's healthy
	docker compose up -d --wait db

db-stop: ## Stop local Postgres (data is kept in a volume)
	docker compose stop db

migrate: ## Apply database migrations to local Postgres
	cd backend && uv run alembic upgrade head

api: ## Run the FastAPI dev server on :8000 with auto-reload
	cd backend && uv run uvicorn --factory gym_manager.main:create_app --reload --port 8000

web: ## Run the Vite dev server on :5173 (proxies /api to :8000)
	cd frontend && npm run dev

openapi: ## Re-export the OpenAPI spec for the frontend client generator
	cd backend && uv run python -m gym_manager.export_openapi ../frontend/openapi.json

test: ## Run backend tests (needs Docker for testcontainers)
	cd backend && uv run pytest

lint: ## Lint + typecheck backend and frontend
	cd backend && uv run ruff format --check . && uv run ruff check . && uv run pyrefly check
	cd frontend && npm run lint && npm run typecheck

check: lint test ## Everything CI runs
