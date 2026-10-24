#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$ROOT/.run"

for name in mocks backend frontend; do
  pid_file="$LOG_DIR/$name.pid"
  if [[ -f "$pid_file" ]]; then
    pid="$(cat "$pid_file" || true)"
    if [[ -n "${pid:-}" ]]; then
      kill "$pid" 2>/dev/null || true
      # vite/uvicorn --reload порождают детей
      pkill -P "$pid" 2>/dev/null || true
      echo "Stopped $name PID $pid"
    fi
    rm -f "$pid_file"
  fi
done

if command -v lsof >/dev/null 2>&1; then
  for port in 5173 8000 8001; do
    lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | xargs -r kill -9 || true
  done
fi

echo "Стек FinForge остановлен."
