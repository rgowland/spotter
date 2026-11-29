"""Application factory: builds the app with its settings, database, routes and static files."""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import Settings, get_settings
from app.db import create_db_engine, init_db
from app.logging_config import configure_logging
from app.routes import health, pages

logger = logging.getLogger(__name__)

_APP_DIR = Path(__file__).parent
PROTOTYPE_WARNING = (
    "Spotter prototype: no encryption at rest or TLS. Run only on a trusted machine, "
    "never expose it to the internet, and use only data from consenting test climbers "
    "(ADR 002)."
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
    app.state.templates = Jinja2Templates(directory=_APP_DIR / "templates")

    app.mount("/static", StaticFiles(directory=_APP_DIR / "static"), name="static")
    app.include_router(health.router)
    app.include_router(pages.router)

    logger.warning(PROTOTYPE_WARNING)
    logger.info("Spotter started; data in %s, logs in %s", settings.data_dir, settings.log_dir)
    return app
