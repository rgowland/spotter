# Research Sources

The papers and videos behind the [research report](research_report.md). The files themselves are **not in git**: they're large, and several aren't ours to redistribute. Download them into this folder with the links below (the file names match what the report and other documents expect).

## Papers (downloaded locally)

| File | Source | Access |
|---|---|---|
| `Low_2005_Biomechanics_of_Rock_Climbing_Technique.pdf` | Low, C. J. (2005). *Biomechanics of rock climbing technique.* PhD thesis, University of Leeds. [White Rose eTheses](https://etheses.whiterose.ac.uk/5391/) | Free to read |
| `Langer_2023_Physical_performance_testing_in_climbing_systematic_review.pdf` | Langer, Simon & Wiemeyer (2023). Physical performance testing in climbing — a systematic review. *Frontiers in Sports and Active Living.* [PMC10203485](https://pmc.ncbi.nlm.nih.gov/articles/PMC10203485/) | Open access |
| `Faggian_2024_Sport_climbing_performance_determinants_and_functional_testing.pdf` | Faggian et al. (2024). Sport climbing performance determinants and functional testing methods: a systematic review. *Journal of Sport and Health Science.* [PMC11904605](https://pmc.ncbi.nlm.nih.gov/articles/PMC11904605/) | Open access |
| `Breen_2023_Wearable_and_noninvasive_sensors_for_rock_climbing.pdf` | Breen et al. (2023). Wearable and non-invasive sensors for rock climbing applications. *Sensors* 23(11), 5080. [PMC10255440](https://pmc.ncbi.nlm.nih.gov/articles/PMC10255440/) | Open access |
| `Leipner_2026_3D_motion_analysis_of_finger_in_sport_climbing.pdf` | Leipner et al. (2026). Three-dimensional motion analysis of finger in sport climbing in different age groups. *Bioengineering* 13(8), 865. [PMC13509331](https://pmc.ncbi.nlm.nih.gov/articles/PMC13509331/) | Open access |
| `Niu_2026_Perceptual_weight_reversal_in_3D-printed_climbing_holds.pdf` | Niu et al. (2026). Dynamic–static perceptual weight reversal in 3D-printed climbing holds. *Sensors.* [PMC13766035](https://pmc.ncbi.nlm.nih.gov/articles/PMC13766035/) | Open access |
| `Markerless_2026_RGB-D_motion_measurement_sport_climbing.pdf` | A markerless motion measurement method for sport climbing using a single RGB-D camera and ICP-based model fitting (2026). *Applied Sciences* 16(18), 9029. [MDPI](https://www.mdpi.com/2076-3417/16/18/9029) | Open access |

## Videos (downloaded locally)

`ircra_test_videos/`: the ten IRCRA test battery demonstration videos (Nov 2015), from the [IRCRA YouTube playlist](https://www.youtube.com/playlist?list=PLfttw387e66OeMzkztIpNcGdCGm9NPl-x). To download them with yt-dlp:

```bash
yt-dlp -f "bv*[height<=720]+ba/b[height<=720]/b" --merge-output-format mp4 --write-description \
  -o "ircra_test_videos/%(playlist_index)02d_%(title)s.%(ext)s" \
  "https://www.youtube.com/playlist?list=PLfttw387e66OeMzkztIpNcGdCGm9NPl-x"
```

## Not downloaded (manual download or library access needed)

| Source | Link | Why not downloaded |
|---|---|---|
| IRCRA Test Manual v1.6 | [ircra.rocks/mct-documents](https://ircra.rocks/mct-documents) | Page loads files with JavaScript; download in a browser |
| ROCKMIND: multimodal neurophysiological assessment of grip force control and fatigue (2026) | [De Gruyter](https://www.degruyterbrill.com/document/doi/10.1515/cdbme-2026-0224/html) | Free to read, but blocks scripted downloads |
| Rock climbing motion evaluation system based on deep learning and pose estimation | [ACM](https://dl.acm.org/doi/10.1145/3829441.3829488) | Download refused; may need access |
| Calibration of an instrumented mounting screw for monitoring sport climbing | [SAGE](https://journals.sagepub.com/doi/abs/10.1177/17543371241306476) | Paywalled |
| Kinematic determinants of the Tomoa skip in elite speed climbing | [PubMed](https://pubmed.ncbi.nlm.nih.gov/41889356/) | Paywalled |
| Giles, Rhodes & Taunton (2006). The physiology of rock climbing. *Sports Medicine* 36, 529–545 | [doi:10.2165/00007256-200636060-00006](https://www.doi.org/10.2165/00007256-200636060-00006) | Paywalled |
| Noé, Quaine & Martin (2001). Influence of steep gradient supporting walls in rock climbing. *Gait & Posture* 13, 86–94 | — | Paywalled |

## Other references

- [Beta Angel](https://beta-angel.com/): climbing research summaries and its monthly "Latest Climbing Research" list.
- Design mockup: [resources/design_canvas](../resources/design_canvas/README.md).
