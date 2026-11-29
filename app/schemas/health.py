"""Health check response model."""

from enum import StrEnum

from pydantic import BaseModel


class ComponentStatus(StrEnum):
    """Status of a single component."""

    OK = "ok"
    UNAVAILABLE = "unavailable"


class HealthStatus(BaseModel):
    """Overall health of the application and its dependencies."""

    status: ComponentStatus
    database: ComponentStatus

    @property
    def healthy(self) -> bool:
        """Whether every component is OK."""
        return self.status is ComponentStatus.OK
