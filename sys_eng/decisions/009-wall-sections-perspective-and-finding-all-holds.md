# 009 — Wall sections, perspective correction and finding every hold

## Status
Accepted (30 Nov 2026) · stage 3 kickoff · amends [ADR 008](008-walls-holds-problems-and-photo-handling.md) and extends [ADR 006](006-hold-detection-colour-segmentation.md)

## Context
Testing stage 2 on real home-wall photos showed two problems (register I-19):
- Colour detection doesn't suit home walls. A home-wall problem uses holds of any colour, and colour thresholds picked up brick, grass, sky and the climber while missing teal, salmon and pastel holds.
- Photos are rarely taken straight on, so distances measured in the photo are distorted. Stage 4's measurements need positions in the plane of the wall.

A spike on a straight-on home-wall photo showed that correcting perspective for each flat section of wall works well. Finding holds by how much they differ from the wall around them, whatever their colour, found about two-thirds of the holds with around ten false ones (judged by eye; real labels still needed). Colour detection found almost none of these holds.

Stage 3 adds REQ-WALL-007 (wall sections with perspective correction) and REQ-WALL-008 (detect every hold). This ADR decides how sections are stored, how they relate to holds and scale, and how every hold is found.

## Decision

1. **A wall has zero or more sections, each marked by four corners.**
   - A `WallSection` belongs to a wall and its owner. It stores four corners in 0–1 photo coordinates (top-left, top-right, bottom-right, bottom-left), plus an optional real width and height in metres.
   - The user taps the four corners in any order. The app sorts them into that order and rejects shapes that aren't a convex four-sided shape, or that cover less than 1% of the photo.
   - There are at most 6 sections per wall. A section is changed by deleting it and marking it again.
   - Sections are optional, so stage 2 walls keep working unchanged.

2. **Holds stay in photo coordinates; plane positions are worked out from the section.**
   - ADR 008's storage doesn't change: holds keep their centre and outline in 0–1 photo coordinates, because that's where the user taps and sees them.
   - `vision/sections.py` works out each section's perspective correction (a homography) from its corners when needed. It maps a photo point to the section plane, and says whether a point is inside the section.
   - Section plane units are metres when the section's width and height are given. Otherwise the plane's proportions are estimated from the lengths of the section's sides, and the plane has no scale.
   - One correction per flat section, not per photo: wide-angle lenses bend straight lines across the frame, and walls with kickers or angle changes need sections anyway.

3. **A section's real size is a scale source.**
   - When a section has a width and height, distances inside it are measured in metres directly, and the scale is recorded with the source `section_size`.
   - The stage 2 reference line remains the wall-wide scale, and is used for points outside any sized section.
   - Stage 4 measures in the section plane whenever a point is inside a section.

4. **Sections are the wall outline for detection.**
   - When a wall has sections, hold detection only looks inside them, so brick, sky, grass and people beside the wall are ignored.
   - Detection ignores a 2% margin inside each section's edge, where roof lines and pillar edges give false holds.

5. **Finding every hold: difference from the surrounding wall, not colour.**
   - `HoldDetector.detect` takes an optional colour and the wall's sections. With a colour, it runs ADR 006's colour segmentation. Without one, it finds every hold.
   - Finding every hold works on each section after perspective correction (or on the whole photo if there are no sections):
     - Estimate the wall's own appearance with a large median filter in Lab colour, so anything smaller than the filter, such as holds, is removed.
     - Mark pixels that differ enough from it. Clean the mask, then keep blobs of hold-like size, solidity and elongation.
     - Drop blobs that are close to the wall's own colour unless they're much brighter. These are pale patches, knots and shadows.
     - Map centres and outlines back to photo coordinates.
   - The thresholds live in `vision/hold_finding.yaml` next to `hold_colours.yaml`, to be tuned against labelled photos (`evaluation/hold_detection.py`).
   - In the UI, a problem without a colour on a gym or home wall gets a **Find all holds** button. Outdoor walls keep hand tagging only (REQ-WALL-005), because rock texture would swamp the finder.

## Consequences
- **Easier:**
  - home walls work without colour coding;
  - one marking step gives the wall outline, perspective correction and, optionally, the scale;
  - stage 2 data needs no migration;
  - mapping holds into video frames (stage 3, ADR 010) can be done per section with the same kind of homography.
- **Harder:**
  - the user has one more step (tapping corners) to get the best results;
  - without a real width and height, a section's proportions are only estimated;
  - plain dark holds on dark wood are rejected along with knots and shadows;
  - the finder's thresholds come from one photo until labelled photos exist.
- **Later:**
  - suggested corners from plank lines and wall edges;
  - picking a colour by tapping a hold (REQ-WALL-010, stage 7);
  - the bolt-hole grid (release 2) fitted per section, in the section plane.
