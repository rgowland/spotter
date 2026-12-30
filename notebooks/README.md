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

## Depth estimation spike (`depth_spike.py`)

Can a monocular depth model help find holds the colour detector misses, and see how far the climber is from the wall (I-06)? Uses [Depth Anything V2 Small](https://github.com/DepthAnything/Depth-Anything-V2) (Apache-2.0; the Base and Large sizes are non-commercial) through Hugging Face `transformers`. Nothing here is used by the app.

### How to run

PyTorch and `transformers` are in the optional `depth` dependency group, which a plain `uv sync` doesn't install:

```bash
uv run --group depth python -m notebooks.depth_spike photos [--size 518] [--threshold 3]
uv run --group depth python -m notebooks.depth_spike video sessions/2026-12-29-gallery/climber-001-wall-06-1.mp4
```

The model (about 100 MB) downloads once into the Hugging Face cache. It uses the GPU if PyTorch finds one. Images, a CSV and a Markdown report go to `$EVAL_DATA_DIR/experiments/depth/`, outside the repo, because video frames show climbers. The script's docstring explains each measure.

### Findings (30 Dec 2026, four wall labels and one video)

**Holds.** "Relief" is depth minus a smoothed copy, so a point scores high when it's nearer than the wall around it. It shows holds of every colour, including white holds on a white wall. Taking one candidate per raised, hold-shaped blob (threshold 3, 518 px input):

| Label | Holds | Separation (AUC) | Depth blobs | Recall: depth | Chance | Recall: colour (app) |
|---|---|---|---|---|---|---|
| gallery wall-01 white | 18 | 0.78 | 58 | 83% | 14% | 6% |
| gallery wall-01 yellow | 14 | 0.83 | 58 | 86% | 18% | 64% |
| gallery wall-06 orange (roof) | 13 | 0.67 | 42 | 31% | 10% | 0% |
| harrowall wall-01 pink (414 × 487 composite) | 10 | 0.71 | 67 | 40% | 16% | 0% |

- **On a flat panel, depth finds nearly every hold** (about one blob per hold on the wall), whatever its colour.
- **It doesn't know colour.** Keeping the blobs the app's HSV thresholds call the label's colour recovers only 11% of the white holds and none of the orange or pink, because the colour thresholds themselves fail on these photos. Depth would need a better colour step: for example, the colour of each blob compared with a hold the user taps, rather than fixed thresholds.
- **On the roof it struggles.** Small screw-ons sit beside folds in the wall, and the folds dominate the relief. Wall sections, with relief measured against each flat panel, may fix this; this label has no sections.
- A 1036 px input didn't help (the roof got worse), and thresholds of 2–4 changed little. The tiny composite photo limits the pink result.

**Climber off the wall** (climber-001-wall-06-1). Each frame's depth is fitted to the background frame's, then the climber's depth is compared with a ring of wall just around them, in units of the depth noise in that ring. The climber was found in 36 of 40 sampled frames:
- standing at the start with hands on the start holds: about 0×;
- tucked under the roof: 2–3×;
- **feet cut loose, swinging out from one hand (8.2–9.2 s): 8–16×**;
- stepped back onto the mat at the end: 13–21×.

The signal follows how far the body is from the wall, and it picks out feet cutting loose. That's one video, and the climber mask is a rough motion mask, not a person segmentation. The "middle band" is the middle fifth of the climber's height, not the hips from pose.

### Next, if this goes further
- Hold finding: depth blobs plus a colour step that adapts to the photo; try per-section relief on the roof; run on the held-back test set only once tuned.
- Hips (I-06): hips from the pose model (stage 4) instead of the middle band; more videos, including hand-held ones; Video Depth Anything for steadier depth from frame to frame; Depth Anything 3 Small or Base (Apache-2.0), which `transformers` doesn't support yet.
- If it's kept: an ADR (model, licence, running it on the GPU versus the CPU, ONNX to avoid PyTorch at runtime).
