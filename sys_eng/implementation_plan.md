# Implementation Plan

Status: **Draft, for team review** · Covers the prototype in detail, later releases in outline

Sources: [PRD](PRD.md), [functional breakdown](architecture/functional_breakdown.md), [structure plan](diagrams/structure.md), [tech stack](architecture/tech_stack.md), ADRs [001](decisions/001-local-server-web-ui-for-prototype.md), [002](decisions/002-accounts-and-phased-security.md), [003](decisions/003-llm-and-learned-model-use.md)

## How the plan is organised

- The work is split into **stages**. Each stage is one version (`v0.<stage>`), tracked in `sys_eng/todo.md` while active and archived in `sys_eng/archive/` when done ([Developer's Guide §9](developers_guide.md#91-stages)).
- Stages build bottom-up: each one adds a layer the next depends on, and each ends with something a user can actually try.
- Stages 0–5 build the prototype and end at the **prototype gate** (PRD release plan). Stages 6–8 complete the core loop and prepare the private beta. Stages 9 onward are planned in outline only and will be detailed when they're closer.

```mermaid
flowchart LR
    S0[0 Foundations] --> S1[1 Accounts and body profile]
    S1 --> S2[2 Walls and problems]
    S1 --> S3[3 Video intake]
    S2 --> S4[4 Pose and movement]
    S3 --> S4
    S4 --> S5[5 Faults and tips]
    S5 --> G1{{Prototype gate}}
    G1 --> S6[6 Training plans and logging]
    S6 --> S7[7 MVP extensions]
    S7 --> S8[8 Private beta readiness]
    S8 --> G2{{Beta gate}}
    G2 --> S9[9 Production security and platform]
    S9 --> S10[10 MVP launch]
    S10 --> R2[Release 2]
    R2 --> R3[Release 3]
```

## Steps in every stage

Every stage runs the same steps. Only what's specific to each stage is listed in the stage sections.

1. **Kickoff** ([Developer's Guide §9](developers_guide.md#91-stages)):
   - confirm the stage's requirements have IDs in the PRD;
   - resolve the [issues](risks_and_issues.md#issues) needed by this stage and review its [risks](risks_and_issues.md#risks);
   - write **failing acceptance tests** for them, tagged with `@pytest.mark.req`;
   - baseline the diagrams the stage touches;
   - write any ADRs listed for the stage;
   - put the stage's tasks in `todo.md`.
2. **Build** bottom-up through the layers, each task on its own branch with a reviewed pull request.
3. **Quality gate:** ruff, mypy, pytest with 90% coverage; contract tests if a Protocol changed; e2e tests if the UI changed.
4. **Evaluate:** for stages that change detection or analysis, run the evaluation set and record the results.
5. **Update the user manual** ([docs/user_manual.md](../docs/user_manual.md)): describe the new features in user terms, update the "what you can do now" summary, and add the stage's **Try it** scenarios (listed below) so anyone can check the features built so far. Mark anything that's a prototype limitation.
6. **Demo** the Try it scenarios to the team on a fresh database. They double as the e2e test scenarios.
7. **Close:** check requirement test coverage (`pytest --collect-only -q -m req`), update the PRD and README if anything changed, update the [risks and issues register](risks_and_issues.md), and archive the version.

---

## Prototype

### Stage 0 — Foundations (v0.0)

**Goal:** a running, empty application with the project's rules enforced from the first commit, and the evaluation data collection started.

| Area | Work |
|---|---|
| Decisions to settle first | Stage 0 issues in the [register](risks_and_issues.md#issues): I-01 requirement ID format, I-02 derived functions, I-03 fewer than 3 tips, I-16 P1 scope, I-17 evaluation video storage (all resolved at the stage 0 kickoff); `vision/` and `storage/` packages in the structure plan. ADRs: frontend approach (Jinja2 + HTMX), pose model (MediaPipe), hold detection method (colour segmentation) |
| Baselines | Agree [structure.md](diagrams/structure.md); draft `interfaces.md`, `database.md`, `pipeline.md`, `api.md` in `sys_eng/diagrams/` |
| Tooling | Ruff, mypy and pytest settings in `pyproject.toml`; `.pre-commit-config.yaml`; Playwright browser; `scripts/log_check.sh` |
| App skeleton | `create_app()`, settings (`PORT`, `HOST`, `DATA_DIR`, `LOG_*`, `LLM_PROVIDER=none`, `EVAL_DATA_DIR`), logging setup, SQLite connection, base template, health endpoint, smoke tests |
| Evaluation data | Consent form for test climbers; label file schema (`evaluation/schema.py`); start collecting test videos (indoor, home wall, outdoor) and labelling them. This runs alongside stages 1–4 |
| User manual | Create [docs/user_manual.md](../docs/user_manual.md): what Spotter is, prototype warning (trusted machine only, test climbers only), how to start the server |

**Try it:**
- Start the server and open the home page in a browser.
- Open the health endpoint and see that the app and database are up.

**Exit:** quality gate passes on an empty app; the baselines are agreed; at least a handful of consented test videos are collected.

### Stage 1 — Accounts and body profile (v0.1)

**Goal:** several people can use one server, each seeing only their own data, with the security seams from ADR 002 in place.

| Area | Work |
|---|---|
| Requirements | REQ-ACC-001, REQ-ACC-002, REQ-ACC-003, REQ-ACC-004, REQ-BODY-001; REQ-ACC-005 via an admin command only |
| Functions | F1.1–F1.7, F1.8 (admin command), F1.9, F8.4 |
| Decisions | [ADR 007](decisions/007-authentication-argon2-server-side-sessions.md): email + password, Argon2id, server-side sessions; metric or imperial units per user; equipment checklist and structured injuries (taken at the stage 1 kickoff) |
| Build | User, Profile and BodyProfile tables; password hashing and session login; owner-scoped `Repository`; `MediaStore` interface with filesystem implementation and `open_for_analysis` window; account deletion that removes all records and files; `scripts/manage.py` (create user, reset password); a startup warning that the prototype isn't secure |
| Tests | Wrong-user access is refused for every endpoint; deleting an account leaves nothing behind |
| User manual | Creating an account, logging in and out, editing your profile and body measurements, deleting your account |

**Try it:**
- Sign up, log out, and log back in.
- Fill in your wall type, equipment, injuries and height; change your height later and see it saved.
- Create a second account in another browser and check that neither account can see the other's profile.
- Delete the second account and check that you can no longer log in with it.

**Exit:** acceptance tests for REQ-ACC-001–004 and REQ-BODY-001 pass, including the wrong-user tests.

### Stage 2 — Walls and problems (v0.2)

**Goal:** a user can define a problem on a wall photo, with holds, start and top, scale and angle.

| Area | Work |
|---|---|
| Requirements | REQ-WALL-001, REQ-WALL-002, REQ-WALL-006 (manual path), REQ-WALL-005 |
| Functions | F2.1–F2.4, F2.9, F2.11–F2.13 (manual first), F8.8 |
| Build | Photo upload with location metadata stripped; colour-based hold detection behind `HoldDetector`; hold editor (tap to add/remove, mark start and top); the same editor without colour detection for outdoor or unmarked walls; scale tool (draw a line, enter its length) and wall-angle entry |
| Evaluate | Hold detection against labelled wall photos: share of holds found, number of corrections needed |
| User manual | Photographing a wall, picking a problem by colour, fixing holds, tagging holds by hand outdoors, setting scale and angle, and tips for good wall photos |

**Try it:**
- Upload a photo of a gym wall, tap a colour, and see the matching holds highlighted.
- Remove a wrongly detected hold, add a missed one, and mark the start and top holds.
- Draw a line over something of known length (e.g. a 1 m tape), enter its length, and set the wall angle.
- Upload a photo of an outdoor boulder and tag its holds by hand.
- Check that a photo taken with location services on no longer contains GPS data after upload.

**Exit:** acceptance tests pass; hold-detection results recorded.

### Stage 3 — Video intake (v0.3)

**Goal:** walls are measured in their own plane and home walls work, then attempt videos can be uploaded, played in the browser, checked for quality and linked to their problem.

Stage 3 has two parts, built in this order: **wall sections and detection** (added 30 Nov 2026 after testing stage 2 on real home-wall photos), then **video intake**.

| Area | Work |
|---|---|
| Requirements | REQ-WALL-007, REQ-WALL-008; REQ-VID-001 (browser upload; written filming guidance instead of an in-camera frame), REQ-VID-008, REQ-VID-009 |
| Functions | F2.14, F2.15; F3.1 (guidance page), F3.2, F3.3, F3.4, F8.3, F8.8 |
| Decisions | ADR (amends ADR 008): how holds and scale are stored once walls have sections: photo coordinates plus each section's perspective correction, or flattened coordinates. Wall-section corners optionally carry the section's real width and height as a scale source |
| Build: walls | Wall-section tool (tap four corners per flat section; one perspective correction per section); hold detection only inside sections; colour-blind "find all holds" detector for home walls behind `HoldDetector`; the editor and scale tool working with sections |
| Build: video | Upload with ffmpeg conversion to H.264 MP4 and a fixed frame rate; quality checks (climber in frame, lighting, camera movement); registering wall holds into the video frames; filming guidance page; delete a video and everything derived from it; analysis runs as a background job with a status display |
| Evaluate | Hold detection on labelled home-wall photos with sections, against the stage 2 results (share of holds found, corrections) |
| User manual | Marking wall sections; finding every hold on a home wall; how to film an attempt (distance, angle, whole problem in view), uploading, what quality warnings mean, deleting videos |

**Try it:**
- Upload a photo of a home wall taken at an angle, tap the corners of each flat section, and see it straightened.
- On a home wall, find all holds and check that nothing outside the wall (brick, sky, grass) is picked up.
- Upload an iPhone `.mov` and check that it plays in the browser.
- Upload a dark or badly framed video and read the quality warning.
- Open a video and see the problem's holds drawn in the right places on the video.
- Delete a video and check that it's gone from your list.

**Exit:** acceptance tests pass; home-wall detection results recorded; registration checked on the test videos.

### Stage 4 — Pose and movement (v0.4)

**Goal:** the analysis pipeline turns a video into a skeleton, contacts and moves, and the team can inspect them.

| Area | Work |
|---|---|
| Requirements | REQ-VID-002 |
| Functions | F4.1–F4.4; shared body model (pose sanity checks, reach metrics); F1.10 default proportions scaled by height |
| ADR / baselines | Baseline `pipeline.md`; confirm the pose model choice with real test videos |
| Build | `PoseEstimator` interface with MediaPipe implementation; keypoint smoothing; contact timeline; move segmentation; metrics in real and body-relative units; skeleton overlay and move timeline view |
| Evaluate | Evaluation harness (`evaluation/evaluate.py`): contacts and moves against labels |
| User manual | What the analysis view shows (skeleton, contacts, moves) and what affects its accuracy |

**Try it:**
- Upload an attempt and watch it with the skeleton drawn over the climber.
- Step through the move timeline and see which hand or foot moved on each move.
- See a reach shown as a percentage of your arm span.

**Exit:** contact and move detection meet a target agreed at kickoff on the evaluation set.

### Stage 5 — Faults and tips (v0.5)

**Goal:** the core value: up to 5 confident, timestamped tips per attempt.

| Area | Work |
|---|---|
| Requirements | REQ-VID-003, REQ-VID-004 |
| Functions | F4.5, F4.6, F5.1–F5.5 |
| Build | The five MVP fault rules from the fault catalogue; confidence scoring; ranking and filtering; tip templates; tips view with jump-to-timestamp; tip rating. Optional: LLM tip wording behind `LanguageModel` with template fallback ([ADR 003](decisions/003-llm-and-learned-model-use.md)) |
| Evaluate | Precision and recall per fault type on the evaluation set; review sessions where experienced climbers rate tips |
| User manual | Reading your tips, jumping to the moment in the video, rating tips, why you sometimes get fewer than 3 tips |

**Try it:**
- Upload an attempt and read your tips in order.
- Tap a tip's timestamp and see the video jump to that moment.
- Rate each tip as useful or not.
- Upload a deliberately poor attempt (e.g. hips held away from the wall) and see the matching tip appear.

**Exit — prototype gate:** tips judged accurate by experienced climbers, backed by the evaluation results (PRD release plan).

---

## Core loop and private beta

### Stage 6 — Training plans and logging (v0.6)

**Goal:** tips turn into a plan the user can follow and log.

| Area | Work |
|---|---|
| Requirements | REQ-PLAN-001, REQ-PLAN-002, REQ-PLAN-003, REQ-PLAN-004, REQ-LOG-001 |
| Functions | F6.1–F6.5, F7.1, F7.2, F9.1, F9.2 (text first) |
| Build | Exercise library in YAML, tagged by focus, muscle group, category, equipment and contraindications; mapping faults to focuses; equipment and injury filters (no finger loading); session scheduling over 2–4 weeks; warm-up block; plan and session-log views; plan progress on Home. Optional: injury intake from free text with a local LLM, confirmed by the user |
| User manual | Building a plan, how equipment and injuries shape it, following sessions, logging them, safety notes |

**Try it:**
- From an analysis, tap "Build my training plan" and look through the weeks.
- Untick an item of equipment in your profile, rebuild the plan, and check no exercise needs it.
- Add a shoulder injury and check that the plan avoids loading it.
- Mark a session done and see the progress bar on Home move.

**Exit:** acceptance tests pass; plans reviewed by an experienced climber or coach for safety.

### Stage 7 — MVP extensions (v0.7)

**Goal:** the remaining P1 features of the MVP.

| Area | Work |
|---|---|
| Requirements | REQ-PLAN-005, REQ-LOG-002, REQ-WALL-003, REQ-WALL-009, REQ-WALL-010; REQ-WALL-006 automatic estimates (optional) |
| Functions | F6.6, F7.3, F2.5, F2.16, F2.17; F2.11–F2.12 automatic (optional) |
| Build | Workouts generated when the session starts, from current focuses (seeded random source); comparing tips across attempts on the same problem; saving a home wall for reuse; saved personal scale references (e.g. a water bottle) to pick in the scale tool; setting the detection colour by tapping a hold or with a colour picker. Optional: finding a saved reference in the photo automatically; automatic scale and angle estimates (bolt spacing, body, edge lines) alongside the manual path; LLM "why this workout" explanation; tap-to-outline holds with SAM behind `Segmenter` |
| Evaluate | If automatic scale is built: scale error against walls of known size |
| User manual | Fresh workouts, comparing attempts, saving your home wall, saved scale references, picking a colour from a hold (and automatic scale, if built) |

**Try it:**
- Open the same planned session twice (on different days or after resetting it) and see different exercises matching the same focus.
- Upload a second attempt on a problem and see which tips have improved.
- Save your home wall, then start a new analysis on it without re-taking the photo.
- Save your water bottle as a scale reference, stand it against a new wall, and set the scale by picking it.
- Tap a teal hold to set a problem's colour and see its holds detected.

### Stage 8 — Private beta readiness (v0.8)

**Goal:** a small group of gym, home-wall and outdoor climbers can use the full loop on a trusted server. (Outdoor problems use hand-tagged holds in the MVP.)

| Area | Work |
|---|---|
| Build | Collecting the success metrics (tip ratings, hold corrections, second upload within 14 days, sessions completed); accessibility pass (labels, contrast 4.5:1, 44 px targets); full e2e suite from the Try it scenarios; performance measurement against the target set after prototyping; backup and restore of the data folder |
| Operations | Beta consent and data handling for testers; feedback channel |
| User manual | Complete walk-through of the core loop; FAQ; known limitations; how to give feedback |

**Try it:**
- As a new user, follow the manual from sign-up to a logged training session without help.
- Check the metrics page records your tip ratings and sessions.

**Exit — beta gate:** tip usefulness and plan completion meet the targets set from the success metrics (PRD release plan).

---

## Towards the MVP and later releases (outline)

These stages will be broken down in detail when they're next. Each still follows the "steps in every stage" list, including the user manual update and Try it scenarios.

| Stage | Contents | Decisions needed first |
|---|---|---|
| **9 — Production security and platform** | Encryption at rest with per-user keys and decryption only inside the analysis window (F8.5, F8.6); TLS (F8.7); hardened login, email password reset (REQ-ACC-005); audit logging; data-protection compliance (injury history is health data) | ADR: where processing runs for the MVP (device, server or both), superseding ADR 001; ADR: key management |
| **10 — MVP launch** | iOS and Android apps; guided in-camera filming frame (F3.1); onboarding on phone; consent before upload (F8.2) | ADR: mobile framework |
| **Release 2** | System boards with pre-mapped layouts and grade progress; guided workouts (interval timer, rep recording); IRCRA test battery on demand and random spot tests in workouts; fitness stats and wearables; plus the five requirements deferred from the MVP (next section) | Board licensing; finger-safety approach before IRCRA tests 3 and 4 |
| **Release 3** | Move feasibility checks (shared body model + IK, possibly MuJoCo/mink); planning new problems with the body model and feasibility ratings (REQ-BETA-004, F10.6); problem generation; hold repositioning by grid ID; social, sharing and coach review; finger training | ADR: IK/physics library; safety approach for finger training |

### Release 2 — requirements deferred from the MVP

REQ-BODY-002, REQ-VID-005, REQ-VID-006, REQ-VID-007 and REQ-WALL-004 were moved out of the MVP (register I-16). The detail worked out for them is kept here for when release 2 is planned, together with the beta planner (REQ-BETA-001 to REQ-BETA-003, added 1 Dec 2026). Natural groupings: the reference grid fits with system boards (both use grid IDs); body proportions, muscle estimates, problem beta and the beta planner fit with the IRCRA tests and stats as a "measure and compare" theme.

| Area | Work |
|---|---|
| Requirements | REQ-BODY-002, REQ-VID-005, REQ-VID-006, REQ-VID-007, REQ-WALL-004, REQ-BETA-001 – REQ-BETA-003 |
| Functions | F1.10–F1.11 (photo), F4.7, F2.10, F3.5, F3.6, F4.8, F5.6, F5.7, F2.6–F2.8, F10.1–F10.5 |
| Build | Body proportions from a calibration photo; muscle engagement estimate feeding plan focuses; video stabilisation and holds inferred from limb stops (outdoor); problem beta (upload with consent confirmation, analysis with the beta climber's proportions, move matching by holds, reach check against the user's body model, side-by-side playback); bolt-hole grid with IDs and grid editor; beta planner (posable ragdoll on a wall section with IK and joint limits, centre of gravity and base of support, weight share and muscle demand per pose, saved and animated move sequences, starting poses taken from analysed attempts). Build body proportions before problem beta, and the muscle estimate before the beta planner, which reuses it |
| Evaluate | Inferred holds against hand-tagged ones; muscle estimates reviewed by coaches (optionally checked offline with OpenSim); beta reach labels checked with pairs of climbers of different heights on the same problem; grid detection on real walls, checking the grid is the T-nuts the holds are bolted to and not plank screws (spike, 30 Nov 2026); beta planner: poses rebuilt by hand compared with the same moments in analysed attempts (centre of gravity and contacts), and coaches judging whether the balance and muscle readouts match what the move feels like |
| User manual | Calibration photo, muscle engagement view, outdoor analysis without tagging, adding and comparing problem beta (including consent), wall grid and hold IDs, beta planner (posing, reading the balance and muscle view, building and playing a sequence, and its limits) |
| Decisions needed first | ADR: beta planner rendering (2D in the wall plane with a depth control, or 3D with e.g. three.js) and IK approach (in-house SciPy solver or MuJoCo/mink, see tech stack); register I-20 |

**Try it:**
- Take a calibration photo and compare the estimated arm span with your measured one.
- Open an analysis and see which muscle groups each position demanded, and how the plan reflects them.
- Upload an outdoor attempt without tagging holds and confirm the holds the app found.
- Add a video of a taller friend on a problem you've attempted (with their agreement and height), play the two side by side, and find the moves flagged as needing more reach than you have.
- Add a beta video from a climber of similar height and see where your hold sequence or hip position differs.
- Generate a grid on your home wall and describe a problem by hold IDs (e.g. "start D3 + F3, top K18").
- Open a problem in the beta planner, drag the ragdoll's hands and feet onto the start holds, and see where its centre of gravity sits; move the hips towards the wall and watch the balance and muscle readout change.
- Build two betas for the same crux (e.g. a drop knee and a high step), play each as an animation, and compare which muscles they demand.
- Pick a moment in an analysed attempt, open it in the beta planner, and try a different next move from there.

## Risks to the plan

Risks to the plan (evaluation data on the critical path, stage 5 iterations, research-heavy release 2 features) are tracked with the product risks in the [risks and issues register](risks_and_issues.md) (R-12 to R-14).
