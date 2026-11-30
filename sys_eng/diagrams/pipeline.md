# Analysis Pipeline

Status: **Partly baselined** · transcode, quality check and registration baselined at the stage 3 kickoff (30 Nov 2026, [ADR 010](../decisions/010-video-intake-quality-checks-and-registration.md)); the analysis steps at the stage 4 kickoff

Video intake (`services/attempts.py`, stage 3) runs as a background task when a video is uploaded: convert, sample frames, build the background frame (median of the samples, so no climber), check quality, register. The analysis (`services/analysis.py`, stage 4) runs afterwards when the quality check passes. It reads media only inside `MediaStore.open_for_analysis(...)` ([ADR 002](../decisions/002-accounts-and-phased-security.md)). Function IDs refer to the [functional breakdown](../architecture/functional_breakdown.md).

```mermaid
flowchart TD
    UP[Upload] --> TX[Transcode to H.264 MP4, fixed frame rate<br/>vision/video.py]
    TX --> QC{Quality check F3.3<br/>REQ-VID-008}
    QC -->|too poor| WARN[Warn user with reason]
    QC -->|ok| REG[Register holds into frames F3.4<br/>REQ-VID-009]
    REG --> POSE[Estimate pose per frame F4.1<br/>PoseEstimator]
    POSE --> SM[Smooth keypoints<br/>vision/smoothing.py]
    SM --> SAN[Pose sanity checks<br/>body_model.py: limb lengths, joint limits]
    SAN --> CON[Limb–hold contacts F4.2]
    CON --> MOV[Segment into moves F4.3]
    MOV --> MET[Metrics F4.4<br/>scale, wall angle, body proportions]
    MET --> FLT[Detect faults F4.5]
    FLT --> CONF[Score confidence F4.6]
    CONF --> RANK[Rank and filter F5.1–F5.2]
    RANK --> TIPS[Compose tips F5.3<br/>template or LanguageModel]
    TIPS --> OUT[Up to 5 timestamped tips F5.4]
```

| Step | Input | Output | Stage |
|---|---|---|---|
| Transcode | Uploaded video | H.264 MP4 at a fixed frame rate | 3 |
| Background frame | ~30 frames sampled evenly | Median frame: the wall without the climber | 3 |
| Quality check | Samples, background frame | Issues with codes and reasons; blocking issues mark the video too poor to analyse | 3 |
| Registration | Background frame, wall photo, sections | A homography (photo → video pixels) per section or for the whole photo, with inlier counts; manual corners as the fallback. The camera is assumed steady, so one registration covers every frame | 3 |
| Pose, smoothing, sanity checks | Video | Smoothed keypoints with confidence | 4 |
| Contacts, moves, metrics | Keypoints, holds, scale, angle, proportions | Contact timeline, moves, per-move metrics | 4 |
| Faults, confidence, ranking, tips | Metrics | Up to 5 confident tips | 5 |

Each step logs its start, end and duration with the analysis ID ([Developer's Guide §5](../developers_guide.md#logging)). The pipeline records a `pipeline_version` on each analysis so evaluation results can be compared across changes.
