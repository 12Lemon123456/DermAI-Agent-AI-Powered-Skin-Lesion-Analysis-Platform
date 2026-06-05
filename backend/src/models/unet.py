"""U-Net 医学图像分割模型。"""
import torch
import torch.nn as nn
from typing import List, Optional


class DoubleConv(nn.Module):
    def __init__(self, in_c: int, out_c: int, mid_c: Optional[int] = None):
        super().__init__()
        mid_c = mid_c or out_c
        self.conv = nn.Sequential(
            nn.Conv2d(in_c, mid_c, 3, padding=1),
            nn.BatchNorm2d(mid_c),
            nn.ReLU(inplace=True),
            nn.Conv2d(mid_c, out_c, 3, padding=1),
            nn.BatchNorm2d(out_c),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.conv(x)


class Down(nn.Module):
    def __init__(self, in_c: int, out_c: int):
        super().__init__()
        self.pool_conv = nn.Sequential(
            nn.MaxPool2d(2),
            DoubleConv(in_c, out_c),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.pool_conv(x)


class Up(nn.Module):
    def __init__(self, in_c: int, out_c: int):
        super().__init__()
        self.up = nn.ConvTranspose2d(in_c, in_c // 2, kernel_size=2, stride=2)
        self.conv = DoubleConv(in_c, out_c)

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        x = self.up(x)
        diffY = skip.size(2) - x.size(2)
        diffX = skip.size(3) - x.size(3)
        x = nn.functional.pad(x, (diffX // 2, diffX - diffX // 2, diffY // 2, diffY - diffY // 2))
        x = torch.cat([skip, x], dim=1)
        return self.conv(x)


class UNet(nn.Module):
    """U-Net: 编码器-解码器 + 跳跃连接，用于病灶分割。"""

    def __init__(
        self,
        in_channels: int = 3,
        num_classes: int = 2,
        features: List[int] = (64, 128, 256, 512, 1024),
    ):
        super().__init__()
        self.encoder = nn.ModuleList()
        self.decoder = nn.ModuleList()
        self.pool = nn.MaxPool2d(2)

        # Encoder
        self.encoder.append(DoubleConv(in_channels, features[0]))
        for i in range(len(features) - 1):
            self.encoder.append(Down(features[i], features[i + 1]))

        # Bottleneck
        self.bottleneck = Down(features[-1], features[-1] * 2)

        # Decoder
        for i in range(len(features) - 1, 0, -1):
            self.decoder.append(Up(features[i] * 2, features[i - 1]))
        self.decoder.append(nn.Conv2d(features[0], num_classes, 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        skips = []
        for enc in self.encoder:
            x = enc(x)
            skips.append(x)
        x = self.bottleneck(x)
        skips = skips[::-1]
        for i, dec in enumerate(self.decoder[:-1]):
            x = dec(x, skips[i])
        x = self.decoder[-1](x)
        return x
