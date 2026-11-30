# API Flow

Status: **Partly baselined** · stage 0 and stage 1 routes are built (✅); stage 2 routes baselined at the stage 2 kickoff (30 Nov 2026); the rest stay draft until their stage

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
| GET, POST | `/walls` | Page / Redirect | List walls; upload a wall photo (name, kind, photo; metadata stripped, F8.8) | 2 |
| GET | `/walls/{id}` | Page | Wall photo with its holds, scale and angle, problems | 2 |
| GET | `/walls/{id}/photo` | JPEG | The stored (stripped) photo, owner only | 2 |
| POST | `/walls/{id}/scale` | Redirect | Reference line (two points, 0–1 coordinates) and its length in cm or inches (user's units) | 2 |
| POST | `/walls/{id}/angle` | Redirect | Wall angle in degrees from vertical (−45 slab to 90 roof) | 2 |
| POST | `/walls/{id}/delete` | Redirect | Delete a wall, its holds, problems and photo | 2 |
| POST | `/walls/{id}/problems` | Redirect | New problem (name, optional hold colour) | 2 |
| GET | `/problems/{id}` | Page | Hold editor | 2 |
| POST | `/problems/{id}/detect` | Partial | Detect holds of the problem's colour and add them | 2 |
| POST | `/problems/{id}/holds` | Partial | `action=add` (x, y) · `toggle` (hold_id: in or out of the problem) · `start` / `top` (hold_id: toggle role) | 2 |
| POST | `/problems/{id}/delete` | Redirect | Delete a problem | 2 |
| GET, POST | `/problems/{id}/attempts` | Page | Upload an attempt video | 3 |
| GET | `/attempts/{id}` | Page | Video with holds overlaid; quality result | 3 |
| POST | `/attempts/{id}/delete` | Redirect | Delete a video and its derived data | 3 |
| GET | `/analyses/{id}/status` | Partial | Analysis progress (polled by HTMX) | 3 |
| GET | `/analyses/{id}` | Page | Skeleton, moves, tips with timestamps | 4–5 |
| POST | `/tips/{id}/rating` | Partial | Rate a tip | 5 |
| GET, POST | `/plans`, `/plans/{id}` | Page | Build and view a plan | 6 |
| POST | `/sessions/{id}/done` | Partial | Log a session | 6 |
| GET | `/guide/filming` | Page | How to film an attempt | 3 |

## Typical flow

```mermaid
sequenceDiagram
    actor U as Climber (browser)
    participant R as routes
    participant S as services
    participant J as background job
    U->>R: POST /problems/{id}/attempts (video)
    R->>S: attempts.add(owner, problem, upload)
    S-->>R: attempt (quality pending)
    R-->>U: attempt page
    S->>J: start analysis
    loop every few seconds
        U->>R: GET /analyses/{id}/status (HTMX)
        R->>S: analysis.status(owner, id)
        R-->>U: progress partial
    end
    J-->>S: tips stored
    U->>R: GET /analyses/{id}
    R-->>U: tips page with video seek
```
