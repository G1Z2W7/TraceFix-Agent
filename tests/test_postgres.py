import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from order_sandbox.api import create_app
from order_sandbox.database import database_engine

pytestmark = pytest.mark.postgres


@pytest.fixture(autouse=True)
def require_test_database() -> None:
    url = os.environ.get("TRACEFIX_DATABASE_URL", "")
    if not url or make_url(url).database != "order_sandbox_test":
        pytest.fail(
            "Set TRACEFIX_DATABASE_URL to the isolated order_sandbox_test database."
        )


def test_postgres_readiness() -> None:
    expected = int(os.environ.get("TRACEFIX_EXPECT_READY", "200"))
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == expected


def test_migrations_round_trip() -> None:
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    engine = database_engine()

    def current_revision() -> str | None:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision()

    try:
        command.upgrade(config, "head")
        assert current_revision() == "0001"
        command.downgrade(config, "base")
        assert current_revision() is None
        command.upgrade(config, "head")
        assert current_revision() == "0001"
    finally:
        engine.dispose()
