# 003 — Where to use LLMs and other learned models

## Status
Accepted (29 Nov 2026) · Applies from the prototype onwards; provider choices are revisited for the MVP

## Context
LLMs, vision-language models and segmentation models can make several parts of Spotter better: tip wording, hold outlining, reading free-text injury descriptions, and evaluating the analysis. But Spotter also gives training advice that could injure people, and its analysis must be measurable and testable. Model outputs are non-deterministic, can be wrong with confidence, and sending data to an external API means it leaves the user's machine, which matters under [ADR 002](002-accounts-and-phased-security.md) (videos of people, injury history as health data).

The prototype may use a local LLM (via Ollama) or a hosted API (Anthropic or OpenAI).

## Decision

### 1. The rule
**Models may phrase, interpret and suggest. They never make a decision the user's safety or the analysis's correctness depends on.** These stay deterministic, testable code:
- pose metrics, contact detection and fault detection;
- the physics behind muscle engagement estimates (F4.7);
- grid IDs;
- equipment and injury filtering, the finger-loading ban, and training loads.

### 2. Approved uses

| Use | Function | Model kind | Data sent | Where it may run |
|---|---|---|---|---|
| Tip wording | F5.3 | LLM | Structured fault (type, move, timestamp, metrics), climber level; no identity | Local or API |
| Hold outlining from a tap | F2.3, F2.9 | Segment Anything (SAM) | Wall/rock photo | Local only |
| Depth estimation ([ADR 011](011-monocular-depth-for-holds-and-wall-distance.md)) | F2.2, F2.15, F4 | Monocular depth model (Depth Anything V2 Small) | Wall photos and attempt frames | Local only |
| Injury intake parsing | F1.4 | LLM | Free-text injury description (health data) | **Local only** |
| Workout explanation ("why this workout") | F6.6 | LLM | Chosen exercises and focuses; no identity | Local or API |
| Evaluation second opinion | Evaluation harness | Vision-language model / LLM as judge | Keyframes with skeleton overlay from **consented test videos** | API (development only) |
| Content drafting | Exercise library, tip templates, joint-to-muscle mapping, draft labels | LLM | No user data | API (development only); human review before commit |
| Fault ranking (later) | F5.1 | Classic ML (e.g. gradient-boosted trees) trained on tip ratings and labels | Features from the user's own analyses | Local |

Not approved for now: a conversational "why this tip?" assistant (later release), and any model choosing exercises outside the pre-filtered safe list.

### 3. Guardrails
- **Provider-neutral interface:** a `LanguageModel` Protocol in `app/interfaces.py`, with Ollama, Anthropic and OpenAI implementations chosen by settings (`LLM_PROVIDER`, `LLM_MODEL`, per-use-case overrides). Tests use a fake implementation; contract tests cover each real one.
- **Structured outputs:** every model response is parsed into a Pydantic model. If parsing fails, the call times out, or no provider is configured, the app falls back to the deterministic path (e.g. tip templates). **The app must work fully with no LLM.**
- **Grounding:** prompts for tips and explanations allow restating only the facts provided; outputs are checked so they mention only fault types and exercises that were given.
- **Choosing from safe lists:** where a model picks anything (e.g. ordering exercises), it chooses only from a list already filtered by the safety rules, and its choice is validated against that list.
- **Privacy routing:** each use case declares whether personal data is involved. Personal data (frames of real users, injury text) is routed to the local provider only; sending it to an external API needs a later ADR covering consent and the provider's data-retention terms.
- **Logging:** log the provider, model, latency and success/fallback, never prompts or responses containing personal data.
- **Evaluation:** model-dependent features are measured against fixed examples before and after changing a prompt, model or provider.

### 4. Starting choices
- **Local:** Ollama with a small instruction-tuned model for wording and parsing. Local vision models are noticeably weaker; don't rely on them for analysis.
- **API:** Claude Opus 5.5 (`claude-opus-5-5`) where quality matters (evaluation, content drafting). Claude Haiku 5.5 (`claude-haiku-5-5`) is a much cheaper option for high-volume tip wording. OpenAI is supported through the same interface.
- **Segmentation:** a SAM-family model running locally (exact package in the [tech stack](../architecture/tech_stack.md)).

## Alternatives considered
- *No models at all:* simplest and fully deterministic, but gives up clear wins (hold outlining, readable tips, injury parsing). Rejected.
- *LLM-driven analysis or plan generation:* tempting, but untestable, can't be relied on for geometry, and unsafe for training loads. Rejected.
- *A single provider:* simpler, but ties privacy routing and cost to one vendor. Rejected in favour of the interface.

## Consequences
- **Easier:** better tips and hold editing with little risk; providers can be switched or run locally; the deterministic fallback keeps tests simple.
- **Harder:** prompts and fallbacks have to be maintained as well as templates; model-dependent features need their own evaluation examples.
- **Risk:** model output drifting when providers update models (mitigated by pinned model IDs and the evaluation examples); a SAM model adds a heavy dependency (PyTorch), so it lives behind its own interface and can be optional.
