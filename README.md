# ✦ GToolKit (Pro) — Tumpuk Uji Coba Gratis Google AI Pro

🌐 **Bahasa / Language:** **🇮🇩 Bahasa Indonesia** · [**🇬🇧 English**](README.en.md)

[Fitur Utama](#fitur-utama) · [Persiapan & Prasyarat](#1-persiapan--prasyarat) · [Instalasi & Mulai Cepat](#2-instalasi--mulai-cepat) · [Cara Kerja & Hasil Uji Coba](#3-cara-kerja--hasil-uji-coba) · [Panduan Dasbor TUI](#4-panduan-penggunaan-dasbor-tui--pintasan-keyboard) · [Mode CLI & Skrip Cepat](#5-mode-cli--skrip-cepat) · [Daftar SKU & Pengelolaan](#6-daftar-sku-terverifikasi--pengelolaan-langganan) · [Pemecahan Masalah](#7-pemecahan-masalah-ringkas) · [Struktur Proyek](#8-struktur-proyek) · [Kredit & Referensi](#9-kredit--referensi)

**GToolKit (Branch `pro`)** adalah utilitas terminal modern berbasis **Textual** dan CLI untuk memindai seluruh penawaran uji coba gratis **Google AI Pro** yang masih tersedia di akun Google, mengurutkannya berdasarkan durasi (terpendek di awal, terpanjang di akhir), lalu memasukkannya sekaligus ke dalam **satu halaman checkout Google Play Billing 9.1.0** dengan total tagihan hari ini **US$0.00**.

> [!IMPORTANT]
> **Syarat Akun & Jaringan:** Akun Google target **wajib tidak memiliki langganan Google One aktif sama sekali** dan koneksi internet harus stabil (disarankan aktifkan VPN sesuai region akun, misalnya **VPN USA** dengan [**WireGuard**](https://www.wireguard.com/install/) + [**VPN Jantit**](https://www.vpnjantit.com/free-wireguard-united-states)). **Jangan putuskan koneksi internet selama 15 detik** saat layar Google Play menampilkan status *"Memproses"*, karena pemutusan jaringan akan membatalkan pesanan.

> [!CAUTION]
> **Batas Keamanan & Transaksi — Ini bukan perangkat resmi dari Google.** Alat ini **hanya menyusun parameter `BillingFlowParams` Billing 9.1.0 dan membuka halaman checkout Google Play di emulator; alat ini TIDAK PERNAH mengklik tombol Berlangganan secara otomatis**. Selalu pastikan di layar checkout bahwa **Total hari ini = US$0.00** sebelum mengetuk **【Berlangganan】** secara manual, dan ingat untuk membatalkan tiap langganan uji coba sebelum masa gratisnya berakhir agar tidak terkena tagihan perpanjangan bulanan ($19.99/bulan).

> [!TIP]
> Peluncur `./run_tui.sh` (macOS/Linux) dan `Buka_TUI.bat` (Windows) otomatis membuat virtual environment `.venv` lokal dan memasang seluruh dependensi (`frida`, `textual`, `rich`) dari `requirements.txt`. Unduhan `frida-server` juga sudah dipercepat dengan **8 koneksi paralel** dan disimpan di **cache lokal** (`_plan_a_lib/cache/`).

---

## Fitur Utama

- **Antarmuka TUI Modern *Cyber-Slate* (`pro_trials_tui.py`)** — Dasbor Textual responsif bergaya GToolKit dengan kartu telemetri perangkat & kandidat SKU, checklist tahapan proses di bilah kiri, kartu status langsung dengan spinner & timer, serta konsol log teknis realtime berwarna.
- **Pemindaian & Tumpuk Uji Coba Gratis Otomatis (`US$0.00`)** — Memeriksa 19 kandidat SKU Google AI Pro, menyaring hanya offer uji coba asli (`phases[0].micros == 0`), mengurutkan dari durasi terpendek ke terpanjang, dan membuka satu checkout gabungan melalui `BillingFlowParams.setProductDetailsParamsList()`.
- **Proteksi Multi-Perangkat ADB (`◆ Perangkat` / `k`)** — Jika terdeteksi lebih dari satu emulator/perangkat online, skrip mewajibkan pemilihan nomor seri secara eksplisit agar tidak salah akun.
- **Unduhan Cepat `frida-server` (8 Koneksi Paralel + Cache Lokal)** — Menggunakan `aria2c` (jika terpasang) atau `curl --http2` paralel 8 koneksi dengan fallback resume, lalu menyimpan biner ke `_plan_a_lib/cache/` agar pemakaian berikutnya langsung instan tanpa mengunduh ulang.
- **Modal Konfirmasi Checkout & Panduan Bawaan (`g`)** — Setelah checkout terbuka di emulator, TUI menampilkan ringkasan seluruh paket yang ditumpuk beserta langkah manualnya; panduan lengkap juga bisa dibaca langsung dari footer TUI.
- **Dukungan Penuh macOS, Linux, dan Windows** — Tersedia peluncur TUI (`run_tui.sh`, `Buka_TUI.bat`) maupun skrip CLI cepat (`Aktifkan_Tumpuk_Uji_Coba_Pro.sh/.bat`, `Pindai_Saja_Tanpa_Checkout.sh/.bat`).

---

## Penafian

Proyek ini bersifat independen dan **tidak berafiliasi dengan, disponsori oleh, atau disetujui oleh Google, Google One, Google Play, NetEase, maupun MuMu Player**. Perangkat lunak disediakan *apa adanya* tanpa jaminan kelayakan penawaran di setiap akun atau wilayah. Gunakan hanya pada akun dan perangkat milik Anda sendiri.

---

## 1. Persiapan & Prasyarat

| Komponen | Keterangan |
| :--- | :--- |
| **Sistem Operasi & Python** | **macOS / Windows / Linux** dengan **Python 3.9+** (disarankan 3.11+); `.venv` dikelola otomatis oleh peluncur |
| **Emulator Android (ROOT)** | **MuMu Player** atau **LDPlayer** dengan **ROOT** & **Debugging ADB** aktif |
| **ADB (`platform-tools`)** | `adb` terpasang di `PATH` (mis. `brew install android-platform-tools` di macOS) atau atur `ADB_PATH` |
| **Aplikasi Android** | **Google Play Store** (`com.android.vending`) dan **Google One** (`com.google.android.apps.subscriptions.red`) terpasang & sudah login |
| **Status Akun Target** | Akun Google wajib **tidak memiliki langganan Google One aktif sama sekali** |
| **Koneksi Internet** | Stabil ke server Google (terutama selama 15 detik saat transaksi diproses) |
| **Dependensi Python** | `frida>=16,<17`, `textual>=0.80.0`, `rich>=13.7.0` (dipasang otomatis dari `requirements.txt`) |

---

## 2. Instalasi & Mulai Cepat

### Langkah 1 — Clone Branch `pro`

```bash
git clone -b pro https://github.com/xDiego1st/GToolKit.git GToolKit-Pro
cd GToolKit-Pro
chmod +x run_tui.sh Aktifkan_Tumpuk_Uji_Coba_Pro.sh Pindai_Saja_Tanpa_Checkout.sh
```

### Langkah 2 — Jalankan Antarmuka TUI (Disarankan)

- **macOS / Linux**:
  ```bash
  ./run_tui.sh
  ```
- **Windows**: klik dua kali **`Buka_TUI.bat`**

### Langkah 3 — Alur Aktivasi di Emulator

1. Pastikan emulator sudah menyala (**ROOT** + **ADB Debugging** aktif) dan sudah login ke akun Google target di **Google Play Store** & **Google One**.
2. Di TUI, pastikan kartu **Perangkat** menampilkan status hijau **`● TERHUBUNG`** (jika belum, klik **`⚡ ADB`** atau tekan `a`).
3. Klik **`▶ Pindai & Buka Checkout Tumpuk (US$0.00)`** (atau tekan `r`).
4. Periksa layar checkout di emulator: pastikan **Total hari ini US$0.00**.
5. Ketuk **【Berlangganan】** → muncul halaman konfirmasi akhir → ketuk **【Berlangganan】** sekali lagi.
6. Tunggu hingga *"Memproses"* selesai (**jangan putuskan koneksi internet selama 15 detik ini**).

---

## 3. Cara Kerja & Hasil Uji Coba

### Prinsip Teknis

`BillingFlowParams.setProductDetailsParamsList()` pada **Google Play Billing 9.1.0** menerima **beberapa** `ProductDetailsParams` dalam satu sesi checkout.

Skrip menyaring penawaran uji coba yang memiliki **dua fase** (`phases[0]` gratis dengan `micros == 0`, diikuti `phases[1]` harga reguler berbayar):

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah masa gratis, phases[1] adalah harga reguler ($19.99)
    picked.append(...)
```

Seluruh SKU uji coba yang lolos kemudian diurutkan dari durasi terpendek ke terpanjang lalu dikirim sekaligus:

```python
items = [
    {"product": "g1.2tb.ai.2months_eft",  "offerToken": T1, "keep": False},
    {"product": "g1.play.2tb.ai",         "offerToken": T2, "keep": False},
    {"product": "g1.2tb.ai.4months_eft",  "offerToken": T3, "keep": False},
    {"product": "g1.2tb.ai.6months_eft",  "offerToken": T4, "keep": False},
    {"product": "g1.play.2tb.ai.student", "offerToken": T5, "keep": False},
]
bridge.launch({"action": "launch", "items": items, ...})
```

### Contoh Hasil Uji Coba (Akun Wilayah AS)

```text
g1.play.2tb.ai.student   Berakhir 2027-12-04   12 bulan
g1.2tb.ai.6months_eft    Berakhir 2027-06-04    6 bulan
g1.2tb.ai.4months_eft    Berakhir 2027-04-04    4 bulan
g1.play.2tb.ai           Berakhir 2027-03-04    3 bulan
g1.2tb.ai.2months_eft    Berakhir 2027-02-04    2 bulan
───────────────────────────────────────────────────────
Tagihan hari ini          US$0.00
Paket Google One aktif    Google AI Pro (5 TB)
Kuota penyimpanan         5 TB (sebelumnya 15 GB)
```

---

## 4. Panduan Penggunaan Dasbor TUI & Pintasan Keyboard

| Tombol | Aksi | Keterangan |
| :---: | :--- | :--- |
| **`g`** | **Panduan** | Membuka modal panduan penggunaan langsung dari `README.md` |
| **`a`** | **Sambung ADB** | Memindai & menyambungkan perangkat emulator ADB secara otomatis |
| **`k`** | **Perangkat & SKU** | Memilih serial perangkat ADB aktif, mengatur port manual, atau mengisi daftar SKU kustom |
| **`s`** | **Hanya Pindai** | Menjalankan pemindaian SKU uji coba gratis tanpa membuka halaman checkout |
| **`r`** | **Jalankan** | Memindai seluruh uji coba gratis dan langsung membuka checkout tumpuk (`US$0.00`) |
| **`d`** | **Log Teknis** | Menampilkan atau menyembunyikan panel **Log Teknis Realtime** |
| **`q`** | **Keluar** | Keluar dari TUI dengan aman (terkunci saat tugas aktif sedang berjalan) |

Di bilah kiri juga tersedia tombol **`⬇ Unduh Awal Frida`** (mengunduh `frida-server` 8 koneksi paralel ke cache lokal dan mengirimnya ke perangkat), **`◎ Cek Lingkungan`**, serta **`✦ Bersihkan Cache`** (menghentikan proses Frida menggantung dan menghapus sisa file sementara tanpa menghapus biner cache).

---

## 5. Mode CLI & Skrip Cepat

Selain antarmuka TUI, seluruh fungsi dapat dijalankan langsung melalui CLI atau skrip peluncur:

```bash
# Membuka TUI dengan serial / SKU awal
./run_tui.sh --serial 127.0.0.1:16384
./run_tui.sh --skus g1.play.2tb.ai.student,g1.2tb.ai.6months_eft

# Skrip cepat macOS / Linux
./Aktifkan_Tumpuk_Uji_Coba_Pro.sh
./Pindai_Saja_Tanpa_Checkout.sh

# Menjalankan langsung via Python (.venv)
./.venv/bin/python pro_trials.py --list-devices
./.venv/bin/python pro_trials.py --scan --serial 127.0.0.1:16384
./.venv/bin/python pro_trials.py --serial 127.0.0.1:16384
```

Pengguna **Windows** dapat langsung mengklik dua kali `Buka_TUI.bat`, `Aktifkan_Tumpuk_Uji_Coba_Pro.bat`, atau `Pindai_Saja_Tanpa_Checkout.bat`.

---

## 6. Daftar SKU Terverifikasi & Pengelolaan Langganan

### Daftar SKU Uji Coba Terverifikasi

| SKU | Durasi Masa Gratis |
| :--- | :--- |
| `g1.2tb.ai.18months_eft` | 18 bulan |
| `g1.2tb.ai.15months_eft` | 15 bulan |
| `g1.2tb.ai.12months_eft` | 12 bulan |
| `g1.2tb.ai.6months_eft` | 6 bulan |
| `g1.2tb.ai.4months_eft` | 4 bulan |
| `g1.2tb.ai.3months_eft` | 3 bulan |
| `g1.2tb.ai.2months_eft` | 2 bulan |
| `g1.2tb.ai.1month_eft` | 1 bulan |
| `g1.2tb.ai.subs_variant` | 12 bulan |
| `g1.play.2tb.ai` | 3 bulan |
| `g1.play.2tb.ai.student` | 12 bulan |

Kombinasi yang tersedia di tiap akun berbeda-beda — paket yang sudah pernah digunakan pada akun tersebut tidak akan muncul dan otomatis dilewati.

### Pengelolaan & Pembatalan Sebelum Ditagih

> [!WARNING]
> **Setiap paket uji coba diperpanjang secara terpisah** dengan tanggal berakhir masing-masing (misalnya 2 bulan, 3 bulan, 4 bulan, 6 bulan, dan 12 bulan). Agar tidak terkena tagihan perpanjangan ($19.99/bulan), buka **`Google Play Store → Pembayaran & langganan → Langganan`** dan batalkan masing-masing paket sebelum tanggal berakhirnya. **Membatalkan langganan ≠ langsung kehilangan manfaat** — layanan tetap aktif hingga akhir masa uji coba masing-masing.

---

## 7. Pemecahan Masalah Ringkas

| Gejala | Penyebab | Solusi |
| :--- | :--- | :--- |
| Checkout menampilkan *"dan N lainnya"* | Normal, Play hanya membuka 3 item pertama secara visual | Abaikan saja, semua item sudah terpilih |
| Setelah ketuk Berlangganan muncul tombol *"Berlangganan"* lagi | Halaman konfirmasi akhir Google Play | Ketuk **【Berlangganan】** sekali lagi |
| *"Memproses"* → *"Tidak terhubung ke internet"* | Koneksi terputus saat transaksi sehingga pesanan batal | Ulangi dari awal, pastikan internet stabil selama 15 detik |
| *"Terjadi masalah di pihak kami"* | Pop-up sisa dari percobaan sebelumnya yang gagal | Tekan tombol Kembali untuk menutup, lalu coba lagi |
| Halaman langganan menulis batas batal paling pendek | Play menampilkan tanggal batal berdasarkan paket terpendek | Normal |
| Beranda Google One masih menampilkan *"Total 15 GB"* | Cache aplikasi Google One belum diperbarui | Paksa berhenti (Force Stop) Google One + bersihkan cache lalu buka lagi |
| Gagal koneksi Frida | Proses `frida-server` lama masih berjalan atau Google One tertutup | Klik **`✦ Bersihkan Cache`**, buka ulang Google One di emulator, lalu coba lagi |

---

## 8. Struktur Proyek

```text
.
├── run_tui.sh                         # Peluncur TUI modern (macOS / Linux)
├── Buka_TUI.bat                       # Peluncur TUI modern (Windows)
├── pro_trials_tui.py                  # Aplikasi TUI Textual bergaya GToolKit
├── pro_trials.py                      # Logika inti pemindaian & tumpuk uji coba
├── Aktifkan_Tumpuk_Uji_Coba_Pro.sh    # Skrip CLI aktivasi (macOS / Linux)
├── Aktifkan_Tumpuk_Uji_Coba_Pro.bat   # Skrip CLI aktivasi (Windows)
├── Pindai_Saja_Tanpa_Checkout.sh      # Skrip CLI hanya pindai (macOS / Linux)
├── Pindai_Saja_Tanpa_Checkout.bat     # Skrip CLI hanya pindai (Windows)
├── requirements.txt                   # Dependensi Python (frida, textual, rich)
├── README.md                          # Dokumentasi Bahasa Indonesia (default)
├── README.en.md                       # Dokumentasi Bahasa Inggris
├── Panduan_Penggunaan.md              # Panduan ringkas Bahasa Indonesia
└── _plan_a_lib/
    ├── multiline_ultra.py             # Jembatan Frida & Google Play Billing 9.1.0
    ├── plan_a_device.py               # Manajemen ADB, ROOT, & unduhan paralel frida-server
    └── modules/
        └── module_910.apk             # Modul Google Play Billing 9.1.0 lokal
```

---

## 9. Kredit & Referensi

- **GToolKit (`main`)** — Desain antarmuka Textual modern dan alur kerja MuMu ADB/Frida: [**xDiego1st/GToolKit**](https://github.com/xDiego1st/GToolKit)
- **Billing 9.1.0 Multi-line Bridge** — Terinspirasi dari ekosistem Google Play Billing 9.1.0 (`setProductDetailsParamsList`).
