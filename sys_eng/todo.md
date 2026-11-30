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
- [ ] Wall-section tool: tap four corners per flat section; perspective correction per section
- [ ] Hold detection only inside sections
- [ ] Colour-blind "find all holds" detector for home walls behind `HoldDetector`
- [ ] Editor and scale tool working with sections

### Build: video
- [ ] Upload with ffmpeg conversion to H.264 MP4 at a fixed frame rate
- [ ] Quality checks (climber in frame, lighting, camera movement) with reasons
- [ ] Register the problem's holds into the video frames
- [ ] Filming guidance page; delete a video and everything derived from it
- [ ] Analysis as a background job with a status display

### Evaluate, document, close
- [ ] Hold detection on labelled home-wall photos with sections, compared with stage 2 _(carried from v0.2: real labelled photos still needed)_
- [ ] Registration checked on the test videos
- [ ] Quality gate (ruff, mypy, pytest ≥ 90%), contract and e2e tiers pass
- [ ] User manual: stage 3 features and Try it scenarios
- [ ] README, Developer's Guide, tech stack, structure, diagrams, `.env.example` updated
- [ ] Review and merge the stage 3 pull request
- [ ] Demo the Try it scenarios on a fresh checkout
- [ ] Update the risks and issues register
- [ ] Close: archive stage 3 to `archive/v0.3.md`

## Backlog

- Collect and label consented evaluation videos (indoor, home wall, outdoor); needed by stages 4–5 (R-12) _(deferred from v0.0)_
- Collect a small set of labelled wall photos (gym, home wall, outdoor; no people in shot) under `EVAL_DATA_DIR`; first candidate: the straight-on home-wall photo from 30 Nov 2026
