# Evaluation

Measures how accurate Spotter's analysis is, against ground truth labelled by people ([Developer's Guide §6](../sys_eng/developers_guide.md#6-testing)).

## Where things live

| What | Where | In git? |
|---|---|---|
| Label files (one JSON per video) | `evaluation/labels/` | Yes |
| Label schema | [`schema.py`](schema.py) | Yes |
| The videos and wall photos | The folder set by `EVAL_DATA_DIR` in `.env`, shared privately between developers | **No**: they show real people |
| Consent forms | Kept with the videos, outside the repo; each label file records the consent | No |

## Rules

Contributors who supply photos and videos get [the photos and videos we need](../docs/contributing_photos_and_videos.md), a plain-language guide to what's useful, how to film it and how to send it.


- **Consent first.** Only label videos whose climber has signed the [consent template](consent_template.md). The schema rejects label files without recorded consent.
- **Downloaded videos** (e.g. from YouTube, via `scripts/download_video.py`): for now, the person downloading confirms the video's copyright owner agreed to this use (decision of 13 Dec 2026, register R-06). Record it in the label as `"basis": "copyright_owner"` with the video's `source_url`; the script keeps the confirmation beside the video in `<id>.permission.json`. Store the video under `EVAL_DATA_DIR` like any other, never in git.
- **Pseudonyms only.** Label files identify climbers by pseudonym (e.g. `climber-001`), never by name.
- **Relative paths.** `video_file` is relative to `EVAL_DATA_DIR`; the schema rejects absolute paths.
- Files whose names start with `_` (like `_example.json`) are examples, not real labels.

## Label format

See [`_example.json`](labels/_example.json). In short: holds in normalised wall-photo coordinates (0–1), contacts and moves as time spans per limb, and faults from the five MVP types. Validate a file with:

```bash
uv run python -c "from pathlib import Path; from evaluation.schema import load_label; print(load_label(Path('evaluation/labels/_example.json')).video_file)"
```

## Hold detection (stages 2–3)

Wall-photo labels live in `evaluation/labels/walls/`, one JSON file per photo and hold colour ([`_example.json`](labels/walls/_example.json), schema `WallPhotoLabel`). Each lists the centre of **every** hold of that colour visible in the photo, in 0–1 photo coordinates.

For home walls (stage 3), set `"colour": "any"` to test finding every hold, and list every hold. A label can also give `sections`: four corners each, in any order, as marked in the app. Detection is then limited to them, as in the app ([`_example_home.json`](labels/walls/_example_home.json), [ADR 009](../sys_eng/decisions/009-wall-sections-perspective-and-finding-all-holds.md)). Photos go under `EVAL_DATA_DIR` (e.g. `walls/gym-a-red-v3.jpg`) and shouldn't show people.

```bash
uv run python -m evaluation.hold_detection
```

This prints a table per photo: holds labelled, found, matched, missed, false positives, and **corrections** (missed + false positives: the taps a user would need in the hold editor), plus overall recall. Record the results in the stage archive whenever detection or `app/vision/hold_colours.yaml` changes.

The video evaluation script (`evaluate.py`) arrives in stage 4.
