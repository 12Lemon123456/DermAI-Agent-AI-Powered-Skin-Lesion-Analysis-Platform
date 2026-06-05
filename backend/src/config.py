"""系统配置：路径、超参数、模型选择。"""
import os
from pathlib import Path


def _detect_project_root() -> Path:
    """Bundle root (contains frontend/, uploads/). Works for src/ and backend/src/ layouts."""
    here = Path(__file__).resolve()
    p = here.parent.parent
    if (p / "frontend").is_dir():
        return p
    if (p.parent / "frontend").is_dir():
        return p.parent
    return p


# 项目根目录（部署包含 backend/ 时指向含 frontend 的目录）
PROJECT_ROOT = _detect_project_root()


def _env_first(*names: str, default: str = "") -> str:
    """Read first non-empty environment variable among names (supports XFYUN_* aliases)."""
    for name in names:
        v = os.environ.get(name, "").strip()
        if v:
            return v
    return default


# 加载 .env 与可选 config/xunfei.env（Windows 部署可将讯飞变量集中于此）
try:
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env")
    _xunfei_env = PROJECT_ROOT / "config" / "xunfei.env"
    if _xunfei_env.is_file():
        load_dotenv(_xunfei_env)
except Exception:
    pass
DATA_ROOT = PROJECT_ROOT / "data"
MODEL_SAVE_DIR = PROJECT_ROOT / "checkpoints"
UPLOAD_DIR = PROJECT_ROOT / "uploads"
REPORT_DIR = PROJECT_ROOT / "reports"

# 图像预处理
IMG_SIZE = 224
SEG_SIZE = 256
NORM_MEAN = (0.485, 0.456, 0.406)
NORM_STD = (0.229, 0.224, 0.225)

# 分类任务：与 Kaggle HAM10000 训练时的类别顺序一致（classifier_ham10000.pt）
CLASS_NAMES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
NUM_CLASSES = len(CLASS_NAMES)

# 分割
NUM_SEG_CLASSES = 2  # 背景 + 病灶

# API（可通过环境变量 API_PORT 覆盖端口，避免 8000 被占用）
API_HOST = os.environ.get("API_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("API_PORT", "8000"))

# 讯飞星火 Spark API（IFLYTEK_* 与 XFYUN_* 别名等价，便于部署模板统一命名）
# HTTP 深度推理：https://www.xfyun.cn/doc/spark/X1http.html
IFLYTEK_API_PASSWORD = _env_first("IFLYTEK_API_PASSWORD", "XFYUN_API_PASSWORD")
_default_http = "https://spark-api-open.xf-yun.com/v2"
SPARK_HTTP_BASE_URL = _env_first("SPARK_HTTP_BASE_URL", "XFYUN_BASE_URL", default=_default_http) or _default_http
# HTTP 接口模型名（控制台与文档中的 model 字段，默认 spark-x）
SPARK_HTTP_MODEL = _env_first("SPARK_HTTP_MODEL", "XFYUN_MODEL", default="spark-x") or "spark-x"

# WebSocket — APP_ID、API_KEY、API_SECRET（控制台「Websocket服务接口认证信息」）
IFLYTEK_APP_ID = _env_first("IFLYTEK_APP_ID", "XFYUN_APP_ID")
IFLYTEK_API_KEY = _env_first("IFLYTEK_API_KEY", "XFYUN_API_KEY")
IFLYTEK_API_SECRET = _env_first("IFLYTEK_API_SECRET", "XFYUN_API_SECRET")
IFLYTEK_SPARK_WS_PATH = _env_first("IFLYTEK_SPARK_WS_PATH", "XFYUN_WS_PATH", default="/v1/x1") or "/v1/x1"
IFLYTEK_SPARK_DOMAIN = _env_first("IFLYTEK_SPARK_DOMAIN", "XFYUN_DOMAIN", default="generalv3") or "generalv3"
SPARK_HOST = _env_first("IFLYTEK_SPARK_HOST", "XFYUN_WS_HOST", default="spark-api.xf-yun.com") or "spark-api.xf-yun.com"
