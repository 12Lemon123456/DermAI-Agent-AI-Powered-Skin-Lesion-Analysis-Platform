"""分类模型：基于 ResNet 的迁移学习，支持注意力与多病种。"""
import torch
import torch.nn as nn
from torchvision import models
from typing import Optional, List


def build_classifier(
    num_classes: int = 7,
    backbone: str = "resnet18",
    pretrained: bool = True,
    use_attention: bool = False,
) -> nn.Module:
    """构建分类器：ResNet 骨干 + 全连接头。"""
    if backbone == "resnet18":
        weights = models.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
        backbone_model = models.resnet18(weights=weights)
        feat_dim = 512
    elif backbone == "resnet34":
        weights = models.ResNet34_Weights.IMAGENET1K_V1 if pretrained else None
        backbone_model = models.resnet34(weights=weights)
        feat_dim = 512
    elif backbone == "resnet50":
        weights = models.ResNet50_Weights.IMAGENET1K_V1 if pretrained else None
        backbone_model = models.resnet50(weights=weights)
        feat_dim = 2048
    else:
        backbone_model = models.resnet18(weights=None)
        feat_dim = 512

    if use_attention:
        return ClassifierWithAttention(backbone_model, feat_dim, num_classes)
    backbone_model.fc = nn.Linear(feat_dim, num_classes)
    return backbone_model


class ChannelAttention(nn.Module):
    def __init__(self, channels: int, reduction: int = 16):
        super().__init__()
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Sequential(
            nn.Linear(channels, channels // reduction),
            nn.ReLU(inplace=True),
            nn.Linear(channels // reduction, channels),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, c, _, _ = x.size()
        y = self.pool(x).view(b, c)
        y = self.fc(y).view(b, c, 1, 1)
        return x * y


class ClassifierWithAttention(nn.Module):
    """ResNet 骨干 + 特征注意力 + 分类头。"""

    def __init__(self, backbone: nn.Module, feat_dim: int, num_classes: int, reduction: int = 16):
        super().__init__()
        self.backbone = backbone
        if hasattr(backbone, "fc"):
            backbone.fc = nn.Identity()
        self.attn_scale = nn.Sequential(
            nn.Linear(feat_dim, max(feat_dim // reduction, 32)),
            nn.ReLU(inplace=True),
            nn.Linear(max(feat_dim // reduction, 32), feat_dim),
            nn.Sigmoid(),
        )
        self.fc = nn.Linear(feat_dim, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        feat = self.backbone(x)
        if feat.dim() == 4:
            feat = feat.mean([2, 3])
        feat = feat * self.attn_scale(feat)
        return self.fc(feat)
