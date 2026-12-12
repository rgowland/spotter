# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 3 — Video intake (v0.3) · branch `feature/stage-3-video`

See the [implementation plan](implementation_plan.md#stage-3--video-intake-v03). Two parts, in order: wall sections and detection, then video intake.

### Kickoff
- [x] Close stage 2: archive v0.2; plan changes from real home-wall photos (REQ-WALL-007–010 in the PRD, functions F2.14–F2.17, I-19, R-03)
- [x] Resolve stage 3 issues and review its risks: I-19 resolved by the PRD change; I-02 already resolved (REQ-VID-008/009); R-04 hand-held video caught by the camera-moved check; R-07 video location stripped too; R-09 no audio kept, background frame has no climber; R-12 still open
- [x] [ADR 009](decisions/009-wall-sections-perspective-and-finding-all-holds.md): sections (four corners, optional size), holds stay in photo coordinates, detection only inside sections, finding every hold by difference from the wall
- [x] [ADR 010](decisions/010-video-intake-quality-checks-and-registration.md): system ffmpeg, keep only the converted copy (no audio or metadata); `BackgroundTasks` with status in the DB; quality checks with a motion-based climber check; SIFT registration per section with a manual-corners fallback; Range requests through the service
- [x] Acceptance tests for REQ-WALL-007, REQ-WALL-008, REQ-VID-001, REQ-VID-008, REQ-VID-009 (tagged `@pytest.mark.req`; synthetic home wall and ffmpeg-rendered test videos)
- [x] Baseline stage 3 parts of `interfaces.md` (`AttemptRepository`, `WallRepository` sections, `HoldDetector` colour optional), `database.md` (WALL_SECTION, ATTEMPT), `pipeline.md` (intake steps), `api.md` (stage 3 routes); `structure.md` amended

### Build: walls
- [x] Wall-section tool: tap four corners per flat section; perspective correction per section; straightened view
- [x] Hold detection only inside sections (2% edge margin)
- [x] Colour-blind "find all holds" detector for home walls behind `HoldDetector` (`PhotoHoldDetector`, settings in `vision/hold_finding.yaml`)
- [x] Editor and scale tool working with sections (tap-mode switch on the wall page)

### Build: video
- [x] Upload (streamed) with ffmpeg conversion to H.264 MP4 at a fixed frame rate, no audio or metadata; original deleted
- [x] Quality checks (dark, bright, camera moved, no climber, out of frame, short, low resolution) with reasons
- [x] Register the problem's holds into the video (SIFT per section, manual corners fallback); holds drawn over the video
- [x] Filming guidance page; delete a video and everything derived from it (also with its problem or wall)
- [x] Intake as a background task with a status display polled by HTMX; interrupted jobs marked failed at startup

### Evaluate, document, close
- [ ] Hold detection on labelled home-wall photos with sections, compared with stage 2: evaluation supports `colour: any` and sections; synthetic home wall 16/16 found with 0 false; real home-wall photo about 65 found by eye. **Real labelled photos still needed** _(carried from v0.2)_
- [x] Registration checked on the synthetic test videos (hold positions within 0.05% of the truth); real consented videos still needed (R-12)
- [x] Quality gate (ruff, mypy, pytest ≥ 90%), contract and e2e tiers pass (317 tests, 97% coverage; 73 contract + e2e; 78 req-tagged)
- [x] User manual: wall sections, any-colour problems, attempt videos, filming, and six stage 3 Try it scenarios
- [x] README, Developer's Guide, tech stack, structure, diagrams, `.env.example`, evaluation README updated
- [ ] Review and merge the stage 3 pull request
- [ ] Demo the Try it scenarios on a fresh checkout
- [x] Update the risks and issues register (R-02, R-03, R-04, R-07, R-09)
- [ ] Close: archive stage 3 to `archive/v0.3.md`

## Backlog

- Collect and label consented evaluation videos (indoor, home wall, outdoor); needed by stages 4–5 (R-12) _(deferred from v0.0)_
- Collect a small set of labelled wall photos (gym, home wall, outdoor; no people in shot) under `EVAL_DATA_DIR`; first candidate: the straight-on home-wall photo from 30 Nov 2026
- [x] *(Jess Hawthorne)* Exploration: prototype standalone YouTube video download & Stage 3 quality-check workflow (`scripts/download_video.py`, `tests/unit/scripts/test_download_video.py`, `notebooks/video_quick_check.ipynb`, `notebooks/README.md`) using Homebrew `yt-dlp` and `ffmpeg` without modifying `pyproject.toml`/`uv.lock` or `app/`; verified on `https://www.youtube.com/shorts/da332Qv5HSM` — ready for review on whether to keep `download_video.py` in `scripts/`
