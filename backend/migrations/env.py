"""
Alembic environment.

The URL comes from the application's own settings, so `alembic` on the command
line and the application's startup upgrade always target the same database.

Two entry points share this file:
  * the CLI, which opens its own connection from app.db.engine;
  * app.db.init_db(), which passes an open connection in config.attributes so
    the upgrade runs inside the application's existing async engine.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import Connection

from app.db import DATABASE_URL, IS_SQLITE, Base, engine
from app.models.db_models import UTCDateTime  # noqa: F401
from app.models import db_models  # noqa: F401  — registers every table on Base.metadata

config = context.config
if config.config_file_name is not None and not config.attributes.get("connection"):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def render_item(type_, obj, autogen_context) -> str | bool:
    """Keep migration scripts independent of application code.

    UTCDateTime only adds Python-side UTC conversion; its DDL is the same as
    DateTime(timezone=True) on both PostgreSQL and SQLite. Writing that instead
    of the model class means an old migration never breaks when models move.
    """
    if type_ == "type" and isinstance(obj, UTCDateTime):
        return "sa.DateTime(timezone=True)"
    return False


def _configure(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        render_item=render_item,
        # SQLite cannot ALTER most columns; batch mode rebuilds the table instead,
        # so the same migration script works on SQLite and PostgreSQL.
        render_as_batch=IS_SQLITE,
    )


def run_migrations_offline() -> None:
    """Emit SQL to stdout without a database connection (`alembic upgrade head --sql`)."""
    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        render_item=render_item,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def _run(connection: Connection) -> None:
    _configure(connection)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    async with engine.connect() as connection:
        await connection.run_sync(_run)
        await connection.commit()
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
elif (existing := config.attributes.get("connection")) is not None:
    # Called from init_db() with a live synchronous connection inside run_sync().
    _run(existing)
else:
    asyncio.run(run_migrations_online())
