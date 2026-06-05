#!/usr/bin/env bash
# 本机一键：创建 .venv、安装依赖、为「损坏的 conda 前缀」写入 bin 垫片。
# 适用：项目误放在 miniforge envs 目录下导致 conda activate 后无 python 的情况。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "未找到 $PY，请先安装 Python 3.9+（macOS 可用 brew install python）" >&2
  exit 1
fi

if [[ ! -d "$ROOT/.venv" ]]; then
  "$PY" -m venv "$ROOT/.venv"
fi

"$ROOT/.venv/bin/pip" install -q --upgrade pip
"$ROOT/.venv/bin/pip" install -q -r "$ROOT/requirements.txt"

# 使用 exec 包装脚本而非指向 .venv 的符号链接：否则 Python 会以 argv0=.../bin/python
# 解析环境，sys.prefix 会错误地落到系统 Python，导致找不到已安装的包。
mkdir -p "$ROOT/bin"
write_shim() {
  local name="$1"
  local target="$2"
  local path="$ROOT/bin/$name"
  cat >"$path" <<EOF
#!/usr/bin/env sh
ROOT="\$(cd "\$(dirname "\$0")/.." && pwd)"
exec "\$ROOT/.venv/bin/$target" "\$@"
EOF
  chmod +x "$path"
}
for name in python python3 pip pip3 uvicorn; do
  if [[ -x "$ROOT/.venv/bin/$name" ]]; then
    write_shim "$name" "$name"
  fi
done

echo "完成。启动服务:"
echo "  source \"$ROOT/.venv/bin/activate\" && python \"$ROOT/scripts/run_server.py\""
echo "若仍使用 conda activate Medical_Images，现在应能找到 python："
echo "  conda activate Medical_Images && which python"
