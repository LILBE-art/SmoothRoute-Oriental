#!/usr/bin/env bash
# Usage : ./start.sh  (backend) | ./start.sh mobile | ./start.sh all
cd "$(dirname "$0")"
[ -x backend/.venv/bin/python ] || { echo "Lancez d'abord ./install.sh"; exit 1; }
getenv() { grep -E "^$1=" .env 2>/dev/null | head -1 | cut -d= -f2-; }
PORT="$(getenv PORT)"; PORT="${PORT:-5000}"
API_BASE_URL="$(getenv API_BASE_URL)"; API_BASE_URL="${API_BASE_URL:-http://10.0.2.2:5000}"

backend() {
  cd backend
  export FLASK_APP=run.py
  ./.venv/bin/python -m flask db upgrade
  echo "Serveur : http://localhost:$PORT/api/health  (Ctrl+C pour arreter)"
  exec ./.venv/bin/python -m flask run --host 0.0.0.0 --port "$PORT" --debug
}
mobile() {
  command -v flutter >/dev/null || { echo "Flutter introuvable."; exit 1; }
  [ -d mobile/android/app ] || { echo "Projet Android absent : relancez ./install.sh"; exit 1; }
  cd mobile && exec flutter run --dart-define=API_BASE_URL="$API_BASE_URL"
}
case "${1:-}" in
  mobile) mobile ;;
  all) (backend) & sleep 6; mobile ;;
  *) backend ;;
esac
