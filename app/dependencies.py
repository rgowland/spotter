"""FastAPI dependency providers for shared resources held on the application state."""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import Engine

from app.config import Settings
from app.exceptions import NotAuthenticated
from app.models import User
from app.services.accounts import AccountService
from app.services.attempts import AttemptService
from app.services.walls import WallService

SESSION_COOKIE = "spotter_session"


def get_settings(request: Request) -> Settings:
    """Provide the settings the app was created with.

    Args:
        request: The current request.

    Returns:
        The application settings.
    """
    settings: Settings = request.app.state.settings
    return settings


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


def get_account_service(request: Request) -> AccountService:
    """Provide the account service.

    Args:
        request: The current request.

    Returns:
        The account service.
    """
    service: AccountService = request.app.state.account_service
    return service


def get_wall_service(request: Request) -> WallService:
    """Provide the wall service.

    Args:
        request: The current request.

    Returns:
        The wall service.
    """
    service: WallService = request.app.state.wall_service
    return service


def get_attempt_service(request: Request) -> AttemptService:
    """Provide the attempt service.

    Args:
        request: The current request.

    Returns:
        The attempt service.
    """
    service: AttemptService = request.app.state.attempt_service
    return service


def get_optional_user(
    request: Request, accounts: Annotated[AccountService, Depends(get_account_service)]
) -> User | None:
    """Provide the logged-in user, if any.

    Args:
        request: The current request.
        accounts: The account service.

    Returns:
        The user whose session cookie came with the request, or None.
    """
    return accounts.user_for_session(request.cookies.get(SESSION_COOKIE))


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    """Require a logged-in user.

    Args:
        user: The logged-in user, if any.

    Returns:
        The logged-in user.

    Raises:
        NotAuthenticated: If nobody is logged in (the app redirects to the login page).
    """
    if user is None:
        raise NotAuthenticated
    return user
