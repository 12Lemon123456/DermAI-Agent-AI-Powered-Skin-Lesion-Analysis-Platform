"""医学图像处理AI智能体 - FastAPI 后端。"""
import base64
import io
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# 后端代码根（扁平: 项目根；部署: backend/）
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from src.config import (
    PROJECT_ROOT as ROOT,
    UPLOAD_DIR,
    CLASS_NAMES,
    IFLYTEK_API_PASSWORD,
    SPARK_HTTP_BASE_URL,
    SPARK_HTTP_MODEL,
)
from src.agent.engine import AgentEngine
from src.models.classifier import build_classifier
from src.models.unet import UNet

app = FastAPI(
    title="医学图像处理AI智能体",
    description="影像上传、病灶分割与分类、结构化报告生成",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局引擎（懒加载模型）
_engine: AgentEngine | None = None
MODEL_DIR = ROOT / "checkpoints"
FRONTEND_DIR = ROOT / "frontend"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


def get_engine() -> AgentEngine:
    global _engine
    if _engine is None:
        classifier = None
        segmenter = None
        device = "cuda" if __import__("torch").cuda.is_available() else "cpu"
        torch = __import__("torch")
        # 优先使用 HAM10000 训练得到的权重（项目根或 checkpoints 下）
        clf_path = ROOT / "classifier_ham10000.pt"
        if not clf_path.exists():
            clf_path = MODEL_DIR / "classifier_ham10000.pt"
        if not clf_path.exists():
            clf_path = MODEL_DIR / "classifier.pt"
        seg_path = MODEL_DIR / "unet.pt"
        if clf_path.exists():
            classifier = build_classifier(num_classes=len(CLASS_NAMES), pretrained=False)
            state = torch.load(clf_path, map_location=device)
            classifier.load_state_dict(state, strict=False)
            classifier.eval()
        else:
            classifier = build_classifier(num_classes=len(CLASS_NAMES), pretrained=True)
            classifier.eval()
        if seg_path.exists():
            segmenter = UNet(in_channels=3, num_classes=2)
            seg_state = torch.load(seg_path, map_location=device)
            if isinstance(seg_state, dict) and "state_dict" in seg_state:
                seg_state = seg_state["state_dict"]
            segmenter.load_state_dict(seg_state, strict=False)
            segmenter.eval()
        _engine = AgentEngine(
            classifier=classifier,
            segmenter=segmenter,
            class_names=CLASS_NAMES,
            device=device,
        )
    return _engine


def decode_image(content: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(content)).convert("RGB")
    return np.array(img)


def encode_png(arr: np.ndarray) -> str:
    if arr.dtype == np.float32:
        arr = (np.clip(arr, 0, 1) * 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@app.get("/")
async def root():
    index_path = FRONTEND_DIR / "index.html"
    if FRONTEND_DIR.exists() and index_path.exists():
        return FileResponse(index_path)
    return {"message": "医学图像处理AI智能体 API", "docs": "/docs", "app": "/app"}


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    do_seg: bool = Query(True),
    do_clf: bool = Query(True),
    uncertainty_threshold: float = Query(0.6, ge=0, le=1),
):
    """上传一张影像，返回分析报告与分割结果（base64 PNG）。"""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "请上传图片文件（如 JPEG/PNG）")
    content = await file.read()
    try:
        image = decode_image(content)
    except Exception as e:
        raise HTTPException(400, f"无法解析图片: {e}")
    engine = get_engine()
    report, mask, prob_map = engine.run_pipeline(
        image, do_seg=do_seg, do_clf=do_clf, uncertainty_threshold=uncertainty_threshold
    )
    out = {"report": report}
    if mask is not None:
        mask_vis = mask
        if mask.dtype == np.uint8 and mask.max() <= 1:
            mask_vis = (mask * 255).astype(np.uint8)
        out["mask_b64"] = encode_png(mask_vis)
    if prob_map is not None:
        out["prob_map_b64"] = encode_png(prob_map)
    return out


@app.post("/api/report/text")
async def report_text(file: UploadFile = File(...)):
    """上传影像，仅返回文本报告。"""
    content = await file.read()
    image = decode_image(content)
    engine = get_engine()
    report, _, _ = engine.run_pipeline(image, do_seg=True, do_clf=True)
    text = engine.generate_report_text(report)
    return {"report_text": text, "report": report}


class ChatRequest(BaseModel):
    message: str
    report: dict | None = None  # 当前分析报告，用于上下文；无则仅一般对话


@app.post("/api/chat")
async def chat_with_llm(req: ChatRequest):
    """基于当前分析报告（可选）与讯飞星火大模型对话。"""
    if not req.message or not req.message.strip():
        raise HTTPException(400, "请输入消息")
    if not IFLYTEK_API_PASSWORD or not SPARK_HTTP_BASE_URL:
        raise HTTPException(503, "未配置讯飞星火 API，无法对话。请在 .env 中配置 IFLYTEK_API_PASSWORD。")
    try:
        from src.agent.spark_client import chat_http
    except ImportError:
        raise HTTPException(503, "讯飞星火客户端未就绪")
    system_prompt = "你是医学影像辅助说明助手，根据用户提供的分析结果或问题，用通俗语言回答。不替代医生诊断，建议有疑虑时就医。"
    user_content = req.message.strip()
    if req.report:
        summary = req.report.get("summary") or ""
        layman = req.report.get("layman_description") or ""
        if summary or layman:
            user_content = (
                "【当前分析报告摘要】\n" + (summary + "\n" if summary else "") + (layman[:800] if layman else "")
                + "\n\n【用户提问】" + req.message.strip()
            )
    reply = chat_http(
        base_url=SPARK_HTTP_BASE_URL,
        api_password=IFLYTEK_API_PASSWORD,
        user_content=user_content,
        system_prompt=system_prompt,
        temperature=0.5,
        max_tokens=1024,
        timeout=30.0,
        model=SPARK_HTTP_MODEL,
    )
    if not reply:
        raise HTTPException(502, "大模型未返回内容，请稍后重试")
    return {"reply": reply}


@app.get("/api/classes")
async def list_classes():
    return {"classes": CLASS_NAMES}


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool


@app.get("/api/health", response_model=HealthResponse)
async def health():
    try:
        get_engine()
        return HealthResponse(status="ok", models_loaded=True)
    except Exception:
        return HealthResponse(status="ok", models_loaded=False)


@app.get("/app", response_class=HTMLResponse)
async def serve_app():
    index_path = FRONTEND_DIR / "index.html"
    if FRONTEND_DIR.exists() and index_path.exists():
        return FileResponse(index_path)
    return HTMLResponse("<p>前端未找到 index.html</p>", status_code=404)


def main():
    import uvicorn
    from src.config import API_HOST, API_PORT
    uvicorn.run(app, host=API_HOST, port=API_PORT)


if __name__ == "__main__":
    main()
