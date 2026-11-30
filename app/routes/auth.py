"""Sign-up, log-in and log-out pages."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.config import Settings
from app.dependencies import (
    SESSION_COOKIE,
    get_account_service,
    get_optional_user,
    get_settings,
    get_templates,
)
from app.exceptions import EmailAlreadyRegistered, InvalidCredentials
from app.models import User
from app.routes.forms import clear_session_cookie, error_messages, set_session_cookie
from app.schemas.account import PASSWORD_MIN_LENGTH, Credentials
from app.services.accounts import AccountService

router = APIRouter()

Templates = Annotated[Jinja2Templates, Depends(get_templates)]
Accounts = Annotated[AccountService, Depends(get_account_service)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
AppSettings = Annotated[Settings, Depends(get_settings)]


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=status.HTTP_303_SEE_OTHER)


def _form(
    request: Request, templates: Jinja2Templates, name: str, errors: list[str], email: str = ""
) -> Response:
    context = {"errors": errors, "email": email, "min_length": PASSWORD_MIN_LENGTH}
    code = status.HTTP_400_BAD_REQUEST if errors else status.HTTP_200_OK
    return templates.TemplateResponse(request, f"auth/{name}.html", context, status_code=code)


@router.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request, templates: Templates, user: OptionalUser) -> Response:
    """Show the sign-up form, or go home if already logged in.

    Args:
        request: The current request.
        templates: The template renderer.
        user: The logged-in user, if any.

    Returns:
        The sign-up page or a redirect home.
    """
    return _redirect("/") if user else _form(request, templates, "signup", [])


@router.post("/signup")
def signup(
    request: Request,
    templates: Templates,
    accounts: Accounts,
    settings: AppSettings,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    password_confirm: Annotated[str, Form()],
) -> Response:
    """Create an account, log it in and continue to profile set-up (REQ-ACC-001).

    Args:
        request: The current request.
        templates: The template renderer.
        accounts: The account service.
        settings: Application settings (cookie options).
        email: Email as entered.
        password: Password as entered.
        password_confirm: Password repeated.

    Returns:
        A redirect to the account page, or the form with errors.
    """
    if password != password_confirm:
        return _form(request, templates, "signup", ["The passwords do not match."], email)
    try:
        user = accounts.sign_up(Credentials(email=email, password=password))
    except ValidationError as error:
        return _form(request, templates, "signup", error_messages(error), email)
    except EmailAlreadyRegistered:
        errors = ["An account with this email already exists. Try logging in."]
        return _form(request, templates, "signup", errors, email)
    assert user.id is not None
    response = _redirect("/account?welcome=1")
    set_session_cookie(response, accounts.start_session(user.id), settings)
    return response


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, templates: Templates, user: OptionalUser) -> Response:
    """Show the log-in form, or go home if already logged in.

    Args:
        request: The current request.
        templates: The template renderer.
        user: The logged-in user, if any.

    Returns:
        The log-in page or a redirect home.
    """
    return _redirect("/") if user else _form(request, templates, "login", [])


@router.post("/login")
def login(
    request: Request,
    templates: Templates,
    accounts: Accounts,
    settings: AppSettings,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
) -> Response:
    """Log in with email and password (REQ-ACC-002).

    Args:
        request: The current request.
        templates: The template renderer.
        accounts: The account service.
        settings: Application settings (cookie options).
        email: Email as entered.
        password: Password as entered.

    Returns:
        A redirect home, or the form with an error.
    """
    try:
        user = accounts.authenticate(email, password)
    except InvalidCredentials:
        errors = ["The email or password is incorrect."]
        return _form(request, templates, "login", errors, email)
    assert user.id is not None
    response = _redirect("/")
    set_session_cookie(response, accounts.start_session(user.id), settings)
    return response


@router.post("/logout")
def logout(request: Request, accounts: Accounts) -> Response:
    """Log out this browser's session (REQ-ACC-002).

    Args:
        request: The current request.
        accounts: The account service.

    Returns:
        A redirect home with the session cookie cleared.
    """
    accounts.end_session(request.cookies.get(SESSION_COOKIE))
    response = _redirect("/")
    clear_session_cookie(response)
    return response
