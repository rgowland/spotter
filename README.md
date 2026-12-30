# Spotter

Spotter turns a video of a bouldering attempt into prioritised movement tips and a short training plan aimed at what held the climber back. It covers gym walls, home walls and outdoor boulders.

The current version is a **proof-of-principle prototype**: a local Python server with a web interface. A phone is used only as a camera, and all processing happens on your computer ([ADR 001](sys_eng/decisions/001-local-server-web-ui-for-prototype.md)).

> **Status:** stage 3 (wall sections and video intake) of the [implementation plan](sys_eng/implementation_plan.md): accounts and body profile; wall photos (location data stripped) with colour detection or finding every hold, a hold editor, hand tagging outdoors, scale and angle; wall sections with perspective correction; attempt videos converted to browser-playable MP4 (no sound, location or device data), quality checks, and the problem's holds mapped onto the video. Movement analysis arrives in stage 4. See the [user manual](docs/user_manual.md#what-you-can-do-now) for what works now.

> **Prototype security:** the prototype has basic accounts but no encryption or TLS. Run it only on a trusted machine, never on the internet, and only with data from consenting test climbers ([ADR 002](sys_eng/decisions/002-accounts-and-phased-security.md)).

## Documentation

| For | Read |
|---|---|
| What the app can do so far, with things to try | [User manual](docs/user_manual.md) |
| What photos and videos help develop Spotter, for contributors | [The photos and videos we need](docs/contributing_photos_and_videos.md) |
| How we develop: process, standards, definition of done | [Developer's Guide](sys_eng/developers_guide.md) |
| Requirements | [PRD](sys_eng/PRD.md) |
| Build stages and what each delivers | [Implementation plan](sys_eng/implementation_plan.md) |
| Risks and open issues | [Risks and issues register](sys_eng/risks_and_issues.md) |
| Functions, features and traceability | [Functional breakdown](sys_eng/architecture/functional_breakdown.md) |
| Tools and libraries | [Tech stack](sys_eng/architecture/tech_stack.md) |
| Module layout and interfaces | [Structure plan](sys_eng/diagrams/structure.md) |
| Design decisions | [ADRs](sys_eng/decisions/) |
| Background research | [Research report](sys_eng/research/research_report.md) |

## Installation

### Prerequisites

| Tool | Version | Why | Install |
|---|---|---|---|
| [uv](https://docs.astral.sh/uv/) | 0.11+ | Manages Python, the virtual environment and dependencies | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Python | 3.12 | Pinned in `.python-version` | uv installs it automatically if it's missing |
| ffmpeg | any recent, with `libx264` (and `libx265` for the tests) | Converts phone videos (e.g. HEVC `.mov`) to browser-playable MP4; required for video uploads and their tests | Ubuntu/Debian: `sudo apt install ffmpeg` · macOS: `brew install ffmpeg` |
| git | any | Source control | — |
| [Ollama](https://ollama.com/) *(optional)* | any recent | Local LLM for tip wording and injury parsing ([ADR 003](sys_eng/decisions/003-llm-and-learned-model-use.md)) | See the Ollama site; the app works without it |

### Basic setup

```bash
git clone git@github.com:rgowland/spotter.git
cd spotter
uv sync --no-dev        # runtime dependencies only
cp .env.example .env    # local settings; edit if needed
```

### Configuration

Settings are read from `.env`; nothing is hard-coded. `.env.example` lists what exists so far.

| Setting | Purpose | Status |
|---|---|---|
| `PORT` | Local server port, **required** (8006, registered in the shared `ports.md` one level up) | Available |
| `HOST` | Address to listen on; keep `127.0.0.1` so the prototype isn't reachable from other machines | Available |
| `DATA_DIR`, `LOG_DIR`, `LOG_LEVEL` | Where the database, uploads and logs go; log detail | Available |
| `EVAL_DATA_DIR` | Folder outside the repo holding evaluation videos (developers only) | Available |
| `SESSION_DAYS`, `SECURE_COOKIES` | How long a login lasts (default 14 days); set `SECURE_COOKIES=true` once the app is served over HTTPS | Available |
| `UPLOAD_MAX_MB`, `PHOTO_MAX_PX` | Largest photo upload accepted (default 25 MB); longest side of stored wall photos (default 2400 px) | Available |
| `FFMPEG_PATH`, `VIDEO_UPLOAD_MAX_MB`, `VIDEO_MAX_SECONDS`, `VIDEO_FPS`, `VIDEO_MAX_PX` | ffmpeg command (ffprobe is found beside it); largest video upload (default 500 MB); longest video (default 180 s); frame rate and longest side of converted videos (defaults 30 fps, 1280 px) | Available |
| `LLM_PROVIDER` (`none` · `ollama` · `anthropic` · `openai`), `LLM_MODEL`, `OLLAMA_HOST`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` | Optional language model; `none` uses the built-in templates | `LLM_PROVIDER` available (default `none`); the rest when LLM features land (stage 5 onwards) |

### Running the app

```bash
uv run python -m scripts.download_models   # once: model files into data/weights/ (~100 MB)
uv run python -m app
```

The download is optional: without it, hold detection uses colour only. With it, the app also uses a depth model to find holds whose colour is close to the wall's ([ADR 011](sys_eng/decisions/011-monocular-depth-for-holds-and-wall-distance.md)). `--check` reports what's missing.

Then open `http://127.0.0.1:8006` (or whatever `HOST` and `PORT` are set to in `.env`). Press Ctrl+C to stop. The database and logs are created in `data/` and `logs/` on first start. `http://127.0.0.1:8006/health` shows whether the app and database are up.

Admin commands (passwords are prompted for, never shown):

```bash
uv run python -m scripts.manage create-user --email someone@example.com
uv run python -m scripts.manage reset-password --email someone@example.com   # also logs them out everywhere
```

## Developer setup

Read the [Developer's Guide](sys_eng/developers_guide.md) before your first change.

### 1. Install all dependencies

```bash
uv sync                 # runtime + dev dependencies (pytest, ruff, mypy, ...)
cp .env.example .env
```

Run every tool through `uv run` so it uses the project's virtual environment, e.g. `uv run pytest`.

### 2. Install the Playwright browser (for end-to-end tests)

```bash
uv run playwright install chromium
```

On a fresh Linux machine you may also need its system libraries: `uv run playwright install-deps chromium`.

### 3. Install the git hooks

```bash
uv run pre-commit install
```

### 4. Check the setup

```bash
uv run python -c "import cv2, mediapipe, fastapi; print('ok')"
ffmpeg -version | head -1
```

### Managing dependencies

Always use uv. Never edit the dependency lists in `pyproject.toml` by hand.

```bash
uv add <package>          # runtime dependency
uv add --dev <package>    # development-only dependency
uv remove <package>
uv sync                   # bring the environment in line with uv.lock
```

Commit `pyproject.toml` and `uv.lock` together. A new dependency with real alternatives needs an ADR and an entry in the [tech stack](sys_eng/architecture/tech_stack.md).

> OpenCV comes in as `opencv-contrib-python`, a MediaPipe dependency. Don't add `opencv-python` or `opencv-python-headless` as well: they install the same `cv2` module and clash.

### Quality gate

All three must pass, in this order, before a task is marked complete:

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy app/ evaluation/ scripts/ tests/
uv run pytest --cov=app --cov-fail-under=90
```

Other test tiers, run when in scope:

| Tier | Command | When |
|---|---|---|
| Smoke | `uv run pytest tests/smoke/ -v` | Session start, after environment changes |
| Contract | `uv run pytest tests/contracts/ -v` | When a `Protocol` implementation changes |
| End-to-end | `uv run pytest tests/e2e/ -v` | When templates, UI routes or frontend behaviour change |
| Requirement coverage | `uv run pytest --collect-only -q -m req` | Session end, stage close |

At the start of each session, `scripts/log_check.sh` lists warnings and errors logged since the last check.

### Development process in brief

The full process is in the [Developer's Guide](sys_eng/developers_guide.md). In short:

- **Design first:** requirements go into the [PRD](sys_eng/PRD.md) and [functional breakdown](sys_eng/architecture/functional_breakdown.md), significant decisions into [ADRs](sys_eng/decisions/), and structure into baselined [diagrams](sys_eng/diagrams/), all before code.
- **Stages:** work follows the [implementation plan](sys_eng/implementation_plan.md). Each stage is a version with the same steps: kickoff with failing acceptance tests, build bottom-up, quality gate, evaluation, **user manual update with Try it scenarios**, demo, close and archive.
- **Branches and reviews:** every feature on its own branch off `main` (`feature/<short-name>`), merged through a reviewed pull request.
- **Done means done:** see the [definition of done](sys_eng/developers_guide.md#10-definition-of-done).
- **Data and privacy:** photos, videos, the database and logs live in `data/` and `logs/`, which git ignores. Never commit climbing videos; they show real people. Personal data never goes to external AI services.
