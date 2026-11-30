# 010 — Video intake: conversion, background jobs, quality checks and registration

## Status
Accepted (30 Nov 2026) · stage 3 kickoff

## Context
Stage 3 lets a user upload attempt videos for a problem (REQ-VID-001), checks each video's quality (REQ-VID-008), and maps the problem's holds into the video frames (REQ-VID-009). Stage 4's analysis runs on what stage 3 produces.

- Phone videos are often HEVC in a `.mov`, which browsers on Linux may not play.
- They carry location metadata.
- They can be long and large.
- Processing takes seconds to minutes on a CPU.

Four choices shape this:
- how videos are converted;
- how the work runs in the background;
- how quality is judged without the stage 4 pose model;
- how holds are found in the video.

## Decision

1. **Convert with the system ffmpeg, keeping only the converted copy.**
   - ffmpeg and ffprobe are called as subprocesses (`vision/video.py`); the binary is set by `FFMPEG_PATH` (default `ffmpeg`). The README lists ffmpeg as a prerequisite, and startup logs a warning if it's missing.
   - Every upload is converted to:
     - H.264 MP4 (`yuv420p`, `+faststart`), at a fixed frame rate (`VIDEO_FPS`, default 30), with the longest side at most `VIDEO_MAX_PX` (default 1280);
     - **no audio** (not needed, and it can record bystanders);
     - **no metadata or chapters** (location, device, times: F8.8).
   - The original upload is deleted as soon as conversion finishes or fails.
   - Limits: `VIDEO_UPLOAD_MAX_MB` (default 500) and `VIDEO_MAX_SECONDS` (default 180). Longer or unreadable videos fail with a reason.
   - The upload is streamed to the media store, never held in memory.

2. **Background work with FastAPI `BackgroundTasks`, with status in the database.**
   - This was already chosen in the tech stack. An `Attempt` row records its status: `processing`, `ready` or `failed`, with a message.
   - The attempt page polls a status fragment with HTMX every 2 seconds until it's done.
   - On startup, attempts left in `processing` (the server stopped mid-job) are marked `failed`, with a message asking the user to upload again. Revisit with a job queue if analyses must survive restarts (structure plan open point 2).

3. **Quality checks from simple image measures; the climber found by motion.**
   - About 30 frames are sampled evenly through the video. With a steady camera, the median of the samples is the empty wall, the **background frame**. The climber is what differs from it.
   - Checks, each giving a code and a plain reason:

     | Check | Rule (defaults) | Blocks analysis? |
     |---|---|---|
     | Too dark | median brightness below 50 of 255 | Yes |
     | Too bright | over 25% of pixels clipped white | Yes |
     | Camera moved | shift between samples (phase correlation) over 3% of the frame diagonal | Yes |
     | No climber found | moving region under 0.5% of the frame in more than 70% of samples | Yes |
     | Climber goes out of frame | the moving region touches the frame edge in over 40% of the samples where it's seen | No (warning) |
     | Very short | under 2 seconds | No (warning) |
     | Low resolution | shorter side under 480 px | No (warning) |
   - Thresholds are module constants in `vision/quality.py`, to be tuned on the evaluation videos.
   - A video with a blocking problem is kept and playable, but marked "too poor to analyse", with the reasons. Stage 4 won't analyse it.
   - The motion-based climber check is a stand-in until the pose model arrives (ADR 005, stage 4). The pose model will then confirm a person is in frame.

4. **Registration: match the wall photo to the background frame, per section.**
   - The background frame has no climber in it, so it's a clean view of the wall to match against.
   - SIFT features are matched between the wall photo and the background frame, using a ratio test and a RANSAC homography.
   - When the wall has sections, a homography is fitted per section from the matches inside it. A section with too few good matches uses the whole-photo homography.
   - A registration counts only if:
     - it has at least 15 inlier matches;
     - the photo's corners map to a convex shape covering a sensible share of the frame.
   - Stored on the attempt: the method (`features` or `manual`), each homography (photo pixels to video pixels), and its inlier count.
   - **Fallback when matching fails:** on a wall with sections, the user taps each section's four corners on the background frame, and those corners give the homography (method `manual`).
   - The camera is assumed steady, so one registration covers every frame. A moving camera fails the quality check instead. Hand-held outdoor video (F3.5) is release 2.
   - The background frame is stored as a JPEG with the attempt. It's used for display and manual registration, and contains no climber.
   - The attempt page draws the problem's holds over the video in an SVG overlay, using positions mapped server-side.

5. **Video playback with byte ranges through the service.**
   - `GET /attempts/{id}/video` answers HTTP Range requests, so browsers can seek. The service reads only the requested bytes inside `MediaStore.open_for_analysis`, so storage stays behind the interface (ADR 002) and nothing large is held in memory.

## Consequences
- **Easier:**
  - any phone video plays in any browser;
  - no location, audio or device data is kept;
  - no new services to run;
  - quality checks and registration work on synthetic test videos, so they can be tested without real climbing videos in git;
  - the background frame gives a privacy-friendly picture of each attempt's wall.
- **Harder:**
  - ffmpeg becomes a system prerequisite;
  - analyses don't survive a restart;
  - the motion-based climber check can be fooled by other moving people, or by a climber who barely moves;
  - registration on plain walls with few features may need the manual fallback.
- **Later:**
  - the pose-based climber check (stage 4);
  - video stabilisation for hand-held video (F3.5, release 2);
  - a job queue if needed;
  - registration per frame for moving cameras.
