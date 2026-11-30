# 008 — Walls, holds and problems; photo handling; hold editor

## Status
Accepted (30 Nov 2026) · stage 2 kickoff

## Context
Stage 2 lets a user define a problem on a wall photo (REQ-WALL-001, REQ-WALL-002, REQ-WALL-005, REQ-WALL-006 manual path) and strips location metadata from uploads (F8.8, R-07). Four choices shape the data model and the UI for every later stage: how walls, photos and problems relate; what happens to photo metadata; how the hold editor is built; and how a hold's position is stored.

## Decision

1. **One photo per wall; holds belong to the wall; problems pick holds.**
   - A `Wall` is one photographed section, with a name, a kind (gym, home or outdoor), its photo, and its scale and angle.
   - A `Hold` belongs to the wall, whether colour detection found it or the user tagged it.
   - A `Problem` sits on one wall and links to its holds through `ProblemHold`, with a role of `hold`, `start` or `top`.
   - Several problems on one wall share the photo, the scale and the holds. Scale and angle are set once per wall.
   - A problem is **ready** when it has at least one start hold and one top hold.
2. **Strip all metadata, always.**
   - On upload, the photo is checked to be a JPEG, PNG or WebP image.
   - It is turned upright using its EXIF orientation, shrunk so its longest side is at most `PHOTO_MAX_PX` (default 2400), and saved again as JPEG **with no EXIF, XMP or ICC data**. That removes GPS, time, camera serial and device details.
   - The original upload is never stored.
   - F8.8's "unless the user opts in" is deferred until a feature needs location (outdoor crag records); until then nobody can keep it.
3. **The hold editor is an SVG overlay with a small vanilla JS file.**
   - The photo and its holds are drawn in one `<svg>`.
   - `static/js/hold_editor.js` and `static/js/scale_tool.js` turn taps into photo coordinates and send them with `htmx.ajax`.
   - The server returns the redrawn editor as a partial ([ADR 004](004-server-rendered-frontend-htmx.md)).
   - No new JS dependency. Holds stay in the DOM, so Playwright tests can find them.
4. **A hold is a centre point plus an optional outline, in coordinates from 0 to 1.**
   - `x` and `y` are fractions of the photo's width and height. `outline` is a list of `[x, y]` points, the same way.
   - Detected holds carry an outline and a confidence. Hand-tagged holds are a point (`user_added = true`).
   - Because the coordinates don't depend on photo size, later stages can map holds into video frames (F3.4) and test limb contact against outlines (F4.2).

**Scale and angle (I-13, R-02):** in stage 2 the user is the authority.
- A reference line drawn on the photo, with its real length, gives pixels per metre in the wall plane (`scale_source = reference_line`).
- An entered angle gives the wall angle from vertical: negative is slab, positive is overhang (`angle_source = user`).
- Automatic estimates (stage 7) will be stored with their own source and confidence, and never override a user value.

**Correction metric (ADR 006):** each problem records how many holds detection found and how many add or remove actions the user made afterwards.

Alternatives considered:
- *Several photos per wall:* lets one wall be shot in parts, but every problem then needs its own scale and registration. Not worth it before video registration (stage 3) shows what's needed.
- *Strip only GPS, keep camera data:* focal length could help automatic scale later. But serial numbers and timestamps are personal data, and stage 7 can ask for the camera model directly if it turns out to matter.
- *Canvas library (Konva.js):* better pinch-zoom, but adds a dependency and hides holds from DOM-based tests.
- *Circles (centre + radius):* simpler, but a poor fit for rails and volumes, and too rough for contact checks.

## Consequences
- **Easier:**
  - one scale per wall;
  - simple owner-scoped queries;
  - photos are safe to keep and show;
  - the editor is testable end to end.
- **Harder:**
  - re-encoding loses a little image quality;
  - a wall that needs more than one photo has to be split into separate walls for now;
  - pinch-zoom on phones relies on the browser's own zoom.
- **Later:** a location opt-in, automatic scale and angle estimates (stage 7), SAM tap-to-outline (optional), and the bolt-hole grid (release 2) all fit this model. Grid positions will link to holds.
