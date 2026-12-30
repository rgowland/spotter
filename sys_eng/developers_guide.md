# Developer's Guide

How we build Spotter together: the process, the standards, and what "done" means. Read this before your first change. For installing the project, see the [README](../README.md#developer-setup).

Items marked *(to agree)* are proposals the team hasn't settled yet. Raise them before relying on them.

---

## 1. How we work

### 1.1 Design first, then code

Spotter follows a V-model approach. **What "done" looks like is defined before the code is written**, and the code is built and tested from the bottom layer up.

```mermaid
flowchart LR
    R[Requirements<br/>PRD.md] --> FB[Functional breakdown<br/>architecture/]
    FB --> A[Baselines<br/>diagrams/]
    A --> D[ADRs<br/>decisions/]
    D --> P[Implementation plan<br/>stages = versions]
    R --> AT[Acceptance tests<br/>written first, failing]
    P --> I[Build bottom-up<br/>per stage]
    AT --> V{Acceptance tests<br/>pass?}
    I --> V
    V -->|yes| M[User manual +<br/>Try it scenarios]
    M --> Done[Stage done]
```

Rules that follow from this:

- **Acceptance tests come from requirements, not from the code.** Write them before implementing, and don't change them to match what got built. If a test turns out to be wrong, that's a requirements change; raise it.
- **Architecture documents are baselines, not after-the-fact records.** If your implementation needs to differ from an agreed diagram or breakdown, raise it with the team *before* changing the diagram. Divergence is a design decision, not a documentation fix.
- **Significant decisions get an ADR before coding** (section 8).
- **Every stage ends with something a user can try**, described in the [user manual](../docs/user_manual.md) (section 9).

### 1.2 Where things are written down

| Document | Holds | Update when |
|---|---|---|
| [PRD.md](PRD.md) | Requirements with IDs, priorities, non-functional requirements, risks, open questions | Scope changes or a requirement is clarified, **before** building it |
| [architecture/functional_breakdown.md](architecture/functional_breakdown.md) | Functions (`F<n>.<m>`), features (`FT-<n>`), traceability, prototype allocation | A requirement or function is added or changed |
| [risks_and_issues.md](risks_and_issues.md) | Risks (`R-nn`) with mitigations, issues (`I-nn`) with the stage they're needed by | A risk or issue is found, changes or is resolved; reviewed at every stage kickoff and close |
| [architecture/tech_stack.md](architecture/tech_stack.md) | Decided and proposed tools and libraries | A dependency is proposed, decided or removed |
| [diagrams/](diagrams/) | Baselined structure, interfaces, database, pipeline and API diagrams | Planned *before* a structural change (section 7) |
| [decisions/](decisions/) | ADRs | Before coding a significant decision (section 8) |
| [implementation_plan.md](implementation_plan.md) | Stages, their scope, Try it scenarios and gates | A stage's scope changes or the next stages are detailed |
| `todo.md` | Tasks for the current stage, and the backlog | Every task (section 9) |
| `archive/` | Completed stages | A stage closes |
| [../docs/user_manual.md](../docs/user_manual.md) | What users can do, with Try it scenarios | Every user-visible change (section 9) |
| [../README.md](../README.md) | Installation, setup, quick reference | Setup, tooling or commands change |
| This guide | Process and standards | The way we work changes (through a PR) |

---

## 2. Repository layout

```
spotter/
├── README.md                 Installation, setup, quick reference
├── pyproject.toml, uv.lock   Dependencies (managed only with uv)
├── .env.example              Settings template (copy to .env, never commit .env)
├── app/                      Application code
│   ├── routes/               HTTP handling only
│   ├── services/             Business logic and orchestration
│   ├── vision/               Computer vision, movement analysis, body model
│   ├── llm/                  LanguageModel providers and prompts (ADR 003)
│   ├── storage/              Owner-scoped data access, media storage, metadata stripping
│   ├── models/               Database tables
│   ├── schemas/              Pydantic request/response and cross-layer models
│   ├── content/              Exercise library, tip text, muscle-group mapping (YAML)
│   ├── interfaces.py         Protocol classes between layers
│   ├── exceptions.py         Domain exceptions
│   └── templates/, static/   Web interface (Jinja2, HTMX, small JS modules)
├── tests/                    Mirrors app/: unit/ integration/ contracts/ smoke/ e2e/ fixtures/
├── evaluation/               Ground-truth labels and the evaluation script (videos live outside git)
├── scripts/                  Admin and maintenance (manage.py, log_check.sh, download_models.py,
│                             download_video.py, strip_metadata.py, export_wall_labels.py
│                             for evaluation files)
├── notebooks/                Exploration only; code moves into app/ when kept
├── docs/
│   └── user_manual.md        User manual, updated every stage
├── data/, logs/              Local runtime data, ignored by git
└── sys_eng/                  Systems engineering (see 1.2)
    ├── PRD.md
    ├── developers_guide.md   This guide
    ├── implementation_plan.md
    ├── risks_and_issues.md   Risk and issue register
    ├── architecture/         Functional breakdown, tech stack
    ├── diagrams/             Mermaid diagrams: structure (baseline), interfaces, database, pipeline, api (drafts)
    ├── decisions/            ADRs
    ├── todo.md, archive/     Current stage tasks, completed stages
    ├── research/             Papers, research report, reference videos
    └── resources/            Design mockup snapshot and other references
```

The full module-level plan, layer rules and interfaces are in [diagrams/structure.md](diagrams/structure.md).

---

## 3. Git workflow

### Branches

- `main` is always releasable: the quality gate passes on every commit.
- **Every new feature gets its own branch** off the latest `main`. Never commit a feature directly to `main`.

| Kind | Branch name |
|---|---|
| Feature | `feature/<short-name>` (e.g. `feature/hold-detection`) |
| Bug fix | `fix/<short-name>` |
| Docs, tooling, chores | `chore/<short-name>` or `docs/<short-name>` |

Keep branches short-lived and focused on one requirement or task. Rebase on or merge `main` often to avoid big conflicts.

### Commits

- One logical change per commit. Don't mix refactors with behaviour changes.
- Message: a short imperative summary line (≤ 72 characters), a blank line, then *why* if it isn't obvious. Reference requirement IDs where relevant, e.g. `Add colour-based hold detection (REQ-WALL-001)`.
- Commit `pyproject.toml` and `uv.lock` together.

### Pull requests *(to agree: review rules once there is more than one developer)*

The repository is hosted on GitHub at [rgowland/spotter](https://github.com/rgowland/spotter).

- Push your branch and open a pull request into `main` for every branch (from GitHub, or the VS Code GitHub extension).
- At least **one review from another developer** before merging.
- The PR description says what changed, which requirement IDs and stage it belongs to, how it was tested, evaluation results if analysis changed, and any change to a baseline, ADR or the user manual.
- The author merges after approval and a green quality gate. Delete the branch after merging.

### Never commit

- `.env`, API keys or any credential.
- Photos or videos of climbers, calibration photos, databases or logs (`data/`, `logs/` are ignored for this reason).
- Large binaries such as model weights. Download them by script instead.
- Notebooks with output cells showing user data.

---

## 4. Requirements and traceability

- Requirements live in [PRD.md](PRD.md), each with a unique ID in the format `REQ-<AREA>-<NNN>` (e.g. `REQ-WALL-001`). IDs are never reused or renumbered; a deferred requirement keeps its ID with priority `R2`.
- The chain is: **requirement → function (`F2.2`) → feature (`FT-2`) → stage → tests**. The [functional breakdown](architecture/functional_breakdown.md) holds the first three; the [implementation plan](implementation_plan.md) assigns them to stages.
- Tag each test that directly verifies a requirement:

  ```python
  @pytest.mark.req("REQ-WALL-001")
  def test_detects_green_holds_in_reference_photo() -> None:
      ...
  ```

- `uv run pytest --collect-only -q -m req` lists which requirements have tests.
- Anything new or changed in scope goes into the PRD first (and the functional breakdown), through a PR, before it's built.

---

## 5. Coding standards

### Tooling

| Tool | Command | Rule |
|---|---|---|
| Ruff | `uv run ruff check .` · `uv run ruff format .` | Line length 100; rule sets `E, F, I, UP, B, SIM` |
| mypy | `uv run mypy app/ evaluation/ scripts/ tests/` | Strict mode with the Pydantic plugin |
| pytest-cov | `uv run pytest --cov=app --cov-fail-under=90` | 90% line coverage minimum |
| pre-commit | `uv run pre-commit install` (once) | Runs Ruff and mypy before each commit (config added in stage 0) |

### Dependencies

- **uv is the only way to change dependencies:** `uv add <pkg>`, `uv add --dev <pkg>`, `uv remove <pkg>`. Never edit the lists in `pyproject.toml` by hand.
- Don't add a second OpenCV package: `opencv-contrib-python` comes with MediaPipe, and other OpenCV packages clash with it over the `cv2` module.
- Heavy, optional features (e.g. SAM segmentation, which needs PyTorch) go in their own optional dependency group, and the app must work without them.
- A new dependency with real alternatives (a framework, a model, a database) needs an ADR, and an entry in the [tech stack](architecture/tech_stack.md).

### Types

- Every public function and method has full type annotations, including `-> None`.
- Layer boundaries are defined as `Protocol` classes in `app/interfaces.py` (`PoseEstimator`, `MediaStore`, `Repository`, `HoldDetector`, `LanguageModel`, `Segmenter`, `GridFitter`). Code depends on the Protocol, not the concrete class.
- Use `Enum`/`StrEnum` for fixed sets of values (fault types, hold colours, exercise categories, wall types).
- Use Pydantic models at every external boundary: API bodies, settings (`pydantic-settings`), model (LLM) responses, and data crossing layers (hold maps, keypoints, faults, tips, plans).
- Avoid `Any`. If it's unavoidable, add `# type: ignore[<code>]` with a short reason.

### Architecture rules

| Layer | Location | Does | Never does |
|---|---|---|---|
| Routes | `app/routes/` | Parse request → call service → return response | Business logic, DB queries, file I/O |
| Services | `app/services/` | Business logic, orchestration, analysis pipeline | HTTP concerns |
| Vision | `app/vision/` | Image, video, pose and body-model computations | HTTP, database, anything user-related |
| LLM | `app/llm/` | Provider implementations of `LanguageModel`, prompts, routing | Business logic, database access |
| Storage | `app/storage/` | Owner-scoped data access, media storage | Business logic |
| Models | `app/models/` | Database tables | Logic |
| Schemas | `app/schemas/` | Pydantic data models | Logic |
| Interfaces | `app/interfaces.py` | Protocols between layers | Implementations |

The import rules between packages are in [structure.md §2](diagrams/structure.md#2-layer-dependencies).

- If a route handler exceeds about 20 lines, move the logic into a service.
- Use FastAPI `Depends()` for shared resources (DB session, settings, current user, stores, pose estimator, language model). No module-level globals holding mutable state.
- Inject sources of non-determinism (random number generators, clocks) so tests can fix them. For example, the workout generator takes its random source as a dependency.
- Define domain exceptions in `app/exceptions.py`. Catch specific exceptions; never use a bare `except:`, or `except Exception:` without logging and re-raising.
- No ports, paths, thresholds or model names hard-coded in source. They come from settings (`.env`) or a config file.

### Using LLMs and learned models ([ADR 003](decisions/003-llm-and-learned-model-use.md))

- **Models phrase, interpret and suggest; they never decide** anything safety or analysis correctness depends on. Fault detection, physics, grid IDs, safety filters and training loads stay deterministic.
- Call models only through the `LanguageModel` Protocol. Never import a provider SDK outside `app/llm/`.
- Parse every response into a Pydantic model. On failure, timeout or `LLM_PROVIDER=none`, fall back to the deterministic path. **The app must work fully with no LLM configured.**
- A model choosing anything (e.g. exercises) chooses only from a list already filtered by the safety rules, and the choice is validated.
- Personal data (frames of real users, injury text, body measurements) goes to the **local** provider only.
- Pin model IDs in settings, and keep a fixed set of examples to compare before and after any prompt, model or provider change.

### Documentation in code

- Each module starts with a one-line docstring stating its single responsibility.
- Public classes, functions and methods have Google-style docstrings (Args, Returns, Raises).
- Comments explain *why*, never restate *what* the code does.

### Logging

- Use the standard library: `logger = logging.getLogger(__name__)` at the top of each module. Logging is configured once at startup from settings (console plus a rotating file in `logs/`).
- Levels: `DEBUG` for pipeline internals, `INFO` for stage start/finish with timings, `WARNING` for recoverable problems (e.g. low pose confidence, LLM fallback used), `ERROR` for failures.
- Include identifiers (video ID, analysis ID) so a run can be followed through the log.
- Never log personal data, image contents, LLM prompts or responses containing personal data, or secrets. Log IDs, not contents.
- Don't use `print()` in `app/`.

---

## 6. Testing

### Tiers

| Tier | Location | Command | Run when |
|---|---|---|---|
| Unit | `tests/unit/` | `uv run pytest` | Every change |
| Integration | `tests/integration/` | `uv run pytest` | Every change |
| Smoke | `tests/smoke/` | `uv run pytest tests/smoke/ -v` | Session start, after environment changes |
| Contract | `tests/contracts/` | `uv run pytest tests/contracts/ -v` | A `Protocol` or its implementation changes |
| End-to-end | `tests/e2e/` | `uv run pytest tests/e2e/ -v` | Templates, UI routes or frontend behaviour change |
| Requirement coverage | — | `uv run pytest --collect-only -q -m req` | Session end, stage close |

The default `uv run pytest` runs unit, integration and smoke; contract and e2e are run explicitly.

### Rules

- **Test layout mirrors the source:** `tests/unit/services/test_walls.py` covers `app/services/walls.py`.
- **Unit tests** use no real filesystem or database: use `tmp_path` and in-memory SQLite (`sqlite:///:memory:`).
- **Integration tests** start the full app with a temporary database file. **Every endpoint gets a wrong-user test** showing another user is refused.
- **Contract tests:** one file per Protocol, checking every implementation satisfies it (including each LLM provider and the fake).
- **One assertion concept per test**, with a name that says what it checks.
- **No test-only code paths in production code.** If something needs a seam for testing, inject the dependency.
- **LLM-dependent code** is tested with the fake `LanguageModel`, including the fallback path; real providers are exercised only in contract tests and evaluation runs.
- **Computer-vision tests** use small, consented reference images and short clips stored as test fixtures (or generated synthetically), never real users' videos. The synthetic home wall (`tests/images.py`) and attempt videos (`tests/videos.py`, rendered through ffmpeg with a known camera position) cover sections, every-hold detection, quality checks and registration.
- **Video tests need ffmpeg** with `libx264` and `libx265` (the latter to fake iPhone HEVC videos), as on any normal ffmpeg install.
- **End-to-end tests follow the stage's Try it scenarios** from the user manual, so the manual and the tests describe the same behaviour.

### Analysis accuracy

Unit tests show the code does what it's written to do. They don't show the analysis is *right*. Accuracy is measured separately against a **labelled evaluation set** in `evaluation/`: consented reference videos with ground-truth holds, moves, contacts and faults, scored by `evaluation/evaluate.py` (precision and recall per fault type, hold-detection and scale error). Report the evaluation results in any PR that changes detection or analysis logic, and at every stage close that touches analysis. Evaluation videos are stored **outside the repository**, in the folder set by `EVAL_DATA_DIR` in `.env`, and shared privately between developers; only the label files (JSON, in `evaluation/labels/`) are in git. Record each video's consent in its label file.

---

## 7. Architecture diagrams

Baselined diagrams live in `sys_eng/diagrams/` as Mermaid inside Markdown so they render in the IDE and on the repository host.

| Diagram | File | Baseline when… |
|---|---|---|
| Package structure | [diagrams/structure.md](diagrams/structure.md) | A new module, file or interface is planned |
| Interface map | [diagrams/interfaces.md](diagrams/interfaces.md) *(draft)* | A Protocol, service or layer dependency is planned |
| Database schema | [diagrams/database.md](diagrams/database.md) *(draft)* | Tables, fields or relationships are planned |
| Pipeline flow | [diagrams/pipeline.md](diagrams/pipeline.md) *(draft, baselined in stage 4)* | An analysis stage is added, removed or reordered |
| API flow | [diagrams/api.md](diagrams/api.md) *(draft)* | New endpoints or integration points are planned |

Higher-level design documents (functional breakdown, tech stack) are in `sys_eng/architecture/`.

---

## 8. Architecture Decision Records

Write an ADR **before coding** whenever a choice has real alternatives or non-obvious consequences: frameworks, models, storage, where processing runs, data formats, security.

- **Location and name:** `sys_eng/decisions/NNN-short-title.md`, numbered in sequence (e.g. `004-pose-estimation-model.md`).
- ADRs are never deleted. To reverse one, mark it `Superseded by NNN` and write a new one; to change one point, write a new ADR that amends it and note that in the old one's status.
- Propose an ADR through a PR so the team can review it.

```markdown
# NNN — Short Title

## Status
Proposed | Accepted | Superseded by NNN

## Context
What constraint, requirement or trade-off forces this decision?

## Decision
What was decided, and why this option over the alternatives?

## Consequences
What becomes easier, harder or riskier as a result?
```

**Current ADRs:**
- [001 — Local server with a web interface for the prototype](decisions/001-local-server-web-ui-for-prototype.md)
- [002 — Account management from the start, security added in phases](decisions/002-accounts-and-phased-security.md) (amends 001)
- [003 — Where to use LLMs and other learned models](decisions/003-llm-and-learned-model-use.md)
- [004 — Server-rendered web interface with Jinja2 and HTMX](decisions/004-server-rendered-frontend-htmx.md)
- [005 — MediaPipe for pose estimation, behind a PoseEstimator interface](decisions/005-pose-estimation-mediapipe.md)
- [006 — Colour segmentation for hold detection, with manual correction](decisions/006-hold-detection-colour-segmentation.md)
- [007 — Email and password login, Argon2 hashing, server-side sessions](decisions/007-authentication-argon2-server-side-sessions.md)
- [008 — Walls, holds and problems; photo handling; hold editor](decisions/008-walls-holds-problems-and-photo-handling.md)
- [009 — Wall sections, perspective correction and finding every hold](decisions/009-wall-sections-perspective-and-finding-all-holds.md) (amends 008, extends 006)
- [010 — Video intake: conversion, background jobs, quality checks and registration](decisions/010-video-intake-quality-checks-and-registration.md)

**Still needed:** where processing runs for the MVP, key management, mobile framework and an IK/physics library. See the [tech stack](architecture/tech_stack.md#decisions-needed) and the [implementation plan](implementation_plan.md).

---

## 9. Stages, sessions and tasks

### 9.1 Stages

The [implementation plan](implementation_plan.md) splits the work into **stages**; each stage is one version (`v0.<stage>`).

- `sys_eng/todo.md` holds the **current stage's** tasks and a **backlog**. Take a task by putting your name on it, so two people don't pick up the same one.
- Every stage runs the same steps:

  1. **Kickoff:** confirm the stage's requirements have IDs; resolve the [issues](risks_and_issues.md#issues) needed by this stage and review its [risks](risks_and_issues.md#risks); write **failing** acceptance tests tagged with their IDs; baseline the diagrams the stage touches; write the stage's ADRs; put the tasks in `todo.md`; agree all of this as a team.
  2. **Build** bottom-up through the layers, one branch and pull request per task.
  3. **Quality gate** (section 10).
  4. **Evaluate** against the evaluation set, if the stage touches detection or analysis.
  5. **Update the user manual** ([docs/user_manual.md](../docs/user_manual.md)): new features in user terms, the "what you can do now" summary, the stage's **Try it** scenarios, and any prototype limitations.
  6. **Demo** the Try it scenarios to the team on a fresh database.
  7. **Close:** check requirement test coverage; update the PRD and README if anything changed; update the [risks and issues register](risks_and_issues.md) (close resolved items with their resolution, add new ones); archive the stage.

- **Archiving:** copy the stage section to `sys_eng/archive/vX.Y.md` (including deferred items), add a row to `sys_eng/archive/README.md`, remove it from `todo.md`, move deferred items to the backlog marked `(deferred from vX.Y)`, and review the whole backlog: promote, remove or keep each item.
- A stage with a **gate** (prototype gate after stage 5, beta gate after stage 8) doesn't move on until the gate is met.

### 9.2 Each working session

**Start:**
1. Pull `main`, run the full test suite and confirm it's clean: `uv run pytest --cov=app --cov-fail-under=90`.
2. Read `todo.md` and the [implementation plan](implementation_plan.md): confirm the current stage and your task.
3. Run `scripts/log_check.sh` (once it exists) to catch runtime errors the tests missed.
4. Read the relevant requirements, baselined diagrams and existing code before writing anything.

**End:**
1. Run `uv run pytest --collect-only -q -m req` and confirm the requirements for completed tasks have passing tests.
2. Review your changes for dead code, duplication and unused imports.
3. Check the session's logs for problems the tests didn't catch.
4. Stop any processes you started (dev server, background jobs).
5. Update `todo.md` (close done tasks, add new ones), the PRD if a requirement was clarified, the user manual and README if user-facing behaviour or setup changed.
6. Commit with a specific message and push your branch.
7. Note anything that needs a team decision before the next session, and add new risks or issues to the [register](risks_and_issues.md).

### 9.3 Each task

1. Create your branch from the latest `main`.
2. Write unit tests for the component. The acceptance tests for its requirement already exist and are failing, from kickoff.
3. Implement bottom-up until the unit and acceptance tests pass.
4. Run the quality gate and any extra tiers in scope.
5. If the implementation diverged from a baseline, raise it with the team before updating the baseline.
6. Update the user manual if the task changes anything a user can see.
7. Open a pull request.

---

## 10. Definition of done

A task is done when **all** of these hold:

- [ ] The quality gate passes, in order:
  ```bash
  uv run ruff check . && uv run ruff format --check .
  uv run mypy app/ evaluation/ scripts/ tests/
  uv run pytest --cov=app --cov-fail-under=90
  ```
- [ ] Contract tests pass if a Protocol or its implementation changed; e2e tests pass if the UI changed.
- [ ] Acceptance tests for the requirement pass and are tagged with its ID.
- [ ] New endpoints have wrong-user tests.
- [ ] Evaluation results are included if detection or analysis logic changed.
- [ ] LLM-dependent features work with `LLM_PROVIDER=none` (fallback path tested).
- [ ] Implementation matches the baselined diagrams, or the divergence was agreed and the baseline updated.
- [ ] No dead code, unused imports or stray debug output.
- [ ] Logs from the change were checked for warnings or errors the tests didn't catch.
- [ ] `todo.md`, PRD and README updated where relevant.
- [ ] [User manual](../docs/user_manual.md) updated for any user-visible change, with Try it scenarios for new features.
- [ ] Reviewed and approved in a pull request.

---

## 11. Data, privacy and safety

Spotter handles videos of real people, body measurements and health information, and gives training advice, so these rules aren't optional:

- **Climbing videos and photos stay local.** They live in `data/` (ignored by git) and are never committed, pasted into issues, or sent to external services without the person's consent.
- **Test and evaluation videos need the climber's consent** for use in development. Record who consented and for what.
- **Deleting a video deletes everything derived from it** (keypoints, faults, tips); **deleting an account deletes everything the user owns**. Keep it that way as features are added.
- **Beta videos show other people.** The uploader confirms the filmed climber agreed; beta videos are private to the uploader's account, deleted with it, and only used if the uploader has the right to use them (not copied from public sources without permission).
- **Location data is stripped** from uploaded photos and videos unless the user opts in (outdoor problems reveal where people climb).
- **Body measurements are personal data.** A calibration photo is processed locally and deleted once proportions are extracted, unless the user keeps it.
- **Injury history is health data:** local LLM only, never logged, and treated as special-category data in the final product.
- **Training safety:** conservative loads by default, injury history respected, and **no finger (hangboard) loading in the MVP**. Any change here needs a PRD change and team agreement.
- **Tips only when confident:** show fewer, surer tips rather than a long list (PRD accuracy requirement). Estimates (muscle engagement, scale, move feasibility) are presented as estimates, never as measurements or medical advice.

### Security: minimal now, required later

Security is added in phases ([ADR 002](decisions/002-accounts-and-phased-security.md)).

**Prototype (now):** basic accounts only: hashed passwords, a session cookie, and every user's data kept separate. There's no encryption at rest, no TLS, no rate limiting and no MFA. So:

- **Run the prototype only on a trusted machine** (localhost or a trusted private network). **Never expose it to the internet.**
- **Only consenting test climbers' data goes into it.** No real users' data until the final-product security is in place.

**Final product (required before real users' data, stage 9):** encryption at rest with per-user keys; data **decrypted only temporarily, for the duration of an analysis**, then wiped; TLS; hardened login; audit logging; data-protection compliance.

**Rules that apply from the first line of code**, so the final security can be added without a rewrite:

- **All media goes through the `MediaStore` interface.** Only `app/storage/` knows file locations; everything else passes IDs, not paths.
- **Analysis reads media only inside `media_store.open_for_analysis(...)`.** That block is the future decryption window. Don't keep copies of media or frames outside it.
- **Every data access is owner-scoped** through the repository layer, with a wrong-user test for every endpoint.
- **Never log, cache or commit plaintext user data**: no frames, keypoints tied to a person, body measurements, injury details or passwords in logs, exceptions or notebooks.
- **Secrets come from `.env`** (e.g. API keys), never from source code. Passwords are only ever stored as Argon2 hashes and session tokens only as SHA-256 hashes ([ADR 007](decisions/007-authentication-argon2-server-side-sessions.md)).
