from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from gym_manager.api import health
from gym_manager.config import Settings


def _operation_id(route: APIRoute) -> str:
    # Use the endpoint function's name as the OpenAPI operationId, so the
    # generated TypeScript client gets `health()` rather than `healthApiHealthGet()`.
    return route.name


def create_app(settings: Settings | None = None) -> FastAPI:
    """App factory. Tests pass their own Settings, e.g. pointing at a throwaway DB."""
    settings = settings or Settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        yield
        engine.dispose()

    app = FastAPI(
        title="Gym Manager API",
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=_operation_id,
    )
    app.state.session_factory = sessionmaker(engine, expire_on_commit=False)

    # Everything lives under /api: same path CloudFront routes to Lambda in prod,
    # and the Vite dev server proxies locally.
    app.include_router(health.router, prefix="/api")
    return app
