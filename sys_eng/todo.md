# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 0 — Foundations (v0.0) · branch `feature/stage-0-foundations`

### Kickoff
- [x] Resolve stage 0 issues: I-01 requirement IDs migrated to `REQ-<AREA>-<NNN>`; I-02 REQ-VID-008/009 added; I-03 up to 5 tips; I-16 P1 scope; I-17 evaluation videos in `EVAL_DATA_DIR`
- [x] ADR 004 frontend (Jinja2 + HTMX), ADR 005 pose model (MediaPipe), ADR 006 hold detection (colour segmentation)
- [x] Baseline [structure.md](diagrams/structure.md) (vision/ and storage/ packages accepted)
- [x] Draft `interfaces.md`, `database.md`, `pipeline.md`, `api.md` in `diagrams/`

### Build
- [x] Ruff, mypy and pytest configuration in `pyproject.toml`
- [x] `.pre-commit-config.yaml` (Ruff, mypy)
- [x] Playwright Chromium installed
- [x] `scripts/log_check.sh`
- [x] App skeleton: settings (PORT required, from `.env`), logging, SQLite, `create_app()`, `python -m app`
- [x] Health endpoint, home page, base template, vendored HTMX 2.0.4, prototype security banner and startup warning
- [x] Smoke, unit, integration and e2e tests (stage 0 Try it scenarios)
- [x] Evaluation: label schema, example label, consent template, README

### Evaluate, document, close
- [x] Quality gate passes (ruff, mypy, pytest ≥ 90% coverage); e2e passes
- [x] User manual: getting started and stage 0 Try it scenarios
- [x] README: running the app, pre-commit
- [ ] Review the stage 0 pull request on GitHub, then merge to `main`
- [ ] Demo the Try it scenarios on a fresh checkout
- [ ] Collect the first consented evaluation videos and label them (continues through stages 1–4; R-12)
- [x] Assign owners in the [risks and issues register](risks_and_issues.md) (all RIG)
- [ ] Close: archive stage 0 to `archive/v0.0.md`

## Backlog

- Stage 1 — Accounts and body profile (see [implementation plan](implementation_plan.md#stage-1--accounts-and-body-profile-v01))
