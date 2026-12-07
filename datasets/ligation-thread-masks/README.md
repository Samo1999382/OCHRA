# Ligation-thread frame and mask handoff

**Status: unreviewed segmentation proposals, not validated training ground truth.**
Review the target, boundaries, missed thread segments, reflections and tool contamination
before using these masks as supervised training labels. Other errors may remain.

`thread-mask-pairs-1fps.zip` contains **191 RGB frames and 191 matching binary PNG masks**,
sampled nearest each integer second during selected intervals. Frame and mask resolutions
match their source; the images have no mask overlay.

| Filename prefix | Source clip | Pairs | Clip timestamps | Resolution |
| --- | --- | ---: | --- | --- |
| `440480e8` | Ladd Procedure | 77 | 00:18–01:34 | 480 × 360 |
| `48650736` | Pediatric Appendectomy | 98 | 02:08–03:45 | 1920 × 1080 |
| `834b64b6` | Retrocecal Appendectomy | 16 | 00:04–00:19 | 1280 × 720 |

Timestamps refer to the provided source clips, not their longer parent recordings.
This is a selection of frames, not exhaustive annotation of every source video.
Situs Inversus has no frame/mask pairs in this archive. Its two original copies
were byte-identical and must not be treated as independent data.

## Extract and read

From the repository root:

```sh
python -m zipfile -e datasets/ligation-thread-masks/thread-mask-pairs-1fps.zip datasets/ligation-thread-masks/extracted
```

The extracted directory contains:

```text
images/                 RGB JPEG frames
masks/                  Single-channel PNG masks with matching filename stems
manifest.json           Source IDs, source frame indices, timestamps and review status
integrity-report.json   File and mask-format checks; not anatomical validation
README.txt              Additional coverage and review notes
```

Mask pixels are `255` (white) for the proposed visible ligation thread and `0` (black)
for unmarked pixels. **Black pixels are not confirmed negative/background labels.**
Do not interpret missing masks or unprocessed frames as confirmed negatives either.

The manifest was generated on Windows. Normalize its relative paths when reading
them on Linux or macOS:

```python
import json
from pathlib import Path

root = Path("datasets/ligation-thread-masks/extracted")
manifest = json.loads((root / "manifest.json").read_text())
for row in manifest["frames"]:
    image_path = root / row["image"].replace("\\", "/")
    mask_path = root / row["mask"].replace("\\", "/")
    # Inspect/approve labels before preparing training targets.
```

Keep all frames from the same source video together when splitting data, rather
than randomly distributing adjacent frames between training and validation.

## Exclusion and integrity

The incorrect Retrocecal mask at **00:03 / source frame 90** selected an external
instrument. It was removed from this package and CVAT. Its audit record remains in
`manifest.json`; the excluded example's image/overlay paths refer to local audit
material and are intentionally absent from this archive.

Empty/lost proposals are also excluded. Native frame/mask dimensions and binary
pixel values were checked for all 191 pairs. Use `SHA256SUMS` to check the ZIP after
download; a passing checksum does not establish annotation correctness.

Only the curated ZIP and handoff documentation are shared here. Model checkpoints,
Python environments, source videos, drafts, CVAT credentials and local review files
are not part of this handoff.
