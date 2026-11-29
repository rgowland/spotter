# Spotter

Spotter turns a video of a bouldering attempt into prioritised movement tips and a short training plan aimed at what held the climber back. It covers gym walls, home walls and outdoor boulders.

The current version is a **proof-of-principle prototype**: a local Python server with a web interface. A phone is used only as a camera, and all processing happens on your computer ([ADR 001](sys_eng/decisions/001-local-server-web-ui-for-prototype.md)).

> **Status:** design complete, implementation not started. Next up is **stage 0 (foundations)** of the [implementation plan](sys_eng/implementation_plan.md). Until then there is nothing to run beyond the development tools.

> **Prototype security:** the prototype has basic accounts but no encryption or TLS. Run it only on a trusted machine, never on the internet, and only with data from consenting test climbers ([ADR 002](sys_eng/decisions/002-accounts-and-phased-security.md)).

## Documentation

| For | Read |
|---|---|
| What the app can do so far, with things to try | [User manual](docs/user_manual.md) |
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
| ffmpeg | any recent | Converts phone videos (e.g. HEVC `.mov`) to browser-playable MP4 | Ubuntu/Debian: `sudo apt install ffmpeg` · macOS: `brew install ffmpeg` |
| git | any | Source control | — |
| [Ollama](https://ollama.com/) *(optional)* | any recent | Local LLM for tip wording and injury parsing ([ADR 003](sys_eng/decisions/003-llm-and-learned-model-use.md)) | See the Ollama site; the app works without it |

### Basic setup

```bash
git clone <repo-url> spotter
cd spotter
uv sync --no-dev        # runtime dependencies only
cp .env.example .env    # local settings; edit if needed
```

### Configuration

Settings are read from `.env`; nothing is hard-coded. `.env.example` lists what exists so far.

| Setting | Purpose | Status |
|---|---|---|
| `PORT` | Local server port (default **8006**, registered in the shared `ports.md` one level up) | Available |
| `DATA_DIR`, `LOG_DIR`, `LOG_LEVEL` | Where data and logs go; log detail | Stage 0 |
| `SECRET_KEY` | Signs session cookies | Stage 1 |
| `LLM_PROVIDER` (`none` · `ollama` · `anthropic` · `openai`), `LLM_MODEL`, `OLLAMA_HOST`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` | Optional language model; `none` uses the built-in templates | When LLM features land (stage 5 onwards) |

### Running the app

Not available yet. Stage 0 adds the server entry point; this section will then give the command to start it and the address to open.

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

### 3. Install the git hooks (from stage 0)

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
uv run mypy app/
uv run pytest --cov=app --cov-fail-under=90
```

Other test tiers, run when in scope:

| Tier | Command | When |
|---|---|---|
| Smoke | `uv run pytest tests/smoke/ -v` | Session start, after environment changes |
| Contract | `uv run pytest tests/contracts/ -v` | When a `Protocol` implementation changes |
| End-to-end | `uv run pytest tests/e2e/ -v` | When templates, UI routes or frontend behaviour change |
| Requirement coverage | `uv run pytest --collect-only -q -m req` | Session end, stage close |

The `app/` package, the `tests/` folders and the Ruff/mypy/pytest configuration in `pyproject.toml` are created in stage 0; until then, these commands have nothing to check.

### Development process in brief

The full process is in the [Developer's Guide](sys_eng/developers_guide.md). In short:

- **Design first:** requirements go into the [PRD](sys_eng/PRD.md) and [functional breakdown](sys_eng/architecture/functional_breakdown.md), significant decisions into [ADRs](sys_eng/decisions/), and structure into baselined [diagrams](sys_eng/diagrams/), all before code.
- **Stages:** work follows the [implementation plan](sys_eng/implementation_plan.md). Each stage is a version with the same steps: kickoff with failing acceptance tests, build bottom-up, quality gate, evaluation, **user manual update with Try it scenarios**, demo, close and archive.
- **Branches and reviews:** every feature on its own branch off `main` (`feature/<short-name>`), merged through a reviewed pull request.
- **Done means done:** see the [definition of done](sys_eng/developers_guide.md#10-definition-of-done).
- **Data and privacy:** photos, videos, the database and logs live in `data/` and `logs/`, which git ignores. Never commit climbing videos; they show real people. Personal data never goes to external AI services.
