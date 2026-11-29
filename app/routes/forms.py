"""Helpers shared by routes for turning HTML form values and errors into usable data."""

from fastapi import Response
from pydantic import ValidationError

from app.config import Settings
from app.dependencies import SESSION_COOKIE


def optional_float(value: str | None) -> float | None:
    """Parse an optional number from a form field.

    Args:
        value: The raw field value; blank means "not given".

    Returns:
        The number, or None if blank.

    Raises:
        ValueError: If the value isn't a number.
    """
    if value is None or not value.strip():
        return None
    return float(value)


def error_messages(error: ValidationError | ValueError) -> list[str]:
    """Turn a validation error into short messages for the user.

    Args:
        error: The validation error.

    Returns:
        One message per problem.
    """
    if isinstance(error, ValidationError):
        return [str(item["msg"]).removeprefix("Value error, ") for item in error.errors()]
    return ["Please enter numbers only."]


def set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    """Put the login session token in an HttpOnly cookie (ADR 007).

    Args:
        response: The outgoing response.
        token: The session token.
        settings: Application settings (cookie lifetime and Secure flag).
    """
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 24 * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
    )


def clear_session_cookie(response: Response) -> None:
    """Remove the login session cookie.

    Args:
        response: The outgoing response.
    """
    response.delete_cookie(SESSION_COOKIE)
