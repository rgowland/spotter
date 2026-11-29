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

- **Consent first.** Only label videos whose climber has signed the [consent template](consent_template.md). The schema rejects label files without recorded consent.
- **Pseudonyms only.** Label files identify climbers by pseudonym (e.g. `climber-001`), never by name.
- **Relative paths.** `video_file` is relative to `EVAL_DATA_DIR`; the schema rejects absolute paths.
- Files whose names start with `_` (like `_example.json`) are examples, not real labels.

## Label format

See [`_example.json`](labels/_example.json). In short: holds in normalised wall-photo coordinates (0–1), contacts and moves as time spans per limb, and faults from the five MVP types. Validate a file with:

```bash
uv run python -c "from pathlib import Path; from evaluation.schema import load_label; print(load_label(Path('evaluation/labels/_example.json')).video_file)"
```

The evaluation script (`evaluate.py`) arrives in stage 4.
