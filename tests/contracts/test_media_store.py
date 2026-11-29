"""Contract tests: every MediaStore implementation must behave the same way."""

import io
from collections.abc import Callable
from pathlib import Path

import pytest

from app.exceptions import InvalidMediaId, MediaNotFound
from app.interfaces import MediaStore
from app.storage.media_fs import FileSystemMediaStore

IMPLEMENTATIONS: dict[str, Callable[[Path], MediaStore]] = {
    "filesystem": FileSystemMediaStore,
}


@pytest.fixture(params=list(IMPLEMENTATIONS))
def store(request: pytest.FixtureRequest, tmp_path: Path) -> MediaStore:
    return IMPLEMENTATIONS[request.param](tmp_path / "media")


def test_saved_file_exists(store: MediaStore) -> None:
    media_id = store.save(1, io.BytesIO(b"data"), ".mp4")
    assert store.exists(1, media_id)


def test_saved_file_can_be_read_for_analysis(store: MediaStore) -> None:
    media_id = store.save(1, io.BytesIO(b"data"), ".mp4")
    with store.open_for_analysis(1, media_id) as path:
        assert path.read_bytes() == b"data"


def test_other_owner_cannot_see_file(store: MediaStore) -> None:
    media_id = store.save(1, io.BytesIO(b"data"), ".mp4")
    assert not store.exists(2, media_id)


def test_other_owner_cannot_open_file(store: MediaStore) -> None:
    media_id = store.save(1, io.BytesIO(b"data"), ".mp4")
    with pytest.raises(MediaNotFound), store.open_for_analysis(2, media_id):
        pass


def test_deleted_file_is_gone(store: MediaStore) -> None:
    media_id = store.save(1, io.BytesIO(b"data"), ".jpg")
    store.delete(1, media_id)
    assert not store.exists(1, media_id)


def test_delete_all_removes_only_that_owners_files(store: MediaStore) -> None:
    store.save(1, io.BytesIO(b"a"), ".jpg")
    kept = store.save(2, io.BytesIO(b"b"), ".jpg")
    store.delete_all(1)
    assert (list(store.list_ids(1)), list(store.list_ids(2))) == ([], [kept])


def test_list_ids_of_owner_without_files_is_empty(store: MediaStore) -> None:
    assert list(store.list_ids(42)) == []


@pytest.mark.parametrize("media_id", ["../1/x.mp4", "/etc/passwd", "abc", "a" * 32 + "/x"])
def test_malformed_media_id_is_rejected(store: MediaStore, media_id: str) -> None:
    with pytest.raises(InvalidMediaId):
        store.exists(1, media_id)


@pytest.mark.parametrize("suffix", ["mp4", ".tar.gz", "./x", ".VERYLONGEXT"])
def test_bad_suffix_is_rejected(store: MediaStore, suffix: str) -> None:
    with pytest.raises(InvalidMediaId):
        store.save(1, io.BytesIO(b"x"), suffix)
