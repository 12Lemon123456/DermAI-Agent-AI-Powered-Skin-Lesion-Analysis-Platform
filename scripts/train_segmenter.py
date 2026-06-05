#!/usr/bin/env python3
"""训练分割模型（U-Net），保存到 checkpoints/unet.pt。"""
import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import torch
from torch.utils.data import DataLoader
from src.config import DATA_ROOT, MODEL_SAVE_DIR, SEG_SIZE
from src.data import ISICSegmentationDataset
from src.models import UNet, DiceLoss

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-dir", type=Path, default=DATA_ROOT / "ISIC" / "images")
    parser.add_argument("--mask-dir", type=Path, default=DATA_ROOT / "ISIC" / "masks")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--out", type=Path, default=MODEL_SAVE_DIR / "unet.pt")
    args = parser.parse_args()

    MODEL_SAVE_DIR.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    dataset = ISICSegmentationDataset(
        args.image_dir,
        mask_dir=args.mask_dir if args.mask_dir.exists() else None,
        size=(SEG_SIZE, SEG_SIZE),
        train=True,
    )
    if len(dataset) == 0:
        print("无数据，保存随机初始化 U-Net 结构供接口使用。")
        model = UNet(in_channels=3, num_classes=2)
        torch.save(model.state_dict(), args.out)
        print("已保存:", args.out)
        return

    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, num_workers=0)
    model = UNet(in_channels=3, num_classes=2).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    criterion = DiceLoss(num_classes=2)

    for epoch in range(args.epochs):
        model.train()
        total_loss = 0.0
        for x, m in loader:
            x, m = x.to(device), m.to(device)
            if m.max() > 1:
                m = (m > 0).long()
            opt.zero_grad()
            logits = model(x)
            loss = criterion(logits, m)
            loss.backward()
            opt.step()
            total_loss += loss.item()
        print(f"Epoch {epoch+1}/{args.epochs} loss={total_loss/len(loader):.4f}")

    torch.save(model.state_dict(), args.out)
    print("已保存:", args.out)


if __name__ == "__main__":
    main()
