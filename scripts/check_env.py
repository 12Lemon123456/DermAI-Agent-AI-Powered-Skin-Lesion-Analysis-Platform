#!/usr/bin/env python3
"""Environment checks for Windows/macOS/Linux deployment (exit 0=ok, 1=critical)."""
from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _has_venv() -> bool:
    if sys.platform == "win32":
        return (ROOT / ".venv" / "Scripts" / "python.exe").is_file()
    return (ROOT / ".venv" / "bin" / "python").is_file()


def _load_env_keys() -> dict[str, str]:
    keys: dict[str, str] = {}
    for name in (".env",):
        p = ROOT / name
        if not p.is_file():
            continue
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            keys[k.strip()] = v.strip()
    xf = ROOT / "config" / "xunfei.env"
    if xf.is_file():
        for line in xf.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            keys[k.strip()] = v.strip()
    return keys


def _xunfei_configured(keys: dict[str, str]) -> bool:
    pw = keys.get("IFLYTEK_API_PASSWORD") or keys.get("XFYUN_API_PASSWORD") or ""
    if pw and pw not in ("", "your_http_api_password"):
        return True
    return False


def main() -> int:
    log_path = ROOT / "logs" / "check_env.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []

    def log(msg: str) -> None:
        lines.append(msg)
        print(msg)

    critical = False

    log("=== check_env.py ===")
    log(f"ROOT={ROOT}")

    py = sys.version.split()[0]
    log(f"[OK] Python {py}")

    if not _has_venv():
        log("[WARN] .venv not found — run install_env.bat first (imports skipped)")
        try:
            import fastapi  # noqa: F401
            import uvicorn  # noqa: F401
            import torch  # noqa: F401

            log("[OK] Imports: fastapi, uvicorn, torch (system python)")
        except ImportError as e:
            log(f"[WARN] System Python import: {e} — expected before install_env")
        critical = False
    else:
        log("[OK] .venv exists")
        try:
            import fastapi  # noqa: F401
            import uvicorn  # noqa: F401
            import torch  # noqa: F401

            log("[OK] Imports: fastapi, uvicorn, torch")
        except ImportError as e:
            log(f"[FAIL] Import error: {e}")
            critical = True

    env_f = ROOT / ".env"
    win_f = ROOT / ".env.windows"
    if env_f.is_file():
        log("[OK] .env present")
    elif win_f.is_file():
        log("[WARN] .env missing — copy from .env.windows (init_project.bat)")
    else:
        log("[WARN] no .env or .env.windows")

    keys = _load_env_keys()
    if _xunfei_configured(keys):
        log("[OK] Xunfei HTTP password appears configured (IFLYTEK_API_PASSWORD or XFYUN_API_PASSWORD)")
    else:
        log("[WARN] Xunfei chat disabled until IFLYTEK_API_PASSWORD / XFYUN_API_PASSWORD is set (core image API still works)")

    port = int(os.environ.get("API_PORT", keys.get("API_PORT", "8000") or "8000"))
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        log(f"[OK] Port {port} is free")
    except OSError:
        log(f"[WARN] Port {port} may be in use")
    finally:
        s.close()

    body = "\n".join(lines) + "\n"
    log_path.write_text(body, encoding="utf-8")
    log(f"Wrote {log_path}")

    return 1 if critical else 0


if __name__ == "__main__":
    raise SystemExit(main())
