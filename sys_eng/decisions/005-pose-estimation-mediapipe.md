# 005 — MediaPipe for pose estimation, behind a PoseEstimator interface

## Status
Accepted (29 Nov 2026) · To be confirmed against real climbing videos in stage 4

## Context
Every analysis feature depends on body keypoints per video frame (F4.1). The foot-related faults (late foot placement, feet cutting loose) need heel and toe points, not just ankles. The prototype runs on a developer's machine, possibly without a GPU, and the model may need replacing if accuracy on climbing videos (unusual poses, busy walls, the climber facing away) isn't good enough. Pose estimation is the biggest product risk (R-01).

## Decision
Use **MediaPipe Pose Landmarker** for the prototype, wrapped behind a **`PoseEstimator` Protocol** in `app/interfaces.py`.

- MediaPipe gives 33 landmarks including heels and toes, runs on CPU, and has a simple Python API. It's already installed (it also brings `opencv-contrib-python`).
- All analysis code depends on `PoseEstimator`, never on MediaPipe directly; the implementation lives in `app/vision/pose_mediapipe.py`.
- A contract test checks every implementation returns keypoints in the shared schema (`app/schemas/pose.py`) with per-joint confidence.
- Model files are downloaded by `scripts/download_models.py` into `data/weights/`, never committed.

Alternatives considered:
- *RTMPose / MMPose:* more accurate on hard poses, but a heavier setup. The first replacement candidate if MediaPipe falls short in stage 4.
- *Ultralytics YOLO-pose:* accurate and fast, but AGPL-licensed. Rejected unless the licence is accepted.
- *Markerless RGB-D methods:* need depth cameras users don't have. Rejected.

## Consequences
- **Easier:** quick start on CPU; heel and toe points available; swapping models later doesn't touch analysis code.
- **Harder:** MediaPipe tracks one person, so videos with several people in frame need cropping or will confuse it; accuracy on climbing poses is unproven.
- **Check in stage 4:** measure keypoint quality on the evaluation set; if it's not good enough, write an ADR for the replacement (superseding this one).
