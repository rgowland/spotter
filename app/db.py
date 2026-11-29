"""Database engine creation, schema initialisation and connectivity check (SQLite via SQLModel)."""

import logging

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import SQLModel, create_engine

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
    connect_args: dict[str, object] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if settings.database_url is None:
            settings.data_dir.mkdir(parents=True, exist_ok=True)
    return create_engine(url, connect_args=connect_args)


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
