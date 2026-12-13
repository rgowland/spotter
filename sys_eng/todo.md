# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 4 — Pose and movement (v0.4) · branch `feature/stage-4-pose`

See the [implementation plan](implementation_plan.md#stage-4--pose-and-movement-v04).

### Kickoff
- [x] Close stage 3: archive v0.3
- [ ] Resolve stage 4 issues (I-13 body-relative units, I-18 research figures; prepare I-06 hips from 2D video, due stage 5) and review its risks (R-01 pose, R-02 scale, R-12 evaluation data)
- [ ] Agree the contact and move detection target for the exit criterion
- [ ] Confirm the pose model (MediaPipe, ADR 005) on real test videos; `scripts/download_models.py`
- [ ] Acceptance tests for REQ-VID-002 (tagged `@pytest.mark.req`)
- [ ] Baseline `pipeline.md` (analysis steps), stage 4 parts of `interfaces.md` (`PoseEstimator`), `database.md` (ANALYSIS, keypoint storage), `api.md`

### Build
- [ ] `PoseEstimator` interface with the MediaPipe implementation
- [ ] Keypoint smoothing and pose sanity checks (body model)
- [ ] Climber-in-frame check confirmed by pose (replaces the motion stand-in, ADR 010)
- [ ] Contact timeline (limb on hold, using the stage 3 registration)
- [ ] Move segmentation
- [ ] Metrics in real and body-relative units (section plane where available, ADR 009); default proportions from height (F1.10)
- [ ] Analysis as a background job after a ready attempt that passed its quality check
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
- [x] *(Jess Hawthorne)* Exploration: prototype standalone YouTube video download & Stage 3 quality-check workflow (`scripts/download_video.py`, `tests/unit/scripts/test_download_video.py`, `notebooks/video_quick_check.ipynb`, `notebooks/README.md`) using Homebrew `yt-dlp` and `ffmpeg` without modifying `pyproject.toml`/`uv.lock` or `app/`; verified on `https://www.youtube.com/shorts/da332Qv5HSM` — ready for review on whether to keep `download_video.py` in `scripts/`
