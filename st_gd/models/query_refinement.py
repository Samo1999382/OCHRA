"""
Query-Guided Feature Refinement (paper Sec 3.5).
Uses Grounding DINO's language-guided queries to build a
text-aligned per-frame feature.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class QueryGuidedRefinement(nn.Module):
    def __init__(self, dim: int = 256, top_k: int = 8):
        super().__init__()
        self.dim = dim
        self.top_k = top_k

    def forward(
        self,
        visual_queries: torch.Tensor,   # (B, T, N_q, D)
        text_query: torch.Tensor,       # (B, D)
    ):
        """
        Returns:
            frame_features: (B, T, D)
        """
        B, T, N_q, D = visual_queries.shape
        # cosine similarity: (B, T, N_q)
        v = F.normalize(visual_queries, dim=-1)
        c = F.normalize(text_query, dim=-1).unsqueeze(1).unsqueeze(2)  # (B,1,1,D)
        sim = (v * c).sum(-1)                                          # (B,T,N_q)

        # top-K per frame
        k = min(self.top_k, N_q)
        topk_scores, topk_idx = sim.topk(k, dim=-1)                    # (B,T,k)

        # gather corresponding queries
        gather_idx = topk_idx.unsqueeze(-1).expand(-1, -1, -1, D)     # (B,T,k,D)
        selected = torch.gather(visual_queries, 2, gather_idx)         # (B,T,k,D)

        # softmax over k
        weights = F.softmax(topk_scores, dim=-1).unsqueeze(-1)         # (B,T,k,1)
        frame_feat = (selected * weights).sum(dim=2)                   # (B,T,D)
        return frame_feat