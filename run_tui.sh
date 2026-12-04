#!/usr/bin/env bash
# ProTrials TUI – Tumpuk Uji Coba Gratis Google AI Pro
# Pintu masuk tunggal berbasis Bash untuk membuka TUI Textual maupun CLI.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

VENV_DIR="$ROOT_DIR/.venv"
PYTHON="$VENV_DIR/bin/python"

pick_base_python() {
  for candidate in python3.14 python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      echo "$candidate"
      return 0
    fi
  done
  echo "[X] Python 3.9+ tidak ditemukan. Silakan pasang Python terlebih dahulu." >&2
  exit 1
}

ensure_venv() {
  if [ ! -x "$PYTHON" ]; then
    local base_py
    base_py="$(pick_base_python)"
    echo "[ProTrials] Membuat virtual environment (.venv) menggunakan $base_py..."
    "$base_py" -m venv "$VENV_DIR"
    "$PYTHON" -m pip install --upgrade pip >/dev/null
    "$PYTHON" -m pip install -r "$ROOT_DIR/requirements.txt"
  elif ! "$PYTHON" -c "import textual, rich, frida; assert int(frida.__version__.split('.')[0]) == 16" >/dev/null 2>&1; then
    echo "[ProTrials] Memasang dependensi (frida 16.x, textual, rich) dari requirements.txt..."
    "$PYTHON" -m pip install -r "$ROOT_DIR/requirements.txt"
  fi
}

ensure_venv
exec "$PYTHON" "$ROOT_DIR/pro_trials_tui.py" "$@"
