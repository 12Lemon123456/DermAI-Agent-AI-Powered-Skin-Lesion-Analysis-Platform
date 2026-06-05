"""损失函数：Dice Loss、Focal Loss，应对类别不平衡。"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional


class DiceLoss(nn.Module):
    """Dice 系数损失，适用于分割任务类别不平衡。"""

    def __init__(self, smooth: float = 1.0, num_classes: int = 2):
        super().__init__()
        self.smooth = smooth
        self.num_classes = num_classes

    def forward(
        self,
        logits: torch.Tensor,
        targets: torch.Tensor,
    ) -> torch.Tensor:
        # logits: (N, C, H, W), targets: (N, 1, H, W) long
        probs = F.softmax(logits, dim=1)
        loss = 0.0
        for c in range(1, self.num_classes):
            pred_c = probs[:, c]
            target_c = (targets == c).float().squeeze(1)
            intersection = (pred_c * target_c).sum()
            union = pred_c.sum() + target_c.sum()
            dice = (2 * intersection + self.smooth) / (union + self.smooth)
            loss += 1 - dice
        return loss / max(1, self.num_classes - 1)


class FocalLoss(nn.Module):
    """Focal Loss，降低易分类样本权重，应对分类不平衡。"""

    def __init__(self, gamma: float = 2.0, reduction: str = "mean", ignore_index: int = -100):
        super().__init__()
        self.gamma = gamma
        self.reduction = reduction
        self.ignore_index = ignore_index

    def forward(
        self,
        logits: torch.Tensor,
        targets: torch.Tensor,
    ) -> torch.Tensor:
        ce = F.cross_entropy(logits, targets, reduction="none", ignore_index=self.ignore_index)
        pt = torch.exp(-ce)
        focal = ((1 - pt) ** self.gamma) * ce
        if self.reduction == "mean":
            return focal.mean()
        if self.reduction == "sum":
            return focal.sum()
        return focal
