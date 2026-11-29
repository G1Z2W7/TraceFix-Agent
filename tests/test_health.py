from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from order_sandbox.api import create_app


def test_ready_reports_a_successful_database_query() -> None:
    engine = create_engine("sqlite://")
    with TestClient(create_app(engine)) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_database_failure_leaves_process_healthy() -> None:
    def unavailable() -> None:
        raise OperationalError(None, None, RuntimeError("private connection details"))

    engine = create_engine("sqlite://", creator=unavailable)
    with TestClient(create_app(engine)) as client:
        health = client.get("/health")
        readiness = client.get("/ready")

    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert readiness.status_code == 503
    assert readiness.json() == {"detail": "database unavailable"}
