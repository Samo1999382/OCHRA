"""
Spatial-Temporal Adapter.
Paper Sec 3.3, Fig 4(a).
Zero-initialized, identity mapping at start.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class STAdapter(nn.Module):
    def __init__(self, in_channels: int, reduction: int = 4):
        super().__init__()
        hidden = max(in_channels // reduction, 8)

        self.up = nn.Conv2d(in_channels, hidden, kernel_size=1)
        # depth-wise spatial and temporal branches
        self.spatial_conv = nn.Conv2d(
            hidden, hidden, kernel_size=3, padding=1, groups=hidden
        )
        self.temporal_conv = nn.Conv1d(
            hidden, hidden, kernel_size=3, padding=1, groups=hidden
        )
        self.down = nn.Conv2d(hidden, in_channels, kernel_size=1)
        self.norm = nn.GroupNorm(1, in_channels)

        # --- zero-init last layer (identity mapping at start) ---
        nn.init.zeros_(self.down.weight)
        nn.init.zeros_(self.down.bias)

    def forward(self, x: torch.Tensor, b: int = None, t: int = None):
        """
        x: (B*T, C, H, W) or (B, T, C, H, W).
        If (B*T, ...), pass b and t so we know how to split.
        """
        squeeze = False
        if x.dim() == 5:
            B, T, C, H, W = x.shape
            x = x.reshape(B * T, C, H, W)
            squeeze = True
        elif x.dim() == 4:
            B = b
            T = t

        residual = x
        h = self.up(x)                                # (B*T, hidden, H, W)
        BT, C, Hh, Ww = h.shape
        # spatial branch
        s = self.spatial_conv(h)                      # (B*T, hidden, H, W)
        # temporal branch: (B*T, hidden, H, W) -> (B, T, hidden, H*W)
        h_seq = h.view(B, T, C, Hh * Ww)              # (B,T,C,HW)
        t_seq = h_seq.permute(0, 2, 3, 1)             # (B,C,HW,T)
        t_seq = t_seq.reshape(B * C * Hh * Ww, 1, T)
        t_seq = self.temporal_conv(t_seq)             # (B*C*HW, 1, T)
        t_seq = t_seq.view(B, C, Hh * Ww, T).permute(0, 3, 1, 2)  # (B,T,C,HW)
        t_feat = t_seq.reshape(B * T, C, Hh, Ww)

        fused = s + t_feat
        out = self.down(fused)
        out = self.norm(out + residual)
        if squeeze:
            out = out.view(B, T, *out.shape[1:])
        return out