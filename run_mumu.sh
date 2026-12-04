#!/usr/bin/env bash
# GToolkit – Ultra Subscription Swapper (1 Month)
# Pintu masuk tunggal berbasis Bash untuk menjalankan TUI maupun utilitas CLI.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

VENV_DIR="$ROOT_DIR/.venv"
PYTHON="$VENV_DIR/bin/python"

pick_base_python() {
  for candidate in python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      echo "$candidate"
      return 0
    fi
  done
  echo "Python 3.9+ tidak ditemukan. Silakan pasang Python terlebih dahulu." >&2
  exit 1
}

ensure_venv() {
  if [ ! -x "$PYTHON" ]; then
    local base_py
    base_py="$(pick_base_python)"
    echo "[GToolkit] Membuat virtual environment (.venv) menggunakan $base_py..."
    "$base_py" -m venv "$VENV_DIR"
    "$PYTHON" -m pip install --upgrade pip >/dev/null
    "$PYTHON" -m pip install -r "$ROOT_DIR/requirements.txt"
  fi
}

show_help() {
  cat <<'EOF'
GToolkit – Ultra Subscription Swapper (1 Month)

Penggunaan:
  ./run_mumu.sh                    Buka antarmuka TUI (default: Bahasa Indonesia)
  ./run_mumu.sh --en               Buka antarmuka TUI dalam Bahasa Inggris
  ./run_mumu.sh --id               Buka antarmuka TUI dalam Bahasa Indonesia
  ./run_mumu.sh tui [opsi]         Buka TUI dengan opsi (--alias, --base-sku, --serial, --lang)

Perintah CLI:
  ./run_mumu.sh envcheck [opsi]    Cek & perbaiki lingkungan (default: --fix --prefetch-frida-server)
  ./run_mumu.sh mumu-lang [opsi]   Atur bahasa MuMu Player (macOS -> EN & Android -> ID/EN)
  ./run_mumu.sh inspect [opsi]     Cek Offer & langganan aktif (read-only)
  ./run_mumu.sh auto [opsi]        Jalankan 3 tahap penuh via CLI
  ./run_mumu.sh initial [opsi]     Jalankan Tahap 1 (Dasar + Gmail)
  ./run_mumu.sh add-ultra [opsi]   Jalankan Tahap 2 (Ganti Gmail -> AI Ultra)
  ./run_mumu.sh strip-base [opsi]  Jalankan Tahap 3 (Hapus Paket Dasar -> AI Ultra)
  ./run_mumu.sh selftest           Uji mandiri offline (uji unit + kompilasi + integritas APK)
  ./run_mumu.sh cleanup            Hentikan Frida di perangkat & bersihkan cache sementara
  ./run_mumu.sh help               Tampilkan bantuan ini
EOF
}

CMD="${1:-tui}"
if [ $# -gt 0 ]; then
  shift
fi

case "$CMD" in
  help|-h|--help)
    show_help
    exit 0
    ;;
  --en)
    ensure_venv
    exec "$PYTHON" -m gtoolkit.tui --lang en "$@"
    ;;
  --id)
    ensure_venv
    exec "$PYTHON" -m gtoolkit.tui --lang id "$@"
    ;;
  tui)
    ensure_venv
    exec "$PYTHON" -m gtoolkit.tui "$@"
    ;;
  envcheck)
    ensure_venv
    if [ $# -eq 0 ]; then
      exec "$PYTHON" -m gtoolkit.tools envcheck --fix --prefetch-frida-server
    else
      exec "$PYTHON" -m gtoolkit.tools envcheck "$@"
    fi
    ;;
  mumu-lang|selftest|cleanup)
    ensure_venv
    exec "$PYTHON" -m gtoolkit.tools "$CMD" "$@"
    ;;
  inspect|auto|initial|add-ultra|strip-base)
    ensure_venv
    exec "$PYTHON" -m gtoolkit.billing --stage "$CMD" "$@"
    ;;
  *)
    # Jika argumen pertama berupa flag seperti --alias atau --lang, teruskan ke TUI
    if [[ "$CMD" == -* ]]; then
      ensure_venv
      exec "$PYTHON" -m gtoolkit.tui "$CMD" "$@"
    fi
    echo "[GToolkit] Perintah tidak dikenal: $CMD" >&2
    echo "Jalankan './run_mumu.sh help' untuk melihat daftar perintah." >&2
    exit 1
    ;;
esac
