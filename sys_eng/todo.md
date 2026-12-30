# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 4 — Pose and movement (v0.4) · branch `feature/stage-4-pose`

See the [implementation plan](implementation_plan.md#stage-4--pose-and-movement-v04).

### Kickoff
- [x] Close stage 3: archive v0.3
- [ ] Resolve stage 4 issues (I-13 body-relative units, I-18 research figures; prepare I-06 hips from 2D video, due stage 5) and review its risks (R-01 pose, R-02 scale, R-12 evaluation data)
- [x] Agree the contact and move detection target for the exit criterion: **≥ 80% of labelled contacts detected within 0.3 s, and ≥ 80% of moves naming the right limb** (agreed 30 Dec 2026)
- [ ] Confirm the pose model (MediaPipe, ADR 005) on real test videos; add it to `scripts/download_models.py` (which already fetches the depth model, ADR 011)
- [ ] Acceptance tests for REQ-VID-002 (tagged `@pytest.mark.req`)
- [ ] Baseline `pipeline.md` (analysis steps), stage 4 parts of `interfaces.md` (`PoseEstimator`), `database.md` (ANALYSIS, keypoint storage), `api.md`

### Build
- [ ] `PoseEstimator` interface with the MediaPipe implementation
- [ ] Keypoint smoothing and pose sanity checks (body model)
- [ ] Climber-in-frame check confirmed by pose (replaces the motion stand-in, ADR 010)
- [ ] Contact timeline (limb on hold, using the stage 3 registration)
- [ ] Move segmentation
- [ ] Metrics in real and body-relative units (section plane where available, ADR 009); default proportions from height (F1.10)
- [ ] Hips' distance from the wall per analysed frame: hip depth against the wall just around the climber, in units of the depth noise there ([ADR 011](decisions/011-monocular-depth-for-holds-and-wall-distance.md)); stored with the keypoints for the stage 5 fault (I-06)
- [ ] Analysis as a background job after a ready attempt that passed its quality check
- [ ] **Labelling screen for evaluation videos** _(added 30 Dec 2026)_: step through an attempt frame by frame over the problem's holds (as mapped by registration) and mark, per limb, when it lands on and leaves a hold; mark moves and faults on the timeline; export a `VideoLabel` (`evaluation/schema.py`) to `evaluation/labels/` or `labels/test/`, with consent and climber height entered once per video. Hold IDs come from the problem, as in `scripts/export_wall_labels.py`. Developer-only (behind a setting, off by default); needs the evaluation data folder, not uploads. Decide in kickoff whether it's in the app or a separate local tool (ADR), and whether pose suggestions are shown (faster, but biases labels the same way as correcting detector output)
- [ ] Skeleton overlay and move timeline view

### Evaluate, document, close
- [ ] Evaluation harness (`evaluation/evaluate.py`): contacts and moves against labels
- [ ] Hold detection on labelled home-wall photos with sections _(carried from v0.2 and v0.3: real labelled photos still needed)_
- [ ] Quality gate (ruff, mypy, pytest ≥ 90%), contract and e2e tiers pass
- [ ] User manual: stage 4 features and Try it scenarios
- [ ] README, Developer's Guide, tech stack, structure, diagrams, `.env.example` updated
- [ ] Review and merge the stage 4 pull request
- [ ] Demo the Try it scenarios on a fresh checkout
- [ ] Update the risks and issues register
- [ ] Close: archive stage 4 to `archive/v0.4.md`

## Backlog

- Collect and label consented evaluation videos (indoor, home wall, outdoor); needed by stages 4–5 (R-12) _(deferred from v0.0)_. Targets: 20–30 videos from ≥ 8 climbers for stage 4 (≥ 10 videos from ≥ 4 climbers to start); 40–60 in all, with 10–15 examples of each fault, for stage 5 ([evaluation README](../evaluation/README.md#how-many-we-need))
- Collect 20–30 labelled wall photos (≈10 gym, ≈10 home, ≈5 outdoor; no people in shot) under `EVAL_DATA_DIR`; first candidate: the straight-on home-wall photo from 30 Nov 2026
- Hold back about a third of photos and videos (whole walls and climbers) in the `test/` label folders when they're first labelled
- Label the 29 Dec gallery wall photos with the app and `scripts/export_wall_labels.py` ([how](../evaluation/README.md#labelling-wall-photos-with-the-app)), tagging holds by hand
- [x] Spike: depth estimation _(30 Dec 2026)_; built into hold detection by [ADR 011](decisions/011-monocular-depth-for-holds-and-wall-distance.md) (recall on the four labels 18% → 62%); the hips' wall distance is a stage 4 task
- Depth hold detection: label held-back test photos and an every-hold (`any`) label before trusting the numbers; check the Lab rules for the colours not yet labelled (red, green, blue, purple, black); try relief per wall section on roofs ([ADR 011](decisions/011-monocular-depth-for-holds-and-wall-distance.md) risks)
- **Feature: automatically remove third parties from photos and videos** _(added 29 Dec 2026)_. Find every person in a frame (the stage 4 pose model, or a person-segmentation model), keep the climber, and blur or crop out everyone else, tracking them through a video; the user checks the result before it's kept. Uses: evaluation files (done by hand for the 29 Dec session, with crops and a tracked blur box) and, later, user uploads, where bystanders haven't consented (privacy NFR, F8). Open points: how to tell the climber from others (most motion, the person on the problem's holds, or a tap to choose); whether to blur or crop; what to do when a third party passes in front of the climber. Needs the pose model first (stage 4); place it in the plan with a requirement ID and ADR when it's scheduled
- **Feature: build the wall photo from the video** _(added 29 Dec 2026)_. Take stills from different moments of an attempt and combine them, masking out the climber in each, into one clean picture of the wall to use as the problem's wall photo, so no separate photo is needed. A hand-made example exists for the 19 Oct evaluation video, which had no wall photo (`sessions/2026-10-19-harrowall/wall-01.png`: 414 × 487 px, part of the frame, with faint compositing streaks), so the automated version can be compared against it. Builds on stage 3's background frame (the median of ~30 samples, `vision/quality.py`), which already removes a climber who moves around; masks from the pose or segmentation model would also clear places the climber stays for long (start holds, rests) and third parties. Open points: holds hidden in every still (fill from the wall photo or mark as unknown); hand-held videos (register the stills first); the resolution of video frames compared with photos, which may limit hold detection. Same dependencies and planning steps as above
- [x] *(Jess Hawthorne)* Exploration: prototype standalone YouTube video download & Stage 3 quality-check workflow (`scripts/download_video.py`, `tests/unit/scripts/test_download_video.py`, `notebooks/video_quick_check.ipynb`, `notebooks/README.md`) using Homebrew `yt-dlp` and `ffmpeg` without modifying `pyproject.toml`/`uv.lock` or `app/`; verified on `https://www.youtube.com/shorts/da332Qv5HSM` — ready for review on whether to keep `download_video.py` in `scripts/`
