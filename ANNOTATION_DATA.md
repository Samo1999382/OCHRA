# Video annotation downloads

These files are on the **video-annotation** branch.

- [Multi-project annotation handoff (ZIP, 22 records)](annotation_dataset.zip)
- [Merged multi-project annotations (JSON, 22 records)](annotations/surgical-phases/annotations_merged.json)

The multi-project handoff has verified relative Drive paths and four consistent phase labels. The three records without matching videos are excluded. It retains two annotation records for one shared video; keep those together when splitting training and evaluation data. Paths are relative to the directory containing `New_OCHRA` and `MedTube_Appendectomy_Videos`. The ZIP includes the matching report, per-source exports, and setup instructions.

- [Combined surgical phase / timestamp annotations (JSON)](annotations/surgical-phases/project-1-timestamps.json)
- [Phase export notes and task coverage](annotations/surgical-phases/README.md)
- [Ligation-thread frames and binary masks (ZIP, 43.3 MB)](datasets/ligation-thread-masks/thread-mask-pairs-1fps.zip)
- [Ligation-thread dataset notes](datasets/ligation-thread-masks/README.md)

The ZIP targets the ligation thread itself. It is a separate dataset from the later Appendix/Cecum organ masks.

Existing phase annotations and segmentation proposals still require appropriate review before model training.
