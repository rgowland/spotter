"""Home page and other static pages."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import get_templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request, templates: Annotated[Jinja2Templates, Depends(get_templates)]
) -> HTMLResponse:
    """Render the home page.

    Args:
        request: The current request.
        templates: The template renderer.

    Returns:
        The rendered home page.
    """
    return templates.TemplateResponse(request, "home.html")
