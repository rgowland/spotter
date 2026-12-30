# Tech Stack: Prototype

Status: **Draft** · Scope: proof-of-principle prototype ([ADR 001](../decisions/001-local-server-web-ui-for-prototype.md): local server + web interface)

Items are **Decided** (agreed) or **Proposed** (suggested, awaiting agreement). A proposed item marked *ADR* has real alternatives and needs a decision record in `sys_eng/decisions/` before coding starts.

## Decided

| Area | Choice | Notes |
|---|---|---|
| Language | Python 3.12+ | `.python-version`, `pyproject.toml` |
| Package management | uv | Per project strategy; never edit dependencies by hand |
| Testing | pytest (+ pytest-cov, 90% line coverage) | Requirement tags via `@pytest.mark.req` |
| Lint / format | Ruff | Config in `pyproject.toml` per project strategy |
| Type checking | mypy (strict, pydantic plugin) | |
| Logging | Python standard `logging` | Configured once at startup (see below) |

## Proposed

### Server and web interface

| Area | Proposal | Why | Alternatives |
|---|---|---|---|
| Web framework | **FastAPI + uvicorn** | Fits the strategy's thin-routes / `Depends()` DI rules; Pydantic at the boundaries; async file uploads | Flask, Django (heavier) |
| Config | **pydantic-settings** reading `.env` | Strategy requires it; `PORT=8006` lives here | — |
| Data models | **Pydantic v2** | API bodies and cross-layer data (hold maps, keypoints, faults, tips) | dataclasses |
| Frontend *(ADR)* | **Jinja2 templates + HTMX**, with small vanilla-JS modules for the hold editor (SVG/canvas taps) and video seek (`<video>.currentTime`) | No build step; all logic stays in Python; enough for four screens | React/Svelte SPA (more power, needs a JS toolchain) |
| Long-running analysis | **FastAPI `BackgroundTasks`** + a status endpoint polled by HTMX | Analysis takes seconds to minutes; avoids a job queue for one local user | Celery/RQ + Redis (overkill for the prototype) |

### Accounts and security ([ADR 002](../decisions/002-accounts-and-phased-security.md))

| Area | Proposal | Phase | Why |
|---|---|---|---|
| Password hashing | **pwdlib** with Argon2id ✅ installed | Prototype | Modern, recommended password hash ([ADR 007](../decisions/007-authentication-argon2-server-side-sessions.md)) |
| Sessions | **Server-side sessions table** ✅: random token in an HttpOnly, SameSite=Lax cookie; only its SHA-256 hash stored; expiry from `SESSION_DAYS` | Prototype | Revocable (logout everywhere on password reset or deletion); no signing secret needed ([ADR 007](../decisions/007-authentication-argon2-server-side-sessions.md)) |
| Encryption at rest | **cryptography** (AES-GCM) with envelope encryption: per-user data keys wrapped by a master key | Final product | Supports decrypting only inside the analysis window |
| Key management | A key-management service, hardware module or OS keychain *(ADR needed)* | Final product | Master key held outside the data store |
| TLS | Reverse proxy (e.g. Caddy) in front of uvicorn | Final product | Encryption in transit |

None of these are installed yet.

### Language and learned models ([ADR 003](../decisions/003-llm-and-learned-model-use.md))

| Area | Proposal | Why | Notes |
|---|---|---|---|
| Local LLM | **Ollama** (system service) + the `ollama` Python package | Keeps personal data (injury text) on the machine | Small instruction-tuned model for wording and parsing |
| Hosted LLM | **`anthropic`** SDK: Claude Opus 5.5 (`claude-opus-5-5`) for quality, Claude Haiku 5.5 (`claude-haiku-5-5`) for cheap high-volume wording | Strong structured outputs; used for development-time evaluation and content drafting | Only non-personal or consented data |
| Hosted LLM (alternative) | **`openai`** SDK | Same interface, provider choice | Only non-personal or consented data |
| Segmentation | A **SAM-family model** (e.g. Meta's SAM 2 package, or a lighter MobileSAM variant) | Tap-to-outline holds on walls and rock | Needs PyTorch (large). Make it an optional dependency group. Avoid Ultralytics packages unless the AGPL licence is accepted |
| Learned ranking (later) | **scikit-learn** (gradient-boosted trees, logistic regression) | Interpretable fault ranking from tip ratings | Once enough ratings exist |

None of these are installed yet.

### Body model, inverse kinematics and feasibility

| Phase | Proposal | Why |
|---|---|---|
| Prototype / MVP | **In-house body model with NumPy + SciPy** (already installed): skeleton scaled to the climber, joint limits, reach envelope, inverse statics; IK solved as a SciPy optimisation when needed | Covers pose sanity checks, reach metrics and the muscle estimate (F4.7) without a new dependency. Optimisation handles several fixed contacts and joint limits more naturally than chain-based IK libraries |
| Release 3 (if the in-house solver isn't enough) | **MuJoCo** + the **mink** IK library | Humanoid models, multi-contact IK, physics for balance checks; Apache 2.0 licence |
| Alternative | **Pinocchio** | Fast rigid-body kinematics/dynamics with IK; lighter than a simulator, harder to learn |
| Offline validation only | **OpenSim** | Musculoskeletal models that estimate muscle forces; use to check F4.7's estimates, not in the app |
| Not recommended | ikpy (one chain at a time, poor fit for multiple contacts); PyBullet (largely overtaken by MuJoCo) | |

A library choice for release 3 needs an ADR. Encryption at rest, key management and TLS are not installed yet (stage 9).

### Storage

| Area | Proposal | Why | Alternatives |
|---|---|---|---|
| Database | **SQLite** via **SQLModel** (or SQLAlchemy 2) | Zero setup, single file, in-memory SQLite for unit tests per strategy | PostgreSQL (not needed locally) |
| Media files | Local data directory (path from settings), DB holds paths | Videos are large; keep them out of the DB | — |
| Migrations | Alembic, only once the schema starts changing | Can wait at first | Recreate DB |

### Computer vision and analysis

| Area | Proposal | Why | Alternatives |
|---|---|---|---|
| Image / video I/O, hold detection | **OpenCV** (`opencv-contrib-python`, the variant MediaPipe depends on; a second OpenCV package would clash over the `cv2` module) + **NumPy** | HSV colour segmentation and contour finding for holds (F2.2); finding every hold by Lab difference from the wall, and perspective correction per wall section ([ADR 009](../decisions/009-wall-sections-perspective-and-finding-all-holds.md)); frame sampling, quality checks and SIFT registration of the wall photo to the video ([ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)) | scikit-image |
| Photo uploads ✅ | **Pillow** | Check the format, turn upright from EXIF orientation, shrink, and re-encode as JPEG with no metadata (F8.8, [ADR 008](../decisions/008-walls-holds-problems-and-photo-handling.md)); also draws synthetic wall photos in tests | OpenCV (drops EXIF orientation handling and format checks), piexif (strips tags but keeps the original encoding) |
| Depth estimation ✅ | **Depth Anything V2 Small** (Apache-2.0) as ONNX, run with **ONNX Runtime** on the CPU, behind a `DepthEstimator` Protocol | Raised areas of relief are hold candidates of any colour (F2.2, F2.15); the climber's distance from the wall (F4, I-06). Optional: fetched by `scripts/download_models.py` ([ADR 011](../decisions/011-monocular-depth-for-holds-and-wall-distance.md)) | PyTorch in the app (gigabytes; kept for experiments in the optional `depth` group), Depth Anything V2 Base/Large (non-commercial licence), Depth Anything 3 (no ONNX export yet), Depth Pro |
| Pose estimation *(ADR)* | **MediaPipe Pose Landmarker** to start, behind a `PoseEstimator` Protocol | Runs on CPU, simple Python API, 33 landmarks including heels and toes (needed for foot faults) | RTMPose / MMPose (more accurate on hard poses, heavier setup); Ultralytics YOLO-pose (accurate, but AGPL licence) |
| Video conversion ✅ | **ffmpeg** (system binary, called as a subprocess; `FFMPEG_PATH`) | Phone videos are often HEVC/`.mov`, which browsers on Linux may not play; convert to H.264 MP4 at a fixed frame rate with no audio or metadata, and keep only that copy ([ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)) | PyAV (bindings to the same libraries; more code for the same result) |
| Signal processing | **SciPy** | Smoothing keypoint trajectories (e.g. Savitzky–Golay or Butterworth; Low 2005 used GCV splines) and finding contact/still periods | — |
| Exploration | **Jupyter** (dev dependency only) | Trying detection thresholds on test videos before moving code into `app/` | — |

### Plans and content

| Area | Proposal | Why |
|---|---|---|
| Exercise library | **YAML or JSON files** validated by Pydantic models on load | Easy to edit and review in git; no admin UI needed |
| Fault → tip → plan logic | **Rule-based Python** | Predictable, testable, traceable to the fault catalogue. An LLM for wording tips could come later, but isn't needed to pass the prototype gate |

### Development and quality

| Area | Proposal | Why |
|---|---|---|
| Git hooks | **pre-commit** running Ruff and mypy | Catches failures before commit rather than at session end |
| End-to-end tests | **Playwright (pytest-playwright)** | Already the strategy's e2e tier; covers upload → tips → seek |
| Evaluation set | **Labelled test videos + an evaluation script** (ground-truth holds, moves and faults in JSON) | The prototype gate is "tips judged accurate". This turns that into a repeatable measurement (detection precision/recall per fault) instead of a one-off opinion |
| Logging setup | `logging.config.dictConfig` from settings: console plus rotating file in a `logs/` folder, one logger per module (`logging.getLogger(__name__)`) | Gives `scripts/log_check.sh` (project strategy) a file to scan; log analysis stages with video ID and timings |

## Decisions taken at the stage 0 kickoff

1. **Frontend approach:** server-rendered Jinja2 + HTMX, small plain-JS modules ([ADR 004](../decisions/004-server-rendered-frontend-htmx.md)).
2. **Pose model:** MediaPipe behind a `PoseEstimator` interface, to be confirmed in stage 4 ([ADR 005](../decisions/005-pose-estimation-mediapipe.md)).
3. **Hold detection method:** OpenCV colour segmentation with manual correction ([ADR 006](../decisions/006-hold-detection-colour-segmentation.md)).

## Decisions needed

Later decisions are listed in the [implementation plan](../implementation_plan.md) (stages 9, 10, release 3) and the [Developer's Guide](../developers_guide.md#8-architecture-decision-records).
