# To Do

Current stage and backlog ([Developer's Guide §9](developers_guide.md#9-stages-sessions-and-tasks)). Put your name on a task when you take it.

## Stage 1 — Accounts and body profile (v0.1) · branch `feature/stage-1-accounts`

### Kickoff
- [x] Resolve stage 1 issues and review its risks (R-09 privacy; no issues due in stage 1)
- [x] Decisions: email + password, server-side sessions, metric or imperial, checklists + structured injuries; [ADR 007](decisions/007-authentication-argon2-server-side-sessions.md)
- [x] Acceptance tests for REQ-ACC-001–004, REQ-BODY-001 (tagged `@pytest.mark.req`)
- [x] Baseline `interfaces.md` (AccountRepository, MediaStore), `database.md` (User, Profile, BodyProfile, LoginSession), `api.md` (stage 1 routes)

### Build
- [x] Tables: User, Profile, BodyProfile, LoginSession; SQLite foreign keys on
- [x] `AccountRepository` (owner-scoped) and `MediaStore` (filesystem, `open_for_analysis` window), with contract tests
- [x] `AccountService`: sign-up, Argon2 login, server-side sessions with expiry, profile, injuries, body measurements, units, deletion cascade (records + media)
- [x] Pages: sign up, log in, log out, My account (climbing, injuries, measurements, units, delete)
- [x] `scripts/manage.py`: create user, reset password (logs out everywhere)
- [x] Wrong-user tests; deletion leaves nothing behind

### Evaluate, document, close
- [x] Quality gate (ruff, mypy, pytest ≥ 90%), contract and e2e tiers pass
- [x] User manual: stage 1 features and Try it scenarios
- [x] README, Developer's Guide, tech stack, structure, `.env.example` updated
- [ ] Review and merge the stage 1 pull request
- [ ] Demo the Try it scenarios on a fresh checkout
- [ ] Close: archive stage 1 to `archive/v0.1.md`

## Backlog

- Collect and label consented evaluation videos (indoor, home wall, outdoor); needed by stages 4–5 (R-12) _(deferred from v0.0)_
- Stage 2 — Walls and problems (see [implementation plan](implementation_plan.md#stage-2--walls-and-problems-v02))
