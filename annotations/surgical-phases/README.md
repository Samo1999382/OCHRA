# Surgical phase / timestamp annotations

`project-1-timestamps.json` combines the currently saved, non-cancelled timeline annotations from Label Studio project 1. It is a Label Studio task-list JSON, containing **5 annotated tasks and 18 phase segments**.

| Task | Source clip |
| --- | --- |
| 1 | Retrocecal appendectomy, from 7m05 |
| 2 | Ladd Procedure, selected clip |
| 3 | Pediatric appendectomy, from 50s |
| 4 | Situs Inversus, from 1m20s |
| 6 | Laparoscopic Appendectomy Pediatric Patient |

Task 5 has no saved timeline annotation and is omitted. Unannotated intervals remain unannotated; phases have not been reordered or filled in to impose an expected surgical sequence.

The original `value.ranges[].start/end` coordinates are preserved exactly. These are Label Studio timeline frame coordinates, **not timestamps in seconds**. Use the source video's frame mapping/frame rate when converting them; no frame-rate conversion was guessed for this export. The source clip's time origin applies, not the start of a longer parent recording.

`label-config.xml` contains the corresponding project labeling configuration. In task 1's exported copy, the legacy `$undefined$` video data key is normalized to `video_url` to match this configuration; the source database is unchanged. `/data/...` URLs refer to local Label Studio media and must be remapped to the corresponding videos on another machine.

The export preserves the existing annotations and does not establish new clinical validation. No original video files, credentials, database, Python environment or model weights are included.
