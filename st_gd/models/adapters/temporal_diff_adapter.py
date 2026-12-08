"""
Temporal Difference Adapter (paper Sec 3.4, Fig 4(c)).
Eq. (2): Q_out = Q + Conv1D(Δt(Q) W_up) W_down
where Δt(Q)_t = Q_{t+1} - Q_t
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class TemporalDiffAdapter(nn.Module):
    def __init__(self, dim: int, reduction: int = 4):
        super().__init__()
        hidden = max(dim // reduction, 8)
        self.up = nn.Linear(dim, hidden)
        self.conv = nn.Conv1d(hidden, hidden, kernel_size=3, padding=1)
        self.down = nn.Linear(hidden, dim)

        nn.init.zeros_(self.down.weight)
        nn.init.zeros_(self.down.bias)

    @staticmethod
    def temporal_diff(x: torch.Tensor) -> torch.Tensor:
        """x: (B, T, D) -> Δx: (B, T, D)"""
        diff = torch.zeros_like(x)
        diff[:, :-1] = x[:, 1:] - x[:, :-1]
        return diff

    def forward(self, x: torch.Tensor):
        residual = x
        diff = self.temporal_diff(x)
        h = self.up(diff)
        h = h.permute(0, 2, 1)
        h = self.conv(h)
        h = h.permute(0, 2, 1)
        h = self.down(h)
        return residual + h