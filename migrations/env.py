"""Apply migrations using the same settings as the API."""

from alembic import context

from order_sandbox.database import database_engine
from order_sandbox.models import Base

target_metadata = Base.metadata


def run_migrations() -> None:
    engine = database_engine()
    try:
        if context.is_offline_mode():
            context.configure(
                dialect_name=engine.dialect.name,
                target_metadata=target_metadata,
                literal_binds=True,
            )
            with context.begin_transaction():
                context.run_migrations()
            return

        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
