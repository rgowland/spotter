# API Flow

Status: **Partly baselined** · stage 0 and stage 1 routes are built (✅); stage 2 routes built (✅); stage 3 routes baselined at the stage 3 kickoff (30 Nov 2026); the rest stay draft until their stage

Server-rendered pages with HTMX partials ([ADR 004](../decisions/004-server-rendered-frontend-htmx.md)). All routes except health, home, sign-up and log-in require a logged-in user (from stage 1), and every route acting on user data is owner-scoped: another user's wall, problem or photo returns 404.

## Routes

| Method | Path | Returns | Purpose | Stage |
|---|---|---|---|---|
| GET | `/health` | JSON | App and database status; 503 if a dependency is down | 0 ✅ |
| GET | `/` | Page | Home: start an analysis, current plan, recent analyses | 0 ✅ (placeholder) |
| GET, POST | `/signup`, `/login` | Page | Create an account, log in | 1 ✅ |
| POST | `/logout` | Redirect | Log out | 1 ✅ |
| GET | `/account` | Page | Profile, equipment, injuries, body measurements | 1 ✅ |
| POST | `/account/profile` | Redirect | Save wall type and equipment | 1 ✅ |
| POST | `/account/injuries`, `/account/injuries/{index}/delete` | Redirect | Add or remove an injury | 1 ✅ |
| POST | `/account/body`, `/account/units` | Redirect | Save measurements; switch metric/imperial | 1 ✅ |
| POST | `/account/delete` | Redirect | Delete account and all data (email typed to confirm) | 1 ✅ |
| GET, POST | `/walls` | Page / Redirect | List walls; upload a wall photo (name, kind, photo; metadata stripped, F8.8) | 2 ✅ |
| GET | `/walls/{id}` | Page | Wall photo with its holds, scale and angle, problems | 2 ✅ |
| GET | `/walls/{id}/photo` | JPEG | The stored (stripped) photo, owner only | 2 ✅ |
| POST | `/walls/{id}/scale` | Redirect | Reference line (two points, 0–1 coordinates) and its length in cm or inches (user's units) | 2 ✅ |
| POST | `/walls/{id}/angle` | Redirect | Wall angle in degrees from vertical (−45 slab to 90 roof) | 2 ✅ |
| POST | `/walls/{id}/delete` | Redirect | Delete a wall, its holds, problems and photo | 2 ✅ |
| POST | `/walls/{id}/problems` | Redirect | New problem (name, optional hold colour) | 2 ✅ |
| GET | `/problems/{id}` | Page | Hold editor | 2 ✅ |
| POST | `/problems/{id}/detect` | Partial | Detect holds of the problem's colour and add them; without a colour (gym or home wall), find every hold (stage 3). Only inside the wall's sections, if it has any | 2 ✅, 3 |
| POST | `/problems/{id}/holds` | Partial | `action=add` (x, y) · `toggle` (hold_id: in or out of the problem) · `start` / `top` (hold_id: toggle role) | 2 ✅ |
| POST | `/problems/{id}/delete` | Redirect | Delete a problem | 2 ✅ |
| POST | `/walls/{id}/sections` | Redirect | New wall section: four corners (x1..y4, 0–1, any order) and optional width and height in cm or inches ([ADR 009](../decisions/009-wall-sections-perspective-and-finding-all-holds.md)) | 3 |
| POST | `/walls/{id}/sections/{section_id}/delete` | Redirect | Delete a section | 3 |
| GET | `/walls/{id}/sections/{section_id}/flat` | JPEG | The section with perspective corrected | 3 |
| POST | `/problems/{id}/attempts` | Redirect | Upload an attempt video (streamed); conversion, quality check and registration run in the background ([ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)) | 3 |
| GET | `/attempts/{id}` | Page | Status; when ready: video with the problem's holds overlaid, quality result, registration | 3 |
| GET | `/attempts/{id}/status` | Partial | Processing status, polled by HTMX every 2 s until ready or failed | 3 |
| GET | `/attempts/{id}/video` | MP4 | The converted video; answers Range requests (206) so the browser can seek | 3 |
| GET | `/attempts/{id}/frame` | JPEG | Background frame (the wall without the climber) | 3 |
| POST | `/attempts/{id}/sections/{section_id}/corners` | Redirect | Manual registration: the section's four corners tapped on the background frame | 3 |
| POST | `/attempts/{id}/delete` | Redirect | Delete a video, its frame and derived data | 3 |
| GET | `/analyses/{id}/status` | Partial | Analysis progress (polled by HTMX) | 4 |
| GET | `/analyses/{id}` | Page | Skeleton, moves, tips with timestamps | 4–5 |
| POST | `/tips/{id}/rating` | Partial | Rate a tip | 5 |
| GET, POST | `/plans`, `/plans/{id}` | Page | Build and view a plan | 6 |
| POST | `/sessions/{id}/done` | Partial | Log a session | 6 |
| GET | `/guide/filming` | Page | How to film an attempt (F3.1, written guidance in place of an in-camera frame) | 3 |

## Typical flow

```mermaid
sequenceDiagram
    actor U as Climber (browser)
    participant R as routes
    participant S as services
    participant J as background task
    U->>R: POST /problems/{id}/attempts (video, streamed)
    R->>S: attempts.upload(owner, problem, stream)
    S-->>R: attempt (processing)
    R-->>U: 303 to /attempts/{id}
    R->>J: attempts.process(owner, attempt)
    Note over J: convert (ffmpeg) → quality checks → background frame → registration
    loop every 2 s until ready or failed
        U->>R: GET /attempts/{id}/status (HTMX)
        R-->>U: status partial
    end
    U->>R: GET /attempts/{id}/video (Range)
    R-->>U: 206 partial content
    Note over U,J: Stage 4 adds the analysis job after a ready attempt that passed its quality check
```
