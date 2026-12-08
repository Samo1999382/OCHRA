"""
Temporal Adapter (paper Sec 3.4, Fig 4(b)).
Eq. (1): Z_out = Z + Conv1d(Z W_up) W_down
"""
import torch
import torch.nn as nn


class TemporalAdapter(nn.Module):
    def __init__(self, dim: int, reduction: int = 4):
        super().__init__()
        hidden = max(dim // reduction, 8)
        self.up = nn.Linear(dim, hidden)
        self.conv = nn.Conv1d(hidden, hidden, kernel_size=3, padding=1)
        self.down = nn.Linear(hidden, dim)

        # zero-init down projection → identity at start
        nn.init.zeros_(self.down.weight)
        nn.init.zeros_(self.down.bias)

    def forward(self, x: torch.Tensor):
        """
        x: (B, T, D)
        """
        residual = x
        h = self.up(x)                    # (B, T, hidden)
        h = h.permute(0, 2, 1)            # (B, hidden, T)
        h = self.conv(h)
        h = h.permute(0, 2, 1)            # (B, T, hidden)
        h = self.down(h)
        return residual + h