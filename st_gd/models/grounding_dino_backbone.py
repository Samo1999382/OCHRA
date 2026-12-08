"""
Frozen Grounding DINO + S-T PEFT adapters in the visual encoder.
We keep both vision and language branches of GD frozen, but add
S-T adapters after each Swin stage.
"""
import torch
import torch.nn as nn

from .adapters.st_adapter import STAdapter


class GroundingDINOBackbone(nn.Module):
    """
    Loads the official Grounding DINO checkpoint, then:
      - freezes everything
      - inserts an S-T adapter at the end of every Swin stage
    """

    def __init__(
        self,
        config_path: str,
        ckpt_path: str,
        hidden_dim: int = 256,
    ):
        super().__init__()

        from groundingdino.util.inference import load_model
        self.gd = load_model(config_path, ckpt_path)

        # Freeze the entire GD model
        for p in self.gd.parameters():
            p.requires_grad = False

        # Insert S-T adapters into the Swin backbone
        self._install_adapters(self.gd.backbone, hidden_dim)

    def _install_adapters(self, backbone, hidden_dim: int):
        """
        Swin has 4 stages: body[0..3]. Each ends with a PatchMerging
        (or BasicLayer). We wrap each stage's output with an S-T adapter.
        """
        self.adapters = nn.ModuleList()
        for stage in backbone.body:
            # Detect channel dimension from the stage
            # Swin-T: 96, 192, 384, 768
            in_ch = stage.blocks[-1].norm2.weight.shape[0] \
                if hasattr(stage.blocks[-1], "norm2") else hidden_dim
            # input channels to a conv = last block's feature dim
            adapter = STAdapter(in_channels=in_ch)
            self.adapters.append(adapter)

        # Patch each stage's forward
        self._orig_forwards = []
        for idx, stage in enumerate(backbone.body):
            self._orig_forwards.append(stage.forward)
            stage.forward = self._make_patched_forward(stage, idx)

    def _make_patched_forward(self, stage, idx):
        orig = stage.forward
        adapter = self.adapters[idx]
        return lambda x, *a, **kw: adapter(orig(x, *a, **kw))

    def forward(self, video: torch.Tensor):
        """
        Args:
            video: (B*T, 3, H, W)
        Returns:
            visual_features: (B*T, C, H', W')  (Swin output)
            gd_outputs: full Grounding DINO output dict
        """
        # Video is (B,T,3,H,W) -> flatten to (B*T,3,H,W)
        return self.gd(video)