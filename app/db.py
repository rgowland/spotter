"""Database engine creation, schema initialisation and connectivity check (SQLite via SQLModel)."""

import logging
from typing import Any

from sqlalchemy import Engine, event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, create_engine

import app.models  # noqa: F401  # registers all tables on SQLModel.metadata
from app.config import Settings

logger = logging.getLogger(__name__)


def create_db_engine(settings: Settings) -> Engine:
    """Create the database engine, making sure the data directory exists for SQLite files.

    Args:
        settings: Application settings providing the database URL and data directory.

    Returns:
        A SQLAlchemy engine.
    """
    url = settings.resolved_database_url()
    if not url.startswith("sqlite"):
        return create_engine(url)
    if settings.database_url is None:
        settings.data_dir.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
    if ":memory:" in url:
        kwargs["poolclass"] = StaticPool  # one shared connection, so the in-memory DB persists
    engine = create_engine(url, **kwargs)
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    return engine


def _enable_sqlite_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
    # SQLite leaves foreign-key enforcement off unless asked, per connection
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_db(engine: Engine) -> None:
    """Create all tables defined on SQLModel models that don't exist yet.

    Args:
        engine: The database engine.
    """
    SQLModel.metadata.create_all(engine)


def check_db(engine: Engine) -> bool:
    """Check the database can be reached.

    Args:
        engine: The database engine.

    Returns:
        True if a trivial query succeeds, False otherwise.
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("Database connectivity check failed", exc_info=True)
        return False
    return True
