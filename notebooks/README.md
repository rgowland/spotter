# Notebooks (Exploration)

Scratchpad for experimenting with Spotter's computer vision pipeline outside the web app ([Developer's Guide §2](../sys_eng/developers_guide.md#2-repository-layout)).

## Video download & quality-check experiment (`video_quick_check.ipynb`)

**Author:** Jess Hawthorne

Explores downloading public climbing videos from YouTube (using `yt-dlp` + `ffmpeg`) and running Spotter's Stage 3 video utilities (`probe`, `sample_frames`, `background_frame`, `check_quality`, `convert`) directly in Python—no web server or user account needed.

### Prerequisites

- Environment synced with dev dependencies (includes `jupyter` and `ipykernel`):
  ```bash
  uv sync
  ```
- System binaries installed (e.g. via Homebrew on macOS):
  ```bash
  brew install ffmpeg yt-dlp
  ```

### Files involved

- [`video_quick_check.ipynb`](video_quick_check.ipynb) — interactive notebook to download/load a clip, inspect metadata and quality warnings, and preview sampled frames alongside the computed median background frame.
- [`../scripts/download_video.py`](../scripts/download_video.py) — standalone wrapper around the `yt-dlp` CLI (`fetch_video_info`, `download_video`, and CLI entry point `uv run python -m scripts.download_video <url>`), keeping `pyproject.toml` and `uv.lock` unchanged.
- [`../tests/unit/scripts/test_download_video.py`](../tests/unit/scripts/test_download_video.py) — mocked unit tests for `download_video.py`.

### How to run

1. **In VS Code / Jupyter:** Open [`video_quick_check.ipynb`](video_quick_check.ipynb), select the `.venv` (`Python 3.12`) kernel, set `YOUTUBE_URL` (or `VIDEO_PATH`), and run all cells. Downloaded files are saved to gitignored `data/downloads/`.
2. **From the terminal:**
   ```bash
   uv run python -m scripts.download_video --confirm-permission https://www.youtube.com/shorts/da332Qv5HSM
   ```

**Permission:** only download videos whose copyright owner (usually the uploader) has agreed to this use. The script won't download without `--confirm-permission` (or `PERMISSION_CONFIRMED = True` in the notebook), and records the confirmation beside the video in `<id>.permission.json`. See the [evaluation rules](../evaluation/README.md#rules).

### Initial notes (12 Dec 2026)

- Tested against `https://www.youtube.com/shorts/da332Qv5HSM` (*Nave Espacial, 7A+. Arico*, 57.7s, 29.97 fps).
- With the default `max_height=720`, vertical Shorts download at `360x640`, which triggers Spotter's `low_resolution` quality warning (`width < 480`). Passing `max_height=1280` (with `overwrite=True`) selects a higher-resolution vertical stream when available.
