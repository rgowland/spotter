"""Configures logging once at startup: console plus a rotating file in the log directory."""

import logging.config

from app.config import Settings

LOG_FILE_NAME = "spotter.log"
_MAX_BYTES = 5 * 1024 * 1024
_BACKUP_COUNT = 5


def configure_logging(settings: Settings) -> None:
    """Set up console and rotating-file logging from settings.

    Args:
        settings: Application settings providing the log directory and level.
    """
    settings.log_dir.mkdir(parents=True, exist_ok=True)
    level = settings.log_level.value
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                    "level": level,
                },
                "file": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "formatter": "standard",
                    "level": level,
                    "filename": str(settings.log_dir / LOG_FILE_NAME),
                    "maxBytes": _MAX_BYTES,
                    "backupCount": _BACKUP_COUNT,
                    "encoding": "utf-8",
                },
            },
            "loggers": {"app": {"handlers": ["console", "file"], "level": level}},
        }
    )
