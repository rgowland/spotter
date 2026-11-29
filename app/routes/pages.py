"""Home page and other static pages."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import get_optional_user, get_templates
from app.models import User

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    templates: Annotated[Jinja2Templates, Depends(get_templates)],
    user: Annotated[User | None, Depends(get_optional_user)],
) -> HTMLResponse:
    """Render the home page.

    Args:
        request: The current request.
        templates: The template renderer.
        user: The logged-in user, if any.

    Returns:
        The rendered home page.
    """
    context = {"user": user, "deleted": request.query_params.get("deleted") == "1"}
    return templates.TemplateResponse(request, "home.html", context)
