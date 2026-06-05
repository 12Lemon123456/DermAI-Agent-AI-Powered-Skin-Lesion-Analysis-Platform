#!/usr/bin/env python3
"""训练分类模型（ResNet + 可选注意力），保存到 checkpoints/classifier.pt。"""
import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import torch
from torch.utils.data import DataLoader
from src.config import PROJECT_ROOT as ROOT, DATA_ROOT, MODEL_SAVE_DIR, CLASS_NAMES, IMG_SIZE
from src.data import ISICClassificationDataset
from src.models import build_classifier, FocalLoss
from src.metrics import compute_clf_metrics

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-dir", type=Path, default=DATA_ROOT / "ISIC" / "images")
    parser.add_argument("--csv", type=Path, default=DATA_ROOT / "ISIC" / "labels.csv")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--out", type=Path, default=MODEL_SAVE_DIR / "classifier.pt")
    args = parser.parse_args()

    MODEL_SAVE_DIR.mkdir(parents=True, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    dataset = ISICClassificationDataset(
        args.image_dir,
        csv_path=args.csv if args.csv.exists() else None,
        size=(IMG_SIZE, IMG_SIZE),
        train=True,
    )
    if len(dataset) == 0:
        print("无数据，使用虚拟数据演示保存结构。")
        model = build_classifier(num_classes=len(CLASS_NAMES), pretrained=True)
        torch.save(model.state_dict(), args.out)
        print("已保存:", args.out)
        return

    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, num_workers=0)
    model = build_classifier(num_classes=len(CLASS_NAMES), pretrained=True).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    criterion = FocalLoss(gamma=2.0)

    for epoch in range(args.epochs):
        model.train()
        total_loss = 0.0
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            opt.zero_grad()
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            opt.step()
            total_loss += loss.item()
        print(f"Epoch {epoch+1}/{args.epochs} loss={total_loss/len(loader):.4f}")

    torch.save(model.state_dict(), args.out)
    print("已保存:", args.out)


if __name__ == "__main__":
    main()
