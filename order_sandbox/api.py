"""HTTP entry point for the Order Sandbox."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, TimeoutError

from order_sandbox.database import database_engine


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

    return app
