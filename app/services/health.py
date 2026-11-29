"""Checks whether the application and its dependencies are available."""

from sqlalchemy import Engine

from app.db import check_db
from app.schemas.health import ComponentStatus, HealthStatus


def check_health(engine: Engine) -> HealthStatus:
    """Report the health of the application and its database.

    Args:
        engine: The database engine to check.

    Returns:
        The overall status and the database's status.
    """
    database = ComponentStatus.OK if check_db(engine) else ComponentStatus.UNAVAILABLE
    return HealthStatus(status=database, database=database)
