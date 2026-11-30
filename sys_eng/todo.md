# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 2 — Walls and problems (v0.2) · branch `feature/stage-2-walls`

### Kickoff
- [ ] Resolve stage 2 issues (I-13 scale accuracy) and review its risks (R-02 scale, R-03 hold detection, R-04 outdoor, R-07 location metadata)
- [ ] Kickoff decisions recorded (ADRs where needed)
- [ ] Acceptance tests for REQ-WALL-001, REQ-WALL-002, REQ-WALL-005, REQ-WALL-006 (manual path) and F8.8 (tagged `@pytest.mark.req`)
- [ ] Baseline stage 2 parts of `interfaces.md` (`HoldDetector`), `database.md` (wall, photo, problem, hold tables), `api.md` (stage 2 routes)

### Build
- [ ] Photo upload with location metadata stripped (F8.8)
- [ ] Colour-based hold detection behind `HoldDetector` (ADR 006)
- [ ] Hold editor: tap to add/remove, mark start and top; works without detection for outdoor or unmarked walls
- [ ] Scale tool (draw a line, enter its length) and wall-angle entry
- [ ] Wrong-user tests for walls, photos and problems

### Evaluate, document, close
- [ ] Hold detection evaluated against labelled wall photos (share of holds found, corrections needed)
- [ ] Quality gate (ruff, mypy, pytest ≥ 90%), contract and e2e tiers pass
- [ ] User manual: stage 2 features and Try it scenarios
- [ ] README, Developer's Guide, structure, diagrams updated
- [ ] Review and merge the stage 2 pull request
- [ ] Demo the Try it scenarios on a fresh checkout
- [ ] Update the risks and issues register (R-02, R-03, R-07, I-13)
- [ ] Close: archive stage 2 to `archive/v0.2.md`

## Backlog

- Collect and label consented evaluation videos (indoor, home wall, outdoor); needed by stages 4–5 (R-12) _(deferred from v0.0)_
- Collect a small set of labelled wall photos for the stage 2 hold-detection evaluation (gym, home wall, outdoor)
- Stage 3 — Video intake (see [implementation plan](implementation_plan.md#stage-3--video-intake-v03))
