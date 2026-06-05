# Demo Guide

## 1. Getting Started

No login is required. Open the web UI directly after starting the server:

```bash
pip install -r requirements.txt
python scripts/run_server.py
```

Navigate to `http://localhost:8000/`.

## 2. Main Workflow

1. **Upload** — Drag and drop a dermoscopic image (JPG/PNG, max 10 MB) or click to browse
2. **Select mode** — Choose full analysis, classification only, or segmentation only
3. **Configure** — Toggle lesion segmentation / lesion classification; adjust confidence threshold (default 0.6)
4. **Analyze** — Click send or use a quick-action card to start inference
5. **Review** — View probability chart, segmentation mask, structured report, and layman explanation
6. **Chat (optional)** — Ask follow-up questions about the current report (requires LLM API credentials)

## 3. Core Functions

| Function | Description | API Endpoint |
|----------|-------------|--------------|
| Full Analysis | Classification + segmentation + report | `POST /api/analyze` |
| Classification Only | 7-class probability distribution | `POST /api/analyze?mode=classify` |
| Segmentation Only | Binary lesion mask | `POST /api/analyze?mode=segment` |
| Health Check | Server and model status | `GET /api/health` |
| LLM Chat | Follow-up Q&A about report | `POST /api/chat` |
| API Docs | Interactive Swagger UI | `GET /docs` |

## 4. Example Results

**Input:** ISIC dermoscopic image (`13_ISIC_0000013.jpg`)

**Classification output:**

| Class | Probability |
|-------|------------|
| nv (melanocytic nevus) | 78.9% |
| mel (melanoma) | 10.0% |
| vasc (vascular lesion) | 7.9% |
| bcc | 1.2% |
| bkl | 1.0% |
| df | 0.7% |
| akiec | 0.3% |

**Segmentation output:**

- Lesion area ratio: 22.28%
- Decision: auto (no manual review needed)
- Confidence above threshold (0.6)

**Report highlights:**

- Structured diagnosis with confidence breakdown
- Layman-friendly explanation in plain language
- Clinical follow-up suggestions (not a substitute for professional diagnosis)

## 5. Screenshot List

| # | File | Description |
|---|------|-------------|
| 1 | `screenshots/welcome.png` | Welcome page with upload area, quick-action cards, and mode toggles |
| 2 | `screenshots/analysis-results.png` | Uploaded image, probability pie chart, and segmentation mask |
| 3 | `screenshots/report.png` | Structured analysis report and layman-friendly explanation panel |

### Suggested Additional Screenshots

- FastAPI Swagger docs (`/docs`)
- LLM chat panel with report context
- Multi-image batch analysis view
- Mobile-responsive layout
