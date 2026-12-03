# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.15-slim AS base
COPY --from=uv /uv /usr/local/bin/uv
# The venv lives outside /app, so syncing source into /app can never touch it.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1
WORKDIR /app

# Local development, run by docker-compose.yml. The Lambda target comes later
# (docs/design.md, "Lambda packaging").
FROM base AS dev
# Dependencies get their own layer, so code edits don't reinstall them.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev
EXPOSE 8000
CMD ["uvicorn", "--factory", "gym_manager.main:create_app", "--reload", "--host", "0.0.0.0", "--port", "8000"]
