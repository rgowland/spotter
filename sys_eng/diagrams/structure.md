# Package Structure: Prototype

Status: **Baseline (agreed at the stage 0 kickoff, 29 Nov 2026)** · Scope: proof-of-principle prototype ([ADR 001](../decisions/001-local-server-web-ui-for-prototype.md), [ADR 002](../decisions/002-accounts-and-phased-security.md))

This is the planned folder and module structure. Once agreed it becomes the baseline: adding, removing or moving a module afterwards is a design change to raise with the team first ([Developer's Guide §1](../developers_guide.md#11-design-first-then-code)). Function IDs (`F…`) refer to the [functional breakdown](../architecture/functional_breakdown.md).

## 1. Repository tree

```
spotter/
├── README.md
├── pyproject.toml, uv.lock          Dependencies (uv only)
├── .env.example                     Settings template: PORT, HOST, DATA_DIR, LOG_*, SESSION_DAYS, ...
├── .gitignore
│
├── app/                             The application
│   ├── __init__.py
│   ├── __main__.py                  `python -m app`: runs uvicorn on HOST/PORT from settings
│   ├── main.py                      App factory: create_app(), mounts routes, static files, middleware
│   ├── config.py                    Settings (pydantic-settings, read from .env)
│   ├── logging_config.py            Logging setup (console + rotating file in logs/)
│   ├── db.py                        Engine and session factory (SQLite via SQLModel)
│   ├── dependencies.py              FastAPI Depends() providers: settings, DB session, current user, stores
│   ├── interfaces.py                Protocols between layers (section 3)
│   ├── exceptions.py                Domain exceptions
│   │
│   ├── routes/                      HTTP only: parse → call service → respond
│   │   ├── auth.py                  Sign up, log in/out, password reset            F1.1, F1.5, F1.8
│   │   ├── account.py               Profile edit, delete account, body measurements and calibration photo  F1.2–F1.4, F1.6, F1.7, F1.9–F1.11
│   │   ├── walls.py                 Wall photo upload, hold editor, start/top, grid editor, scale and angle  F2
│   │   ├── attempts.py              Video upload, quality result, delete video     F3, F8.3
│   │   ├── analyses.py              Start analysis, status, tips, tip rating       F4, F5
│   │   ├── plans.py                 Build and view plan                            F6
│   │   ├── training_log.py          Mark sessions done, progress                   F7
│   │   ├── health.py                Health check: app up, database reachable (stage 0)
│   │   ├── forms.py                 Shared form helpers: number parsing, error messages, session cookie (stage 1)
│   │   └── pages.py                 Home and static pages (e.g. filming guidance)  F3.1
│   │
│   ├── services/                    Business logic and orchestration
│   │   ├── accounts.py              Accounts, password hashing, deletion cascade   F1, F8.3
│   │   ├── health.py                App and database health check (stage 0)
│   │   ├── walls.py                 Wall and hold-map management                   F2.3–F2.5
│   │   ├── attempts.py              Video intake: transcode, quality check, registration (background task)  F3
│   │   ├── analysis.py              Runs the analysis pipeline as a background job F4.1–F4.7
│   │   ├── feedback.py              Rank, filter, compose tips (LLM wording, template fallback)  F5
│   │   ├── beta.py                  Add beta videos, run their analysis, compare with the user's attempt  F3.6, F4.8, F5.6 (R2)
│   │   ├── injury_intake.py         Free-text injuries → structured constraints (local LLM, user confirms)  F1.4
│   │   ├── units.py                 Metric/imperial conversion for body measurements (stage 1)
│   │   ├── planning.py              Faults + muscle demand → focuses → session slots  F6.1–F6.5
│   │   ├── workout_generator.py     Random workout from current focuses at time of use  F6.6 (P1)
│   │   └── training_log.py          Session logging and progress                   F7
│   │
│   ├── vision/                      Computer vision and movement analysis (pure functions where possible)
│   │   ├── video.py                 ffprobe/ffmpeg: probe, transcode, sample frames  F3.2
│   │   ├── quality.py               Background frame and quality checks (ADR 010)   F3.3
│   │   ├── photos.py                Check, turn upright, shrink and strip all metadata from uploaded photos  F8.8
│   │   ├── holds.py                 Colour-based hold detection, plus depth blobs      F2.2
│   │   ├── hold_colours.yaml        HSV thresholds per hold colour (ADR 006)
│   │   ├── hold_finding.yaml        Settings for finding every hold, whatever its colour (ADR 009)
│   │   ├── depth.py                 Depth model (ONNX), relief and raised blobs (ADR 011)  F2.2, F2.15, F4
│   │   ├── depth_finding.yaml       Relief and blob settings (ADR 011)
│   │   ├── hold_colours_lab.yaml    Colour-name rules for depth blobs, in Lab (ADR 011)
│   │   ├── sections.py              Wall sections: corner order, perspective correction, inside tests (ADR 009)  F2.14
│   │   ├── wall_grid.py             Bolt-hole detection, per-panel lattice fitting, grid IDs  F2.6–F2.8 (R2)
│   │   ├── segmentation_sam.py      SAM implementation of Segmenter: tap → hold outline     F2.3, F2.9 (optional)
│   │   ├── hold_inference.py        Holds from limb stops (outdoor / no hold map)          F2.10 (R2)
│   │   ├── stabilise.py             Align hand-held frames to the rock or wall              F3.5 (R2)
│   │   ├── registration.py          Map wall-photo holds into video frames         F3.4
│   │   ├── pose_mediapipe.py        MediaPipe implementation of PoseEstimator      F4.1
│   │   ├── smoothing.py             Keypoint smoothing (SciPy)
│   │   ├── contacts.py              Limb–hold contact timeline                     F4.2
│   │   ├── moves.py                 Segment attempt into moves                     F4.3
│   │   ├── metrics.py               Per-move metrics                               F4.4
│   │   ├── faults.py                Fault rules and confidence                     F4.5, F4.6
│   │   ├── muscle_demand.py         Inverse statics: joint torques → muscle groups per pose  F4.7 (R2)
│   │   ├── body_segments.py         Segment masses and centres of mass (de Leva 1996)        F1.10, F4.7
│   │   ├── body_model.py            Shared skeleton scaled to the climber: joint limits, reach envelope, statics  F4.1 checks, F4.4 reach, F4.7, F5.6
│   │   ├── beta_compare.py          Match moves by holds; body-relative differences; does the beta suit this climber  F5.6 (R2)
│   │   ├── body_proportions.py      Segment lengths and ape index from a calibration photo + height  F1.10 (photo: R2)
│   │   ├── scale.py                 Pixels-per-metre and wall angle from references; source + confidence  F2.11, F2.12
│   │   └── overlay.py               Debug drawing: skeleton and holds on frames
│   │
│   ├── llm/                         LanguageModel implementations (ADR 003); no business logic here
│   │   ├── ollama_model.py          Local models via Ollama
│   │   ├── anthropic_model.py       Anthropic API
│   │   ├── openai_model.py          OpenAI API
│   │   ├── routing.py               Picks a provider per use case; personal data → local only
│   │   └── prompts/                 Prompt templates per use case (tip wording, injury parsing, workout explanation)
│   │
│   ├── storage/                     Persistence and access control
│   │   ├── repository.py            Owner-scoped data access (SqlAccountRepository from stage 1)  F8.4
│   │   ├── wall_repository.py       Owner-scoped walls, holds, problems, sections (SqlWallRepository, stages 2-3)  F8.4
│   │   ├── attempt_repository.py    Owner-scoped attempts (SqlAttemptRepository, stage 3)  F8.4
│   │   └── media_fs.py              Filesystem implementation of MediaStore (plain files in the prototype)
│   │
│   ├── models/                      Database tables (SQLModel)
│   │   ├── user.py                  User (email, units), Profile, BodyProfile, LoginSession (ADR 007)
│   │   ├── wall.py                  Wall (photo, scale, angle, each with a source), Hold, Problem, ProblemHold (ADR 008); Panel, GridPosition (R2)
│   │   ├── attempt.py               Attempt (video metadata, never the video itself; kind: own or beta), BetaClimber (height, arm span, source, consent confirmed)
│   │   ├── analysis.py              Analysis, Fault, Tip, TipRating
│   │   └── plan.py                  Plan, Session, SessionLog
│   │
│   ├── schemas/                     Pydantic models crossing layers and API boundaries
│   │   ├── account.py, wall.py, attempt.py, analysis.py, plan.py
│   │   ├── health.py                Health check response (stage 0)
│   │   └── pose.py                  Keypoints, frames, contact timeline, moves
│   │
│   ├── content/                     Authored content, validated on load
│   │   ├── exercises/*.yaml         Exercise library: focus, muscle groups, category, equipment, contraindications  F9.1
│   │   ├── muscle_groups.yaml       Joint actions → muscle groups mapping          F4.7 (R2)
│   │   └── tips.yaml                Tip text per fault type                        F5.3
│   │
│   ├── templates/                   Jinja2 pages and HTMX partials
│   │   ├── base.html
│   │   ├── auth/, account/, walls/, attempts/, analyses/, plans/
│   │   └── partials/                Fragments swapped in by HTMX (e.g. analysis status)
│   │
│   └── static/
│       ├── css/app.css
│       ├── js/photo_point.js        Tap on the wall photo → 0-1 photo coordinates (shared by the editors, stage 2)
│       ├── js/hold_editor.js        Tap to add/remove holds, mark start and top
│       ├── js/grid_editor.js        Show grid overlay; add, remove, move or rename positions (R2)
│       ├── js/section_tool.js       Tap four corners on a photo or video frame (wall sections, manual registration)
│       ├── js/scale_tool.js         Draw a reference line and enter its length; enter wall angle
│       ├── js/submit_once.js        Forms marked data-submit-once are sent only once (no duplicate uploads)
│       ├── js/video_tips.js         Jump the video to a tip's timestamp
│       ├── js/video_sync.js         Play the user's attempt and a beta video side by side, synced by move (R2)
│       └── vendor/htmx.min.js       Vendored, pinned version
│
├── tests/                           Mirrors app/
│   ├── conftest.py                  Shared fixtures: app, in-memory DB, test users
│   ├── unit/                        services/, vision/, storage/ (no real filesystem or DB)
│   ├── integration/                 Full app with a temp DB, including wrong-user access tests
│   ├── contracts/                   One file per Protocol: test_pose_estimator.py, test_media_store.py, ...
│   ├── smoke/                       App starts, DB connects, root responds
│   ├── e2e/                         Playwright: sign up → wall → video → tips → plan
│   └── fixtures/                    Small consented or synthetic images and clips
│
├── evaluation/                      Measuring analysis accuracy (videos live outside git)
│   ├── labels/                      Ground truth per video (holds, moves, faults) as JSON
│   ├── schema.py                    Pydantic model for label files
│   └── evaluate.py                  Precision/recall per fault type against labels
│
├── scripts/
│   ├── log_check.sh                 Scan logs/ for errors since last session
│   ├── download_models.py           Fetch pinned model files (depth now; pose in stage 4) into data/weights/
│   ├── download_video.py            Download a clip, with the copyright owner's permission recorded
│   ├── strip_metadata.py            Remove location and device data from evaluation files
│   ├── export_wall_labels.py        Export a problem tagged in the app as a wall-photo label
│   └── manage.py                    Admin tasks: create user, reset password
│
├── notebooks/                       Exploration only; code moves into app/ when it's kept
│
├── data/                            Git-ignored runtime data
│   ├── spotter.db                   SQLite database
│   ├── media/<user_id>/             Each user's photos and videos (per-user folders)
│   └── weights/                     Downloaded model files
│
├── logs/                            Git-ignored log files
│
└── sys_eng/                         Requirements, architecture, decisions, research
```

## 2. Layer dependencies

Arrows point from the code that depends to the code it depends on. Nothing depends on `routes/`. `vision/` has no knowledge of HTTP, the database or users, so it can be tested and evaluated on its own.

```mermaid
flowchart TD
    R[routes/] --> D[dependencies.py]
    R --> S[services/]
    R --> SC[schemas/]
    D --> S
    S --> I[interfaces.py<br/>Protocols]
    S --> V[vision/]
    S --> SC
    S --> C[content/]
    ST[storage/] -.implements.-> I
    L[llm/] -.implements.-> I
    V -.pose_mediapipe implements.-> I
    ST --> M[models/]
    S --> E[exceptions.py]
    V --> SC
```

| Package | May import | Must not import |
|---|---|---|
| `routes/` | `services/`, `schemas/`, `dependencies.py` | `models/`, `storage/`, `vision/` directly |
| `services/` | `interfaces.py`, `vision/`, `schemas/`, `content/`, `exceptions.py` | `routes/`, FastAPI request objects |
| `vision/` | `schemas/`, `exceptions.py`, NumPy, OpenCV, Pillow, SciPy, MediaPipe | `services/`, `storage/`, `models/`, anything HTTP or user-related |
| `storage/` | `models/`, `interfaces.py`, `db.py`, `schemas/`, `exceptions.py` | `routes/`, `services/` |
| `llm/` | `interfaces.py`, `schemas/`, `config.py`, provider SDKs | `services/`, `storage/`, `models/`, `routes/` |

## 3. Interfaces (Protocols)

Defined in `app/interfaces.py`, each with a contract test in `tests/contracts/`.

| Protocol | Prototype implementation | Why it's an interface |
|---|---|---|
| `PoseEstimator` | `vision/pose_mediapipe.py` | Swap MediaPipe for RTMPose without touching analysis ([tech stack](../architecture/tech_stack.md)) |
| `MediaStore` | `storage/media_fs.py` (plain files) | Security seam: a later `EncryptedMediaStore` adds encryption at rest with no changes to callers ([ADR 002](../decisions/002-accounts-and-phased-security.md)) |
| `AccountRepository` (stage 1; one repository per aggregate, owner-scoped) | `storage/repository.py` | One place for access control (F8.4) and, later, audit logging |
| `HoldDetector` | `vision/holds.py` | Colour segmentation plus depth blobs; a trained detector later if needed |
| `DepthEstimator` | `vision/depth.py` (ONNX Runtime; a fake in tests) | Optional: without the model file, detection uses colour only ([ADR 011](../decisions/011-monocular-depth-for-holds-and-wall-distance.md)) |
| `LanguageModel` | `llm/ollama_model.py`, `llm/anthropic_model.py`, `llm/openai_model.py` (+ a fake in tests) | Provider-neutral; structured outputs; deterministic fallback when absent ([ADR 003](../decisions/003-llm-and-learned-model-use.md)) |
| `Segmenter` *(optional)* | `vision/segmentation_sam.py` | Keeps the heavy SAM/PyTorch dependency optional and swappable |
| `GridFitter` *(R2)* | `vision/wall_grid.py` | Lattice fitting now; other methods (or imported system-board layouts) can plug in later |

### The decryption window

Analysis never touches file paths or keys. It asks the `MediaStore` for data inside a scoped block:

```python
with media_store.open_for_analysis(owner_id, attempt_id) as video:
    keypoints = pose_estimator.estimate(video)
```

| Phase | What the window does |
|---|---|
| Prototype | Opens the user's plain file; closes it on exit |
| Final product | Unwraps the user's data key, decrypts into memory (or a short-lived restricted temp area) on entry, and wipes the plaintext on exit; results are encrypted before they're stored |

Rules that keep this seam intact from day one:
- Only `storage/` knows where media lives on disk; other code passes IDs, not paths.
- Plaintext media never goes into logs, caches, exceptions or notebooks committed to git.
- Every `MediaStore` and `Repository` method takes the owner's ID, and integration tests check that a different user is refused.

Modules marked *(R2)* belong to requirements deferred to release 2. They are kept in the plan so the structure accounts for them, but aren't built for the MVP.

## 4. Open points

1. ~~`vision/` vs `services/`~~ **Resolved at the stage 0 kickoff:** the `vision/` and `storage/` packages are part of the baseline.
2. Background job handling: FastAPI `BackgroundTasks` for the prototype ([tech stack](../architecture/tech_stack.md)); revisit if analyses need to survive a server restart.
3. Release 2 additions (guided workouts, IRCRA tests and spot tests) will need new modules, e.g. `services/workout_runner.py`, `services/testing.py`, `content/tests/ircra.yaml`, and timer UI in `static/js/`. They aren't part of this baseline.
4. **Changed at the stage 2 kickoff (30 Nov 2026):** metadata stripping moved from `storage/metadata.py` to `vision/photos.py`, because `services/` may not import `storage/` and stripping is pure image processing; `storage/wall_repository.py` and `vision/hold_colours.yaml` added; `vision/` may import `exceptions.py` and Pillow, `storage/` may import `schemas/` and `exceptions.py` (as the stage 1 repository already did).
5. **Changed at the stage 3 kickoff (30 Nov 2026):** `vision/quality.py`, `vision/sections.py`, `vision/hold_finding.yaml`, `storage/attempt_repository.py` and `js/section_tool.js` added; `vision/video.py` no longer holds the quality checks ([ADR 009](../decisions/009-wall-sections-perspective-and-finding-all-holds.md), [ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)).
6. Release 3 move feasibility checks will add `vision/feasibility.py` (IK + balance on top of `body_model.py`), possibly backed by MuJoCo/mink; not part of this baseline.
7. The random workout generator (F6.6) should take its random source as an injected dependency, so tests can fix the seed and check results reproducibly.
8. Settings in `.env.example`: `PORT`, `HOST`, `DATA_DIR`, `LOG_DIR`, `LOG_LEVEL`, `SESSION_DAYS`, `SECURE_COOKIES`, `UPLOAD_MAX_MB`, `PHOTO_MAX_PX`, `FFMPEG_PATH`, `VIDEO_UPLOAD_MAX_MB`, `VIDEO_MAX_SECONDS`, `VIDEO_FPS`, `VIDEO_MAX_PX`, `EVAL_DATA_DIR` (no `SECRET_KEY`: sessions are server-side, ADR 007); still to come for ADR 003 `LLM_PROVIDER` (`none` | `ollama` | `anthropic` | `openai`), `LLM_MODEL`, `OLLAMA_HOST`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`.
