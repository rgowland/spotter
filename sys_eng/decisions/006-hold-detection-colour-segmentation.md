# 006 — Colour segmentation for hold detection, with manual correction

## Status
Accepted (29 Nov 2026)

## Context
REQ-WALL-001 asks the app to detect the holds of a chosen colour from a wall photo; REQ-WALL-002 requires the user to be able to correct them, and the PRD says correction is always offered before analysis. Gym problems are colour-coded, but lighting, chalk, shadows and similar colours make detection imperfect (R-03). There's no labelled training data for a learned hold detector yet.

## Decision
Detect holds with **classical colour segmentation in OpenCV**: convert to HSV, threshold around the chosen colour, clean up with morphological operations, and find contours, giving each candidate hold an outline, centre and confidence. It sits behind a **`HoldDetector` Protocol** (`app/vision/holds.py`).

- The **manual correction step is always shown** before analysis; detection only has to be good enough to save the user time.
- Colour thresholds come from configuration, not code, and are tuned against labelled wall photos in the evaluation set.
- The share of holds the user corrects is recorded as a success metric, which tells us when detection needs improving.

Alternatives considered:
- *A trained hold detector (e.g. a segmentation or object-detection model):* likely more robust, but needs labelled data we don't have. Revisit once corrections and labels have built up.
- *Segment Anything (SAM) tap-to-outline:* complements rather than replaces detection; planned as an optional aid in the hold editor ([ADR 003](003-llm-and-learned-model-use.md)).
- *Manual tagging only:* always works (and is the outdoor path, REQ-WALL-005), but slow on a busy gym wall. Kept as the fallback.

## Consequences
- **Easier:** no training data needed; fast; easy to test with synthetic images.
- **Harder:** struggles with similar colours, multicoloured holds, strong shadows and chalked holds; tuning per gym may be needed.
- **Later:** user corrections become labelled data for a learned detector, which can replace this behind the same interface.
