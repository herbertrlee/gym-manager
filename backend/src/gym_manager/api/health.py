from enum import StrEnum

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from gym_manager.db import SessionDep

router = APIRouter(tags=["health"])


class HealthState(StrEnum):
    OK = "ok"
    DEGRADED = "degraded"


class DependencyState(StrEnum):
    OK = "ok"
    UNAVAILABLE = "unavailable"


class HealthStatus(BaseModel):
    status: HealthState
    database: DependencyState


@router.get("/health")
def health(session: SessionDep, response: Response) -> HealthStatus:
    """Liveness plus a database round-trip. Returns 503 if Postgres is unreachable."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthStatus(status=HealthState.DEGRADED, database=DependencyState.UNAVAILABLE)
    return HealthStatus(status=HealthState.OK, database=DependencyState.OK)
