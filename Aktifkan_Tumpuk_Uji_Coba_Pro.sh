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
  echo "[X] Python tidak ditemukan. Pasang Python 3.9+ terlebih dahulu."
  exit 1
fi

echo "============================================================"
echo "  Tumpuk Uji Coba Gratis Google AI Pro"
echo "============================================================"
echo ""
echo "  Yang dilakukan skrip ini:"
echo "    1. memindai semua SKU uji coba gratis Pro yang diketahui"
echo "    2. mengurutkan berdasarkan durasi (terpendek awal, terpanjang akhir)"
echo "    3. membuka SATU checkout dengan semua uji coba ditumpuk"
echo ""
echo "  TAGIHAN HARI INI: US\$0.00"
echo ""
echo "  Anda harus mengetuk [Berlangganan] DUA KALI secara manual."
echo "  JANGAN putuskan koneksi internet saat \"memproses\"."
echo "============================================================"
echo ""
echo "--- Perangkat online ---"
"$PY" "pro_trials.py" --list-devices
echo ""
echo "Salin nomor seri yang diinginkan (contoh: 127.0.0.1:16448)"
read -r -p "Nomor Seri: " SERIAL
if [ -z "$SERIAL" ]; then
  echo ""
  echo "[X] Nomor seri wajib diisi jika beberapa perangkat online."
  exit 1
fi
echo ""

"$PY" "pro_trials.py" --serial "$SERIAL"
