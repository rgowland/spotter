"""Application factory: builds the app with its settings, database, routes and static files."""

import logging
from datetime import timedelta
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pwdlib import PasswordHash
from sqlalchemy import Engine

from app.config import Settings, get_settings
from app.db import create_db_engine, init_db
from app.exceptions import HoldNotFound, NotAuthenticated, ProblemNotFound, WallNotFound
from app.logging_config import configure_logging
from app.routes import account, auth, health, pages, walls
from app.services.accounts import AccountService
from app.services.walls import WallService
from app.storage.media_fs import FileSystemMediaStore
from app.storage.repository import SqlAccountRepository
from app.storage.wall_repository import SqlWallRepository
from app.vision.holds import ColourHoldDetector

logger = logging.getLogger(__name__)

_APP_DIR = Path(__file__).parent
PROTOTYPE_WARNING = (
    "Spotter prototype: no encryption at rest or TLS. Run only on a trusted machine, "
    "never expose it to the internet, and use only data from consenting test climbers "
    "(ADR 002)."
)


def build_account_service(settings: Settings, engine: Engine) -> AccountService:
    """Assemble the account service with its storage and password hasher.

    Args:
        settings: Application settings.
        engine: The database engine.

    Returns:
        The account service.
    """
    return AccountService(
        repository=SqlAccountRepository(engine),
        media_store=FileSystemMediaStore(settings.media_dir),
        password_hasher=PasswordHash.recommended(),
        session_lifetime=timedelta(days=settings.session_days),
    )


def build_wall_service(settings: Settings, engine: Engine) -> WallService:
    """Assemble the wall service with its storage and hold detector.

    Args:
        settings: Application settings.
        engine: The database engine.

    Returns:
        The wall service.
    """
    return WallService(
        repository=SqlWallRepository(engine),
        media_store=FileSystemMediaStore(settings.media_dir),
        detector=ColourHoldDetector(),
        photo_max_px=settings.photo_max_px,
        upload_max_bytes=settings.upload_max_mb * 1024 * 1024,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application.

    Args:
        settings: Settings to use; loaded from the environment if omitted.

    Returns:
        The configured FastAPI application.
    """
    settings = settings or get_settings()
    configure_logging(settings)

    engine = create_db_engine(settings)
    init_db(engine)

    app = FastAPI(title="Spotter", docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.engine = engine
    templates = Jinja2Templates(directory=_APP_DIR / "templates")
    templates.env.filters["label"] = _label
    app.state.templates = templates
    app.state.account_service = build_account_service(settings, engine)
    app.state.wall_service = build_wall_service(settings, engine)

    app.mount("/static", StaticFiles(directory=_APP_DIR / "static"), name="static")
    app.add_exception_handler(NotAuthenticated, _redirect_to_login)
    for not_found in (WallNotFound, ProblemNotFound, HoldNotFound):
        app.add_exception_handler(not_found, _not_found)
    for module in (health, pages, auth, account, walls):
        app.include_router(module.router)

    logger.warning(PROTOTYPE_WARNING)
    logger.info("Spotter started; data in %s, logs in %s", settings.data_dir, settings.log_dir)
    return app


async def _redirect_to_login(_request: Request, _exc: Exception) -> RedirectResponse:
    return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)


async def _not_found(_request: Request, _exc: Exception) -> HTMLResponse:
    """Another user's (or a missing) wall, problem or hold looks the same: not found."""
    return HTMLResponse("<h1>Not found</h1>", status_code=status.HTTP_404_NOT_FOUND)


def _label(value: object) -> str:
    """Turn an enum value like "pull_up_bar" into a label like "Pull up bar"."""
    return str(value).replace("_", " ").capitalize()
