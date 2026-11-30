# Interface Map

Status: **Partly baselined** · `AccountRepository` and `MediaStore` baselined at the stage 1 kickoff (29 Nov 2026); `WallRepository` and `HoldDetector` at the stage 2 kickoff (30 Nov 2026), extended and `AttemptRepository` added at the stage 3 kickoff (30 Nov 2026); the rest stay draft until the stage that implements them

Protocols live in `app/interfaces.py`; each gets a contract test in `tests/contracts/`. Package rules are in [structure.md §2](structure.md#2-layer-dependencies).

## Services and the interfaces they depend on

```mermaid
flowchart LR
    subgraph services[services/]
        ACC[accounts]
        WAL[walls]
        ATT[attempts]
        ANA[analysis]
        FB[feedback]
        PL[planning]
        INJ[injury_intake]
        TL[training_log]
    end
    subgraph protocols[interfaces.py]
        REPO[[AccountRepository / repositories]]
        MS[[MediaStore]]
        HD[[HoldDetector]]
        PE[[PoseEstimator]]
        LM[[LanguageModel]]
        SEG[[Segmenter]]
    end
    ACC --> REPO
    ACC --> MS
    WAL --> WREPO[[WallRepository]]
    WAL --> MS
    WAL --> HD
    WAL -.optional.-> SEG
    ATT --> AREPO[[AttemptRepository]]
    ATT --> WREPO
    ATT --> MS
    WAL --> AREPO
    ANA --> MS
    ANA --> PE
    ANA --> REPO
    FB --> LM
    FB --> REPO
    PL --> REPO
    PL -.optional.-> LM
    INJ --> LM
    TL --> REPO
```

## Protocols

| Protocol | Key methods (draft) | Implementations | Stage |
|---|---|---|---|
| `AccountRepository` ✅ | `add_user`, `get_user`, `get_user_by_email`, `set_password_hash`, `set_units`, `get_profile`/`save_profile`, `get_body`/`save_body`, `add_login_session`/`get_login_session`/`delete_login_session(s)`, `delete_user_data(owner_id)`; every user-data method takes the owner's ID. Later stages add one repository per aggregate (walls, attempts, plans) | `storage/repository.py` (`SqlAccountRepository`) | 1 |
| `MediaStore` ✅ | `save(owner_id, stream, suffix) -> media_id`, `exists`, `open_for_analysis(owner_id, media_id)` (context manager: the future decryption window), `delete`, `delete_all(owner_id)`, `list_ids(owner_id)`; media IDs are validated so they can't escape the owner's folder | `storage/media_fs.py` (`FileSystemMediaStore`, plain files) | 1 |
| `WallRepository` ✅ | `add_wall`, `get_wall`, `list_walls`, `save_wall`, `delete_wall`; `add_holds`, `list_holds`, `delete_hold`, `hold_in_use`; `add_problem`, `get_problem`, `list_problems`, `save_problem`, `delete_problem`; `problem_roles(owner_id, problem_id) -> {hold_id: role}`, `set_role(owner_id, problem_id, hold_id, role \| None)`; stage 3: `add_section`, `list_sections(owner_id, wall_id)`, `delete_section` ([ADR 009](../decisions/009-wall-sections-perspective-and-finding-all-holds.md)). Every method takes the owner's ID; a wall, hold or problem of another owner behaves as if it doesn't exist ([ADR 008](../decisions/008-walls-holds-problems-and-photo-handling.md)) | `storage/wall_repository.py` (`SqlWallRepository`) | 2, 3 |
| `HoldDetector` ✅ | `detect(image_path, colour \| None, sections) -> list[CandidateHold]`; a candidate has a centre and outline in 0–1 photo coordinates, and a confidence. With a colour: colour segmentation; without: every hold (stage 3). With sections (lists of four 0–1 corners), only inside them | `vision/holds.py` (`PhotoHoldDetector`: HSV thresholds from `vision/hold_colours.yaml`, [ADR 006](../decisions/006-hold-detection-colour-segmentation.md); every-hold settings from `vision/hold_finding.yaml`, [ADR 009](../decisions/009-wall-sections-perspective-and-finding-all-holds.md)) | 2, 3 |
| `AttemptRepository` | `add_attempt`, `get_attempt`, `list_attempts(owner_id, problem_id)`, `save_attempt`, `delete_attempt`; `media_ids(owner_id, wall_id=None, problem_id=None)` (videos and frames to delete with a wall or problem); `fail_unfinished(message) -> int` (startup: attempts left processing). Owner-scoped like the others ([ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)) | `storage/attempt_repository.py` (`SqlAttemptRepository`) | 3 |
| `PoseEstimator` | `estimate(video) -> PoseSequence` (keypoints per frame with per-joint confidence) | `vision/pose_mediapipe.py` ([ADR 005](../decisions/005-pose-estimation-mediapipe.md)) | 4 |
| `LanguageModel` | `generate(task, input_model, output_schema) -> output_model`; raises a domain error on failure so callers fall back | `llm/ollama_model.py`, `llm/anthropic_model.py`, `llm/openai_model.py`, fake in tests ([ADR 003](../decisions/003-llm-and-learned-model-use.md)) | 5 (optional) |
| `Segmenter` *(optional)* | `outline(image, point) -> Polygon` | `vision/segmentation_sam.py` | 7 (optional) |
| `GridFitter` *(R2)* | `fit(positions) -> Grid` | `vision/wall_grid.py` | Release 2 |

Routes depend on services only, and receive services and their Protocol implementations through FastAPI `Depends()`.
