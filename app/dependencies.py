"""FastAPI dependency providers for shared resources held on the application state."""

from fastapi import Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine


def get_engine(request: Request) -> Engine:
    """Provide the database engine.

    Args:
        request: The current request.

    Returns:
        The database engine.
    """
    engine: Engine = request.app.state.engine
    return engine


def get_templates(request: Request) -> Jinja2Templates:
    """Provide the Jinja2 template renderer.

    Args:
        request: The current request.

    Returns:
        The template renderer.
    """
    templates: Jinja2Templates = request.app.state.templates
    return templates
