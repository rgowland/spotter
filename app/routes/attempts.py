"""Attempt videos: upload, status, playback, background frame, registration, deletion."""

import re
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Form,
    Header,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.config import Settings
from app.dependencies import (
    get_attempt_service,
    get_current_user,
    get_settings,
    get_templates,
    get_wall_service,
)
from app.exceptions import InvalidSection, InvalidVideo
from app.models import User
from app.routes.walls import problem_context
from app.schemas.attempt import AttemptStatus
from app.schemas.wall import Point
from app.services.attempts import AttemptService
from app.services.walls import WallService

router = APIRouter()

Templates = Annotated[Jinja2Templates, Depends(get_templates)]
Attempts = Annotated[AttemptService, Depends(get_attempt_service)]
Walls = Annotated[WallService, Depends(get_wall_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AppSettings = Annotated[Settings, Depends(get_settings)]

_RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


def _owner(user: User) -> int:
    assert user.id is not None
    return user.id


def _redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=status.HTTP_303_SEE_OTHER)


@router.post("/problems/{problem_id}/attempts")
def upload_attempt(
    request: Request,
    templates: Templates,
    attempts: Attempts,
    walls: Walls,
    user: CurrentUser,
    settings: AppSettings,
    background: BackgroundTasks,
    problem_id: int,
    video: UploadFile,
) -> Response:
    """Upload an attempt video; it's converted and checked in the background (REQ-VID-001).

    Args:
        request: The current request.
        templates: The template renderer.
        attempts: The attempt service.
        walls: The wall service (to redraw the problem page on errors).
        user: The logged-in user.
        settings: Application settings (upload limit).
        background: FastAPI background tasks.
        problem_id: The problem attempted.
        video: The uploaded video, streamed to disk by the server.

    Returns:
        A redirect to the attempt page, or the problem page with an error.
    """
    owner_id = _owner(user)
    try:
        attempt = attempts.upload(owner_id, problem_id, video.file, video.filename or "")
    except InvalidVideo:
        context = problem_context(walls, attempts, user, problem_id)
        context["errors"] = [
            f"Upload a video file of up to {settings.video_upload_max_mb} MB from your phone."
        ]
        return templates.TemplateResponse(
            request, "walls/problem.html", context, status_code=status.HTTP_400_BAD_REQUEST
        )
    assert attempt.id is not None
    background.add_task(attempts.process, owner_id, attempt.id)
    return _redirect(f"/attempts/{attempt.id}")


@router.get("/attempts/{attempt_id}", response_class=HTMLResponse)
def attempt_page(
    request: Request, templates: Templates, attempts: Attempts, user: CurrentUser, attempt_id: int
) -> Response:
    """Show an attempt: its status, then the video with holds overlaid and the quality result.

    Args:
        request: The current request.
        templates: The template renderer.
        attempts: The attempt service.
        user: The logged-in user.
        attempt_id: The attempt's ID.

    Returns:
        The attempt page.
    """
    view = attempts.view(_owner(user), attempt_id)
    return templates.TemplateResponse(
        request, "attempts/attempt.html", {"user": user, "view": view, "statuses": AttemptStatus}
    )


@router.get("/attempts/{attempt_id}/status", response_class=HTMLResponse)
def attempt_status(
    request: Request, templates: Templates, attempts: Attempts, user: CurrentUser, attempt_id: int
) -> Response:
    """The processing status, polled by HTMX until the attempt is ready or failed.

    Args:
        request: The current request.
        templates: The template renderer.
        attempts: The attempt service.
        user: The logged-in user.
        attempt_id: The attempt's ID.

    Returns:
        The status partial; once done, HTMX is told to reload the page.
    """
    attempt = attempts.get(_owner(user), attempt_id)
    response = templates.TemplateResponse(
        request, "attempts/_status.html", {"attempt": attempt, "statuses": AttemptStatus}
    )
    if attempt.status != AttemptStatus.PROCESSING:
        response.headers["HX-Refresh"] = "true"
    return response


@router.get("/attempts/{attempt_id}/video")
def attempt_video(
    attempts: Attempts,
    user: CurrentUser,
    attempt_id: int,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    """Serve the converted video, honouring Range requests so browsers can seek (ADR 010).

    Args:
        attempts: The attempt service.
        user: The logged-in user.
        attempt_id: The attempt's ID.
        range_header: An HTTP Range header, e.g. "bytes=0-1023".

    Returns:
        200 with the whole video, 206 with the requested part, or 416 if out of range.
    """
    owner_id = _owner(user)
    size = attempts.video_size(owner_id, attempt_id)
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "private"}
    start, end = 0, size - 1
    code = status.HTTP_200_OK
    if range_header:
        match = _RANGE.match(range_header.strip())
        if match is None or match.groups() == ("", ""):
            return Response(status_code=status.HTTP_416_RANGE_NOT_SATISFIABLE, headers=headers)
        first, last = match.groups()
        if first:
            start = int(first)
            end = min(int(last), size - 1) if last else size - 1
        else:  # the last N bytes
            start = max(0, size - int(last))
        if start > end or start >= size:
            headers["Content-Range"] = f"bytes */{size}"
            return Response(status_code=status.HTTP_416_RANGE_NOT_SATISFIABLE, headers=headers)
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        code = status.HTTP_206_PARTIAL_CONTENT
    headers["Content-Length"] = str(end - start + 1)
    return StreamingResponse(
        attempts.video_bytes(owner_id, attempt_id, start, end),
        status_code=code,
        media_type="video/mp4",
        headers=headers,
    )


@router.get("/attempts/{attempt_id}/frame")
def attempt_frame(attempts: Attempts, user: CurrentUser, attempt_id: int) -> Response:
    """Serve the background frame: the wall without the climber.

    Args:
        attempts: The attempt service.
        user: The logged-in user.
        attempt_id: The attempt's ID.

    Returns:
        The JPEG frame.
    """
    content = attempts.frame(_owner(user), attempt_id)
    return Response(content, media_type="image/jpeg", headers={"Cache-Control": "private"})


@router.post("/attempts/{attempt_id}/sections/{section_id}/corners")
def register_section(
    attempts: Attempts,
    user: CurrentUser,
    attempt_id: int,
    section_id: int,
    x1: Annotated[str, Form()] = "",
    y1: Annotated[str, Form()] = "",
    x2: Annotated[str, Form()] = "",
    y2: Annotated[str, Form()] = "",
    x3: Annotated[str, Form()] = "",
    y3: Annotated[str, Form()] = "",
    x4: Annotated[str, Form()] = "",
    y4: Annotated[str, Form()] = "",
) -> Response:
    """Register a wall section from its corners tapped on the frame (REQ-VID-009 fallback).

    Args:
        attempts: The attempt service.
        user: The logged-in user.
        attempt_id: The attempt's ID.
        section_id: The section whose corners were tapped.
        x1: Top-left corner, fraction of video width.
        y1: Top-left corner, fraction of video height.
        x2: Top-right corner.
        y2: Top-right corner.
        x3: Bottom-right corner.
        y3: Bottom-right corner.
        x4: Bottom-left corner.
        y4: Bottom-left corner.

    Returns:
        A redirect to the attempt page, or 400 if the corners are missing.
    """
    try:
        corners = [
            Point(x=float(x), y=float(y))
            for x, y in zip((x1, x2, x3, x4), (y1, y2, y3, y4), strict=True)
        ]
    except (ValidationError, ValueError):
        return Response(
            "Tap the four corners on the video frame.", status_code=status.HTTP_400_BAD_REQUEST
        )
    try:
        attempts.register_manually(_owner(user), attempt_id, section_id, corners)
    except InvalidSection as error:
        return Response(str(error), status_code=status.HTTP_400_BAD_REQUEST)
    return _redirect(f"/attempts/{attempt_id}")


@router.post("/attempts/{attempt_id}/delete")
def delete_attempt(attempts: Attempts, user: CurrentUser, attempt_id: int) -> Response:
    """Delete an attempt, its video and its frame (F8.3).

    Args:
        attempts: The attempt service.
        user: The logged-in user.
        attempt_id: The attempt's ID.

    Returns:
        A redirect to the problem.
    """
    problem_id = attempts.delete(_owner(user), attempt_id)
    return _redirect(f"/problems/{problem_id}")


@router.get("/guide/filming", response_class=HTMLResponse)
def filming_guide(request: Request, templates: Templates, user: CurrentUser) -> Response:
    """How to film an attempt (F3.1: written guidance in place of an in-camera frame).

    Args:
        request: The current request.
        templates: The template renderer.
        user: The logged-in user.

    Returns:
        The guidance page.
    """
    return templates.TemplateResponse(request, "attempts/filming.html", {"user": user})
