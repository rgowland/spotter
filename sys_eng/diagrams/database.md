# Database Schema

Status: **Partly baselined** · USER, PROFILE, BODY_PROFILE and LOGIN_SESSION baselined in stage 1 (29 Nov 2026); WALL, HOLD, PROBLEM and PROBLEM_HOLD at the stage 2 kickoff (30 Nov 2026, [ADR 008](../decisions/008-walls-holds-problems-and-photo-handling.md)); WALL_SECTION and ATTEMPT at the stage 3 kickoff (30 Nov 2026, [ADR 009](../decisions/009-wall-sections-perspective-and-finding-all-holds.md), [ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)); other tables stay draft until their stage

SQLite via SQLModel (`app/models/`). Every user-data table carries `owner_id`, and all access goes through the owner-scoped repository ([ADR 002](../decisions/002-accounts-and-phased-security.md)). Media files are stored by `MediaStore`; tables hold only their IDs and metadata.

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--|| BODY_PROFILE : has
    USER ||--o{ LOGIN_SESSION : has
    USER ||--o{ WALL : owns
    WALL ||--o{ HOLD : has
    WALL ||--o{ WALL_SECTION : has
    WALL ||--o{ PROBLEM : has
    PROBLEM ||--o{ PROBLEM_HOLD : uses
    HOLD ||--o{ PROBLEM_HOLD : used_in
    PROBLEM ||--o{ ATTEMPT : has
    ATTEMPT ||--o| ANALYSIS : produces
    ANALYSIS ||--o{ FAULT : finds
    FAULT ||--o| TIP : explained_by
    TIP ||--o| TIP_RATING : rated_by
    USER ||--o{ PLAN : follows
    PLAN ||--o{ SESSION : schedules
    SESSION ||--o| SESSION_LOG : logged_as

    USER {
        int id PK
        string email UK "lower-cased"
        string password_hash "Argon2id"
        string units "metric or imperial"
        datetime created_at
    }
    LOGIN_SESSION {
        int id PK
        string token_hash UK "SHA-256 of cookie token"
        int owner_id FK
        datetime created_at
        datetime expires_at
    }
    PROFILE {
        int owner_id FK
        string wall_type
        json equipment "list of Equipment values"
        json injuries "list of {area, side, status, note}"
    }
    BODY_PROFILE {
        int owner_id FK
        float height_cm
        float weight_kg "optional"
        float arm_span_cm "optional"
    }
    WALL {
        int id PK
        int owner_id FK
        string name
        string kind "gym, home, outdoor"
        string photo_media_id "stripped JPEG (F8.8)"
        int photo_width "px"
        int photo_height "px"
        float px_per_m "nullable"
        string scale_source "reference_line; later estimates"
        json scale_line "[x1, y1, x2, y2], 0-1 coords"
        float scale_length_m
        float angle_deg "from vertical; negative = slab"
        string angle_source "user; later estimates"
        datetime created_at
    }
    WALL_SECTION {
        int id PK
        int owner_id FK
        int wall_id FK
        int position "order on the wall"
        json corners "[[x, y] x 4]: TL, TR, BR, BL, 0-1 photo coords"
        float width_m "nullable: real size gives scale (section_size)"
        float height_m "nullable"
    }
    HOLD {
        int id PK
        int owner_id FK
        int wall_id FK
        float x "0-1 of photo width"
        float y "0-1 of photo height"
        json outline "list of [x, y], 0-1 coords; empty for a tapped point"
        string colour "nullable"
        float confidence "nullable; detector score"
        bool user_added
    }
    PROBLEM {
        int id PK
        int owner_id FK
        int wall_id FK
        string name
        string colour "nullable: none = tagged by hand"
        int detected_count "holds found by detection"
        int corrections "user adds/removes after detection"
        datetime created_at
    }
    PROBLEM_HOLD {
        int problem_id PK, FK
        int hold_id PK, FK
        string role "hold, start, top"
    }
    ATTEMPT {
        int id PK
        int owner_id FK
        int problem_id FK
        string status "processing, ready, failed"
        string status_message "nullable: reason shown to the user"
        string upload_media_id "nullable: original upload, deleted once processed"
        string video_media_id "nullable until converted: H.264 MP4, no audio or metadata"
        string frame_media_id "nullable: background frame JPEG (no climber)"
        float duration_s "nullable"
        float fps "nullable"
        int width "nullable, px"
        int height "nullable, px"
        bool quality_ok "nullable: false = too poor to analyse"
        json quality_issues "list of {code, message, blocking}"
        json registration "nullable: {method, whole?, sections: {id: {h, inliers}}}"
        string registration_message "nullable: why registration failed"
        datetime created_at
    }
    ANALYSIS {
        int id PK
        int owner_id FK
        int attempt_id FK
        string status
        string pipeline_version
    }
    FAULT {
        int id PK
        int analysis_id FK
        string type
        float start_s
        float end_s
        float confidence
        int rank
    }
    TIP {
        int id PK
        int fault_id FK
        string text
        string wording_source "template or llm"
    }
    TIP_RATING {
        int tip_id FK
        int owner_id FK
        bool useful
    }
    PLAN {
        int id PK
        int owner_id FK
        date start_date
        int weeks
        json focuses
    }
    SESSION {
        int id PK
        int plan_id FK
        date scheduled_for
        json focus
        json exercises "or generated at time of use"
    }
    SESSION_LOG {
        int session_id FK
        int owner_id FK
        datetime completed_at
    }
```

**Deletion:** deleting a wall deletes its holds, problems and their hold links (foreign-key cascades) and its photo via `MediaStore`; removing a hand-tagged hold from its last problem deletes the hold. Deleting a wall or problem also deletes its attempts' videos and background frames via `MediaStore`. Deleting an attempt deletes its analysis, faults, tips and ratings, and its video and background frame via `MediaStore`; deleting a user deletes every row with their `owner_id` and all their media (REQ-ACC-004).

**Not yet modelled:** release 2 tables (grid positions, beta climbers, test results); keypoint storage (likely a media file per analysis rather than rows), to be decided in stage 4.
