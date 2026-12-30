# 011 — Monocular depth for finding holds and the climber's distance from the wall

## Status
Accepted (30 Dec 2026)

## Context
On the first real labelled photos, colour detection (ADR 006) found 1 of 18 white holds on a white wall, 0 of 13 orange holds on a roof and 0 of 10 pink holds in a small composite photo: fixed HSV thresholds fail under gym lighting (R-03). Holds stick out from the wall, and how far they stick out doesn't depend on their colour.

Separately, "hips away from the wall" (I-06) is the riskiest fault signal, because one phone camera can't measure depth (I-13).

A spike (`notebooks/depth_spike.py`, findings in `notebooks/README.md`) ran a monocular depth model on four labelled photos and one attempt video:
- **Holds.** "Relief" (depth minus a smoothed copy, so a point scores high when it's nearer than the wall around it) found 83–86% of the white and yellow holds on a flat panel. Chance was 14–18%.
  - Classifying each raised blob by colour-name rules in Lab colour space (instead of the HSV thresholds) gave 83% recall at 88% precision for white and 86% at 100% for yellow.
  - The roof and the tiny composite stayed weak (23–30%).
  - These rules were tuned on the photos they were scored on.
- **Wall distance.** Comparing the climber's depth with a ring of wall around them followed the body's distance from the wall through the attempt:
  - about 0× the noise with hands on the start holds;
  - 8–16× when the feet cut loose;
  - 13–21× standing on the mat.

## Decision
Use **Depth Anything V2 Small**, run with **ONNX Runtime** on the local machine, behind a **`DepthEstimator` Protocol** (`app/vision/depth.py`).

- **Model:** `onnx-community/depth-anything-v2-small`, fp32 `onnx/model.onnx` (99 MB, Apache-2.0), at a pinned revision. `scripts/download_models.py` fetches it into `data/weights/` and checks its SHA-256; it's never committed. Only the Small size is used: Base and Large are licensed for non-commercial use only.
- **Runtime:** ONNX Runtime on the CPU (about a second per photo). PyTorch stays out of the app; it's only in the optional `depth` dependency group, for experiments.
- **Optional:** if the weights aren't there, everything works as before (colour and difference detection only), and the app logs how to fetch them.
- **Holds (F2.2, F2.15):**
  - Candidates are the existing detector's holds **plus** depth blobs: raised, hold-shaped regions of the relief map, inside the wall sections if there are any. Where both find the same hold, it's kept once.
  - With a colour, a depth blob is kept only if its median colour passes that colour's **Lab rule** (`app/vision/hold_colours_lab.yaml`: lightness, chroma and hue ranges). Like the HSV table, the rules are configuration, tuned against the evaluation set.
  - The user's correction step (ADR 006) is unchanged.
- **Wall distance (stage 4, for the stage 5 fault):** the same estimator gives each analysed frame's depth. Stage 4 measures the hips' depth against the wall just around the climber, in units of the depth noise there. The fault thresholds are set in stage 5 against labels, as deterministic code.
- **Privacy:** frames and photos never leave the machine. This adds a row to ADR 003's approved uses: *depth estimation, F2.2 / F2.15 / F4, monocular depth model, wall photos and attempt frames, local only.* Under ADR 003's rule, the model only measures. Decisions such as which candidates to show and which faults to report stay in tested code.

Alternatives considered:
- *PyTorch in the app:* simplest, as it's what the spike used, but adds gigabytes to every install and a GPU expectation. Rejected for the app; kept for experiments.
- *Depth Anything V2 Base or Large:* sharper, but non-commercial licences. Rejected.
- *Depth Anything 3 Small/Base (Apache-2.0):* newer, but there's no ONNX export or `transformers` support yet. Revisit.
- *Depth Pro, UniDepth V2:* licences not suitable for a product. Rejected.
- *Tapping a hold to set the colour reference (REQ-WALL-010):* in the spike, one hold's colour was too narrow a reference (78% and 43% recall for white and yellow, against 83% and 86% with the rules). Still planned as a way to correct the colour; not the default.
- *Depth only, replacing colour detection:* colour still finds holds depth misses (flat holds, small screw-ons), and depth doesn't know colour. Rejected; they're combined.

## Consequences
- **Easier:** holds whose colour is close to the wall's, white on white for example, are found; the detector no longer depends only on the HSV thresholds; the climber's distance from the wall becomes measurable.
- **Harder:**
  - a 99 MB download and a second model to pin (with the pose model, ADR 005);
  - about a second more per hold detection;
  - two sets of colour configuration (HSV and Lab).
- **Risks:**
  - the Lab rules and depth settings are tuned on only four photos, all in the development set. Label more photos, including held-back test labels and an every-hold ("any") label, before trusting the numbers;
  - depth relief is weak on multi-angle features such as roofs, where folds outweigh small holds; relief per wall section may help;
  - wall distance has been seen on one video only.
