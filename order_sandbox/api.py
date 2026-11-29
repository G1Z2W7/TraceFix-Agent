"""HTTP entry point for the Order Sandbox."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, TimeoutError
from sqlalchemy.orm import Session

from order_sandbox.database import database_engine
from order_sandbox.models import Order
from order_sandbox.schemas import OrderCreate, OrderRead


def create_app(engine: Engine | None = None) -> FastAPI:
    db = engine if engine is not None else database_engine()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            db.dispose()

    app = FastAPI(title="Order Sandbox", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready", responses={503: {"description": "Database unavailable"}})
    def ready() -> dict[str, str]:
        try:
            with db.connect() as connection:
                connection.execute(text("SELECT 1"))
        except (OperationalError, TimeoutError) as error:
            raise HTTPException(
                status_code=503, detail="database unavailable"
            ) from error
        return {"status": "ready"}

    @app.post("/orders", status_code=201)
    def create_order(payload: OrderCreate) -> OrderRead:
        order = Order(id=uuid4(), sku=payload.sku, quantity=payload.quantity)
        with Session(db) as session, session.begin():
            session.add(order)
            result = OrderRead.model_validate(order)
        return result

    @app.get("/orders/{order_id}", responses={404: {"description": "Order not found"}})
    def read_order(order_id: UUID) -> OrderRead:
        with Session(db) as session:
            order = session.get(Order, order_id)
            if order is None:
                raise HTTPException(status_code=404, detail="order not found")
            return OrderRead.model_validate(order)

    return app
