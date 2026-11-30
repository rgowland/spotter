"""Attempt videos: upload, conversion, quality checks, registration (F3.2-F3.4, F8.3; ADR 010).

Upload stores the original and creates an attempt marked processing; process() then runs as a
background task. Only the converted video and its background frame are kept.
"""

import io
import logging
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from app.exceptions import AttemptNotFound, InvalidVideo, ProblemNotFound, SectionNotFound
from app.interfaces import AttemptRepository, MediaStore, WallRepository
from app.models import Attempt, Problem, Wall
from app.schemas.attempt import (
    AttemptStatus,
    QualityIssue,
    Registration,
    RegistrationMethod,
    VideoHold,
)
from app.schemas.wall import Point
from app.vision import quality, registration, video
from app.vision import sections as geometry
from app.vision.photos import read_image

logger = logging.getLogger(__name__)

SAMPLE_FRAMES = 30
CHUNK_BYTES = 1024 * 1024
ALLOWED_SUFFIXES = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".3gp"}
UNREADABLE = "Spotter couldn't read this video. Upload an MP4 or MOV video from your phone."
INTERRUPTED = "Spotter stopped while this video was being processed. Please upload it again."
NOT_REGISTERED = "Spotter couldn't match the wall photo to this video."


@dataclass(frozen=True)
class VideoLimits:
    """Settings for video intake (ADR 010)."""

    ffmpeg_path: str
    fps: int
    max_px: int
    max_seconds: int
    upload_max_bytes: int


@dataclass(frozen=True)
class AttemptView:
    """What the attempt page shows."""

    attempt: Attempt
    problem: Problem
    wall: Wall
    issues: list[QualityIssue]
    holds: list[VideoHold]
    registration: RegistrationMethod | None
    manual_section_id: int | None  # the next section to tap on the frame, if matching failed
    section_numbers: dict[int, int]  # section ID -> its number on the wall page


class AttemptService:
    """Takes attempt videos in, checks them and maps the problem's holds into them."""

    def __init__(
        self,
        repository: AttemptRepository,
        walls: WallRepository,
        media_store: MediaStore,
        limits: VideoLimits,
        work_dir: Path,
    ) -> None:
        """Create the service.

        Args:
            repository: Owner-scoped attempt storage.
            walls: Wall, problem, section and hold storage.
            media_store: Where videos and frames are kept.
            limits: Video settings.
            work_dir: Folder for temporary files while converting (inside the data folder).
        """
        self._repo = repository
        self._walls = walls
        self._media = media_store
        self._limits = limits
        self._work_dir = work_dir

    # --- intake ------------------------------------------------------------------------------

    def upload(self, owner_id: int, problem_id: int, stream: BinaryIO, filename: str) -> Attempt:
        """Store an uploaded video and create its attempt, marked processing (F3.2).

        Args:
            owner_id: The owner's ID.
            problem_id: The problem attempted.
            stream: The uploaded file, positioned at its start.
            filename: The uploaded file's name (only its extension is used).

        Returns:
            The new attempt; call process() next, in the background.

        Raises:
            ProblemNotFound: If the owner has no such problem.
            InvalidVideo: If the upload is empty or too large.
        """
        if self._walls.get_problem(owner_id, problem_id) is None:
            raise ProblemNotFound(problem_id)
        stream.seek(0, io.SEEK_END)
        size = stream.tell()
        stream.seek(0)
        if size == 0 or size > self._limits.upload_max_bytes:
            raise InvalidVideo("empty or too large")
        suffix = Path(filename).suffix.lower()
        upload_id = self._media.save(
            owner_id, stream, suffix if suffix in ALLOWED_SUFFIXES else ".video"
        )
        attempt = self._repo.add_attempt(
            Attempt(owner_id=owner_id, problem_id=problem_id, upload_media_id=upload_id)
        )
        logger.info("Attempt %s uploaded (%d bytes)", attempt.id, size)
        return attempt

    def process(self, owner_id: int, attempt_id: int) -> None:
        """Convert, check and register an uploaded video (background task; F3.2-F3.4).

        Never raises: failures are recorded on the attempt with a reason for the user.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.
        """
        attempt = self._repo.get_attempt(owner_id, attempt_id)
        if attempt is None or attempt.upload_media_id is None:
            return
        upload_id = attempt.upload_media_id
        try:
            self._convert(attempt, upload_id)
            self._analyse_frames(attempt)
            attempt.status = AttemptStatus.READY
            logger.info("Attempt %s ready (quality ok: %s)", attempt_id, attempt.quality_ok)
        except InvalidVideo as error:
            attempt.status = AttemptStatus.FAILED
            attempt.status_message = self._failure_message(error)
            logger.info("Attempt %s failed: %s", attempt_id, error)
        except Exception:
            attempt.status = AttemptStatus.FAILED
            attempt.status_message = "Something went wrong while processing this video."
            logger.exception("Attempt %s failed unexpectedly", attempt_id)
        finally:
            self._media.delete(owner_id, upload_id)
            attempt.upload_media_id = None
            self._repo.save_attempt(attempt)

    def fail_unfinished(self) -> int:
        """Mark attempts left processing by a stopped server as failed (at startup).

        Returns:
            How many attempts were marked.
        """
        return self._repo.fail_unfinished(INTERRUPTED)

    # --- reading -----------------------------------------------------------------------------

    def get(self, owner_id: int, attempt_id: int) -> Attempt:
        """Return one of the owner's attempts.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.

        Returns:
            The attempt.

        Raises:
            AttemptNotFound: If the owner has no such attempt.
        """
        attempt = self._repo.get_attempt(owner_id, attempt_id)
        if attempt is None:
            raise AttemptNotFound(attempt_id)
        return attempt

    def list_for_problem(self, owner_id: int, problem_id: int) -> list[Attempt]:
        """Return the attempts on a problem, newest first.

        Args:
            owner_id: The owner's ID.
            problem_id: The problem's ID.

        Returns:
            The attempts.
        """
        return self._repo.list_attempts(owner_id, problem_id)

    def view(self, owner_id: int, attempt_id: int) -> AttemptView:
        """Everything the attempt page shows, with the problem's holds mapped into the video.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.

        Returns:
            The view.

        Raises:
            AttemptNotFound: If the owner has no such attempt.
        """
        attempt = self.get(owner_id, attempt_id)
        problem, wall = self._problem_and_wall(owner_id, attempt)
        sections = self._section_corners(owner_id, wall)
        found = Registration.model_validate(attempt.registration) if attempt.registration else None
        holds: list[VideoHold] = []
        if found is not None and attempt.width and attempt.height:
            roles = self._walls.problem_roles(owner_id, problem.id or 0)
            for hold in self._walls.list_holds(owner_id, wall.id or 0):
                if hold.id is None or hold.id not in roles:
                    continue
                point = registration.map_hold(
                    found,
                    sections,
                    (hold.x, hold.y),
                    (wall.photo_width, wall.photo_height),
                    (attempt.width, attempt.height),
                )
                if point is not None:
                    holds.append(VideoHold(id=hold.id, role=roles[hold.id], x=point[0], y=point[1]))
        manual = None
        if attempt.status == AttemptStatus.READY:
            missing = [int(i) for i in sections if found is None or i not in found.sections]
            if missing and (found is None or found.whole is None):
                manual = missing[0]
        return AttemptView(
            attempt=attempt,
            problem=problem,
            wall=wall,
            issues=[QualityIssue.model_validate(issue) for issue in attempt.quality_issues],
            holds=sorted(holds, key=lambda hold: hold.id),
            registration=found.method if found else None,
            manual_section_id=manual,
            section_numbers={int(i): n for n, i in enumerate(sections, start=1)},
        )

    def video_size(self, owner_id: int, attempt_id: int) -> int:
        """The converted video's size in bytes.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.

        Returns:
            The size.

        Raises:
            AttemptNotFound: If the owner has no such attempt, or it has no video yet.
        """
        media_id = self._video_id(owner_id, attempt_id)
        with self._media.open_for_analysis(owner_id, media_id) as path:
            return path.stat().st_size

    def video_bytes(self, owner_id: int, attempt_id: int, start: int, end: int) -> Iterator[bytes]:
        """Stream part of the converted video, a chunk at a time (for Range requests).

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.
            start: First byte.
            end: Last byte, inclusive.

        Returns:
            The bytes, in chunks; the file is open only while they're read.

        Raises:
            AttemptNotFound: If the owner has no such attempt, or it has no video yet.
        """
        media_id = self._video_id(owner_id, attempt_id)

        def chunks() -> Iterator[bytes]:
            with self._media.open_for_analysis(owner_id, media_id) as path, path.open("rb") as file:
                file.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = file.read(min(CHUNK_BYTES, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    yield chunk

        return chunks()

    def frame(self, owner_id: int, attempt_id: int) -> bytes:
        """The background frame (the wall without the climber), as JPEG.

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.

        Returns:
            JPEG bytes.

        Raises:
            AttemptNotFound: If the owner has no such attempt, or it has no frame yet.
        """
        attempt = self.get(owner_id, attempt_id)
        if attempt.frame_media_id is None:
            raise AttemptNotFound(attempt_id)
        with self._media.open_for_analysis(owner_id, attempt.frame_media_id) as path:
            return path.read_bytes()

    # --- changes -----------------------------------------------------------------------------

    def register_manually(
        self, owner_id: int, attempt_id: int, section_id: int, corners: list[Point]
    ) -> None:
        """Register a wall section from its corners tapped on the background frame (F3.4).

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.
            section_id: The wall section whose corners were tapped.
            corners: The section's corners on the frame in any order, 0-1 video coordinates.

        Raises:
            AttemptNotFound: If the owner has no such attempt, or it isn't ready.
            SectionNotFound: If the attempt's wall has no such section.
            InvalidSection: If the corners don't make a four-sided shape.
        """
        attempt = self.get(owner_id, attempt_id)
        if attempt.status != AttemptStatus.READY or not attempt.width or not attempt.height:
            raise AttemptNotFound(attempt_id)
        _, wall = self._problem_and_wall(owner_id, attempt)
        sections = self._section_corners(owner_id, wall)
        if str(section_id) not in sections:
            raise SectionNotFound(section_id)
        ordered = geometry.order_corners(
            [(point.x, point.y) for point in corners], attempt.width, attempt.height
        )
        homography = registration.from_corners(
            sections[str(section_id)],
            ordered,
            (wall.photo_width, wall.photo_height),
            (attempt.width, attempt.height),
        )
        found = (
            Registration.model_validate(attempt.registration)
            if attempt.registration
            else Registration(method=RegistrationMethod.MANUAL)
        )
        found.method = RegistrationMethod.MANUAL
        found.sections[str(section_id)] = homography
        attempt.registration = found.model_dump(mode="json")
        attempt.registration_message = None
        self._repo.save_attempt(attempt)

    def delete(self, owner_id: int, attempt_id: int) -> int:
        """Delete an attempt with its video and frame (F8.3).

        Args:
            owner_id: The owner's ID.
            attempt_id: The attempt's ID.

        Returns:
            The ID of the problem it was on.

        Raises:
            AttemptNotFound: If the owner has no such attempt.
        """
        attempt = self.get(owner_id, attempt_id)
        self._repo.delete_attempt(owner_id, attempt_id)
        for media_id in (attempt.upload_media_id, attempt.video_media_id, attempt.frame_media_id):
            if media_id:
                self._media.delete(owner_id, media_id)
        logger.info("Attempt %s deleted", attempt_id)
        return attempt.problem_id

    # --- helpers -----------------------------------------------------------------------------

    def _convert(self, attempt: Attempt, upload_id: str) -> None:
        limits = self._limits
        self._work_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self._work_dir) as work:
            target = Path(work) / "attempt.mp4"
            with self._media.open_for_analysis(attempt.owner_id, upload_id) as source:
                info = video.probe(source, limits.ffmpeg_path)
                if info.duration_s > limits.max_seconds:
                    raise InvalidVideo(f"longer than {limits.max_seconds} seconds")
                video.convert(source, target, limits.ffmpeg_path, limits.fps, limits.max_px)
            converted = video.probe(target, limits.ffmpeg_path)
            with target.open("rb") as file:
                attempt.video_media_id = self._media.save(attempt.owner_id, file, ".mp4")
        attempt.duration_s = round(converted.duration_s, 3)
        attempt.fps = converted.fps
        attempt.width, attempt.height = converted.width, converted.height

    def _analyse_frames(self, attempt: Attempt) -> None:
        assert attempt.video_media_id is not None and attempt.width and attempt.height
        with self._media.open_for_analysis(attempt.owner_id, attempt.video_media_id) as path:
            samples = video.sample_frames(path, SAMPLE_FRAMES)
        background = quality.background_frame(samples)
        issues = quality.check_quality(
            samples, background, attempt.duration_s or 0.0, attempt.width, attempt.height
        )
        attempt.quality_issues = [issue.model_dump(mode="json") for issue in issues]
        attempt.quality_ok = not any(issue.blocking for issue in issues)
        attempt.frame_media_id = self._media.save(
            attempt.owner_id, io.BytesIO(video.encode_jpeg(background)), ".jpg"
        )
        _, wall = self._problem_and_wall(attempt.owner_id, attempt)
        with self._media.open_for_analysis(attempt.owner_id, wall.photo_media_id) as photo_path:
            photo = read_image(photo_path)
        found = registration.register(
            photo, background, self._section_corners(attempt.owner_id, wall)
        )
        attempt.registration = found.model_dump(mode="json") if found else None
        attempt.registration_message = None if found else NOT_REGISTERED

    def _failure_message(self, error: InvalidVideo) -> str:
        reason = str(error)
        if reason.startswith("longer than"):
            return (
                f"This video is {reason}. Trim it to the attempt, or film just the climb "
                f"(up to {self._limits.max_seconds} seconds)."
            )
        return UNREADABLE

    def _problem_and_wall(self, owner_id: int, attempt: Attempt) -> tuple[Problem, Wall]:
        problem = self._walls.get_problem(owner_id, attempt.problem_id)
        wall = self._walls.get_wall(owner_id, problem.wall_id) if problem else None
        if problem is None or wall is None:
            raise AttemptNotFound(attempt.id or 0)
        return problem, wall

    def _section_corners(self, owner_id: int, wall: Wall) -> dict[str, list[tuple[float, float]]]:
        return {
            str(section.id): [(x, y) for x, y in section.corners]
            for section in self._walls.list_sections(owner_id, wall.id or 0)
        }

    def _video_id(self, owner_id: int, attempt_id: int) -> str:
        attempt = self.get(owner_id, attempt_id)
        if attempt.video_media_id is None:
            raise AttemptNotFound(attempt_id)
        return attempt.video_media_id


def ffmpeg_missing(ffmpeg_path: str) -> bool:
    """Whether ffmpeg or ffprobe is missing (logged as a warning at startup).

    Args:
        ffmpeg_path: The configured ffmpeg command or path.

    Returns:
        True if either can't be found.
    """
    return not video.available(ffmpeg_path)
