"""
Temporal Decoder built from scratch (paper Sec 3.6).
Lightweight transformer over per-frame features with:
  - start/end classification heads
  - confidence head
  - bbox refinement head (optional)
"""
import torch
import torch.nn as nn
import math


class TemporalDecoder(nn.Module):
    def __init__(
        self,
        dim: int = 256,
        num_layers: int = 3,
        num_heads: int = 8,
        max_len: int = 64,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.dim = dim

        self.pos_embed = nn.Parameter(
            torch.zeros(1, max_len, dim)
        )
        nn.init.trunc_normal_(self.pos_embed, std=0.02)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=dim,
            nhead=num_heads,
            dim_feedforward=dim * 4,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)

        self.start_head = nn.Linear(dim, 1)
        self.end_head = nn.Linear(dim, 1)
        self.score_head = nn.Linear(dim, 1)
        self.box_head = nn.Sequential(
            nn.Linear(dim, dim),
            nn.GELU(),
            nn.Linear(dim, 4),
            nn.Sigmoid(),
        )

    def forward(self, frame_feats: torch.Tensor, frame_mask: torch.Tensor = None):
        """
        Args:
            frame_feats: (B, T, D)
            frame_mask: (B, T) bool, True = padding
        Returns:
            start_logits (B,T), end_logits (B,T),
            scores (B,T), boxes (B,T,4)
        """
        B, T, D = frame_feats.shape
        x = frame_feats + self.pos_embed[:, :T]
        x = self.encoder(x, src_key_padding_mask=frame_mask)

        start_logits = self.start_head(x).squeeze(-1)   # (B,T)
        end_logits = self.end_head(x).squeeze(-1)
        scores = self.score_head(x).squeeze(-1)
        boxes = self.box_head(x)                        # (B,T,4)
        return start_logits, end_logits, scores, boxes