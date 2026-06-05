#!/usr/bin/env python3
"""启动 FastAPI 服务与前端。"""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if (PROJECT_ROOT / "backend" / "api").is_dir():
    sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT))

if __name__ == "__main__":
    logs = PROJECT_ROOT / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    try:
        (logs / "backend.pid").write_text(str(os.getpid()), encoding="utf-8")
    except OSError:
        pass
    import uvicorn
    from src.config import API_HOST, API_PORT
    uvicorn.run(
        "api.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,
    )
