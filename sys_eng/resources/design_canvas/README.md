# Bouldering Training App: Mockup

Design canvas (live version): https://claude.ai/code/artifact/06b3c881-0b27-47b6-a3d9-f574149f7d5e

Local snapshot of the canvas source files (version `1795974244-64fa`, saved 2026-11-29) is in [`project/`](project/). Each artboard is a self-contained `.dc.html` file; `canvas.json` is the board index. The live canvas may change after this snapshot.

## Core flow

Pick the problem → upload a video → get tips → follow a plan. Four phone screens (390×844):

| # | Artboard | File | What it shows |
|---|---|---|---|
| 1 | Home | `project/Main.dc.html` | "Analyse a problem" (upload a video of an attempt), current plan progress (week 2 of 3, focus: body tension, hip mobility), recent analyses |
| 2 | Pick the problem | `project/Holds.dc.html` | Photo of the wall; holds detected by colour (e.g. "10 green holds found"); tap to add/remove holds, confirm start and top |
| 3 | Video tips | `project/Analysis.dc.html` | Video frame with a pose skeleton overlay; timeline markers; time-stamped technique tips |
| 4 | Training plan | `project/Plan.dc.html` | 3-week plan built from the tips; sessions tagged Strength / Stability / Flexibility / Wall problems; warm-up and mobility block before each session |

## Example tips in the mockup

These connect directly to the research in [`../../research/research_report.md`](../../research/research_report.md):

- **0:06 — Hips drift away from the wall:** "Turn the hip in and drop the knee". This is the Outside Edge / CoM-to-wall finding from Low (2005).
- **0:12 — Arms bend before the crux:** "Hang off a straight arm and let the legs push you up."
- **0:19 — Foot placed after the hand moves:** "Place the foot first, then move the hand". This matches the foot-then-hand phase order in Low's reach task.
