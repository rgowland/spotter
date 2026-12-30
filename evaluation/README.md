# Evaluation

Measures how accurate Spotter's analysis is, against ground truth labelled by people ([Developer's Guide §6](../sys_eng/developers_guide.md#6-testing)).

## Where everything goes

There are two places, and nothing else:

| Place | What goes there | In git? |
|---|---|---|
| **The evaluation data folder**, outside the repo | Every photo and video, consent forms, downloaded clips | **Never**: they show real people and walls, and originals carry GPS |
| **`evaluation/labels/`** in the repo | Label files (JSON): the ground truth for each photo or video | Yes |

The repo ignores photos, videos and archives (`.gitignore`), so a file left in the repo by mistake isn't committed, but it doesn't belong there either. Keep nothing in the app's `data/` folder: that's the running app's database and uploads.

### Set up the evaluation data folder (once)

Make a folder **outside the repo**, for example `~/Documents/spotter-eval-data`, and point `EVAL_DATA_DIR` at it in your `.env`:

```
EVAL_DATA_DIR=/home/<you>/Documents/spotter-eval-data
```

Share it privately between developers (never a public link). Inside, use this layout:

```
spotter-eval-data/
├── inbox/                        files as they arrive, before sorting (e.g. inbox/2026-12-29-pixel/)
├── sessions/                     one folder per filming session: its videos and its wall photos
│   └── 2026-12-29-gym-a/
│       ├── climber-001-green-1.mp4
│       ├── climber-001-green-2.mp4
│       ├── wall-1.jpg            bare-wall photos taken during the session
│       └── notes.md              per video: problem, climber height, wall angle, how it went
├── walls/                        bare-wall photos taken without any filming (e.g. gym-b-red-straight.jpg)
├── downloads/                    downloaded clips, each beside its <id>.permission.json
└── consent/                      signed consent forms and the pseudonym key (real names: restricted)
```

**Which folder for a photo?** A bare-wall photo taken in a filming session goes in that session's folder, so the videos and the photo of their wall stay together. A wall photo taken on its own goes in `walls/`. Each file lives in one place only: wall-photo labels point to it wherever it is. Photos with people in them aren't used.

**Names:** sessions are `<date>-<place>`; videos are `<climber pseudonym>-<problem>-<attempt number>`; climbers are always pseudonyms (`climber-001`), never names. Only the pseudonym key in `consent/` links a pseudonym to a person.

### Label files

| Labels | Development set (tune against these) | Held-back test set |
|---|---|---|
| Wall photos: one file per photo and hold colour | `evaluation/labels/walls/<session>-<photo name>-<colour>.json` | `evaluation/labels/walls/test/` |
| Videos: one file per video | `evaluation/labels/<session>-<video name>.json` | `evaluation/labels/test/` |

A label's `photo_file` or `video_file` is the file's path inside the evaluation data folder, e.g. `sessions/2026-12-29-gym-a/wall-1.jpg`.

**The test set is chosen by where the label file goes; photos and videos never move.** When you first label a file, put about a third of them in the test folders, choosing whole walls and whole climbers so nothing in the test set was seen while tuning, and never move a label back. Tune against the development set; run the test set only to check a finished change, and report its results without tuning to them:

```bash
uv run python -m evaluation.hold_detection --split test
```

## Receiving files

1. **Unzip or copy** what arrives into `inbox/<date>-<source>/`. Check for duplicates (phones and zip downloads often repeat a file).
2. **Check consent.** Every climber in a video needs a signed [consent form](consent_template.md) in `consent/`, including you if you're the climber. A downloaded clip needs its `.permission.json`. Without consent, a video can be stored but not labelled.
3. **Sort** each file from the inbox into `sessions/` or `walls/` (see [which folder](#set-up-the-evaluation-data-folder-once)), renaming as above, and write the session's `notes.md` from what the contributor told you.
4. **Remove location and device data:**

   ```bash
   uv run python -m scripts.strip_metadata "$EVAL_DATA_DIR/sessions/2026-12-29-gym-a"
   ```

   Photos are turned upright and saved without EXIF, XMP or ICC data (this also drops the short clip hidden in phone "motion photos", such as Pixel `.MP.jpg` files). Videos keep their picture exactly, with no re-encoding, but lose metadata, audio and data tracks. Other files, such as `notes.md`, are left alone.
5. **Delete the inbox copy** and any zip files once everything is sorted and stripped: they're the originals, with GPS data.

**Downloaded clips** (e.g. from YouTube): save them straight into the data folder with `uv run python -m scripts.download_video --confirm-permission -o "$EVAL_DATA_DIR/downloads" <url>` (the script's default, `data/downloads/`, is inside the repo).

## How many we need

The evaluation set measures accuracy; nothing is trained on it, so tens of examples are enough, not thousands. Variety (climbers, walls, light) matters more than volume, because contacts in one video aren't independent of each other.

| Purpose | Stage | Target | Mix |
|---|---|---|---|
| Wall photos, hold detection | 2–3 (now) | **20–30 photos** | ~10 gym (several colours each), ~10 home walls (5 walls, straight on and at an angle), ~5 outdoor |
| Attempt videos, contacts and moves | 4 | **20–30 videos** | At least 8 climbers and 5 walls; slab, vertical and overhang |
| Attempt videos, movement faults | 5 | **40–60 videos** in all (including stage 4's) | At least 10–15 clear examples of each of the 5 faults, plus clean attempts to catch false alarms |

**Enough to start stage 4:** 10–15 photos and about 10 videos from at least 4 climbers.

Why these numbers: 20–30 photos hold several hundred labelled holds; about 250 labelled contacts (20 videos × 10–20 contacts) measure an 80% detection rate to within ±5%; 10–15 examples of a fault measure its detection rate only to about ±20%, enough for the prototype gate (where experienced climbers also judge the tips) but not a final verdict. Labelling takes roughly 30–60 minutes per minute of video.

## Rules

Contributors who supply photos and videos get [the photos and videos we need](../docs/contributing_photos_and_videos.md), a plain-language guide to what's useful, how to film it and how to send it.

- **Consent first.** Only label videos whose climbers have all signed the [consent template](consent_template.md). The schema rejects label files without recorded consent.
- **Downloaded videos:** for now, the person downloading confirms the video's copyright owner agreed to this use (decision of 13 Dec 2026, register R-06). Record it in the label as `"basis": "copyright_owner"` with the video's `source_url`.
- **Pseudonyms only**, in file names and label files.
- **Relative paths.** `photo_file` and `video_file` are relative to `EVAL_DATA_DIR`; the schema rejects absolute paths.
- Label files whose names start with `_` (like `_example.json`) are examples, not real labels.

## Label format

See [`_example.json`](labels/_example.json). In short: holds in normalised wall-photo coordinates (0–1), contacts and moves as time spans per limb, and faults from the five MVP types. Validate a file with:

```bash
uv run python -c "from pathlib import Path; from evaluation.schema import load_label; print(load_label(Path('evaluation/labels/_example.json')).video_file)"
```

## Labelling wall photos with the app

You can tag a wall photo's holds in the app's hold editor and export them as a label, instead of writing the JSON by hand:

1. Run the app and upload the photo from the evaluation data folder as a wall (same photo, upright: `strip_metadata` has already turned it). Mark its sections if the label should have them.
2. Create a problem. Give it the colour the label is for, or leave its colour empty for a find-every-hold label (`"colour": "any"`), which must then list **every** hold on the photo. A colour label lists every hold of that colour in the photo, not only one problem's. If the problem has no colour but its holds are all one colour, export it with `--colour <colour>`.
3. **Tag every hold by hand.** Don't run "Find all holds" or colour detection and correct the result: a label made from the detector's own output favours the detector. The export says how many holds came from detection.
4. Export it:

   ```bash
   uv run python -m scripts.export_wall_labels --list
   uv run python -m scripts.export_wall_labels --problem 7 --photo-file sessions/2026-12-29-gallery/wall-02.jpg
   ```

   This writes `evaluation/labels/walls/2026-12-29-gallery-wall-02-any.json`; add `--split test` for the held-back test set. It refuses to overwrite a label (use `--force`) and checks the photo has the same shape as the one in the app.

The problem is exported, not the wall: holds you take out of a problem stay on the wall but aren't exported. A problem's start and top holds keep those roles; the rest are `intermediate`. When you've finished, delete the wall from the app, so the copy of the photo in `data/` goes too.

Contacts and moves in videos can't be tagged in the app yet (a labelling screen is planned for stage 4); write those in the video label by hand.

## Hold detection (stages 2–3)

Wall-photo labels live in `evaluation/labels/walls/`, one JSON file per photo and hold colour ([`_example.json`](labels/walls/_example.json), schema `WallPhotoLabel`). Each lists the centre of **every** hold of that colour visible in the photo, in 0–1 photo coordinates.

The evaluation uses the depth model as the app does when it has been downloaded (`scripts/download_models`, [ADR 011](../sys_eng/decisions/011-monocular-depth-for-holds-and-wall-distance.md)); add `--no-depth` to compare with colour only. Depth settings are in `app/vision/depth_finding.yaml` and its colour rules in `app/vision/hold_colours_lab.yaml`.

For home walls (stage 3), set `"colour": "any"` to test finding every hold, and list every hold. A label can also give `sections`: four corners each, in any order, as marked in the app. Detection is then limited to them, as in the app ([`_example_home.json`](labels/walls/_example_home.json), [ADR 009](../sys_eng/decisions/009-wall-sections-perspective-and-finding-all-holds.md)). The photo itself is in the evaluation data folder, in `walls/` or a session folder ([where everything goes](#where-everything-goes)), and shouldn't show people.

```bash
uv run python -m evaluation.hold_detection
```

This prints a table per photo: holds labelled, found, matched, missed, false positives, and **corrections** (missed + false positives: the taps a user would need in the hold editor), plus overall recall. Record the results in the stage archive whenever detection or `app/vision/hold_colours.yaml` changes.

The video evaluation script (`evaluate.py`) arrives in stage 4, with the same `--split` option.
