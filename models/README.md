# Model Weights

Trained model checkpoints are **not included** in this repository due to file size and licensing constraints.

## Expected Files

Place weights in the `checkpoints/` directory at the project root:

| File | Description |
|------|-------------|
| `classifier_ham10000.pt` | Preferred 7-class HAM10000 classifier (ResNet18) |
| `classifier.pt` | Fallback classifier weights |
| `unet.pt` | U-Net binary lesion segmentation model |

## Without Weights

The application still runs without trained checkpoints:

- **Classification** falls back to ImageNet-pretrained ResNet18
- **Segmentation** falls back to OpenCV threshold-based mask generation

## Training Your Own Weights

```bash
# Classifier
python scripts/train_classifier.py \
  --image-dir data/ISIC/images \
  --csv data/ISIC/labels.csv \
  --epochs 10

# Segmenter
python scripts/train_segmenter.py \
  --image-dir data/ISIC/images \
  --mask-dir data/ISIC/masks \
  --epochs 20
```

See `docs/ISIC_Challenge_Data.md` for dataset download instructions.
