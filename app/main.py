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
from app.exceptions import (
    AttemptNotFound,
    HoldNotFound,
    NotAuthenticated,
    ProblemNotFound,
    SectionNotFound,
    WallNotFound,
)
from app.interfaces import DepthEstimator
from app.logging_config import configure_logging
from app.routes import account, attempts, auth, health, pages, walls
from app.services.accounts import AccountService
from app.services.attempts import AttemptService, VideoLimits, ffmpeg_missing
from app.services.walls import WallService
from app.storage.attempt_repository import SqlAttemptRepository
from app.storage.media_fs import FileSystemMediaStore
from app.storage.repository import SqlAccountRepository
from app.storage.wall_repository import SqlWallRepository
from app.vision.depth import MODEL_FILE, OnnxDepthEstimator
from app.vision.holds import PhotoHoldDetector

logger = logging.getLogger(__name__)

BYTES_PER_MB = 1024 * 1024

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


def default_depth_estimator(settings: Settings) -> DepthEstimator | None:
    """The depth model, if its file has been downloaded (ADR 011).

    Args:
        settings: Application settings.

    Returns:
        The estimator, or None (hold detection then uses colour only).
    """
    path = settings.weights_dir / MODEL_FILE
    if not path.is_file():
        logger.info(
            "No depth model at %s: hold detection uses colour only. "
            "Fetch it with: uv run python -m scripts.download_models",
            path,
        )
        return None
    return OnnxDepthEstimator(path)


def build_wall_service(
    settings: Settings, engine: Engine, depth: DepthEstimator | None = None
) -> WallService:
    """Assemble the wall service with its storage and hold detector.

    Args:
        settings: Application settings.
        engine: The database engine.
        depth: Depth estimator for hold detection, if any.

    Returns:
        The wall service.
    """
    return WallService(
        repository=SqlWallRepository(engine),
        media_store=FileSystemMediaStore(settings.media_dir),
        detector=PhotoHoldDetector(depth=depth),
        photo_max_px=settings.photo_max_px,
        upload_max_bytes=settings.upload_max_mb * BYTES_PER_MB,
        attempts=SqlAttemptRepository(engine),
    )


def build_attempt_service(settings: Settings, engine: Engine) -> AttemptService:
    """Assemble the attempt service with its storage and video settings.

    Args:
        settings: Application settings.
        engine: The database engine.

    Returns:
        The attempt service.
    """
    return AttemptService(
        repository=SqlAttemptRepository(engine),
        walls=SqlWallRepository(engine),
        media_store=FileSystemMediaStore(settings.media_dir),
        limits=VideoLimits(
            ffmpeg_path=settings.ffmpeg_path,
            fps=settings.video_fps,
            max_px=settings.video_max_px,
            max_seconds=settings.video_max_seconds,
            upload_max_bytes=settings.video_upload_max_mb * BYTES_PER_MB,
        ),
        work_dir=settings.data_dir / "work",
    )


def create_app(
    settings: Settings | None = None, depth_estimator: DepthEstimator | None = None
) -> FastAPI:
    """Build the application.

    Args:
        settings: Settings to use; loaded from the environment if omitted.
        depth_estimator: Depth estimator for hold detection; the downloaded model if omitted.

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
    depth = depth_estimator or default_depth_estimator(settings)
    app.state.wall_service = build_wall_service(settings, engine, depth)
    app.state.attempt_service = build_attempt_service(settings, engine)

    app.mount("/static", StaticFiles(directory=_APP_DIR / "static"), name="static")
    app.add_exception_handler(NotAuthenticated, _redirect_to_login)
    for not_found in (
        WallNotFound,
        ProblemNotFound,
        HoldNotFound,
        SectionNotFound,
        AttemptNotFound,
    ):
        app.add_exception_handler(not_found, _not_found)
    for module in (health, pages, auth, account, walls, attempts):
        app.include_router(module.router)

    logger.warning(PROTOTYPE_WARNING)
    if ffmpeg_missing(settings.ffmpeg_path):
        logger.warning(
            "ffmpeg/ffprobe not found (FFMPEG_PATH=%s): video uploads will fail",
            settings.ffmpeg_path,
        )
    interrupted = app.state.attempt_service.fail_unfinished()
    if interrupted:
        logger.warning("%d attempt(s) were interrupted by a restart and marked failed", interrupted)
    logger.info("Spotter started; data in %s, logs in %s", settings.data_dir, settings.log_dir)
    return app


async def _redirect_to_login(_request: Request, _exc: Exception) -> RedirectResponse:
    return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)


async def _not_found(_request: Request, _exc: Exception) -> HTMLResponse:
    """Another user's (or a missing) wall, section, problem, hold or attempt: not found."""
    return HTMLResponse("<h1>Not found</h1>", status_code=status.HTTP_404_NOT_FOUND)


def _label(value: object) -> str:
    """Turn an enum value like "pull_up_bar" into a label like "Pull up bar"."""
    return str(value).replace("_", " ").capitalize()
