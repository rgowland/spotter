# Functional and Feature Breakdown

Status: **Draft, for review** · Scope: MVP (PRD of 29 Nov 2026), with later releases listed for context

Sources: [PRD](../PRD.md), [mockup](../resources/design_canvas/README.md), [research report](../research/research_report.md)

This document splits the product two ways:

- **Functional breakdown (Part 1):** *what the system must do*, independent of how it is built or where it runs. Functions are numbered `F<n>.<m>`.
- **Feature breakdown (Part 2):** *what the user gets*, grouped into features and releases, each traced to PRD requirements and to the functions that deliver it.

Parts 1–3 don't say where each function runs. For the **prototype**, [ADR 001](../decisions/001-local-server-web-ui-for-prototype.md) puts all processing on a local server with a web interface; Part 4 shows how the functions split under that decision. Where functions run in the MVP is still open.

---

## Part 1: Functional breakdown

### 1.1 Function tree

```mermaid
flowchart LR
    S[Spotter MVP]
    S --> F1[F1 Manage account and profile]
    S --> F2[F2 Define the problem]
    S --> F3[F3 Capture the attempt]
    S --> F4[F4 Analyse movement]
    S --> F5[F5 Produce feedback]
    S --> F6[F6 Generate training plan]
    S --> F7[F7 Track training]
    S --> F8[F8 Manage data and privacy]
    S --> F9[F9 Manage exercise content]
    S --> F10[F10 Plan beta with a body model]

    F1 --> F1_1[F1.1 Create account]
    F1 --> F1_2[F1.2 Record wall type]
    F1 --> F1_3[F1.3 Record equipment]
    F1 --> F1_4[F1.4 Record injury history]
    F1 --> F1_5[F1.5 Log in and out]
    F1 --> F1_6[F1.6 Edit profile]
    F1 --> F1_7[F1.7 Delete account and data]
    F1 --> F1_8[F1.8 Reset password]
    F1 --> F1_9[F1.9 Record body measurements]
    F1 --> F1_10[F1.10 Estimate body proportions]
    F1 --> F1_11[F1.11 Correct body proportions]

    F2 --> F2_1[F2.1 Acquire wall photo]
    F2 --> F2_2[F2.2 Detect holds by colour]
    F2 --> F2_3[F2.3 Edit holds manually]
    F2 --> F2_4[F2.4 Mark start and top]
    F2 --> F2_5[F2.5 Save and reuse wall]
    F2 --> F2_6[F2.6 Detect potential hold positions]
    F2 --> F2_7[F2.7 Fit reference grid]
    F2 --> F2_8[F2.8 Assign and edit grid IDs]
    F2 --> F2_9[F2.9 Tag holds by hand]
    F2 --> F2_10[F2.10 Infer holds from limb stops]
    F2 --> F2_11[F2.11 Estimate scale]
    F2 --> F2_12[F2.12 Estimate wall angle]
    F2 --> F2_13[F2.13 Correct scale and angle]
    F2 --> F2_14[F2.14 Mark wall sections and correct perspective]
    F2 --> F2_15[F2.15 Detect all holds]
    F2 --> F2_16[F2.16 Sample hold colour]
    F2 --> F2_17[F2.17 Manage saved scale references]

    F3 --> F3_1[F3.1 Guide filming]
    F3 --> F3_2[F3.2 Record or import video]
    F3 --> F3_3[F3.3 Check video quality]
    F3 --> F3_4[F3.4 Register video to wall]
    F3 --> F3_5[F3.5 Stabilise hand-held video]
    F3 --> F3_6[F3.6 Add beta video]

    F4 --> F4_1[F4.1 Estimate pose per frame]
    F4 --> F4_2[F4.2 Detect limb-hold contacts]
    F4 --> F4_3[F4.3 Segment into moves]
    F4 --> F4_4[F4.4 Compute movement metrics]
    F4 --> F4_5[F4.5 Detect faults]
    F4 --> F4_6[F4.6 Score confidence]
    F4 --> F4_7[F4.7 Estimate muscle engagement]
    F4 --> F4_8[F4.8 Analyse beta video]

    F5 --> F5_1[F5.1 Rank faults by impact]
    F5 --> F5_2[F5.2 Filter by confidence]
    F5 --> F5_3[F5.3 Compose tips]
    F5 --> F5_4[F5.4 Link tips to timestamps]
    F5 --> F5_5[F5.5 Collect tip rating]
    F5 --> F5_6[F5.6 Compare attempt with beta]
    F5 --> F5_7[F5.7 Show beta side by side]

    F6 --> F6_1[F6.1 Map faults to training targets]
    F6 --> F6_2[F6.2 Select exercises]
    F6 --> F6_3[F6.3 Apply equipment and safety filters]
    F6 --> F6_4[F6.4 Schedule sessions over 2-4 weeks]
    F6 --> F6_5[F6.5 Add warm-up and mobility block]
    F6 --> F6_6[F6.6 Generate workout at time of use]

    F7 --> F7_1[F7.1 Log completed sessions]
    F7 --> F7_2[F7.2 Show plan progress]
    F7 --> F7_3[F7.3 Compare attempts on a problem]

    F8 --> F8_1[F8.1 Store locally by default]
    F8 --> F8_2[F8.2 Get consent before upload]
    F8 --> F8_3[F8.3 Delete video and derived data]
    F8 --> F8_4[F8.4 Separate each user's data]
    F8 --> F8_5[F8.5 Encrypt data at rest]
    F8 --> F8_6[F8.6 Decrypt only for analysis]
    F8 --> F8_7[F8.7 Protect data in transit]
    F8 --> F8_8[F8.8 Strip location metadata]

    F9 --> F9_1[F9.1 Maintain exercise library]
    F9 --> F9_2[F9.2 Serve exercise demos]

    F10 --> F10_1[F10.1 Pose the body model]
    F10 --> F10_2[F10.2 Start from an attempt pose]
    F10 --> F10_3[F10.3 Compute centre of gravity and balance]
    F10 --> F10_4[F10.4 Show muscle demand per pose]
    F10 --> F10_5[F10.5 Build and play a move sequence]
    F10 --> F10_6[F10.6 Plan a new problem]
```

### 1.2 Functional flow

How data moves between the functions in the core loop:

```mermaid
flowchart TD
    P[(Climber profile<br/>wall type, equipment, injuries,<br/>height, weight, body proportions)]
    W[F2 Define the problem] -->|hold map + scale + wall angle| A
    P -->|segment lengths and masses| A
    V[F3 Capture the attempt] -->|video + wall registration| A[F4 Analyse movement]
    A -->|faults + metrics + confidence + timestamps| FB[F5 Produce feedback]
    FB -->|up to 5 ranked tips| U((Climber))
    FB -->|confirmed faults| PL[F6 Generate training plan]
    A -->|muscle groups needed per pose, F4.7| PL
    P --> PL
    LIB[(F9 Exercise library)] --> PL
    PL -->|2-4 week plan| T[F7 Track training]
    T -->|sessions done| U
    A -.->|later attempt on same problem| T
    PRIV[F8 Data and privacy] -.governs.- V
    PRIV -.governs.- A
```

### 1.3 Function definitions

#### F1 Manage account and profile

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F1.1 | Create account | Sign-up details (username/email, password) | Account with hashed password |
| F1.2 | Record wall type | Gym / home wall / outdoor (system board later) | Wall type on profile |
| F1.3 | Record equipment | Equipment checklist (e.g. pull-up bar, bands, mat) | Equipment set used by F6.3 |
| F1.4 | Record injury history | Injury questionnaire | Injury constraints used by F6.3 |
| F1.5 | Log in and out | Credentials / logout request | Authenticated session, or session ended |
| F1.6 | Edit profile | Changed wall type, equipment or injuries | Updated profile; later plans use it |
| F1.7 | Delete account and data | Confirmed delete request | Account and every record and file it owns removed (uses F8.3) |
| F1.8 | Reset password *(P1)* | Reset request | New password set after verification |
| F1.9 | Record body measurements | Height (required); weight and arm span (optional) | Body measurements on the profile |
| F1.10 | Estimate body proportions *(height-based: MVP; photo: R2)* | Calibration photo (standing, arms out), height; or height alone | Segment lengths, ape index, and segment masses and centres of mass (de Leva 1996 ratios scaled by height and weight). Without a photo: standard proportions scaled by height |
| F1.11 | Correct body proportions | Estimated proportions, user edits (e.g. measured arm span) | Confirmed proportions; user-entered values override estimates |

**Why proportions matter:** the same move is a different problem for climbers with different reach. Proportions are used to:
- turn pixel distances into real or body-relative distances (F4.4), e.g. "hips 40 cm from the wall" or "a reach at 95% of your span";
- supply segment masses and lengths for the muscle engagement estimate (F4.7);
- check pose estimates, since limb lengths should stay constant through a video;
- act as one of the scale sources for the wall (F2.11).

The calibration photo is personal data. It's processed locally and deleted once proportions are extracted, unless the user chooses to keep it.

#### F2 Define the problem

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F2.1 | Acquire wall photo | Camera image | Wall image |
| F2.2 | Detect holds by colour | Wall image, chosen colour | Candidate holds (position, outline, confidence) |
| F2.3 | Edit holds manually | Candidate holds, user taps | Corrected hold set; correction count (success metric) |
| F2.4 | Mark start and top | Corrected hold set, user taps | Hold map with start and top holds |
| F2.5 | Save and reuse wall *(P1)* | Hold map, home wall | Saved wall, selectable in later analyses |
| F2.6 | Detect potential hold positions *(R2)* | Wall image(s) | Candidate bolt-hole positions, empty or occupied; for a hold covering its bolt, the position under the hold |
| F2.7 | Fit reference grid *(R2)* | Candidate positions | One lattice per wall panel, fitted through the positions, including ones missed by detection |
| F2.8 | Assign and edit grid IDs *(R2)* | Fitted grid, user edits | Battleship-style ID for every position (e.g. `D7`, or `2-D7` on panel 2); each detected hold linked to the ID of the position it's bolted to |
| F2.9 | Tag holds by hand *(P1)* | Photo or video frame, user taps | Hold map without colour detection; a tap can be expanded into a hold outline by a segmentation model ([ADR 003](../decisions/003-llm-and-learned-model-use.md)) |
| F2.10 | Infer holds from limb stops *(R2)* | Keypoints from F4.1, stabilised video | Candidate holds where a hand or foot stayed still while bearing weight, for the user to confirm or correct |
| F2.11 | Estimate scale | Wall photo or video, available references (below) | Pixels-per-metre in the wall plane, with a confidence and the source used |
| F2.12 | Estimate wall angle | Wall photo or video, wall type | Wall angle from vertical (e.g. 0° vertical, 30° overhang), with a confidence |
| F2.13 | Correct scale and angle | Estimates, user input | Confirmed scale and angle; a user-drawn reference line of known length, or an entered angle, overrides estimates |
| F2.14 | Mark wall sections and correct perspective | Wall photo, user taps (four corners per flat section) | One perspective correction (homography) per section; the sections also act as the wall outline for detection. One correction per flat section, not per photo, because wide-angle lenses bend straight lines across the frame |
| F2.15 | Detect all holds | Wall image, wall sections | Candidate holds of any colour inside the sections (home walls), for the user to pick the problem's holds from |
| F2.16 | Sample hold colour *(P1)* | Wall image, a tapped hold or a picked colour | A colour range for F2.2 sampled from the real hold under the photo's lighting; covers colours between the fixed ones (teal, salmon, pastels) |
| F2.17 | Manage saved scale references *(P1)* | User's objects and their sizes | Named references (e.g. "my water bottle, 24 cm tall") to pick in the scale tool (F2.13) |

**Scale and wall angle (F2.11–F2.13):** a single phone image has no built-in scale, so the system combines independent sources and shows which one it used:

| Source | Works for | Notes |
|---|---|---|
| User-drawn reference line of known length (e.g. a 1 m mark, a known panel width) | All walls | Most reliable; always offered as the correction |
| Bolt-grid spacing (F2.7) with the known or entered hole spacing | Gym and home walls | Many walls use a regular spacing, but it varies, so the user confirms it |
| The climber's own body, from confirmed proportions (F1.10–F1.11) and pose keypoints | All walls, including outdoor | The body is about 20–40 cm off the wall plane, so it slightly overstates the scale; use it as a cross-check or fallback |
| Known standard dimensions (e.g. plywood panel size, system-board layouts) | Home walls, system boards (later) | |
| A saved personal reference (F2.17), e.g. the user's water bottle | All walls | Must stand against the wall, in its plane, not in front of it; several references in one photo can be averaged |
| The known width and height of a wall section (F2.14) | Home walls | Gives scale everywhere on the flattened section, not just near the reference |

Wall angle matters for the physics (F4.7) and for faults like hips away from the wall. It can be estimated from wall-edge lines and vertical references in the photo, and from the direction the body hangs. But it's error-prone, so it is always shown for the user to confirm or enter. Outdoor rock has no single angle; there the user gives an overall angle, or angles per section.

Distances are reported in body-relative units (e.g. % of arm span) where possible, because those don't depend on the absolute scale being exactly right.

Correction must always be offered before analysis (PRD non-functional requirement for hold detection).

**Outdoor problems (F2.9, F2.10, F3.5):** natural rock has no colour coding and no bolt holes, so colour detection (F2.2) and the reference grid (F2.6–F2.8) don't apply. A problem is defined in one of two ways:
- **Tagged by hand (F2.9):** the user taps holds on a photo or a frame of the video, optionally outlined by a segmentation model.
- **Inferred from the climb (F2.10):** this reverses the normal order. Indoors, holds are known first and contacts are found from them (F4.2). Outdoors, the pose is estimated first (F4.1), then each moment a hand or foot stays still for longer than a threshold is taken as a contact, and the positions where contacts cluster become the holds. The user confirms them before tips are generated.

Outdoor videos are usually hand-held, so the video is stabilised against the rock first (F3.5). Moves where a limb never stops (dynos, smears, campus moves) leave no inferable hold; those positions stay unknown and the related faults are not reported unless the user tags the hold.

**Reference grid approach (F2.6–F2.8, to prototype):**
- **Caution from a spike (30 Nov 2026):** on a real home wall the regular pattern visible in the photo was the screws fixing the planks, not T-nuts, and the holds didn't sit on it. A fitted grid must be checked against where the holds actually are before it is used for IDs or scale.
- **Positions:** empty bolt holes (T-nuts) show as small dark circles in a regular pattern and can be found with blob or circle detection. Occupied positions are hidden under holds; their position is inferred from the hold and the lattice around it.
- **Not necessarily rectangular:** any regular hole pattern, including staggered/offset rows, is a 2D lattice defined by two basis vectors that need not be at right angles. Each panel gets its own lattice, so walls with angled panels, kickers or different hole spacing are covered. A perspective correction (homography) per panel takes out the camera angle. Positions that fit no lattice (irregular drilling) get IDs by nearest-neighbour ordering, or by hand.
- **IDs:** columns as letters and rows as numbers from a fixed corner (e.g. bottom left), with a panel prefix where there's more than one panel. Users can rename the origin, add or remove positions, and fix IDs.
- **Why it matters:** a hold's grid ID is stable even when the photo changes, so it describes problems compactly ("start D3 + F3, top K18"). It also underpins saved home walls (REQ-WALL-003), comparing attempts (REQ-LOG-002), and the release 3 features: problem generation and hold repositioning ("move the crimp from C4 to F9"). System boards (release 2) already use grid IDs, so it gives one model for both.

#### F3 Capture the attempt

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F3.1 | Guide filming | Live camera view, hold map | On-screen frame showing distance, angle, whole problem in view |
| F3.2 | Record or import video | Camera / gallery | Attempt video |
| F3.3 | Check video quality | Attempt video | Pass, or a warning with the reason (climber out of frame, too dark, camera moving) |
| F3.4 | Register video to wall | Attempt video, wall photo, hold map | Hold positions in video frame coordinates |
| F3.5 | Stabilise hand-held video *(R2)* | Attempt video | Frames aligned to the rock or wall, so positions are comparable across the attempt (feature tracking on the background, not the climber) |
| F3.6 | Add beta video *(R2)* | Video of another climber on the same problem; confirmation that the filmed climber agreed; their height (and optionally arm span) if known | Beta video linked to the problem, private to the uploader, location metadata stripped (F8.8) |

F3.3 and F3.4 trace to REQ-VID-008 and REQ-VID-009 (added at the stage 0 kickoff, I-02). They matter because if the video can't be matched to the hold map, contacts and faults like late foot placement can't be found.

#### F4 Analyse movement

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F4.1 | Estimate pose per frame | Attempt video | Body keypoints per frame with per-joint confidence |
| F4.2 | Detect limb-hold contacts | Keypoints, registered holds | Contact timeline: which hand/foot is on which hold, when |
| F4.3 | Segment into moves | Contact timeline | Moves, each with start/end time and the limb that moved |
| F4.4 | Compute movement metrics | Keypoints, contacts, moves, scale, wall angle, body proportions | Per-move metrics in real and body-relative units (see the fault catalogue in 1.4) |
| F4.5 | Detect faults | Metrics | Fault instances (type, move, timestamp, severity) |
| F4.6 | Score confidence | Keypoint confidence, video quality, metric margins | Confidence per fault instance |
| F4.7 | Estimate muscle engagement *(R2)* | Keypoints, contacts, the climber's segment lengths and masses (F1.10), wall angle (F2.12) | Per pose/move: muscle groups that must be engaged to hold it, with relative demand (e.g. core high, shoulder girdle medium) |
| F4.8 | Analyse beta video *(R2)* | Beta video, the beta climber's height/arm span (or estimates), hold map, scale | The beta climber's pose, contacts, moves and metrics, computed with **their** proportions (same pipeline as F4.1–F4.4). Where the problem has no hold map (e.g. outdoors), the beta's limb stops can also supply candidate holds (F2.10) |

**F4.7 approach (to prototype):** treat each held position as a static balance problem. Use body segment masses and centres of mass (de Leva 1996 parameters, as in Low 2005) to find where the body's weight acts relative to the contact points. From that, estimate the torque each joint must resist (inverse statics), then map joints to muscle groups (e.g. shoulder flexion/adduction to lats and shoulder girdle, trunk to core, hip to glutes and adductors). Forces at the holds can't be measured from video, and with several contacts the problem has more unknowns than equations, so the output is an **estimate of relative demand, not a force measurement**. Contact-force assumptions (e.g. how weight splits between hands and feet) must be stated and tested against the evaluation set. The result adds to the plan's targets: muscle groups heavily used on the problem become strength focuses.

**Shared body model:** F4.7 is built on one in-house body model: a skeleton scaled to the climber's proportions (F1.10), with joint limits, contact points on holds, and the wall angle (F2.12). The same model is reused by:
- **pose sanity checks (F4.1):** limb lengths should stay constant and joints within their range, so implausible keypoints are flagged or smoothed;
- **reach metrics (F4.4):** e.g. "this reach is at 95% of your span", computed from the reach envelope, with no inverse kinematics needed;
- **move feasibility checks (release 3, see 2.2):** inverse kinematics plus a balance and joint-torque check, for moves nobody has tried yet.

Keeping it one module means proportions, joint limits and contact handling are defined once.

#### F5 Produce feedback

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F5.1 | Rank faults by impact | Fault instances | Ordered faults |
| F5.2 | Filter by confidence | Ordered faults, threshold | Faults safe to show (fewer, surer tips beat a long list) |
| F5.3 | Compose tips | Faults, problem context | Tip text: what happened and what to do instead |
| F5.4 | Link tips to timestamps | Tips, fault timestamps | Up to 5 tips, each jumping to its moment in the video |
| F5.5 | Collect tip rating | User rating | Tip usefulness rating (success metric) |
| F5.6 | Compare attempt with beta *(R2)* | The user's analysis, a beta analysis, both climbers' proportions | Differences per move: hold and foot sequence, body position (e.g. hips to wall), timing and hesitation. Each beta move labelled *likely to suit you*, *needs more reach than you have* or *you may have an easier option* |
| F5.7 | Show beta side by side *(R2)* | Both videos, matched moves | Playback with the two videos synchronised move by move, holds highlighted |

**Problem beta (F3.6, F4.8, F5.6, F5.7):** comparing with another climber only helps if the differences in their bodies are taken into account:
- **Proportions for both climbers.** The user's come from their profile (F1.9–F1.11). The beta climber's come from the height and arm span the uploader enters, or are estimated from the video using the wall's scale (F2.11), with a lower confidence shown.
- **Compare in comparable units.** The two videos are usually filmed from different positions, so both are mapped onto the wall plane through the hold map and scale. Distances are expressed relative to each climber's body (e.g. % of arm span, hip distance as a share of leg length) rather than raw centimetres.
- **Match moves by holds, not by time.** Moves are aligned by the holds used, so a slower or extra move doesn't throw the comparison out. Where the sequences differ (different holds or order), that difference is itself shown.
- **Check whether the beta suits the user.** For each beta move, the shared body model checks whether the user's reach envelope covers the hand and foot positions used. A tall climber's long reach is flagged as *needs more reach than you have*. Where the user is taller, intermediate holds the beta needed may be skippable, so it can suggest *you may have an easier option*. Full feasibility checks (release 3) would refine this later.
- **Feeding tips:** a beta difference can back up a tip ("the beta climber turned their hip in here"), but only for moves labelled *likely to suit you*.

If fewer than 3 faults pass the confidence filter, the system shows fewer tips (or none) and says why, rather than lowering the threshold (REQ-VID-004; I-03 resolved at the stage 0 kickoff).

#### F6 Generate training plan

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F6.1 | Map faults to training targets | Confirmed faults, muscle demand (F4.7) | The user's current focuses (e.g. body tension, hip mobility, shoulder girdle strength) |
| F6.2 | Select exercises | Targets, exercise library | Candidate exercises by category: strength, stability, flexibility, on-wall drills |
| F6.3 | Apply equipment and safety filters | Candidates, equipment, injury constraints | Allowed exercises; finger loading always excluded in the MVP |
| F6.4 | Schedule sessions | Allowed exercises, plan length 2–4 weeks | Weekly sessions with sets, reps, easier/harder variations |
| F6.5 | Add warm-up and mobility block | Each session | Session with warm-up block first |
| F6.6 | Generate workout at time of use *(P1)* | Session slot, current focuses, equipment, injury constraints, recent workouts | A fresh, randomly selected set of exercises when the user starts the session |

With F6.6, the plan (F6.4) schedules **session slots and focuses** (e.g. "Thursday: stability + hips, 30 min") rather than fixed exercise lists. The exercises are chosen when the user opens the session, randomly within the constraints, avoiding exact repeats of recent workouts. This keeps workouts varied and lets them follow the user's latest analyses.

#### F7 Track training

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F7.1 | Log completed sessions | User marks session done | Session log (success metric: planned sessions completed) |
| F7.2 | Show plan progress | Plan, session log | Progress (e.g. "week 2 of 3", next session) |
| F7.3 | Compare attempts on a problem *(P1)* | Analyses of the same problem over time | Which faults have improved or persisted |

#### F8 Manage data and privacy (cross-cutting)

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F8.1 | Store locally by default | Videos, analyses | On-device storage |
| F8.2 | Get consent before upload | Upload request | Recorded consent, or no upload |
| F8.3 | Delete video and derived data | Delete request | Video, keypoints, faults and tips removed everywhere they are stored |
| F8.4 | Separate each user's data | Every data request, current user | Access only to records and files the user owns; refusal otherwise |
| F8.5 | Encrypt data at rest *(final product)* | User data to store | Data encrypted with a per-user key; keys wrapped by a master key held outside the data store |
| F8.6 | Decrypt only for analysis *(final product)* | Analysis job | Plaintext available only inside the job's decryption window, wiped afterwards; results encrypted before storage |
| F8.7 | Protect data in transit *(final product)* | Any connection | TLS-encrypted traffic |
| F8.8 | Strip location metadata | Uploaded photo or video | File with GPS and device location removed, unless the user opts in to keeping it (matters most for outdoor problems) |

Security is added in phases ([ADR 002](../decisions/002-accounts-and-phased-security.md)). F8.4 is built in the prototype. F8.5–F8.7 are required before the app holds real users' data or leaves a trusted machine. The prototype builds the seams for them: a `MediaStore` interface, and analysis that reads data only through a scoped "open for analysis" window.

#### F9 Manage exercise content (supporting)

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F9.1 | Maintain exercise library | Authored exercise records | Exercises tagged by target, category, equipment, contraindications, difficulty |
| F9.2 | Serve exercise demos | Exercise ID | Demo video and instructions |

#### F10 Plan beta with a body model *(R2; F10.6 R3)*

| ID | Function | Inputs | Outputs |
|---|---|---|---|
| F10.1 | Pose the body model | The climber's proportions (F1.10), joint limits, a wall section with its scale and angle (F2.11–F2.14), the hold map, the limb or hip the user drags | A pose: joint angles and positions in the section plane, with each hand and foot attached to a hold or free; IK keeps attached limbs on their holds and joints within range |
| F10.2 | Start from an attempt pose | An analysed attempt (F4.1, F4.2), a chosen time | The climber's pose and contacts at that moment, fitted to the body model, as a starting pose |
| F10.3 | Compute centre of gravity and balance | Pose, segment masses (de Leva 1996), wall angle | Centre of gravity, its projection along gravity, the base of support formed by the contacts, which contact or hold it lines up with, and an estimated weight share per contact |
| F10.4 | Show muscle demand per pose | Pose, contacts, weight shares (F10.3) | Muscle groups engaged with relative demand, from the same inverse-statics estimator as F4.7 |
| F10.5 | Build and play a move sequence | Ordered poses for a problem | A saved beta (several per problem), animated between poses, with the moving limb and the muscle demand per move; optional muscle focuses for F6.1 |
| F10.6 | Plan a new problem *(R3)* | Poses on any of the wall's holds | A sketched problem (holds, start, top) with each move rated *likely / borderline / unlikely* by the move feasibility check (2.2) |

**F10 approach:** the beta planner is an interactive front end on the shared body model (F4), not a separate model: the skeleton, proportions, joint limits, centre-of-gravity and muscle estimates are the same ones used to analyse videos, so a pose taken from an attempt and a pose built by hand are judged the same way. It works in the plane of a wall section (stage 3), so positions and distances are true and in metres when the section has a size. The photo has no depth, so how far the hips and knees sit off the wall is a control on the model (default: a typical distance for the wall angle), not something measured. Like F4.7, everything is a static estimate: dynamic moves, hold shape and friction aren't modelled, and results are shown as estimates, never as forces or medical advice (register I-20).

### 1.4 Fault catalogue (F4.4 → F4.5 → F5.3 → F6.1)

The five MVP faults, with a *candidate* detection signal for each. The signals are hypotheses to test in the prototype phase, not settled designs. Research links point to [the research report](../research/research_report.md).

| Fault | Candidate signal from pose and contacts | Example tip (from mockup) | Training target | Research basis |
|---|---|---|---|---|
| Hips away from the wall | Hip distance from the wall plane, or from the line between supporting holds, during a reach | "Turn the hip in and drop the knee" | Hip mobility, body tension | Low (2005): Outside Edge keeps the CoM closer to the wall and reduces the gravitational moment (§5–7) |
| Arms bent early | Elbow angle below a threshold while static, before the next move starts | "Hang off a straight arm and let the legs push you up" | Body tension, leg drive | Low (2005): proximal-to-distal leg drive before releasing the hand (§5.3) |
| Late foot placement | Hand leaves a hold before the planned foot reaches its hold | "Place the foot first, then move the hand" | On-wall footwork drills | Low (2005): foot repositioning (phase 2) comes before unweighting the hand (phase 3) |
| Hesitation before a move | CoM speed near zero for longer than a threshold while all contacts are held | *(not in mockup)* | Route reading, commitment drills | Cordier et al.: skilled climbers have smoother, lower-entropy CoM paths (§2.2) |
| Feet cutting loose | Both feet lose contact without being planned, followed by a body swing | *(not in mockup)* | Core tension, stability | Balance on overhangs depends on opposing hand and foot forces (§2.3) |

Wall-plane distance (hips) is hard to get from a single 2D video; the prototype should decide whether a 2D proxy is good enough. This is a key technical risk.

---

## Part 2: Feature breakdown

### 2.1 MVP features

| Feature | User-facing description | PRD requirements | Functions | Mockup screen | Priority |
|---|---|---|---|---|---|
| **FT-1 Onboarding** | Set up account, wall type, equipment, injuries and height (plus optional weight and arm span) before the first analysis | REQ-ACC-001, REQ-BODY-001 | F1.1–F1.4, F1.9 | *(not in mockup)* | P0 |
| **FT-18 Scale and angle** | The app estimates how big the wall is and how steep; you check it and fix it by drawing a line of known length (or picking one of your saved references, e.g. your water bottle) or entering the angle | REQ-WALL-006, REQ-WALL-009 | F2.11–F2.13, F2.17 | 2 Pick the problem *(scale step)* | P0 (saved references: P1) |
| **FT-2 Problem picker** | Photograph the wall, tap a colour (or, on a home wall, see every hold), fix the detected holds, mark start and top | REQ-WALL-001, REQ-WALL-002, REQ-WALL-008, REQ-WALL-010 | F2.1–F2.4, F2.15, F2.16 | 2 Pick the problem | P0 (colour picking from a hold: P1) |
| **FT-20 Wall sections** | Tap the corners of each flat part of the wall; the app straightens the photo so positions and distances are true, and ignores everything outside the wall | REQ-WALL-007 | F2.14 | 2 Pick the problem *(wall step)* | P0 |
| **FT-3 Saved home wall** | Save a home wall once and reuse it | REQ-WALL-003 | F2.5 | — | P1 |
| **FT-16 Outdoor problems** | Analyse an outdoor boulder: tag the holds by hand, or let the app find them from where your hands and feet stopped, then confirm | REQ-WALL-005, REQ-VID-006 | F2.9, F2.10, F3.5, F8.8 | 2 Pick the problem *(outdoor variant)* | P1 (hand tagging); release 2 (inferred holds, REQ-VID-006) |
| **FT-4 Attempt capture** | Record or upload an attempt with a guided filming frame | REQ-VID-001, REQ-VID-008, REQ-VID-009 | F3.1–F3.4 | 1 Home ("Analyse a problem") | P0 |
| **FT-5 Movement analysis** | The system finds moves and faults in the attempt (no UI of its own beyond progress) | REQ-VID-002, REQ-VID-003 | F4.1–F4.6 | — | P0 |
| **FT-6 Video tips** | Up to 5 confident, ranked tips, each jumping to its moment in the video, with a usefulness rating | REQ-VID-004 | F5.1–F5.5 | 3 Video tips | P0 |
| **FT-7 Training plan** | A 2 to 4 week plan of strength, stability and flexibility work that fits the user's equipment, with a warm-up in every session | REQ-PLAN-001 – REQ-PLAN-004 | F6.1–F6.5, F9.1–F9.2 | 4 Training plan | P0 |
| **FT-8 Session log** | Mark sessions done and see plan progress on Home | REQ-LOG-001 | F7.1, F7.2 | 1 Home, 4 Training plan | P0 |
| **FT-9 Attempt comparison** | See which tips have improved across attempts at the same problem | REQ-LOG-002 | F7.3 | 1 Home ("Recent analyses") | P1 |
| **FT-10 Privacy controls** | Videos stay on the phone unless you agree to upload; delete any video and its data | *(NFR only, no ID)* | F8.1–F8.3 | *(not in mockup)* | P0 |
| **FT-11 Account management** | Log in and out, edit your profile, reset your password, delete your account and everything in it; your data is visible only to you | REQ-ACC-002 – REQ-ACC-005 | F1.5–F1.8, F8.4 | *(not in mockup)* | P0 (reset: P1) |
| **FT-14 Fresh workouts** | Each workout is generated when you start it, varied but matched to your current focuses and equipment | REQ-PLAN-005 | F6.6 | 4 Training plan | P1 |
| **FT-12 Data security** *(final product)* | Your data is encrypted, and only decrypted briefly while your video is being analysed | Security NFR | F8.5–F8.7 | — | Before real-user data |

### 2.1a Features deferred to release 2

Moved out of the MVP ([register I-16](../risks_and_issues.md#issues)). Their functions stay in Part 1, marked *(R2)*.

| Feature | User-facing description | PRD requirements | Functions | Mockup screen | Release |
|---|---|---|---|---|---|
| **FT-13 Muscle engagement estimate** | See which muscle groups each position on the problem demands; the plan strengthens them | REQ-VID-005 | F4.7, F6.1 | 3 Video tips *(could add a body map)* | Release 2 |
| **FT-15 Wall reference grid** | Generate a grid of every hold position on the wall (filled or empty) with IDs like `D7`, fix it by hand, and refer to holds by ID | REQ-WALL-004 | F2.6–F2.8 | 2 Pick the problem *(grid overlay option)* | Release 2 |
| **FT-17 Body profile** | Take a calibration photo so the app knows your proportions and reach; check and correct them | REQ-BODY-002 | F1.10, F1.11 | *(not in mockup)* | Release 2 |
| **FT-21 Beta planner** | Pose a ragdoll of yourself on the problem's holds to try out different beta: see where your centre of gravity sits over your holds, which muscles each position works, and play a sequence of moves back as an animation. Later (release 3), sketch a new problem and see which moves are likely to go | REQ-BETA-001 – REQ-BETA-004 | F10.1–F10.6, F6.1 | *(not in mockup)* | Release 2 (planning new problems: release 3) |
| **FT-19 Problem beta** | Add a video of a friend (or anyone who agreed) climbing the same problem; see where your attempt differs, side by side, with moves flagged when their beta needs more reach than you have | REQ-VID-007 | F3.6, F4.8, F5.6, F5.7 | 3 Video tips *(beta tab)* | Release 2 |

### 2.2 Later-release features (from the PRD, not broken down further)

| Release | Feature | New or extended functions |
|---|---|---|
| 2 | System-board support with pre-mapped layouts and grade progress | F2 gains "select board layout" in place of colour detection; F7 gains grade tracking |
| 2 | **Guided workouts:** step through each exercise with an interval timer (work, rest, sets) and record the reps actually done; the workout is logged automatically | New functions: "Run workout" (timer, prompts) and "Record performance" (reps, holds, time); extends F7.1 from "mark done" to detailed logging |
| 2 | **Standardised tests** ([IRCRA battery](../research/research_report.md#9-ircra-test-battery)): run the full battery at any time and record results; the app also inserts a single random test into a workout now and then to track progress without the full battery | New functions: "Run test battery", "Schedule spot tests" (inserted by F6.6, after the warm-up while the user is fresh), "Track test results over time" (each test compared only with its own history), feeding F6.1 alongside faults |
| 2 | Fitness stats and wearable data | Extend "Assess physical capacity" and the performance profile |
| 3 | Problem generation and hold repositioning on home walls | New functions: "Generate problems" using F2's hold map, and "Suggest hold moves" expressed as grid IDs (F2.8), e.g. from `C4` to `F9`. Both depend on "Check move feasibility" (next row) |
| 3 | **Move feasibility checks** | New function "Check move feasibility": for a proposed move, fix the other contacts, solve inverse kinematics for the moving limb with the climber's proportions and joint limits, then check balance and joint torques against rough strength limits (reusing the F4.7 body model). The result is *likely / borderline / unlikely*, not yes/no: static checks can't judge dynamic moves (dynos, deadpoints), and hold friction and shape aren't known. Later, it could also suggest alternative beta |
| 3 | Finger (hangboard) training | Removes the F6.3 finger-loading exclusion, once a safety approach is agreed |
| 3 | Social, sharing, coach review | New functions for sharing and review; extends F8 consent |

### 2.3 Feature map

```mermaid
flowchart LR
    subgraph Onboard[First run]
        FT1[FT-1 Onboarding]
    end
    subgraph Loop[Core loop]
        FT2[FT-2 Problem picker] --> FT4[FT-4 Attempt capture] --> FT5[FT-5 Movement analysis] --> FT6[FT-6 Video tips] --> FT7[FT-7 Training plan] --> FT8[FT-8 Session log]
    end
    FT1 --> FT2
    FT3[FT-3 Saved home wall P1] -.-> FT2
    FT8 -.->|next attempt| FT4
    FT6 -.-> FT9[FT-9 Attempt comparison P1]
    FT10[FT-10 Privacy controls] -.applies to.- FT4
    FT10 -.applies to.- FT5
    FT11[FT-11 Account management] -.applies to.- Loop
    FT12[FT-12 Data security, final product] -.applies to.- Loop
```

---

## Part 3: Traceability, requirement → function

| PRD ID | Priority | Functions | Feature |
|---|---|---|---|
| REQ-ACC-001 | P0 | F1.1, F1.2, F1.3, F1.4 | FT-1 |
| REQ-ACC-002 | P0 | F1.5, F8.4 | FT-11 |
| REQ-ACC-003 | P0 | F1.6 | FT-11 |
| REQ-ACC-004 | P0 | F1.7, F8.3 | FT-11 |
| REQ-ACC-005 | P1 | F1.8 | FT-11 |
| REQ-BODY-001 | P0 | F1.9 | FT-1 |
| REQ-BODY-002 | R2 | F1.10, F1.11 | FT-17 |
| REQ-WALL-001 | P0 | F2.1, F2.2 | FT-2 |
| REQ-WALL-002 | P0 | F2.3, F2.4 | FT-2 |
| REQ-WALL-003 | P1 | F2.5 | FT-3 |
| REQ-WALL-004 | R2 | F2.6, F2.7, F2.8 | FT-15 |
| REQ-WALL-005 | P1 | F2.9 | FT-16 |
| REQ-WALL-006 | P0 | F2.11, F2.12, F2.13 | FT-18 |
| REQ-WALL-007 | P0 | F2.14 | FT-20 |
| REQ-WALL-008 | P0 | F2.15 | FT-2 |
| REQ-WALL-009 | P1 | F2.17, F2.11 | FT-18 |
| REQ-WALL-010 | P1 | F2.16, F2.2 | FT-2 |
| REQ-VID-001 | P0 | F3.1, F3.2 | FT-4 |
| REQ-VID-008 | P0 | F3.3 | FT-4 |
| REQ-VID-009 | P0 | F3.4 | FT-4 |
| REQ-VID-002 | P0 | F4.1, F4.2, F4.3 | FT-5 |
| REQ-VID-003 | P0 | F4.4, F4.5, F4.6, F5.1 | FT-5 |
| REQ-VID-004 | P0 | F5.2, F5.3, F5.4 (+ F5.5 for metrics) | FT-6 |
| REQ-VID-005 | R2 | F4.7, F6.1 | FT-13 |
| REQ-VID-006 | R2 | F2.10, F3.5 | FT-16 |
| REQ-VID-007 | R2 | F3.6, F4.8, F5.6, F5.7 | FT-19 |
| REQ-BETA-001 | R2 | F10.1, F10.2 | FT-21 |
| REQ-BETA-002 | R2 | F10.3, F10.4 | FT-21 |
| REQ-BETA-003 | R2 | F10.5, F6.1 | FT-21 |
| REQ-BETA-004 | R3 | F10.6 | FT-21 |
| *Privacy NFR (location)* | — | F8.8 | FT-16 |
| REQ-PLAN-001 | P0 | F6.1, F6.4 | FT-7 |
| REQ-PLAN-002 | P0 | F6.2, F6.4, F9.1, F9.2 | FT-7 |
| REQ-PLAN-003 | P0 | F6.3 | FT-7 |
| REQ-PLAN-004 | P0 | F6.5 | FT-7 |
| REQ-PLAN-005 | P1 | F6.6 | FT-14 |
| REQ-LOG-001 | P0 | F7.1, F7.2 | FT-8 |
| REQ-LOG-002 | P1 | F7.3 | FT-9 |
| *Privacy NFR* | — | F8.1, F8.2, F8.3 | FT-10 |
| *Security NFR* | — | F8.4 (prototype); F8.5, F8.6, F8.7 (final product) | FT-11, FT-12 |
| *Safety NFR* | — | F1.4, F6.3 | FT-1, FT-7 |
| *Accuracy NFR* | — | F4.6, F5.2 | FT-5, FT-6 |

Every P0 requirement maps to at least one function, and every function traces back to a requirement, an NFR or a PRD risk mitigation.

---

## Part 4: Prototype allocation (ADR 001)

For the proof-of-principle prototype, the phone is only a camera. Videos and wall photos are copied to the computer and uploaded through the browser. The browser handles display and input only; all processing and storage is on the local server.

```mermaid
flowchart LR
    Phone[Phone camera<br/>no app, no processing] -->|copy files| Browser
    subgraph Browser[Web interface: browser]
        UI1[Upload photo and video]
        UI2[Hold editor: tap to add or remove, mark start and top]
        UI3[Tips view with video seek]
        UI4[Plan and session log views]
    end
    subgraph Server[Local server: Python]
        S2[F2.2 Hold detection]
        S3[F3.3 Quality check, F3.4 Registration]
        S4[F4 Movement analysis]
        S5[F5 Feedback]
        S6[F6 Plan generation]
        S7[F7 Tracking]
        DB[(Local files and database)]
    end
    Browser <-->|HTTP on localhost| Server
```

| Function | Prototype | Where | Notes |
|---|---|---|---|
| F1.1, F1.5 Create account, log in/out | Built (basic) | Server; browser forms | Hashed passwords and a session cookie; no email verification, rate limiting or MFA ([ADR 002](../decisions/002-accounts-and-phased-security.md)) |
| F1.2–F1.4, F1.6 Profile | Built | Server stores; browser form | One profile per account |
| F1.7 Delete account | Built | Server | Removes all of the user's records and files |
| F1.8 Reset password *(P1)* | Simplified | Server | Admin resets it from the command line; no email flow |
| F1.9 Body measurements | Built | Browser form, server stores | Part of onboarding |
| F1.10, F1.11 Body proportions *(photo estimate: R2)* | Simplified | Server | Start with standard proportions scaled by height plus user correction; photo-based estimation exploratory |
| F2.1 Acquire wall photo | Changed | Browser upload | Taken with the phone camera, uploaded as a file |
| F2.2 Detect holds | Built | Server | |
| F2.3, F2.4 Edit holds, mark start/top | Built | Browser UI, server stores | Edits are sent to the server |
| F2.5 Save wall *(P1)* | Optional | Server | |
| F2.6–F2.8 Reference grid *(R2)* | Optional exploration | Server / notebooks | Try hole detection and lattice fitting on photos of real walls; the grid editor UI can wait |
| F2.9 Tag holds by hand *(P1)* | Built | Browser UI (reuses the hold editor), server stores | Cheap: same editor without colour detection; segmentation-assisted outlining optional |
| F2.10 Infer holds from limb stops *(R2)* | Optional exploration | Server / notebooks | Try on outdoor and indoor test videos; indoor videos give ground truth to check against |
| F3.5 Stabilise video *(R2)* | Optional exploration | Server | Needed before F2.10 works on hand-held footage |
| F2.11–F2.13 Scale and angle | Built (manual first) | Browser tool to draw a reference line and enter the angle; server stores | Automatic estimates (bolt grid, body, edge lines) exploratory; the manual path always works |
| F3.1 Guide filming | Changed | Written guidance page | An in-camera frame isn't possible with a browser upload |
| F3.2 Record or import video | Changed | Browser upload | |
| F3.3, F3.4 Quality check, registration | Built | Server | More important now that filming isn't guided |
| F4.1–F4.6 Analyse movement | Built | Server | The main thing the prototype tests |
| F4.7 Muscle engagement *(R2)* | Optional exploration | Server / notebooks | Try the inverse-statics approach on test videos; not needed to pass the gate |
| F5.1–F5.4 Feedback | Built | Server composes; browser displays | Video seek happens in the browser |
| F5.5 Tip rating | Built | Browser input, server stores | Feeds the prototype gate ("tips judged accurate") |
| F6.1–F6.5 Plan generation | Built (basic) | Server | Can stay simple; the gate is about tips |
| F6.6 Workout at time of use *(P1)* | Optional | Server | Cheap to build once the exercise library is tagged; affects how plans are stored |
| F7.1, F7.2 Log and progress | Optional | Server | Not needed to pass the prototype gate |
| F7.3 Compare attempts *(P1)* | Not built | — | |
| F3.6, F4.8, F5.6, F5.7 Problem beta *(R2)* | Not built | — | Release 2; needs the analysis pipeline, body proportions (REQ-BODY-002) and scale first |
| F8.1 Store locally | Met by design | Server | Data never leaves the machine |
| F8.2 Consent to upload | Not built | — | No remote upload exists |
| F8.3 Delete data | Built | Server | Simple delete per video and its derived data |
| F8.4 Separate users' data | Built | Server data-access layer | Every query and file access is scoped to the owner |
| F8.8 Strip location metadata | Built | Server, on upload | Simple and cheap; do it from the start |
| F8.5–F8.7 Encryption at rest, decrypt only for analysis, TLS | Not built, but seams built | Server | Media goes through a `MediaStore` interface; analysis opens data only through a scoped window. **Run only on a trusted machine, with consenting test climbers** |
| F9 Exercise content | Minimal | Server | Text descriptions; demo videos can wait |

---

## Part 5: Issues

The open issues for this breakdown have moved to the [risks and issues register](../risks_and_issues.md#issues).
