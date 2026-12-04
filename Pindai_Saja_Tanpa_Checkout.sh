#!/usr/bin/env bash
set -u
cd "$(dirname "$0")" || exit 1

PY=""
if [ -x "./.venv/bin/python" ]; then
  PY="./.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  PY="python3"
elif command -v python >/dev/null 2>&1; then
  PY="python"
else
  echo "[X] Python tidak ditemukan."
  exit 1
fi

echo "Hanya memindai. Halaman checkout tidak akan dibuka."
echo ""
echo "--- Perangkat online ---"
"$PY" "pro_trials.py" --list-devices
echo ""
read -r -p "Nomor Seri: " SERIAL
if [ -z "$SERIAL" ]; then
  echo ""
  echo "[X] Nomor seri wajib diisi."
  exit 1
fi
echo ""

"$PY" "pro_trials.py" --scan --serial "$SERIAL"
