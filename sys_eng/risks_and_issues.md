# Risks and Issues Register

Status: **Living document** · Reviewed at every stage kickoff and close ([implementation plan](implementation_plan.md#steps-in-every-stage))

- **Risks (`R-nn`)** are things that *might* go wrong, with how we reduce them.
- **Issues (`I-nn`)** are known problems or decisions that *must* be resolved, with the stage they're needed by.

Ratings are an initial assessment for the team to review. Owners are assigned at stage 0. Closed items stay in the register with their resolution; never delete them. Product-level open questions stay in the [PRD](PRD.md#open-questions).

---

## Risks

| ID | Risk | Impact | Rating | Mitigation | Related | Review at |
|---|---|---|---|---|---|---|
| R-01 | **Pose estimation is unreliable** on busy walls, odd angles or poor light. *Video analysis quality is the biggest risk to the product.* | Wrong or vague tips | High | Guided filming, quality checks, confidence thresholds, fewer, surer tips; pose model behind an interface so it can be swapped | REQ-VID-002–004, F3.3, F4.1 | Stages 4, 5 |
| R-02 | **Scale and wall angle can't be measured exactly** from a single phone video | Distances, reach, muscle and beta estimates off | Medium | Several independent scale sources, user correction, body-relative units where possible (see I-13) | REQ-WALL-006, F2.11–F2.13 | Stage 2; stage 7 (automatic estimates) |
| R-03 | **Hold detection confuses** similar colours or shadows | Wrong problem analysed | Medium | Manual correction always offered before analysis; optional tap-to-outline (SAM) | REQ-WALL-001, REQ-WALL-002 | Stage 2 |
| R-04 | **Outdoor videos** (hand-held camera, changing light, rock texture, no colour cues) | Holds and contacts missed; unstable analysis | High | Tag holds by hand, infer holds from limb stops, stabilise video against the rock, fewer, surer tips (see I-12) | REQ-WALL-005, REQ-VID-006, F3.5 | Stage 2 (hand tagging); release 2 (inference) |
| R-05 | **Beta from a climber with different proportions** doesn't suit the user | Misleading "do it like them" advice | Medium | Normalise by each climber's proportions; flag moves needing more reach than the user has (see I-14) | REQ-VID-007, F5.6 | Release 2 |
| R-06 | **Beta videos of other people**, or copied from public sources | Consent and copyright problems | Medium | Consent confirmation on upload; only videos the user has the right to use; private to the uploader | REQ-VID-007, F3.6 | Release 2 |
| R-07 | **Outdoor problems reveal where people climb** (photos, GPS in video metadata) | Privacy and access concerns | Low | Strip location metadata on upload unless the user opts in | F8.8 | Stage 2 |
| R-08 | **Training advice causes injury** | User harm, loss of trust | High | Conservative defaults, injury questions, no finger loading in the MVP, coach review of plans | REQ-PLAN-001–005, F6.3 | Stage 6 |
| R-09 | **Videos of people and health data raise privacy concerns** | Legal and trust problems | High | Local-first storage, explicit consent, deletion; phased security with the decryption window ([ADR 002](decisions/002-accounts-and-phased-security.md)); personal data to local models only ([ADR 003](decisions/003-llm-and-learned-model-use.md)) | REQ-ACC-004, F8 | Every stage; stage 9 |
| R-10 | **Exercise demo content** is needed | Plans feel empty without it | Medium | Text descriptions first; commission or license short demo videos (see I-07) | REQ-PLAN-002, F9 | Stage 6 |
| R-11 | **System-board owners** have their own apps and terms | Blocks pre-mapped boards | Medium | Check licensing before that release | Release 2 | Before release 2 |
| R-12 | **Evaluation data is on the critical path:** stages 4 and 5 can't be judged without labelled, consented videos | Prototype gate delayed | High | Start collecting and labelling in stage 0 | Evaluation set | Stages 0–5 |
| R-13 | **Stage 5 needs several iterations** before the prototype gate is met | Schedule slips | Medium | The plan doesn't move to stage 6 until the gate is met; evaluation results guide each iteration | REQ-VID-003, REQ-VID-004 | Stage 5 |
| R-14 | **Release 2's analysis features are research-heavy** (outdoor hold inference, body proportions, muscle estimates, beta, reference grid) | Release 2 slips | Medium | Moved out of the MVP (I-16); each item ships independently, so one stalling doesn't block the others | REQ-BODY-002, REQ-VID-005–007, REQ-WALL-004 | Release 2 planning |
| R-15 | **Model output drifts** when LLM providers update models | Tip wording changes or degrades | Low | Pinned model IDs; fixed comparison examples; deterministic template fallback | F5.3, ADR 003 | Stage 5 onwards |

---

## Issues

| ID | Issue | Needed by | Related | Status |
|---|---|---|---|---|
| I-01 | **Requirements with no ID.** Account deletion has an ID (REQ-ACC-004), but privacy (consent, per-video deletion), security and safety behaviour exist only as non-functional requirements, so acceptance tests can't be tagged to them. The PRD IDs (`REQ-ACC-001`) also don't follow the strategy's `REQ-<AREA>-<NNN>` format. | Stage 0 | PRD, testing | **Resolved (29 Nov 2026):** all IDs migrated to `REQ-<AREA>-<NNN>`. Privacy, security and safety behaviour still need functional IDs; add them as each stage that builds them kicks off |
| I-02 | **Derived functions F3.3 and F3.4** (video quality check, video-to-wall registration) are needed for the core loop but aren't PRD requirements. Add them to the PRD or confirm they fold into REQ-VID-001/REQ-VID-002. | Stage 0 | REQ-VID-001, REQ-VID-002 | **Resolved (29 Nov 2026):** added as REQ-VID-008 (quality check) and REQ-VID-009 (registration) |
| I-03 | **3 to 5 tips vs. confidence.** REQ-VID-004 asks for 3 to 5 tips; the accuracy NFR prefers fewer, surer tips. Decide whether fewer than 3 is allowed (the design assumes yes). | Stage 0 | REQ-VID-004, F5.2 | **Resolved (29 Nov 2026):** up to 5 tips; fewer or none when not confident, with an explanation (REQ-VID-004 reworded) |
| I-04 | **Where processing runs.** Resolved for the prototype by [ADR 001](decisions/001-local-server-web-ui-for-prototype.md) (local server + web interface). Still open for the MVP; needs a new ADR superseding 001, decided together with key management. | Stage 9 | ADR 001, F8 | Resolved for prototype |
| I-05 | **Plan scope.** Is a plan built per problem or from a profile across many analyses (PRD open question)? Changes F6.1's inputs and how F7.3 feeds back. See also I-09. | Stage 6 | REQ-PLAN-001, REQ-LOG-002 | Open |
| I-06 | **Hips-from-wall detection from 2D video** is the riskiest fault signal; the prototype gate should test it explicitly. | Stage 5 | REQ-VID-003, fault catalogue | Open |
| I-07 | **Exercise content** has no requirement ID, but REQ-PLAN-002 depends on it (demos). Its source (commissioned or licensed) is undecided. Every exercise also needs tagging with the focuses and muscle groups it trains (for REQ-PLAN-005 and REQ-VID-005). | Stage 6 | REQ-PLAN-002, F9 | Open |
| I-08 | **Muscle engagement is an estimate.** Contact forces can't be seen in video, so results rest on stated assumptions. Present as relative demand, never as forces or medical advice; check with experienced climbers or coaches. | Release 2 | REQ-VID-005, F4.7 | Open |
| I-09 | **"Current focuses" across analyses.** Workouts at time of use (F6.6) pick from the user's *current* focuses, implying a profile combining several analyses (and later test results). That leans towards answering I-05 with "profile". Confirm, and decide how older analyses fade out. | Stage 6 | REQ-PLAN-005, F6.6 | Open |
| I-10 | **IRCRA finger tests vs the finger-loading rule.** Tests 3 (maximal finger strength) and 4 (finger hang) load the fingers, which the MVP forbids. Settle the finger-safety approach before including them, or run the battery without them. | Release 2 | IRCRA tests | Open |
| I-11 | **Reference grid robustness and stability.** Bolt holes are small and often hidden by holds, chalk or shadow, and gym walls may have far more holes than holds. Measure detection and manual fixing on real walls. IDs belong to *positions*, not holds, and are never renumbered automatically once saved. | Release 2 | REQ-WALL-004, F2.6–F2.8 | Open |
| I-12 | **Outdoor analysis quality.** Pose and contact detection are less reliable outdoors, and holds inferred from limb stops miss dynamic moves. Measure inferred holds against hand-tagged ones. Decide how an outdoor problem is identified for later comparison (a user-given name and photo, since location is stripped by default). | Stage 7 (problem identity for REQ-LOG-002); release 2 (inference) | REQ-WALL-005, REQ-VID-006, REQ-LOG-002 | Open |
| I-13 | **Scale and proportion accuracy.** One phone camera can't measure depth: the body sits off the wall plane and looks larger; wide-angle lenses distort the frame edges; the camera may not face the wall squarely. Using the body as both scale source and subject is partly circular, so prefer an independent reference and treat the body as a cross-check. Measure scale error against walls of known size; decide which metrics use body-relative units. | Stage 2 (scale); release 2 (REQ-BODY-002) | REQ-WALL-006, REQ-BODY-002 | Open |
| I-14 | **Problem beta comparisons.** Depend on both scale and proportions being right, and the beta climber's proportions are often estimated. Decide which body-relative measures to compare, the confidence needed before showing a comparison, and how to handle beta that uses different holds. | Release 2 | REQ-VID-007, F5.6 | Open |
| I-15 | **Spot-test comparability.** A random test inserted into a workout is only comparable with earlier results if conditions match: right after the warm-up, before fatiguing work, following the IRCRA protocol. | Release 2 | IRCRA spot tests | Open |
| I-16 | **P1 scope.** Ten P1 requirements may be more than the MVP can carry. Agree their order and which move to release 2. | Stage 0 | PRD P1 list | **Resolved (29 Nov 2026):** REQ-BODY-002, REQ-VID-005, REQ-VID-006, REQ-VID-007 and REQ-WALL-004 moved to release 2. REQ-ACC-005, REQ-WALL-003, REQ-WALL-005, REQ-PLAN-005 and REQ-LOG-002 stay P1 in the MVP |
| I-17 | **Evaluation video storage.** Evaluation and test videos can't go in git; decide where they're stored and shared, and how consent is recorded. | Stage 0 | Evaluation set | **Resolved (29 Nov 2026):** stored outside the repo in a local folder set by `EVAL_DATA_DIR` in `.env`, shared privately between developers; label files (JSON) stay in git under `evaluation/labels/`; consent recorded per video |
| I-18 | **Research report figures unverified.** Several numbers in the research report look generated; check them against Low (2005) before the design relies on them. | Stage 4 | [Research report](research/research_report.md) | Open |
