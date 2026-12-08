
## `interface.py`

"""
Public interface for ST-GD.
Single entry point — everything else is internal.
"""
import torch
import torch.nn as nn
from typing import List, Dict

from models.st_gd import STGD


class STGDInterface(nn.Module):
    """
    High-level wrapper around the ST-GD model.

    Usage:
        model = STGDInterface(medvlm_path=..., grounding_dino_config=..., grounding_dino_ckpt=...)
        out = model(video_tensor, ["the man in brown clothes"], return_aux=True)
    """

    def __init__(
        self,
        medvlm_path: str,
        grounding_dino_config: str,
        grounding_dino_ckpt: str,
        hidden_dim: int = 256,
        num_queries: int = 900,
        max_video_len: int = 64,
        lora_r: int = 8,
        lora_alpha: int = 16,
        device: str = "cuda",
    ):
        super().__init__()
        self.device = device

        self.model = STGD(
            medvlm_path=medvlm_path,
            grounding_dino_config=grounding_dino_config,
            grounding_dino_ckpt=grounding_dino_ckpt,
            hidden_dim=hidden_dim,
            num_queries=num_queries,
            max_video_len=max_video_len,
            lora_r=lora_r,
            lora_alpha=lora_alpha,
        ).to(device)

        # Freeze everything except PEFT + temporal
        self.model.freeze_backbones()

    # ---------------- forward ----------------
    def forward(
        self,
        video: torch.Tensor,
        text_queries: List[str],
        return_aux: bool = False,
    ) -> Dict[str, torch.Tensor]:
        """
        Args:
            video: (B, T, 3, H, W) float in [0,1] or normalized
            text_queries: list of length B
        Returns:
            dict with keys:
                start_logits   (B, T)
                end_logits     (B, T)
                boxes          (B, T, 4)   xyxy in [0,1]
                temporal_scores (B, T)
                (optional) aux features
        """
        return self.model(video, text_queries, return_aux=return_aux)

    # ---------------- training helpers ----------------
    def trainable_parameters(self):
        return [p for p in self.parameters() if p.requires_grad]

    def num_trainable_params(self) -> int:
        return sum(p.numel() for p in self.trainable_parameters())

    def num_total_params(self) -> int:
        return sum(p.numel() for p in self.parameters())