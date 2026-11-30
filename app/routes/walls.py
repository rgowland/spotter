"""Wall and problem pages: photo upload, hold editor, start and top, scale and angle."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Request, Response, UploadFile, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.config import Settings
from app.dependencies import get_current_user, get_settings, get_templates, get_wall_service
from app.exceptions import InvalidPhoto
from app.models import User
from app.routes.forms import error_messages
from app.schemas.account import UnitSystem
from app.schemas.wall import (
    HoldColour,
    HoldRole,
    Point,
    ProblemInput,
    ReferenceLine,
    WallAngle,
    WallInput,
    WallKind,
)
from app.services.units import length_to_metres
from app.services.walls import WallService, describe_angle

router = APIRouter()

Templates = Annotated[Jinja2Templates, Depends(get_templates)]
Walls = Annotated[WallService, Depends(get_wall_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AppSettings = Annotated[Settings, Depends(get_settings)]

BYTES_PER_MB = 1024 * 1024


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=status.HTTP_303_SEE_OTHER)


def _owner(user: User) -> int:
    assert user.id is not None
    return user.id


def _render(
    request: Request, templates: Jinja2Templates, name: str, context: dict[str, Any], errors: bool
) -> Response:
    code = status.HTTP_400_BAD_REQUEST if errors else status.HTTP_200_OK
    return templates.TemplateResponse(request, name, context, status_code=code)


def _list_page(
    request: Request,
    templates: Jinja2Templates,
    walls: WallService,
    user: User,
    settings: Settings,
    errors: list[str] | None = None,
    form: dict[str, str] | None = None,
) -> Response:
    context = {
        "user": user,
        "walls": walls.list_walls(_owner(user)),
        "kinds": list(WallKind),
        "errors": errors or [],
        "form": form or {},
        "upload_max_mb": settings.upload_max_mb,
    }
    return _render(request, templates, "walls/list.html", context, bool(errors))


def _wall_page(
    request: Request,
    templates: Jinja2Templates,
    walls: WallService,
    user: User,
    wall_id: int,
    errors: list[str] | None = None,
) -> Response:
    owner_id = _owner(user)
    wall = walls.get_wall(owner_id, wall_id)
    context = {
        "user": user,
        "wall": wall,
        "holds": walls.holds(owner_id, wall_id),
        "problems": walls.list_problems(owner_id, wall_id),
        "colours": list(HoldColour),
        "units": UnitSystem(user.units),
        "angle_text": describe_angle(wall.angle_deg) if wall.angle_deg is not None else None,
        "errors": errors or [],
        "saved": request.query_params.get("saved") == "1",
    }
    return _render(request, templates, "walls/wall.html", context, bool(errors))


def _editor_context(walls: WallService, user: User, problem_id: int) -> dict[str, Any]:
    owner_id = _owner(user)
    problem = walls.get_problem(owner_id, problem_id)
    return {
        "user": user,
        "problem": problem,
        "wall": walls.get_wall(owner_id, problem.wall_id),
        "holds": walls.holds(owner_id, problem.wall_id, problem_id),
        "summary": walls.summary(owner_id, problem_id),
    }


@router.get("/walls", response_class=HTMLResponse)
def walls_page(
    request: Request, templates: Templates, walls: Walls, user: CurrentUser, settings: AppSettings
) -> Response:
    """List the user's walls with a form to upload a new wall photo.

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        settings: Application settings (upload limit).

    Returns:
        The walls page.
    """
    return _list_page(request, templates, walls, user, settings)


@router.post("/walls")
def create_wall(
    request: Request,
    templates: Templates,
    walls: Walls,
    user: CurrentUser,
    settings: AppSettings,
    photo: UploadFile,
    name: Annotated[str, Form()] = "",
    kind: Annotated[str, Form()] = "",
) -> Response:
    """Upload a wall photo; its metadata is stripped before storage (REQ-WALL-001, F8.8).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        settings: Application settings (upload limit).
        photo: The uploaded photo.
        name: Wall name.
        kind: gym, home or outdoor.

    Returns:
        A redirect to the new wall, or the walls page with errors.
    """
    form = {"name": name, "kind": kind}
    try:
        data = WallInput.model_validate(form)
    except ValidationError as error:
        return _list_page(request, templates, walls, user, settings, error_messages(error), form)
    limit = settings.upload_max_mb * BYTES_PER_MB
    try:
        wall = walls.create_wall(_owner(user), data, photo.file.read(limit + 1))
    except InvalidPhoto:
        errors = [f"Upload a JPEG, PNG or WebP photo of up to {settings.upload_max_mb} MB."]
        return _list_page(request, templates, walls, user, settings, errors, form)
    return _redirect(f"/walls/{wall.id}")


@router.get("/walls/{wall_id}", response_class=HTMLResponse)
def wall_page(
    request: Request, templates: Templates, walls: Walls, user: CurrentUser, wall_id: int
) -> Response:
    """Show a wall: photo with holds, scale and angle, and its problems.

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        wall_id: The wall's ID.

    Returns:
        The wall page (404 if the user has no such wall).
    """
    return _wall_page(request, templates, walls, user, wall_id)


@router.get("/walls/{wall_id}/photo")
def wall_photo(walls: Walls, user: CurrentUser, wall_id: int) -> Response:
    """Serve the stored, metadata-free wall photo to its owner only.

    Args:
        walls: The wall service.
        user: The logged-in user.
        wall_id: The wall's ID.

    Returns:
        The JPEG photo.
    """
    content = walls.photo(_owner(user), wall_id)
    return Response(content, media_type="image/jpeg", headers={"Cache-Control": "private"})


@router.post("/walls/{wall_id}/scale")
def set_scale(
    request: Request,
    templates: Templates,
    walls: Walls,
    user: CurrentUser,
    wall_id: int,
    x1: Annotated[str, Form()] = "",
    y1: Annotated[str, Form()] = "",
    x2: Annotated[str, Form()] = "",
    y2: Annotated[str, Form()] = "",
    length: Annotated[str, Form()] = "",
) -> Response:
    """Set the scale from a reference line and its real length (REQ-WALL-006).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        wall_id: The wall's ID.
        x1: First end, fraction of photo width.
        y1: First end, fraction of photo height.
        x2: Other end, fraction of photo width.
        y2: Other end, fraction of photo height.
        length: Real length in cm (metric) or inches (imperial).

    Returns:
        A redirect to the wall, or the wall page with errors.
    """
    if not all((x1, y1, x2, y2)):
        errors = ["Tap two different points on the photo to draw the reference line."]
        return _wall_page(request, templates, walls, user, wall_id, errors)
    try:
        length_m = length_to_metres(float(length), UnitSystem(user.units))
        line = ReferenceLine(
            x1=float(x1), y1=float(y1), x2=float(x2), y2=float(y2), length_m=length_m
        )
    except (ValidationError, ValueError) as error:
        return _wall_page(request, templates, walls, user, wall_id, error_messages(error))
    walls.set_scale(_owner(user), wall_id, line)
    return _redirect(f"/walls/{wall_id}?saved=1")


@router.post("/walls/{wall_id}/angle")
def set_angle(
    request: Request,
    templates: Templates,
    walls: Walls,
    user: CurrentUser,
    wall_id: int,
    angle_deg: Annotated[str, Form()] = "",
) -> Response:
    """Set the wall angle in degrees from vertical (REQ-WALL-006).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        wall_id: The wall's ID.
        angle_deg: Degrees from vertical; negative is slab.

    Returns:
        A redirect to the wall, or the wall page with errors.
    """
    try:
        angle = WallAngle(angle_deg=float(angle_deg))
    except (ValidationError, ValueError) as error:
        return _wall_page(request, templates, walls, user, wall_id, error_messages(error))
    walls.set_angle(_owner(user), wall_id, angle)
    return _redirect(f"/walls/{wall_id}?saved=1")


@router.post("/walls/{wall_id}/delete")
def delete_wall(walls: Walls, user: CurrentUser, wall_id: int) -> Response:
    """Delete a wall with its holds, problems and photo.

    Args:
        walls: The wall service.
        user: The logged-in user.
        wall_id: The wall's ID.

    Returns:
        A redirect to the walls page.
    """
    walls.delete_wall(_owner(user), wall_id)
    return _redirect("/walls")


@router.post("/walls/{wall_id}/problems")
def create_problem(
    request: Request,
    templates: Templates,
    walls: Walls,
    user: CurrentUser,
    wall_id: int,
    name: Annotated[str, Form()] = "",
    colour: Annotated[str, Form()] = "",
) -> Response:
    """Create a problem; with no colour its holds are tagged by hand (REQ-WALL-005).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        wall_id: The wall's ID.
        name: Problem name.
        colour: Hold colour, or blank to tag by hand.

    Returns:
        A redirect to the hold editor, or the wall page with errors.
    """
    try:
        data = ProblemInput.model_validate({"name": name, "colour": colour})
    except ValidationError as error:
        return _wall_page(request, templates, walls, user, wall_id, error_messages(error))
    problem = walls.create_problem(_owner(user), wall_id, data)
    return _redirect(f"/problems/{problem.id}")


@router.get("/problems/{problem_id}", response_class=HTMLResponse)
def problem_page(
    request: Request, templates: Templates, walls: Walls, user: CurrentUser, problem_id: int
) -> Response:
    """Show the hold editor for a problem (REQ-WALL-002).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        problem_id: The problem's ID.

    Returns:
        The hold editor page.
    """
    context = _editor_context(walls, user, problem_id)
    return templates.TemplateResponse(request, "walls/problem.html", context)


@router.post("/problems/{problem_id}/detect", response_class=HTMLResponse)
def detect_holds(
    request: Request, templates: Templates, walls: Walls, user: CurrentUser, problem_id: int
) -> Response:
    """Detect holds of the problem's colour and add them to it (REQ-WALL-001).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        problem_id: The problem's ID.

    Returns:
        The redrawn editor.
    """
    walls.detect_holds(_owner(user), problem_id)
    context = _editor_context(walls, user, problem_id)
    return templates.TemplateResponse(request, "walls/_editor.html", context)


@router.post("/problems/{problem_id}/holds", response_class=HTMLResponse)
def edit_holds(
    request: Request,
    templates: Templates,
    walls: Walls,
    user: CurrentUser,
    problem_id: int,
    action: Annotated[str, Form()],
    hold_id: Annotated[int | None, Form()] = None,
    x: Annotated[str, Form()] = "",
    y: Annotated[str, Form()] = "",
) -> Response:
    """Add, remove or mark holds (REQ-WALL-002, REQ-WALL-005).

    Args:
        request: The current request.
        templates: The template renderer.
        walls: The wall service.
        user: The logged-in user.
        problem_id: The problem's ID.
        action: "add" (needs x, y), "toggle", "start" or "top" (need hold_id).
        hold_id: The hold acted on.
        x: Tap position, fraction of photo width.
        y: Tap position, fraction of photo height.

    Returns:
        The redrawn editor, or 400 for a malformed action.
    """
    owner_id = _owner(user)
    if action == "add":
        try:
            point = Point(x=float(x), y=float(y))
        except (ValidationError, ValueError):
            return Response("Tap inside the photo.", status_code=status.HTTP_400_BAD_REQUEST)
        walls.add_hold(owner_id, problem_id, point.x, point.y)
    elif action in ("toggle", "start", "top") and hold_id is not None:
        if action == "toggle":
            walls.toggle_hold(owner_id, problem_id, hold_id)
        else:
            walls.toggle_role(owner_id, problem_id, hold_id, HoldRole(action))
    else:
        return Response("Unknown editor action.", status_code=status.HTTP_400_BAD_REQUEST)
    context = _editor_context(walls, user, problem_id)
    return templates.TemplateResponse(request, "walls/_editor.html", context)


@router.post("/problems/{problem_id}/delete")
def delete_problem(walls: Walls, user: CurrentUser, problem_id: int) -> Response:
    """Delete a problem.

    Args:
        walls: The wall service.
        user: The logged-in user.
        problem_id: The problem's ID.

    Returns:
        A redirect to the problem's wall.
    """
    wall_id = walls.delete_problem(_owner(user), problem_id)
    return _redirect(f"/walls/{wall_id}")
