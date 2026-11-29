"""Entry point for `python -m app`: runs the server on HOST and PORT from settings."""

import uvicorn

from app.config import get_settings


def main() -> None:
    """Start the Spotter server with uvicorn."""
    settings = get_settings()
    uvicorn.run("app.main:create_app", factory=True, host=settings.host, port=settings.port)


if __name__ == "__main__":  # pragma: no cover - exercised by running the module
    main()
