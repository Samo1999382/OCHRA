"""
Losses from paper Sec 3.7 (Eqs. 6-8).
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


def _one_hot_temporal(target: torch.Tensor, T: int) -> torch.Tensor:
    """target: (B,) int. Returns (B, T) soft target (delta at index)."""
    B = target.shape[0]
    out = torch.zeros(B, T, device=target.device)
    valid = (target >= 0) & (target < T)
    out[torch.arange(B)[valid], target[valid]] = 1.0
    return out


def _bce_temporal(logits: torch.Tensor, target_start, target_end, T):
    """Binary cross entropy over start/end positions."""
    tgt_s = _one_hot_temporal(target_start, T)
    tgt_e = _one_hot_temporal(target_end, T)
    # soft targets → use binary_cross_entropy_with_logits with soft labels
    loss_s = F.binary_cross_entropy_with_logits(logits["start_logits"], tgt_s)
    loss_e = F.binary_cross_entropy_with_logits(logits["end_logits"], tgt_e)
    return loss_s + loss_e


def _giou(box1, box2, eps=1e-7):
    """GIoU between two (N,4) xyxy boxes in [0,1]."""
    x1 = torch.max(box1[:, 0], box2[:, 0])
    y1 = torch.max(box1[:, 1], box2[:, 1])
    x2 = torch.min(box1[:, 2], box2[:, 2])
    y2 = torch.min(box1[:, 3], box2[:, 3])
    inter = (x2 - x1).clamp(min=0) * (y2 - y1).clamp(min=0)
    a1 = (box1[:, 2] - box1[:, 0]) * (box1[:, 3] - box1[:, 1])
    a2 = (box2[:, 2] - box2[:, 0]) * (box2[:, 3] - box2[:, 1])
    union = a1 + a2 - inter + eps
    iou = inter / union
    # smallest enclosing box
    cx1 = torch.min(box1[:, 0], box2[:, 0])
    cy1 = torch.min(box1[:, 1], box2[:, 1])
    cx2 = torch.max(box1[:, 2], box2[:, 2])
    cy2 = torch.max(box1[:, 3], box2[:, 3])
    area_c = (cx2 - cx1) * (cy2 - cy1) + eps
    return iou - (area_c - union) / area_c


def stgd_loss(
    outputs,
    targets,
    T: int,
    lambda_s: float = 1.0,
    lambda_e: float = 1.0,
    lambda_t: float = 1.0,
    lambda_box: float = 5.0,
    lambda_giou: float = 2.0,
):
    """
    outputs: dict from STGD forward
    targets: dict with start (B,), end (B,), boxes (B,T,4)
    """
    loss = 0.0

    # ---- temporal (start/end BCE) ----
    loss += lambda_s * F.binary_cross_entropy_with_logits(
        outputs["start_logits"],
        _one_hot_temporal(targets["start"], T),
    )
    loss += lambda_e * F.binary_cross_entropy_with_logits(
        outputs["end_logits"],
        _one_hot_temporal(targets["end"], T),
    )

    # ---- temporal confidence ----
    loss += lambda_t * F.binary_cross_entropy_with_logits(
        outputs["temporal_scores"],
        _one_hot_temporal(targets["start"], T),
    )

    # ---- spatial (only on ground-truth segment) ----
    B = targets["boxes"].shape[0]
    spatial_loss = 0.0
    count = 0
    for b in range(B):
        s = int(targets["start"][b].item())
        e = int(targets["end"][b].item())
        if e <= s:
            continue
        pred_b = outputs["boxes"][b, s:e]                  # (L,4)
        gt_b = targets["boxes"][b, s:e]
        l1 = F.smooth_l1_loss(pred_b, gt_b, reduction="sum")
        giou = 1.0 - _giou(pred_b, gt_b).mean()
        spatial_loss += l1 * lambda_box + giou * lambda_giou
        count += 1
    if count > 0:
        loss += spatial_loss / count

    return loss