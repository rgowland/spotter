# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 2 — Walls and problems (v0.2) · branch `feature/stage-2-walls`

### Kickoff
- [x] Resolve stage 2 issues (I-13 scale accuracy: partly resolved, rest due stage 4) and review its risks (R-02 scale, R-03 hold detection, R-04 outdoor, R-07 location metadata)
- [x] Kickoff decisions: one photo per wall, holds on the wall, problems pick holds; strip all metadata; SVG + small JS editor; centre + outline in 0–1 coordinates ([ADR 008](decisions/008-walls-holds-problems-and-photo-handling.md))
- [x] Acceptance tests for REQ-WALL-001, REQ-WALL-002, REQ-WALL-005, REQ-WALL-006 (manual path) and F8.8 (tagged `@pytest.mark.req`)
- [x] Baseline stage 2 parts of `interfaces.md` (`WallRepository`, `HoldDetector`), `database.md` (WALL, HOLD, PROBLEM, PROBLEM_HOLD), `api.md` (stage 2 routes); `structure.md` amended (metadata stripping in `vision/photos.py`)

### Build
- [x] Photo upload with all metadata stripped (F8.8)
- [x] Colour-based hold detection behind `HoldDetector` (ADR 006), thresholds in `vision/hold_colours.yaml`
- [x] Hold editor: tap to add/remove, mark start and top; works without detection for outdoor or unmarked walls
- [x] Scale tool (draw a line, enter its length) and wall-angle entry
- [x] Wrong-user tests for walls, photos and problems

### Evaluate, document, close
- [ ] Hold detection evaluated against labelled wall photos (share of holds found, corrections needed): script ready (`evaluation/hold_detection.py`), synthetic wall 5/5 found with 0 corrections; **real labelled photos still needed**
- [x] Quality gate (ruff, mypy, pytest ≥ 90%), contract and e2e tiers pass
- [x] User manual: stage 2 features and Try it scenarios
- [x] README, Developer's Guide, tech stack, structure, diagrams, `.env.example`, evaluation README updated
- [ ] Review and merge the stage 2 pull request
- [ ] Demo the Try it scenarios on a fresh checkout
- [x] Update the risks and issues register (R-02, R-03, R-04, R-07, I-13)
- [ ] Close: archive stage 2 to `archive/v0.2.md`

## Backlog

- Collect and label consented evaluation videos (indoor, home wall, outdoor); needed by stages 4–5 (R-12) _(deferred from v0.0)_
- Collect a small set of labelled wall photos for the stage 2 hold-detection evaluation (gym, home wall, outdoor)
- Stage 3 — Video intake (see [implementation plan](implementation_plan.md#stage-3--video-intake-v03))
