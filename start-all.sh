#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$ROOT/.run"
mkdir -p "$LOG_DIR"

free_port() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | xargs -r kill -9 || true
  fi
}

wait_http() {
  local url="$1" name="$2" n="${3:-40}"
  for _ in $(seq 1 "$n"); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.4
  done
  echo "$name не ответил на $url" >&2
  exit 1
}

ensure_venv() {
  local dir="$1"
  if [[ ! -x "$dir/.venv/bin/python" ]]; then
    echo "Создаю venv в $dir..."
    python3 -m venv "$dir/.venv"
  fi
  "$dir/.venv/bin/pip" install -q -r "$dir/requirements.txt"
}

echo ""
echo "=== FinForge: запуск стека ==="

free_port 8001
free_port 8000
free_port 5173

ensure_venv "$ROOT/mocks"
ensure_venv "$ROOT/backend"

if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "npm install (frontend)..."
  (cd "$ROOT/frontend" && npm install)
fi

export MOCKS_BASE_URL="http://127.0.0.1:8001"
export MOCKS_SERVICE_TOKEN="demo-service-token"

(
  cd "$ROOT/mocks"
  nohup .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 \
    >"$LOG_DIR/mocks.log" 2>&1 &
  echo $! >"$LOG_DIR/mocks.pid"
)
wait_http "http://127.0.0.1:8001/health" "Mocks"
echo "✓ Моки     http://127.0.0.1:8001"

(
  cd "$ROOT/backend"
  nohup .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload \
    >"$LOG_DIR/backend.log" 2>&1 &
  echo $! >"$LOG_DIR/backend.pid"
)
wait_http "http://127.0.0.1:8000/health" "Backend"
echo "✓ Backend  http://127.0.0.1:8000"

python3 -c "
import subprocess
with open('$LOG_DIR/frontend.log', 'w') as out:
    p = subprocess.Popen(
        ['npx', 'vite', '--host', '127.0.0.1', '--port', '5173'],
        cwd='$ROOT/frontend',
        stdin=subprocess.DEVNULL,
        stdout=out,
        stderr=out,
        start_new_session=True
    )
    with open('$LOG_DIR/frontend.pid', 'w') as pf:
        pf.write(str(p.pid))
"
wait_http "http://127.0.0.1:5173/" "Frontend"
echo "✓ Frontend http://127.0.0.1:5173"

cat <<EOF

Кабинет:     http://127.0.0.1:5173
API docs:    http://127.0.0.1:8000/docs
Mocks docs:  http://127.0.0.1:8001/docs
Логи:        $LOG_DIR

Остановка:   ./stop-all.sh
Демо:        кнопка «Разрыв (-860к ₽)» → 3 инструмента → овердрафт → код 1234

EOF
