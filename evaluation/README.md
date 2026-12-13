# Evaluation

Measures how accurate Spotter's analysis is, against ground truth labelled by people ([Developer's Guide §6](../sys_eng/developers_guide.md#6-testing)).

## Where things live

| What | Where | In git? |
|---|---|---|
| Label files (one JSON per video) | `evaluation/labels/` | Yes |
| Label schema | [`schema.py`](schema.py) | Yes |
| The videos and wall photos | The folder set by `EVAL_DATA_DIR` in `.env`, shared privately between developers | **No**: they show real people |
| Consent forms | Kept with the videos, outside the repo; each label file records the consent | No |

## How many we need

The evaluation set measures accuracy; nothing is trained on it, so tens of examples are enough, not thousands. Variety (climbers, walls, light) matters more than volume, because contacts in one video aren't independent of each other.

| Purpose | Stage | Target | Mix |
|---|---|---|---|
| Wall photos, hold detection | 2–3 (now) | **20–30 photos** | ~10 gym (several colours each), ~10 home walls (5 walls, straight on and at an angle), ~5 outdoor |
| Attempt videos, contacts and moves | 4 | **20–30 videos** | At least 8 climbers and 5 walls; slab, vertical and overhang |
| Attempt videos, movement faults | 5 | **40–60 videos** in all (including stage 4's) | At least 10–15 clear examples of each of the 5 faults, plus clean attempts to catch false alarms |

**Enough to start stage 4:** 10–15 photos and about 10 videos from at least 4 climbers.

Why these numbers: 20–30 photos hold several hundred labelled holds; about 250 labelled contacts (20 videos × 10–20 contacts) measure an 80% detection rate to within ±5%; 10–15 examples of a fault measure its detection rate only to about ±20%, enough for the prototype gate (where experienced climbers also judge the tips) but not a final verdict. Labelling takes roughly 30–60 minutes per minute of video.

## Folder layout

The private shared folder that `EVAL_DATA_DIR` points to:

```
spotter-eval-data/
├── walls/                       wall photos, no people (e.g. gym-a-straight.jpg, home-garage-angle.jpg)
├── sessions/                    one folder per filming session
│   └── 2026-12-20-gym-a/
│       ├── empty-wall.jpg       same camera position, nobody on the wall
│       ├── climber-003-green-1.mp4
│       └── notes.md             problem, climber height, wall angle, how it went
├── downloads/                   downloaded clips, each beside its <id>.permission.json
└── consent/                     signed forms and the pseudonym key (real names: restricted access)
```

Label files in git mirror it:

| Labels | Development (tune against these) | Held-back test set |
|---|---|---|
| Wall photos | `evaluation/labels/walls/<photo>-<colour>.json` | `evaluation/labels/walls/test/` |
| Videos | `evaluation/labels/<session>-<clip>.json` | `evaluation/labels/test/` |

**Held-back test set:** put about a third of the photos and videos (whole walls and whole climbers, so nothing in the test set was seen while tuning) in the test folders when they're first labelled, and never move them back. Tune against the development labels; run the test set only to check a finished change, and report its results without tuning to them:

```bash
uv run python -m evaluation.hold_detection --split test
```

## Receiving files

1. Check the signed consent form (or, for a download, the `.permission.json`) is there before anything else.
2. Copy the files into the layout above, naming climbers by pseudonym (`climber-003`), never by name. Only the pseudonym key in `consent/` links the two.
3. Remove location and device metadata. Contributors send originals, which can carry GPS position; the app strips it on upload, but this folder holds the raw files:

   ```bash
   uv run python -m scripts.strip_metadata "$EVAL_DATA_DIR/sessions/2026-12-20-gym-a"
   ```

   Photos are turned upright and saved without EXIF, XMP or ICC data; videos keep their picture exactly (no re-encoding) but lose metadata, audio and data tracks. Run it on a folder or single files; other files (such as `notes.md`) are left alone.
4. Keep nothing in the app's `data/` folder: that's the running app's database and uploads. `data/downloads/` is only where `scripts/download_video.py` saves by default; move clips and their permission files into `downloads/` here.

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

The video evaluation script (`evaluate.py`) arrives in stage 4, with the same `--split` option.
