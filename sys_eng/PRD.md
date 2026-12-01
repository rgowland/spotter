# Bouldering Training App: PRD

Nov 29, 2026 · @Richard

## Summary

The app turns a video of a bouldering attempt into prioritised movement tips and a short training plan that targets what held the climber back.

**Problem:** boulderers can tell a problem is hard but rarely know why they fail on it. Coaching is expensive and generic training plans ignore the specific problem a climber is trying.

**Product:** a mobile app where the user photographs a wall, picks a problem by hold colour, uploads a video of an attempt, receives timestamped tips, and gets a 2 to 4 week plan of strength, stability and flexibility work.

**Audience:** gym climbers, home-wall climbers and system-board climbers, using the app on their own. See the [mockup](https://claude.ai/artifact/1q18k2G5cyT1o1d3JkoG6Z) for the core screens.

## Goals, non-goals and success metrics

The MVP succeeds if climbers find the tips accurate and useful enough to come back and follow the plan.

**Goals**

- Give each uploaded attempt up to 5 confident tips that are specific to the video and the problem.
- Identify a problem's holds from a photo by colour, with an easy manual fix.
- Turn the tips into a plan with strength, stability and flexibility work the user can actually do with their equipment.

**Non-goals for the MVP**

- Standardised fitness tests and wearable data.
- Setting new problems or recommending hold repositioning.
- Finger (hangboard) training prescriptions.
- Social, sharing and coach features.

**Proposed success metrics** (targets to be set after early testing)

| Metric | What it tells us |
| --- | --- |
| Tip usefulness rating per analysis | Whether the advice is right and specific |
| Share of analyses where the user corrects detected holds | How well hold detection works |
| Users who upload a second video within 14 days | Whether the loop brings people back |
| Planned sessions completed | Whether the plans are realistic |

## Users and use cases

Three groups of boulderers use the app solo, each with a different wall.

| User | Wall | Main use case |
| --- | --- | --- |
| Gym climber | Colour-coded problems that change every few weeks | Understand why a specific problem is not going, and train for it |
| Home-wall climber | Fixed wall with self-set problems | Save the wall once, analyse attempts, get drills to do on it |
| System-board climber | Standard boards such as Moon, Kilter or Tension | Analyse attempts on known layouts and track progress by grade |
| Outdoor boulderer | Natural rock: no colour-coded holds, no bolt holes, variable light, often filmed hand-held | Analyse attempts on an outdoor problem and train for it |

The MVP covers gym walls through colour detection, and home walls by detecting every hold whatever its colour, since a home-wall problem can use holds of any colour (REQ-WALL-008). Outdoor problems are supported by tagging holds by hand (REQ-WALL-005); inferring holds from where the climber's hands and feet stop in the video (REQ-VID-006) follows in release 2. System boards come in a later release once hold layouts and licensing are settled.

## Functional requirements

P0 items are required for the MVP, P1 items should ship if time allows. R2 items were moved to release 2; they stay in this table so their IDs remain stable.

| ID | Requirement | Priority |
| --- | --- | --- |
| REQ-ACC-001 | Create an account and set wall type (gym, home wall, outdoor), equipment and injury history | P0 |
| REQ-ACC-002 | Log in and out; each user can see and change only their own walls, videos, analyses and plans | P0 |
| REQ-ACC-003 | Edit profile details (wall type, equipment, injury history) | P0 |
| REQ-ACC-004 | Delete the account and all of its data (videos, photos, analyses, plans, logs of sessions) | P0 |
| REQ-ACC-005 | Reset a forgotten password | P1 |
| REQ-BODY-001 | Record the climber's height (required), and optionally weight and arm span, and let them update these at any time | P0 |
| REQ-BODY-002 | Estimate the climber's body proportions (limb and segment lengths, ape index) from a calibration photo scaled by their height, with defaults from standard body proportions when no photo is given, and let the user correct them | R2 |
| REQ-WALL-001 | Photograph a wall and detect holds of a chosen colour | P0 |
| REQ-WALL-002 | Add or remove holds manually and mark start and top holds | P0 |
| REQ-WALL-003 | Save a home wall and reuse it for later analyses | P1 |
| REQ-WALL-004 | Optionally generate a reference grid of every potential hold position (bolt holes, occupied or empty), give each a battleship-style ID such as `D7`, and let the user correct it. The grid need not be rectangular (e.g. staggered rows, angled panels, kickers) | R2 |
| REQ-WALL-005 | Define a problem without colour detection by tagging holds by hand on a photo or a video frame (outdoor rock, unmarked walls) | P1 |
| REQ-WALL-006 | Estimate the scale of each wall or problem (pixels to metres) and the wall angle, and let the user correct them, e.g. by drawing a line of known length or entering the angle | P0 |
| REQ-WALL-007 | Mark the flat sections of the wall on the photo (e.g. by tapping each section's corners) and correct the camera's perspective for each, so hold positions, scale and distances are measured in the wall plane; hold detection ignores anything outside the sections | P0 |
| REQ-WALL-008 | Detect every hold on the wall regardless of colour (home walls, where a problem uses holds of any colour), for the user to pick the problem's holds from | P0 |
| REQ-WALL-009 | Save personal scale references (objects the user usually has with them, e.g. a water bottle) with their size, and pick one when setting a wall's scale | P1 |
| REQ-WALL-010 | Set the detection colour by tapping a hold on the photo, or with a colour picker, as well as from the fixed colour list | P1 |
| REQ-VID-001 | Upload or record a video of an attempt, with a guided filming frame | P0 |
| REQ-VID-002 | Estimate body pose and split the attempt into moves | P0 |
| REQ-VID-003 | Detect the movement faults listed below and rank them by impact | P0 |
| REQ-VID-004 | Show up to 5 tips, each linked to a timestamp in the video. Show only tips the system is confident in; when fewer than 3 (or none) qualify, say why rather than lowering the bar | P0 |
| REQ-VID-005 | Estimate from the climber's poses which muscle groups must be engaged to hold each position, and feed the result into the plan | R2 |
| REQ-VID-006 | When no hold map exists (e.g. outdoors), infer the holds used from where the climber's hands and feet stop during the attempt, and let the user confirm or correct them | R2 |
| REQ-VID-007 | Add videos of other climbers on the same problem as "problem beta"; compare the user's attempt with each beta, taking account of the different body proportions of each climber (e.g. flag beta that relies on more reach than the user has) | R2 |
| REQ-VID-008 | Check each uploaded video's quality (climber in frame, lighting, camera movement) and warn the user with the reason when it's too poor to analyse reliably | P0 |
| REQ-VID-009 | Map the problem's holds from the wall photo into the video frames, so contacts with holds can be detected | P0 |
| REQ-BETA-001 | Pose an interactive model of the climber (a "ragdoll" scaled to their body proportions, with realistic joint limits) on a problem's wall photo: drag hands, feet and hips onto holds while the rest of the body follows. A pose can also be started from a moment in an analysed attempt | R2 |
| REQ-BETA-002 | For each pose, show the estimated centre of gravity, how it lines up with the contacts and holds (e.g. over the supporting foot, or outside the base of support), how weight is likely shared between the contacts, and which muscle groups are engaged with their relative demand (same estimate as REQ-VID-005) | R2 |
| REQ-BETA-003 | Build a sequence of poses as a beta for a problem, save and compare several betas per problem, and play a sequence back as an animation showing each move, the limb that moves, and the muscles needed; optionally add a beta's muscle demands to the training plan's focuses | R2 |
| REQ-BETA-004 | Plan a new problem by placing the model on any of the wall's holds, with each move rated *likely / borderline / unlikely* by the move feasibility check | R3 |
| REQ-PLAN-001 | Generate a 2 to 4 week plan from the faults found | P0 |
| REQ-PLAN-002 | Include strength, stability and flexibility exercises with demos, sets, reps and easier or harder variations | P0 |
| REQ-PLAN-003 | Filter exercises by the equipment the user has | P0 |
| REQ-PLAN-004 | Include a warm-up and mobility block in every session | P0 |
| REQ-PLAN-005 | Generate each workout's exercises at the time of use, randomly selected to fit the user's current focuses, equipment and safety constraints | P1 |
| REQ-LOG-001 | Log completed sessions and mark them done | P0 |
| REQ-LOG-002 | Compare tips across later attempts at the same problem | P1 |

**Faults detected in the MVP:** hips away from the wall, arms bent early, late foot placement, hesitation before a move, and feet cutting loose.

## Key user flow

The core flow has four steps, shown as screens in the [mockup](https://claude.ai/artifact/1q18k2G5cyT1o1d3JkoG6Z).

1. **Home:** the user starts a new analysis or opens the current plan.
2. **Pick the problem:** the user photographs the wall, taps a hold colour, corrects the detected holds and confirms the start and top.
3. **Video tips:** the user uploads a video and reviews tips in order, each jumping to its moment in the video.
4. **Training plan:** the user taps "Build my training plan" and follows weekly sessions, logging each one as done.

First-time users also pass through onboarding to set wall type, equipment and injury history before step 2.

## Non-functional requirements

Accuracy and safety matter more than speed for the MVP.

| Area | Requirement |
| --- | --- |
| Accuracy | Show only tips the system is confident in; fewer, surer tips beat a long list |
| Hold detection | Always allow manual correction before analysis runs |
| Performance | Analysis of a typical video returns within a time to be set after prototyping |
| Privacy | Videos stay on the device unless the user consents to upload; users can delete any video and its data. Body measurements are personal data; a calibration photo is deleted once proportions are extracted, unless the user chooses to keep it. Beta videos show other people: the uploader confirms the filmed climber agreed, and beta videos stay private to the uploader's account. Location and device metadata (GPS, time, camera serial) are stripped from uploaded photos and videos (F8.8) |
| Security | Phased ([ADR 002](decisions/002-accounts-and-phased-security.md)). **Prototype:** basic accounts (hashed passwords, session login, per-user data separation), run only on a trusted machine with consenting test climbers. **Final product:** user data encrypted at rest and in transit; videos and derived data decrypted only temporarily, for the duration of an analysis, then wiped; hardened login, audit logging and data-protection compliance (injury history is health data) |
| Safety | Conservative training loads, injury history asked at onboarding, no finger loading prescribed in the MVP |
| Accessibility | Real buttons and labels, text contrast of at least 4.5:1, touch targets of at least 44 px |
| Platforms | iOS and Android, phone screens first |

## Out of scope and later releases

These features are planned but not part of the MVP.

- System-board support with pre-mapped layouts and grade-based progress.
- **Guided workouts:** step the user through each exercise of a workout with an interval timer (work, rest, sets), let them record the reps they actually did, and log the workout automatically.
- **Standardised tests (IRCRA battery), fitness stats and wearable data** feeding a performance profile:
  - The user can run the full IRCRA test battery at any time and record the results.
  - The app also inserts a single, randomly chosen test into a workout from time to time, so progress is tracked without forcing the full battery. Results are compared only with earlier results of the same test.
- Problem generation from wall photos and optional hold repositioning on home walls.
- Finger (hangboard) training, once a safety approach is agreed.
- Social features, sharing, and coach review of videos.

## Dependencies and risks

Video analysis quality is the biggest risk to the product. All risks, with their impact and mitigation, are tracked in the [risks and issues register](risks_and_issues.md#risks).

## Release plan and milestones

Each phase starts only when the gate before it is met. Dates are to be set once the team and budget are known.

1. **Prototype:** hold detection and pose analysis on a small set of test videos. Gate: tips judged accurate by experienced climbers.
2. **Private beta:** full core flow with a small group of gym and home-wall climbers. Gate: tip usefulness and plan completion meet the targets set from the metrics above.
3. **MVP launch:** iOS and Android release with onboarding, plans and session logging.
4. **Release 2:** system boards and the wall reference grid; guided workouts; IRCRA tests and stats; body proportions from photos, muscle engagement estimates, problem beta and outdoor hold inference (REQ-BODY-002, REQ-VID-005, REQ-VID-007, REQ-VID-006, REQ-WALL-004, deferred from the MVP); the beta planner with its posable body model (REQ-BETA-001 to REQ-BETA-003).
5. **Release 3:** wall problem generation, planning new problems with the body model (REQ-BETA-004), hold repositioning, social and coach features.

## Open questions

- [ ] Is a plan generated per problem, or built as a profile across many videos?
- [ ] Does analysis run on the device, on a server, or both? *Prototype: local server with a web interface, no processing on the phone ([ADR 001](decisions/001-local-server-web-ui-for-prototype.md)). Still open for the MVP.*
- [ ] Which system board is the first test case, and what are its licensing terms?
- [ ] Is finger training in or out of the first version, and under what safety rules?
- [ ] What target values should the success metrics have?
- [ ] Is the product free, subscription-based or paid per analysis?
