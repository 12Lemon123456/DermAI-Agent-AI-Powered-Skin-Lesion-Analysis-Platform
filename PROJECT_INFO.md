# Project Information

## Project Name

**Dermoscopy AI Analysis Agent**

## Project Type

Full-stack AI web application — computer vision inference service with interactive browser UI and optional LLM enhancement.

## Tech Stack

| Category | Technologies |
|----------|-------------|
| Language | Python 3.9+ |
| Backend Framework | FastAPI, Uvicorn |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Deep Learning | PyTorch, torchvision (ResNet18, U-Net) |
| Image Processing | OpenCV, Albumentations, Pillow, SimpleITK |
| ML Utilities | scikit-learn, numpy, pandas |
| LLM (optional) | iFlytek Spark API (HTTP + WebSocket) |
| Config | python-dotenv, pydantic-settings |

## Dataset

| Dataset | Purpose | License |
|---------|---------|---------|
| [ISIC Challenge](https://challenge.isic-archive.com/data/) | Dermoscopic images & segmentation masks | CC-0 |
| [HAM10000](https://www.kaggle.com/kmader/skin-cancer-mnist-ham10000) | 7-class skin lesion classification labels | CC BY-NC-SA |

## Architecture

```
User → Web UI (Vanilla JS) → FastAPI Backend → Agent Engine
                                                    ├── Image Preprocessing (OpenCV / Albumentations)
                                                    ├── ResNet18 Classifier (7 classes)
                                                    ├── U-Net Segmenter (binary mask)
                                                    ├── Structured Report Generator
                                                    └── Spark LLM Client (optional)
```

Key design decisions:

- **Lazy model loading** — models are loaded on first request to reduce startup time
- **Graceful degradation** — works without trained weights or LLM credentials
- **Uncertainty-aware logic** — flags low-confidence predictions for human review
- **Agent orchestration** — single engine coordinates the full inference pipeline

## My Contributions

1. End-to-end inference pipeline design and agent orchestration
2. FastAPI REST API with image upload, analysis, health checks, and optional chat
3. ResNet18 classifier and U-Net segmenter with Focal Loss and Dice Loss
4. OpenCV / Albumentations preprocessing pipeline for ISIC-style datasets
5. iFlytek Spark LLM integration (HTTP + WebSocket) with optional feature degradation
6. Interactive web frontend with upload, visualization, history, and export
7. Training scripts, environment bootstrap, and functional test utilities
8. Evaluation metric helpers (accuracy, F1, AUC, Dice, IoU)

## Key Features

- 7-class skin lesion classification (akiec, bcc, bkl, df, mel, nv, vasc)
- Binary lesion segmentation with model-based or OpenCV fallback
- Structured JSON reports with confidence scores and uncertainty flags
- Layman-friendly explanations with clinical follow-up suggestions
- Optional LLM-powered report enhancement and conversational Q&A
- Drag-and-drop web UI with probability charts and mask overlays
- OpenAPI documentation at `/docs`

## Results

- Functional end-to-end demo: upload → classify → segment → report
- Supports full pipeline, classification-only, and segmentation-only modes
- Example output: nv (melanocytic nevus) at 78.9% confidence with 22.3% lesion area
- Metric computation utilities implemented (benchmarks not yet published)

## Suitable Job Roles

- Python Developer
- Backend Developer
- AI Application Developer
- Computer Vision Engineer
- Machine Learning Engineer
- Full-Stack Developer (Python + Web)
- MLOps Engineer (inference service deployment)
