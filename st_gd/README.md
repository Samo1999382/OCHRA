# ST-GD: Parameter-Efficient Spatio-Temporal Grounding with MedVLM + Grounding DINO

Implementation of the paper *"Unlocking the Potential of Grounding DINO in Videos"*
adapted for medical video grounding.

## Architecture

- **Vision backbone**: Grounding DINO (frozen) + S-T Adapters (trainable)
- **Language backbone**: MedVLM (frozen) + LoRA (trainable)
- **Spatial head**: Grounding DINO's head (frozen, PEFT-wrapped)
- **Temporal module**: Built from scratch (trainable)

Trainable params ≈ 10–15M vs. hundreds of millions in full fine-tuning.

## Quick Start

```python
from st_gd.interface import STGDInterface

model = STGDInterface(
    medvlm_path="path/to/medvlm",
    grounding_dino_config="path/to/GroundingDINO_SwinT_OGC.py",
    grounding_dino_ckpt="path/to/groundingdino_swint_ogc.pth",
)

# Video: (B, T, 3, H, W) ; text: list of strings
outputs = model(video, text_queries)
# outputs: {
#   "start_logits": (B, T), "end_logits": (B, T),
#   "boxes": (B, T, 4), "temporal_scores": (B, T)
# }