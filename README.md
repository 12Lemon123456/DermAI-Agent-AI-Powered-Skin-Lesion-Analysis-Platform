# Dermoscopy AI Analysis Agent

A full-stack web application for AI-assisted analysis of dermoscopic skin images. Upload a lesion photo, run automated classification and segmentation, and review structured findings in the browser.

## Project Overview

This project is a production-style prototype that combines computer vision and optional large-language-model (LLM) enhancement into a single deployable service. It targets clinicians, researchers, and technical users who need a quick way to analyze skin lesion images and generate readable reports.

The system accepts image uploads through a REST API and web UI, runs a PyTorch-based inference pipeline (ResNet classification + U-Net segmentation), and returns JSON reports with confidence scores, lesion masks, and probability visualizations. An optional iFlytek Spark API layer can enhance layman-friendly explanations and support follow-up Q&A.

## Key Features

- **RESTful FastAPI backend** with OpenAPI docs, health checks, and multipart image upload endpoints
- **7-class skin lesion classification** using ResNet transfer learning (HAM10000 / ISIC labels: akiec, bcc, bkl, df, mel, nv, vasc)
- **U-Net lesion segmentation** with OpenCV-based fallback when no trained weights are available
- **Agent-style inference orchestration** chaining preprocessing → segmentation → classification → report generation
- **Uncertainty-aware decision logic** that flags low-confidence predictions for human review
- **Structured and layman-friendly reports** with follow-up question suggestions
- **Optional LLM integration** via iFlytek Spark HTTP/WebSocket API for report enhancement and chat
- **Interactive web UI** with drag-and-drop upload, probability charts, mask visualization, local history, and result export

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| Backend | Python 3.9+, FastAPI, Uvicorn, Pydantic |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| AI / ML | PyTorch, torchvision, OpenCV, Albumentations, scikit-learn |
| LLM (optional) | iFlytek Spark API (HTTP + WebSocket) |
| Storage | Local file system (`uploads/`, `reports/`) — no database |

## System Architecture

```mermaid
flowchart LR
    User[User] --> WebUI[Web UI]
    WebUI --> API[FastAPI Backend]
    API --> Agent[Agent Engine]
    Agent --> Preprocess[Image Preprocessing]
    Preprocess --> Clf[ResNet Classifier]
    Preprocess --> Seg[U-Net Segmenter]
    Clf --> Report[Structured Report]
    Seg --> Report
    Report --> LLM[Spark LLM - optional]
    API --> Files[(Local File Storage)]
```

The agent engine coordinates the full pipeline: images are normalized with Albumentations, passed through segmentation and classification models, evaluated against a configurable confidence threshold, and converted into structured JSON plus human-readable text.

## Project Structure

```text
Github_Portfolio/
├── backend/
│   ├── api/main.py              # FastAPI routes and model loading
│   ├── src/
│   │   ├── config.py            # Paths, class names, API settings
│   │   ├── agent/               # Inference orchestration & LLM client
│   │   ├── data/                # Dataset loaders & preprocessing
│   │   ├── models/              # ResNet classifier, U-Net, loss functions
│   │   └── metrics/             # Evaluation helpers
│   └── config/                  # Optional LLM config template
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── scripts/
│   ├── run_server.py            # Start the application
│   ├── train_classifier.py
│   └── train_segmenter.py
├── models/                      # Model weight documentation
├── checkpoints/                 # Place trained .pt files here
├── screenshots/                 # UI demo images
├── docs/                        # Dataset & deployment guides
├── requirements.txt
└── .env.example
```

## My Contributions

- Designed the end-to-end inference pipeline and agent orchestration logic
- Built FastAPI REST endpoints for image analysis, text reports, health checks, and optional LLM chat
- Implemented ResNet-based multi-class classifier and U-Net segmentation models with custom loss functions
- Developed data preprocessing pipelines using OpenCV and Albumentations for ISIC-style datasets
- Integrated iFlytek Spark API (HTTP and WebSocket) for report enhancement and conversational follow-up
- Built the web frontend for upload, multi-image analysis, probability visualization, and local session history
- Wrote training scripts, environment bootstrap tooling, and functional test utilities
- Implemented evaluation metric helpers for classification (accuracy, F1, AUC) and segmentation (Dice, IoU)

## Results

**Datasets**

- [ISIC Challenge](https://challenge.isic-archive.com/data/) — dermoscopic images and masks
- HAM10000 — 7-class skin lesion labels for classifier training

**Models**

- ResNet18 classifier — 7 skin lesion classes
- U-Net segmenter — binary lesion mask (background + lesion)

**Example API response** (`POST /api/analyze`):

```json
{
  "report": {
    "classification": {
      "class_name": "nv",
      "confidence": 0.789,
      "probabilities": {
        "akiec": 0.003, "bcc": 0.012, "bkl": 0.010,
        "df": 0.007, "mel": 0.100, "nv": 0.789, "vasc": 0.079
      }
    },
    "segmentation": {
      "lesion_area_ratio": 0.223,
      "fallback": true
    },
    "decision": "auto",
    "need_review": false
  },
  "mask_b64": "<base64 PNG>",
  "prob_map_b64": "<base64 PNG>"
}
```

## Screenshots

### Welcome / upload page

![Welcome and upload page](screenshots/welcome.png)

### Analysis results (classification + segmentation)

![Analysis results](screenshots/analysis-results.png)

### Structured report and layman explanation

![Structured report](screenshots/report.png)

## How to Run

### Prerequisites

- Python 3.9+ (3.13 supported)
- pip or Conda

### Quick Start

```bash
cd Github_Portfolio
pip install -r requirements.txt
cp .env.example .env   # optional — LLM features only
python scripts/run_server.py
```

### Access

- Web UI: `http://localhost:8000/`
- API docs: `http://localhost:8000/docs`

### Model Weights

Place trained weights in `checkpoints/` (see `models/README.md`). The app runs without weights using ImageNet-pretrained ResNet and OpenCV segmentation fallback.

### Training (optional)

```bash
python scripts/train_classifier.py \
  --image-dir data/ISIC/images \
  --csv data/ISIC/labels.csv \
  --epochs 10

python scripts/train_segmenter.py \
  --image-dir data/ISIC/images \
  --mask-dir data/ISIC/masks \
  --epochs 20
```

## Future Improvements

- Docker deployment and single-command production setup
- Published evaluation benchmarks with saved checkpoints and confusion matrices
- User authentication and persistent report storage (database-backed)
- Unit/integration tests and CI pipeline
- Frontend migration to React or Vue for better maintainability
- DICOM/CT workflow support (LIDC-IDRI extension scaffolded)

## License

MIT License — see [LICENSE](LICENSE).

When using ISIC or HAM10000 data, follow the respective dataset licenses and cite the original publications. See `docs/ISIC_Challenge_Data.md` for references.
