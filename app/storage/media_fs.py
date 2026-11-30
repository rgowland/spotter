"""Filesystem implementation of MediaStore: plain files in one folder per owner (prototype)."""

import re
import shutil
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from app.exceptions import InvalidMediaId, MediaNotFound

_MEDIA_ID = re.compile(r"^[0-9a-f]{32}(\.[a-z0-9]{1,8})?$")
_SUFFIX = re.compile(r"^\.[a-z0-9]{1,8}$")


class FileSystemMediaStore:
    """Stores media as plain files under `<root>/<owner_id>/<media_id>`.

    No encryption: acceptable only for the prototype on a trusted machine (ADR 002).
    """

    def __init__(self, root: Path) -> None:
        """Create the store.

        Args:
            root: Folder that holds every owner's media folder.
        """
        self._root = root

    def save(self, owner_id: int, data: BinaryIO, suffix: str) -> str:
        """Store a file.

        Args:
            owner_id: The owner's ID.
            data: Readable binary stream with the file's contents.
            suffix: File extension including the dot, e.g. ".mp4".

        Returns:
            The new media ID.

        Raises:
            InvalidMediaId: If the suffix isn't a short alphanumeric extension.
        """
        suffix = suffix.lower()
        if not _SUFFIX.match(suffix):
            raise InvalidMediaId(f"unsupported file extension: {suffix!r}")
        media_id = uuid.uuid4().hex + suffix
        folder = self._owner_dir(owner_id)
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / media_id).open("xb") as target:
            shutil.copyfileobj(data, target)
        return media_id

    def exists(self, owner_id: int, media_id: str) -> bool:
        """Whether the owner has this file.

        Args:
            owner_id: The owner's ID.
            media_id: The media ID.

        Returns:
            True if the file exists in the owner's folder.

        Raises:
            InvalidMediaId: If the media ID is malformed.
        """
        return self._path(owner_id, media_id).is_file()

    @contextmanager
    def open_for_analysis(self, owner_id: int, media_id: str) -> Iterator[Path]:
        """Give read access to a file for the duration of the block.

        Args:
            owner_id: The owner's ID.
            media_id: The media ID.

        Yields:
            Path to the file. Don't keep it, or copies of the data, after the block ends.

        Raises:
            MediaNotFound: If the owner has no such file.
            InvalidMediaId: If the media ID is malformed.
        """
        path = self._path(owner_id, media_id)
        if not path.is_file():
            raise MediaNotFound(media_id)
        yield path

    def delete(self, owner_id: int, media_id: str) -> None:
        """Delete one file.

        Args:
            owner_id: The owner's ID.
            media_id: The media ID.

        Raises:
            InvalidMediaId: If the media ID is malformed.
        """
        self._path(owner_id, media_id).unlink(missing_ok=True)

    def delete_all(self, owner_id: int) -> None:
        """Delete all of the owner's files.

        Args:
            owner_id: The owner's ID.
        """
        shutil.rmtree(self._owner_dir(owner_id), ignore_errors=True)

    def list_ids(self, owner_id: int) -> Iterator[str]:
        """List the owner's media IDs.

        Args:
            owner_id: The owner's ID.

        Yields:
            Media IDs, in no particular order.
        """
        folder = self._owner_dir(owner_id)
        if folder.is_dir():
            yield from (p.name for p in folder.iterdir() if p.is_file())

    def _owner_dir(self, owner_id: int) -> Path:
        return self._root / str(int(owner_id))

    def _path(self, owner_id: int, media_id: str) -> Path:
        if not _MEDIA_ID.match(media_id):
            raise InvalidMediaId(media_id)
        return self._owner_dir(owner_id) / media_id
