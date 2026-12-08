"""
Top-level ST-GD model wiring everything together.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from .medvlm_backbone import MedVLMLanguageBackbone
from .grounding_dino_backbone import GroundingDINOBackbone
from .adapters.temporal_adapter import TemporalAdapter
from .adapters.temporal_diff_adapter import TemporalDiffAdapter
from .query_refinement import QueryGuidedRefinement
from .temporal_decoder import TemporalDecoder


class STGD(nn.Module):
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
    ):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.max_len = max_video_len

        # --- frozen + PEFT backbones ---
        self.text_backbone = MedVLMLanguageBackbone(
            medvlm_path, lora_r=lora_r, lora_alpha=lora_alpha
        )
        self.vision_backbone = GroundingDINOBackbone(
            grounding_dino_config, grounding_dino_ckpt, hidden_dim=hidden_dim
        )

        # --- project MedVLM text features into GD dim ---
        self.text_proj = nn.Linear(self._medvlm_dim(), hidden_dim)

        # --- temporal adapters around fusion ---
        self.temporal_adapter_enc = TemporalAdapter(hidden_dim)
        self.temporal_diff_enc = TemporalDiffAdapter(hidden_dim)
        self.temporal_adapter_dec = TemporalAdapter(hidden_dim)
        self.temporal_diff_dec = TemporalDiffAdapter(hidden_dim)

        # --- query-guided refinement ---
        self.refine = QueryGuidedRefinement(dim=hidden_dim, top_k=8)

        # --- from-scratch temporal head ---
        self.temporal_decoder = TemporalDecoder(
            dim=hidden_dim, max_len=max_video_len
        )

    def _medvlm_dim(self) -> int:
        # pick from the language model config
        return self.text_backbone.lm.config.hidden_size

    # -------- freezing --------
    def freeze_backbones(self):
        for p in self.text_backbone.parameters():
            if "lora_" not in p.__class__.__name__.lower():
                p.requires_grad = False
        # text backbone LoRA params stay trainable
        for name, p in self.text_backbone.named_parameters():
            if "lora_" in name:
                p.requires_grad = True

        for p in self.vision_backbone.parameters():
            p.requires_grad = False
        # only S-T adapters inside the vision backbone are trainable
        for adapter in self.vision_backbone.adapters:
            for p in adapter.parameters():
                p.requires_grad = True

    # -------- forward --------
    def forward(self, video, text_queries, return_aux: bool = False):
        """
        Args:
            video: (B, T, 3, H, W)
            text_queries: list[str]
        """
        B, T, C, H, W = video.shape
        device = video.device

        # 1. text branch
        text_feats, _ = self.text_backbone(text_queries)   # (B, L, D_t)
        text_cls = text_feats[:, 0]                         # (B, D_t)
        text_cls = self.text_proj(text_cls)                # (B, D)

        # 2. vision branch (frozen GD + adapters)
        flat_video = video.reshape(B * T, C, H, W)
        gd_out = self.vision_backbone(flat_video)

        # 3. extract per-frame visual queries
        # gd_out["pred_boxes"] etc. from the GD decoder.
        # For brevity, we take the penultimate decoder hidden state
        visual_queries = gd_out.get("pred_queries", None)
        if visual_queries is None:
            # Fallback: use encoded features
            visual_queries = gd_out["memory"].reshape(B, T, -1, self.hidden_dim)
        # ensure shape (B, T, N_q, D)
        B_T, N_q, D = visual_queries.shape
        visual_queries = visual_queries.reshape(B, T, N_q, D)
        # project if needed
        if D != self.hidden_dim:
            visual_queries = nn.functional.adaptive_avg_pool1d(
                visual_queries.reshape(B * T * N_q, 1, D),
                self.hidden_dim,
            ).reshape(B, T, N_q, self.hidden_dim)

        # 4. temporal adapters (before refinement)
        vq_flat = visual_queries.reshape(B * T, N_q, self.hidden_dim)
        vq_flat = self.temporal_adapter_enc(vq_flat)
        vq_flat = self.temporal_diff_enc(vq_flat)
        visual_queries = vq_flat.reshape(B, T, N_q, self.hidden_dim)

        # 5. query-guided refinement
        frame_feats = self.refine(visual_queries, text_cls)  # (B, T, D)

        # 6. more temporal adapters
        frame_feats = self.temporal_adapter_dec(frame_feats)
        frame_feats = self.temporal_diff_dec(frame_feats)

        # 7. temporal decoder
        start_logits, end_logits, scores, boxes = self.temporal_decoder(frame_feats)

        outputs = {
            "start_logits": start_logits,
            "end_logits": end_logits,
            "temporal_scores": scores,
            "boxes": boxes,
        }
        if return_aux:
            outputs["frame_feats"] = frame_feats
            outputs["text_cls"] = text_cls
        return outputs