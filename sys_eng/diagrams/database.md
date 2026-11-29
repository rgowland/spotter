# Database Schema

Status: **Partly baselined** · USER, PROFILE, BODY_PROFILE and LOGIN_SESSION baselined in stage 1 (29 Nov 2026); other tables stay draft until their stage

SQLite via SQLModel (`app/models/`). Every user-data table carries `owner_id`, and all access goes through the owner-scoped repository ([ADR 002](../decisions/002-accounts-and-phased-security.md)). Media files are stored by `MediaStore`; tables hold only their IDs and metadata.

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--|| BODY_PROFILE : has
    USER ||--o{ LOGIN_SESSION : has
    USER ||--o{ WALL : owns
    WALL ||--o{ HOLD : has
    WALL ||--o{ PROBLEM : has
    PROBLEM }o--o{ HOLD : uses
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
        string kind "gym, home, outdoor"
        string photo_media_id
        float px_per_m
        string scale_source
        float angle_deg
        string angle_source
    }
    HOLD {
        int id PK
        int wall_id FK
        string colour
        json outline
        float confidence
        bool user_added
    }
    PROBLEM {
        int id PK
        int owner_id FK
        int wall_id FK
        string name
        json start_hold_ids
        json top_hold_ids
    }
    ATTEMPT {
        int id PK
        int owner_id FK
        int problem_id FK
        string video_media_id
        string quality_status
        datetime uploaded_at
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

**Deletion:** deleting an attempt deletes its analysis, faults, tips and ratings, and its video via `MediaStore`; deleting a user deletes every row with their `owner_id` and all their media (REQ-ACC-004).

**Not yet modelled:** release 2 tables (grid positions, beta climbers, test results); keypoint storage (likely a media file per analysis rather than rows), to be decided in stage 4.
