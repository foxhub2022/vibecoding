#!/usr/bin/env bash
set -euo pipefail

# 定位脚本所在目录，保证从任意目录启动时都能服务前端文件。 / Resolve the script directory so frontend files are served correctly from any cwd.
SCRIPT_DIR="$(
  cd "$(dirname "${BASH_SOURCE[0]}")" && pwd
)"

# 默认端口与 runbook 保持一致，可用 FRONTEND_PORT 覆盖。 / Keep the default port aligned with the runbook; override with FRONTEND_PORT.
PORT="${FRONTEND_PORT:-5173}"

echo "启动前端静态服务 / Starting frontend static server"
echo "  目录 / Directory: $SCRIPT_DIR"
echo "  地址 / URL:       http://127.0.0.1:$PORT"
echo "  后端 / Backend:   http://127.0.0.1:8000"

cd "$SCRIPT_DIR"
python -m http.server "$PORT"
