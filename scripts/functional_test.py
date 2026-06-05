#!/usr/bin/env python3
"""功能测试：健康检查、前端路由、分析接口（单图）。"""
import json
import subprocess
import sys
from pathlib import Path

BASE = "http://127.0.0.1:8000"
IMG_DIR = Path(__file__).resolve().parent.parent / "data" / "skin_samples_50"


def get(url, timeout=5):
    r = subprocess.run(
        ["curl", "-s", "-w", "%{http_code}", "-o", "/tmp/func_test_out.txt", url],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    code = int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0
    body = Path("/tmp/func_test_out.txt").read_text(errors="replace")
    return code, body


def post_analyze(file_path, do_seg=False, do_clf=True, timeout=60):
    url = f"{BASE}/api/analyze?do_seg={str(do_seg).lower()}&do_clf={str(do_clf).lower()}&uncertainty_threshold=0.6"
    r = subprocess.run(
        ["curl", "-s", "-X", "POST", url, "-F", f"file=@{file_path.resolve()}"],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr or "curl failed")
    return 200, json.loads(r.stdout)


def main():
    ok = 0
    fail = 0

    # 1. 健康检查
    try:
        code, raw = get(f"{BASE}/api/health")
        if code != 200:
            print(f"[FAIL] GET /api/health -> {code}")
            fail += 1
        else:
            data = json.loads(raw)
            if "status" in data and data["status"] == "ok":
                print(f"[OK] GET /api/health -> 200, models_loaded={data.get('models_loaded')}")
                ok += 1
            else:
                print("[FAIL] GET /api/health 响应格式异常")
                fail += 1
    except Exception as e:
        print(f"[FAIL] GET /api/health 请求异常: {e}")
        fail += 1
        print("提示: 请先启动后端: python scripts/run_server.py")
        return 1

    # 2. 前端首页
    try:
        code, body = get(f"{BASE}/")
        if code != 200:
            print(f"[FAIL] GET / -> {code}")
            fail += 1
        elif "<!DOCTYPE html>" not in body and "<title>" not in body:
            print("[FAIL] GET / 未返回 HTML")
            fail += 1
        else:
            print("[OK] GET / 返回前端 HTML")
            ok += 1
    except Exception as e:
        print(f"[FAIL] GET / 异常: {e}")
        fail += 1

    # 3. 静态资源
    try:
        code, _ = get(f"{BASE}/static/app.js")
        if code != 200:
            print(f"[FAIL] GET /static/app.js -> {code}")
            fail += 1
        else:
            print("[OK] GET /static/app.js -> 200")
            ok += 1
    except Exception as e:
        print(f"[FAIL] GET /static/app.js 异常: {e}")
        fail += 1

    # 4. 分析接口（单图）
    images = sorted(IMG_DIR.glob("*.jpg"))
    if not images:
        print("[SKIP] 未找到 data/skin_samples_50/*.jpg，跳过分析接口测试")
    else:
        try:
            code, data = post_analyze(images[0])
            if code != 200:
                print(f"[FAIL] POST /api/analyze -> {code}")
                fail += 1
            else:
                report = data.get("report") or {}
                cls = report.get("classification") or {}
                probs = cls.get("probabilities")
                if not isinstance(probs, dict) or len(probs) < 7:
                    print(f"[FAIL] POST /api/analyze 缺少 7 类 probabilities，得到: {list(probs.keys()) if probs else 'None'}")
                    fail += 1
                else:
                    # 结果说明与建议（通俗描述 + 支持继续提问）
                    layman_desc = report.get("layman_description")
                    layman_sugg = report.get("layman_suggestions")
                    layman_followup = report.get("layman_followup")
                    if not layman_desc or not isinstance(layman_desc, str):
                        print(f"[FAIL] POST /api/analyze report 缺少或非字符串 layman_description")
                        fail += 1
                    elif not layman_sugg or not isinstance(layman_sugg, str):
                        print(f"[FAIL] POST /api/analyze report 缺少或非字符串 layman_suggestions")
                        fail += 1
                    elif "什么是图片检测" not in layman_desc and "本张结果" not in layman_desc:
                        print(f"[FAIL] POST /api/analyze layman_description 未含新版格式（需重启后端后重测）")
                        fail += 1
                    elif not isinstance(layman_followup, str) or len(layman_followup or "") == 0:
                        print(f"[FAIL] POST /api/analyze report.layman_followup 缺失或为空（支持继续提问）")
                        fail += 1
                    else:
                        print(f"[OK] POST /api/analyze -> 200, class={cls.get('class_name')}, 结果说明与建议=有, 继续提问=有")
                        ok += 1
        except Exception as e:
            print(f"[FAIL] POST /api/analyze 异常: {e}")
            fail += 1

    # 5. 类别接口
    try:
        code, raw = get(f"{BASE}/api/classes")
        if code != 200:
            print(f"[FAIL] GET /api/classes -> {code}")
            fail += 1
        else:
            data = json.loads(raw)
            classes = data.get("classes") or []
            if len(classes) != 7:
                print(f"[FAIL] GET /api/classes 期望 7 类，得到 {len(classes)}")
                fail += 1
            else:
                print(f"[OK] GET /api/classes -> 200, classes={classes}")
                ok += 1
    except Exception as e:
        print(f"[FAIL] GET /api/classes 异常: {e}")
        fail += 1

    print()
    print(f"合计: {ok} 通过, {fail} 失败")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
