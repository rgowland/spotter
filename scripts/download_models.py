"""Download the model files the app uses into data/weights/, checking each one's SHA-256.

Model files are never committed (.gitignore). Each is pinned to a fixed revision and hash, so
a changed file upstream is refused rather than used. Files already there with the right hash
are skipped.

Usage:
    uv run python -m scripts.download_models [--check]
"""

import argparse
import hashlib
import os
import sys
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from app.config import get_settings
from app.vision.depth import MODEL_FILE as DEPTH_FILE

CHUNK = 1 << 20
Opener = Callable[[str], IO[bytes]]


@dataclass(frozen=True)
class ModelFile:
    """A pinned model file."""

    name: str
    file: str
    url: str
    sha256: str
    size: int
    licence: str


DEPTH_REVISION = "4472b7362082ad9968fee890ca0f1e5aca36b93d"
MODELS = [
    ModelFile(
        name="Depth Anything V2 Small (ONNX, fp32), ADR 011",
        file=DEPTH_FILE,
        url=(
            "https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/"
            f"{DEPTH_REVISION}/onnx/model.onnx"
        ),
        sha256="afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c",
        size=99_060_839,
        licence="Apache-2.0",
    ),
]


class DownloadError(Exception):
    """A model file couldn't be downloaded or didn't match its pinned hash."""


def _open(url: str) -> IO[bytes]:  # pragma: no cover - network
    request = urllib.request.Request(url, headers={"User-Agent": "spotter-model-download"})
    response: IO[bytes] = urllib.request.urlopen(request, timeout=60)
    return response


def file_hash(path: Path) -> str:
    """The SHA-256 of a file, as hex.

    Args:
        path: The file.

    Returns:
        Its hash.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def is_current(model: ModelFile, folder: Path) -> bool:
    """Whether the model file is already there with the right size and hash.

    Args:
        model: The pinned file.
        folder: The weights folder.

    Returns:
        True if it's there and matches.
    """
    path = folder / model.file
    return path.is_file() and path.stat().st_size == model.size and file_hash(path) == model.sha256


def fetch(model: ModelFile, folder: Path, opener: Opener = _open) -> Path:
    """Download a model file unless it's already there, checking its hash before keeping it.

    Args:
        model: The pinned file.
        folder: The weights folder (created if needed).
        opener: Opens a URL for reading (replaced in tests).

    Returns:
        The file's path.

    Raises:
        DownloadError: If the download fails or doesn't match the pinned hash.
    """
    target = folder / model.file
    if is_current(model, folder):
        return target
    folder.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    digest = hashlib.sha256()
    try:
        with opener(model.url) as response, partial.open("wb") as out:
            while chunk := response.read(CHUNK):
                digest.update(chunk)
                out.write(chunk)
    except OSError as error:
        partial.unlink(missing_ok=True)
        raise DownloadError(f"{model.name}: download failed: {error}") from error
    if digest.hexdigest() != model.sha256:
        partial.unlink(missing_ok=True)
        raise DownloadError(
            f"{model.name}: the downloaded file's SHA-256 doesn't match the pinned one; not used."
        )
    os.replace(partial, target)
    return target


def main(argv: Sequence[str] | None = None, opener: Opener = _open) -> int:
    """Download every pinned model file, or with --check only report which are missing.

    Args:
        argv: Command-line arguments (defaults to sys.argv[1:]).
        opener: Opens a URL for reading (replaced in tests).

    Returns:
        Process exit code: 0 if every file is present and correct, 1 otherwise.
    """
    parser = argparse.ArgumentParser(prog="download_models", description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only check what's already there")
    args = parser.parse_args(argv)
    folder = get_settings().weights_dir
    ok = True
    for model in MODELS:
        if args.check:
            current = is_current(model, folder)
            ok &= current
            print(f"{'ok     ' if current else 'missing'} {model.file}: {model.name}")
            continue
        size_mb = model.size / 1e6
        print(f"{model.name}, {size_mb:.0f} MB, licence {model.licence}...")
        try:
            path = fetch(model, folder, opener)
        except DownloadError as error:
            print(error, file=sys.stderr)
            ok = False
            continue
        print(f"  {path}")
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
