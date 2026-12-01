from fastapi.testclient import TestClient

from gym_manager.config import Settings
from gym_manager.main import create_app


def test_health_ok(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}


def test_health_reports_unreachable_database() -> None:
    # Port 1 is never a Postgres server, so the connection is refused immediately.
    app = create_app(Settings(database_url="postgresql+psycopg://x:x@127.0.0.1:1/x"))
    with TestClient(app) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 503
    assert resp.json() == {"status": "degraded", "database": "unavailable"}
