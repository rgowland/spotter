"""Health check endpoint: reports whether the app and its database are up."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import Engine

from app.dependencies import get_engine
from app.schemas.health import HealthStatus
from app.services.health import check_health

router = APIRouter()


@router.get("/health", response_model=HealthStatus)
def health(response: Response, engine: Annotated[Engine, Depends(get_engine)]) -> HealthStatus:
    """Return the application's health; 503 if a dependency is unavailable.

    Args:
        response: The outgoing response, used to set the status code.
        engine: The database engine.

    Returns:
        The health status.
    """
    result = check_health(engine)
    if not result.healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
