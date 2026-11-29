"""Database configuration shared by the API and migrations."""

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

LOCAL_DATABASE_URL = (
    "postgresql+psycopg://tracefix:tracefix-local@127.0.0.1:55432/order_sandbox"
)


def database_engine() -> Engine:
    return create_engine(
        os.environ.get("TRACEFIX_DATABASE_URL", LOCAL_DATABASE_URL),
        connect_args={"connect_timeout": 3},
        pool_pre_ping=True,
        hide_parameters=True,
    )
