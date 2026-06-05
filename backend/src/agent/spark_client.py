"""讯飞星火 Spark 大模型客户端：HTTP（深度推理接口）与 WebSocket 两种调用方式。"""
import base64
import hashlib
import hmac
import json
from datetime import datetime
from time import mktime
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from wsgiref.handlers import format_date_time


def _build_auth_url(
    host: str,
    path: str,
    api_key: str,
    api_secret: str,
) -> str:
    """生成带鉴权参数的 WebSocket URL（讯飞通用鉴权）。"""
    now = datetime.now()
    date = format_date_time(mktime(now.timetuple()))
    tmp = f"host: {host}\ndate: {date}\nGET {path} HTTP/1.1"
    tmp_sha = hmac.new(
        api_secret.encode("utf-8"),
        tmp.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    signature = base64.b64encode(tmp_sha).decode("utf-8")
    authorization_origin = (
        f'api_key="{api_key}", algorithm="hmac-sha256", '
        f'headers="host date request-line", signature="{signature}"'
    )
    authorization = base64.b64encode(authorization_origin.encode("utf-8")).decode("utf-8")
    params = {"authorization": authorization, "date": date, "host": host}
    return f"wss://{host}{path}?{urlencode(params)}"


def chat_http(
    base_url: str,
    api_password: str,
    user_content: str,
    system_prompt: Optional[str] = None,
    temperature: float = 0.5,
    max_tokens: int = 1024,
    timeout: float = 30.0,
    model: str = "spark-x",
) -> str:
    """
    使用星火深度推理 HTTP 接口调用大模型（兼容 OpenAI 风格）。
    文档：https://www.xfyun.cn/doc/spark/X1http.html
    鉴权：Authorization: Bearer APIPassword（控制台 http 服务接口认证信息）。
    成功返回助手回复全文，失败返回空字符串。
    """
    url = base_url.rstrip("/") + "/chat/completions"
    messages: List[Dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_content})
    body = {
        "model": model,
        "user": "medical_agent",
        "messages": messages,
        "stream": False,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        req = Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_password}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("code") != 0:
            return ""
        choices = data.get("choices") or []
        if not choices:
            return ""
        msg = choices[0].get("message") or {}
        return (msg.get("content") or "").strip()
    except (HTTPError, URLError, json.JSONDecodeError, KeyError):
        return ""


def _build_request_payload(
    app_id: str,
    messages: List[Dict[str, str]],
    domain: str,
    temperature: float = 0.5,
    max_tokens: int = 1024,
) -> Dict[str, Any]:
    """构造星火 WebSocket 请求体。"""
    text = [{"role": m["role"], "content": m["content"]} for m in messages]
    return {
        "header": {"app_id": app_id, "uid": "medical_agent"},
        "parameter": {
            "chat": {
                "domain": domain,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        },
        "payload": {"message": {"text": text}},
    }


def chat(
    app_id: str,
    api_key: str,
    api_secret: str,
    host: str,
    path: str,
    domain: str,
    user_content: str,
    system_prompt: Optional[str] = None,
    temperature: float = 0.5,
    max_tokens: int = 1024,
    timeout: float = 30.0,
) -> str:
    """
    同步调用星火对话，返回助手回复全文。
    若未安装 websocket-client 或调用失败，返回空字符串。
    """
    try:
        import websocket
    except ImportError:
        return ""

    url = _build_auth_url(host, path, api_key, api_secret)
    messages: List[Dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": user_content})
    payload = _build_request_payload(app_id, messages, domain, temperature, max_tokens)

    result: List[str] = []
    done = {"finished": False}

    def _on_open(ws):
        try:
            ws.send(json.dumps(payload))
        except Exception:
            done["finished"] = True

    def _on_message(ws, message):
        try:
            data = json.loads(message)
            header = data.get("header", {})
            if header.get("code") != 0:
                done["finished"] = True
                return
            if header.get("status") == 2:
                done["finished"] = True
            choices = data.get("payload", {}).get("choices", {})
            for t in choices.get("text", []):
                if isinstance(t, dict) and "content" in t:
                    result.append(t["content"])
        except (json.JSONDecodeError, KeyError):
            pass

    def _on_error(ws, error):
        done["finished"] = True

    ws_app = websocket.WebSocketApp(
        url,
        on_open=_on_open,
        on_message=_on_message,
        on_error=_on_error,
    )
    ws_app.run_forever(
        skip_utf8_validation=True,
        ping_interval=20,
        ping_timeout=10,
    )
    return "".join(result).strip()
