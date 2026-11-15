#!/usr/bin/env bash
# SmoothRoad Oriental - installation (Debian / Ubuntu)
#   ./install.sh              interactif (demande pour le module IA)
#   ./install.sh --sans-ia    n'installe pas PyTorch / YOLOv8
#   ./install.sh --ia         installe aussi le module IA (~2 Go)
set -u
cd "$(dirname "$0")"

WITH_AI=ask
for arg in "$@"; do
  case "$arg" in
    --ia) WITH_AI=yes ;;
    --sans-ia) WITH_AI=no ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
  esac
done

ok()   { echo "[OK] $*"; }
warn() { echo "[ATTENTION] $*"; }
fail() { echo "[ERREUR] $*"; exit 1; }

echo "=== SmoothRoad Oriental - Installation ==="

# --- Prerequis ---
command -v python3 >/dev/null || fail "python3 introuvable : sudo apt install python3 python3-venv python3-pip"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' || fail "Python 3.10 ou plus recent requis."
python3 -c 'import venv, ensurepip' 2>/dev/null || fail "Module venv manquant : sudo apt install python3-venv"

avail_kb=$(df -Pk . | awk 'NR==2 {print $4}')
if [ "${avail_kb:-0}" -lt 500000 ]; then
  fail "Moins de 500 Mo libres sur ce disque. Liberez de la place (voir README, section Depannage)."
fi

# --- Configuration ---
if [ ! -f .env ]; then cp .env.example .env && ok ".env cree (a completer : cle Google Maps)"; else ok ".env conserve"; fi

# --- Backend ---
[ -x backend/.venv/bin/python ] || python3 -m venv backend/.venv || fail "creation du venv"
VPY="$PWD/backend/.venv/bin/python"
"$VPY" -m pip install --upgrade pip >/dev/null
echo "[..] Installation des dependances du backend"
"$VPY" -m pip install -r backend/requirements-dev.txt || fail "installation du backend"

# --- Module IA (optionnel) ---
if [ "$WITH_AI" = ask ]; then
  read -r -p "Installer aussi le module IA (PyTorch + YOLOv8, ~2 Go) ? [o/N] " ans
  [[ "${ans:-}" =~ ^[oO]$ ]] && WITH_AI=yes || WITH_AI=no
fi
if [ "$WITH_AI" = yes ]; then
  "$VPY" -m pip install -r ai/requirements.txt && ok "module IA installe" || warn "echec du module IA (le backend fonctionne sans)"
else
  echo "[--] Module IA ignore (relancez ./install.sh --ia plus tard)"
fi

# --- Base de donnees ---
echo "[..] Base de donnees"
( cd backend && FLASK_APP=run.py "$VPY" -m flask db upgrade ) \
  || ( warn "migrations en echec, tentative avec init_db.py" && cd backend && "$VPY" init_db.py ) \
  || fail "creation de la base"

# --- Tests ---
echo "[..] Tests"
( cd backend && "$VPY" -m pytest -q ) && ok "tests backend" || warn "tests backend en echec"
( cd ai && "$VPY" -m pytest -q ) && ok "tests IA" || warn "tests IA en echec"

# --- Application mobile (optionnelle) ---
if command -v flutter >/dev/null; then
  echo "[..] Application Flutter"
  if [ ! -d mobile/android/app ]; then
    rm -rf mobile/_tmp_android
    if flutter create --platforms=android --project-name smoothroad_mobile --org ma.smoothroad mobile/_tmp_android; then
      cp -r mobile/_tmp_android/android mobile/android
    else
      warn "flutter create a echoue"
    fi
    rm -rf mobile/_tmp_android
  fi
  if [ -d mobile/android/app ]; then
    ( cd mobile && flutter pub get ) && ok "dependances Flutter" || warn "flutter pub get en echec"
    "$VPY" scripts/configure_android.py
  fi
else
  echo "[--] Flutter absent : application mobile non preparee (voir README, section Application mobile)"
fi

echo
echo "=== Installation terminee ==="
echo "  1. Editez .env (cle Google Maps, API_BASE_URL)"
echo "  2. ./start.sh            -> demarre le serveur"
echo "  3. ./start.sh mobile     -> lance l'application"
