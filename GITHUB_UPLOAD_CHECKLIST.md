# GitHub Upload Checklist

Use this checklist before publishing the portfolio version to GitHub.

## Documentation

| Item | Status | Notes |
|------|--------|-------|
| README.md complete | ✅ | English, portfolio-oriented, all 11 sections |
| PROJECT_INFO.md | ✅ | Project summary for recruiters |
| DEMO.md | ✅ | Workflow and screenshot guide |
| LICENSE (MIT) | ✅ | `LICENSE` file included |
| requirements.txt | ✅ | Python dependencies listed |
| .env.example | ✅ | All sensitive vars as empty placeholders |
| .gitignore | ✅ | Excludes weights, data, secrets, caches |

## Assets

| Item | Status | Notes |
|------|--------|-------|
| Screenshots exist | ✅ | 3 screenshots in `screenshots/` |
| Architecture diagram | ⚠️ | Mermaid in README; source at `docs/architecture.mmd` — consider rendering to PNG |
| Model weights docs | ✅ | `models/README.md` explains checkpoint placement |

## Security

| Item | Status | Notes |
|------|--------|-------|
| `.env` excluded | ✅ | Not copied to portfolio |
| API keys removed | ✅ | No real credentials in portfolio files |
| Model weights excluded | ✅ | `classifier_ham10000.pt` not copied |
| Dataset excluded | ✅ | `data/`, `uploads/` not copied |
| Thesis/documents excluded | ✅ | `docx/` folder not copied |

## Sensitive Files Found in Original Project (NOT in portfolio)

| File | Risk | Action Taken |
|------|------|-------------|
| `.env` | Contains real IFLYTEK API credentials | Excluded from portfolio |
| `classifier_ham10000.pt` | Large model weight file | Excluded from portfolio |
| `docx/` | Thesis, defense slides, task documents | Excluded from portfolio |
| `data/` | ISIC sample images and labels | Excluded from portfolio |
| `uploads/` | User-uploaded test images | Excluded from portfolio |

> **Important:** If `.env` was ever committed to git history in the original project, rotate all API keys before publishing.

## Runnable

| Item | Status | Notes |
|------|--------|-------|
| Can install dependencies | ✅ | `pip install -r requirements.txt` |
| Can start server | ✅ | `python scripts/run_server.py` |
| Works without weights | ✅ | ImageNet + OpenCV fallback |
| Works without LLM keys | ✅ | Core analysis only |

## Ready to Upload?

**Yes** — this portfolio version is ready for public GitHub upload.

### Upload Steps

```bash
cd Github_Portfolio
git init
git add .
git commit -m "Initial commit: Dermoscopy AI Analysis Agent portfolio"
git remote add origin https://github.com/YOUR_USERNAME/dermoscopy-ai-agent.git
git push -u origin main
```

## Suggested Improvements Before/After Upload

### Screenshots to Add

- [ ] FastAPI Swagger UI (`/docs`)
- [ ] LLM chat panel screenshot
- [ ] Architecture diagram as rendered PNG (from `docs/architecture.mmd`)

### Architecture Diagram

- [ ] Render `docs/architecture.mmd` to `docs/architecture.png` for README embedding
- [ ] Current README uses inline Mermaid (renders on GitHub automatically)
