import os
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url

from order_sandbox.api import create_app
from order_sandbox.database import database_engine

pytestmark = pytest.mark.postgres
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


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
    config = Config(str(ALEMBIC_INI))
    engine = database_engine()

    def current_revision() -> str | None:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision()

    try:
        command.downgrade(config, "base")
        assert current_revision() is None
        command.upgrade(config, "0001")
        assert not inspect(engine).has_table("orders")
        command.upgrade(config, "head")
        assert current_revision() == "0002"
        assert inspect(engine).has_table("orders")
        command.check(config)
        command.downgrade(config, "0001")
        assert current_revision() == "0001"
        assert not inspect(engine).has_table("orders")
        command.upgrade(config, "head")
        assert current_revision() == "0002"
        assert inspect(engine).has_table("orders")
    finally:
        engine.dispose()


@pytest.fixture
def migrated_database() -> None:
    command.upgrade(Config(str(ALEMBIC_INI)), "head")


@pytest.mark.usefixtures("migrated_database")
def test_create_order_and_read_it_with_a_new_app() -> None:
    payload = {"sku": "SKU-DEMO-01", "quantity": 2}
    with TestClient(create_app()) as client:
        created = client.post("/orders", json=payload)

    assert created.status_code == 201, created.text
    order_id = UUID(created.json()["id"])
    assert created.json() == {"id": str(order_id), **payload}

    with TestClient(create_app()) as client:
        fetched = client.get(f"/orders/{order_id}")

    assert fetched.status_code == 200
    assert fetched.json() == created.json()


@pytest.mark.usefixtures("migrated_database")
def test_invalid_orders_are_not_persisted() -> None:
    engine = database_engine()

    def order_count() -> int:
        with engine.connect() as connection:
            return int(
                connection.execute(text("SELECT count(*) FROM orders")).scalar_one()
            )

    try:
        before = order_count()
        with TestClient(create_app()) as client:
            assert (
                client.post("/orders", json={"sku": " ", "quantity": 2}).status_code
                == 422
            )
            for quantity in (0, -1, 1.5, "2", True, 2_147_483_648):
                response = client.post(
                    "/orders", json={"sku": "SKU-01", "quantity": quantity}
                )
                assert response.status_code == 422, response.text
            assert order_count() == before
    finally:
        engine.dispose()


@pytest.mark.usefixtures("migrated_database")
def test_unknown_order_returns_not_found() -> None:
    with TestClient(create_app()) as client:
        response = client.get(f"/orders/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "order not found"}
