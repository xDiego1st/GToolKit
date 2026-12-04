# ✦ GToolKit — Ultra Subscription Swapper (1 Month)

🌐 **Bahasa / Language:** **🇮🇩 Bahasa Indonesia** · [**🇬🇧 English**](README.en.md)

[Fitur Utama](#fitur-utama) · [Persiapan & Prasyarat](#1-persiapan--prasyarat) · [Setup VPN USA & Mulai Cepat](#2-instalasi-setup-vpn-usa--mulai-cepat) · [Alur 3 Tahap Plan A](#3-alur-3-tahap-plan-a--poin-pengecekan-manual) · [Panduan Dasbor TUI](#4-panduan-penggunaan-dasbor-tui--pintasan-keyboard) · [Mode CLI](#5-mode-cli-lanjutan-run_mumush) · [Pemecahan Masalah](#6-pemecahan-masalah-ringkas) · [Struktur Proyek](#7-struktur-proyek) · [Kredit & Referensi](#8-kredit--referensi)

**GToolKit** adalah perangkat utilitas terminal modern berbasis **Textual** (dwibahasa **Indonesia / English**) untuk menjalankan alur terpandu 3 tahap (**Plan A**) menggunakan **Google Play Billing 9.1.0** *Multi-line Subscription* dan API penggantian tingkat item. Aplikasi ini dilengkapi deteksi & koneksi otomatis **MuMu Player ADB**, integrasi **Frida 16.x**, pengaturan bahasa MuMu Player otomatis, manajemen multi-akun terisolasi, serta konsol log teknis realtime dalam satu pintu masuk Bash (`./run_mumu.sh`).

![Antarmuka Dasbor Utama GToolKit](images/terminal-ui-overview.png)

> [!IMPORTANT]
> **WAJIB Menggunakan VPN Server USA (Amerika Serikat):** Saat menggunakan **GToolKit**, Anda **wajib mengaktifkan VPN USA** terlebih dahulu sebelum membuka MuMu Player / Google Play Store agar daftar penawaran dan alur Billing 9.1.0 terbaca sesuai region US. Disarankan menggunakan [**WireGuard**](https://www.wireguard.com/install/) ([Mac App Store](https://apps.apple.com/us/app/wireguard/id1451685025)) dengan konfigurasi gratis dari [**VPN Jantit — Free WireGuard United States**](https://www.vpnjantit.com/free-wireguard-united-states).

> [!CAUTION]
> **Batas Keamanan & Transaksi — Ini bukan perangkat resmi dari Google dan dapat memicu transaksi berbayar.** GToolKit **hanya menyusun parameter Google Play Billing 9.1.0 dan membuka layar checkout Google Play di perangkat Android/MuMu Player; GToolKit TIDAK PERNAH mengklik tombol beli/berlangganan secara otomatis**. Di setiap tahap, selalu periksa akun aktif, tagihan hari ini, promo/diskon, tanggal tagihan gabungan, dan tarif perpanjangan langsung di layar Google Play sebelum menyelesaikan pembelian secara manual, lalu konfirmasi agar GToolKit memverifikasi pesanan melalui `library.db` perangkat.

> [!TIP]
> Peluncur `./run_mumu.sh` otomatis memakai virtual environment `.venv` lokal — serta akan membuat `.venv` dan memasang seluruh dependensi dari `requirements.txt` secara otomatis jika belum tersedia.

---

## Fitur Utama

- **Antarmuka TUI Modern *Cyber-Slate* (Dwibahasa ID / EN)** — Dasbor Textual responsif bergaya modern dengan kartu telemetri perangkat & akun, daftar progres tahapan di bilah kiri, kartu status langsung, konsol log teknis berwarna, serta pergantian bahasa seketika (**Indonesia ↔ English**, pintasan `l`) termasuk terjemahan log runtime.
- **Koneksi & Pemulihan Otomatis MuMu Player ADB (`⚡ ADB` / `a`)** — Mendeteksi instance MuMu Player secara otomatis (melalui `mumutool` di macOS maupun pemindaian port emulator `16384`, `16416`, `7555`, `5555`), menangani status `offline`, memverifikasi akses **ROOT**, serta menyiapkan & menjalankan `frida-server` 16.x sesuai ABI perangkat.
- **Pengaturan Bahasa MuMu Player Otomatis (`🌐 Bahasa MuMu` / `m`)** — Ubah bahasa antarmuka aplikasi **MuMu Player macOS** (dari Mandarin `zh-Hans` ke **English** melalui `AppleLanguages`) sekaligus ubah bahasa sistem **Android di dalam MuMu** (**Bahasa Indonesia `id-ID`** / **English `en-US`**) secara langsung via ADB Root / Frida tanpa perlu mencari menu pengaturan berbahasa Mandarin.
- **Otomasi Terpandu 3 Tahap Billing 9.1.0 (`Plan A`)** — Menyusun parameter langganan multi-baris (`initial` → `add-ultra` → `strip-base`) dengan modul Billing lokal `modules/module_910.apk`, verifikasi pesanan langsung ke `library.db`, serta sinkronisasi & pemulihan status otomatis (`[sync]`) jika perangkat sudah memiliki langganan aktif dari tahap sebelumnya.
- **Manajemen Multi-Akun Terisolasi (`◆ Akun` / `k`)** — Setiap akun memiliki berkas status terpisah di `multiline-ultra-report/<alias>.json` untuk menyimpan `purchaseToken`, `offer_tokens`, dan riwayat tahapan, dilengkapi pilihan paket dasar interaktif atau SKU kustom serta pemilihan port/perangkat MuMu ADB.
- **Pemeriksaan Lingkungan & Uji Mandiri Offline (`envcheck`, `selftest`, `cleanup`)** — Memvalidasi Python, Frida 16.x, ADB, MuMu Player, ROOT, Google Play Store, Google One, dan integritas `modules/module_910.apk`, serta membersihkan proses Frida & cache sementara tanpa menghapus berkas status akun.

---

## Penafian

**GToolKit** adalah proyek independen yang **tidak berafiliasi dengan, disponsori oleh, atau disetujui oleh Google, Google One, Google Play, NetEase, maupun MuMu Player**. Perangkat lunak disediakan *apa adanya* tanpa jaminan kelayakan penawaran, keberhasilan perpindahan langganan, atau kompatibilitas di seluruh perangkat Android. Gunakan hanya pada akun dan perangkat yang Anda miliki atau memiliki izin resmi untuk mengelolanya.

---

## 1. Persiapan & Prasyarat

| Komponen | Keterangan |
| :--- | :--- |
| **VPN USA (WAJIB)** | Wajib aktif selama penggunaan GToolKit. Unduh [**WireGuard**](https://www.wireguard.com/install/) ([Mac App Store](https://apps.apple.com/us/app/wireguard/id1451685025)) dan buat konfigurasi gratis di [**VPN Jantit — Free WireGuard United States**](https://www.vpnjantit.com/free-wireguard-united-states) |
| **MuMu Player (Emulator)** | **MuMu Player** dengan **ROOT** & **Debugging ADB** aktif — unduh di [**xmac.store — MuMu Player**](https://xmac.store/app?keywords=mumu+player) |
| **Python** | **Python 3.9+** (disarankan 3.11+); `.venv` dan paket Python dikelola otomatis oleh `./run_mumu.sh` |
| **ADB (`platform-tools`)** | `adb` terpasang di `PATH` (mis. `brew install android-platform-tools` di macOS) atau atur variabel lingkungan `ADB_PATH` |
| **Aplikasi Android** | **Google Play Store** (`com.android.vending`) dan **Google One** (`com.google.android.apps.subscriptions.red`) terpasang & sudah login ke akun Google target |
| **Metode Pembayaran (Terverifikasi)** | Pastikan akun Google sudah terhubung ke **metode pembayaran aktif yang telah terverifikasi** — mendukung **semua metode pembayaran Google Play** seperti **DANA, ShopeePay, GoPay, VCC (*Virtual Credit Card*), Kartu Debit/Kredit, dll.** |
| **Dependensi Python** | `frida>=16,<17`, `textual>=0.80.0`, `rich>=13.7.0` (dipasang otomatis dari `requirements.txt`) |
| **Perintah Utama** | `./run_mumu.sh` |

---

## 2. Instalasi, Setup VPN USA & Mulai Cepat

### Langkah 1 — Unduh & Pasang MuMu Player

1. Unduh **MuMu Player** melalui [**xmac.store — MuMu Player**](https://xmac.store/app?keywords=mumu+player).
2. Setelah terpasang, buka pengaturan perangkat Android di MuMu Player lalu aktifkan **ROOT** dan **ADB Debugging**.
3. Pasang **Google Play Store** dan **Google One**, masuk ke akun Google target Anda, dan pastikan akun sudah terhubung ke **metode pembayaran yang terverifikasi** (mendukung semua metode pembayaran: **DANA, ShopeePay, GoPay, VCC, Kartu Debit/Kredit, dll.**).

### Langkah 2 — Aktifkan VPN USA dengan WireGuard (Wajib)

1. Unduh dan pasang aplikasi klien **WireGuard**:
   - Situs Resmi (macOS / Windows / Linux / Android): https://www.wireguard.com/install/
   - Mac App Store: https://apps.apple.com/us/app/wireguard/id1451685025
2. Buat dan unduh berkas konfigurasi `.conf` server **United States (USA)** gratis di:
   - https://www.vpnjantit.com/free-wireguard-united-states
3. Buka **WireGuard** di komputer Anda → klik **Import Tunnel(s) from File** → pilih berkas `.conf` USA yang telah diunduh → klik **Activate**.
4. Pastikan status tunnel **Active** (IP sudah berada di USA) **sebelum** membuka MuMu Player / Google Play Store dan menjalankan GToolKit.

### Langkah 3 — Clone & Jalankan GToolKit

1. Clone repositori ini dan masuk ke folder proyek:

   ```bash
   git clone https://github.com/xDiego1st/GToolKit.git
   cd GToolKit
   chmod +x run_mumu.sh
   ```

2. Pastikan **VPN USA (WireGuard)** aktif dan **MuMu Player** sudah menyala dengan **ROOT** & **Debugging ADB**, lalu jalankan satu perintah:

   ```bash
   ./run_mumu.sh
   ```

3. Opsi cepat peluncur `./run_mumu.sh`:

   ```bash
   ./run_mumu.sh                    # Buka TUI interaktif (default: Bahasa Indonesia)
   ./run_mumu.sh --en               # Buka TUI langsung dalam Bahasa Inggris
   ./run_mumu.sh --id               # Buka TUI dalam Bahasa Indonesia
   ./run_mumu.sh envcheck           # Cek & perbaiki lingkungan (ADB, ROOT, Frida, APK)
   ./run_mumu.sh mumu-lang          # Atur bahasa MuMu Player (macOS -> EN & Android -> ID/EN)
   ./run_mumu.sh inspect            # Cek Offer & langganan aktif (read-only, tanpa checkout)
   ./run_mumu.sh selftest           # Uji mandiri offline (uji unit + kompilasi + integritas APK)
   ./run_mumu.sh cleanup            # Hentikan Frida di perangkat & bersihkan cache sementara
   ./run_mumu.sh help               # Tampilkan daftar lengkap perintah
   ```

---

## 3. Alur 3 Tahap (Plan A) & Poin Pengecekan Manual

| Tahap | Perintah | Perubahan Langganan | Keterangan Teknis Billing 9.1.0 |
| :--- | :--- | :--- | :--- |
| **Tahap 1** | `initial` | `Paket Dasar + g1.workspace_addon` | Menampilkan paket penyimpanan dasar bulanan (`g1.30gb` / `g1.100gb` / `g1.200gb` / `g1.2tb` atau SKU kustom) diurutkan dari termurah, dipilih interaktif lalu membuka checkout gabungan |
| **Tahap 2** | `add-ultra` | `Pertahankan Paket Dasar + g1.ai.pro` | API penggantian tingkat item: paket dasar dipertahankan (`KEEP_EXISTING (6)`), `g1.workspace_addon` diganti menjadi `g1.ai.pro` (`WITHOUT_PRORATION (3)`) |
| **Tahap 3** | `strip-base` | `Hanya g1.ai.pro` | Hanya mempertahankan `g1.ai.pro` (`KEEP_EXISTING (6)`) dan melepas paket penyimpanan dasar |

### Modal Konfirmasi Checkout & Poin Pengecekan Manual

Setelah lembar checkout Google Play terbuka di MuMu Player, GToolKit menampilkan modal konfirmasi manual beserta rincian item (`[PERTAHANKAN]` / `[TAMBAH/GANTI]`) dan daftar pemeriksaan:

![Modal Konfirmasi Checkout Google Play](images/terminal-ui-checkout-confirm.png)

- **Tahap 1 (`initial`)**: Periksa tagihan hari ini, promo/diskon masing-masing item, serta total biaya perpanjangan untuk paket dasar pilihan dan Gmail Add-on (`g1.workspace_addon`).
- **Tahap 2 (`add-ultra`)**: Periksa paket dasar tetap dipertahankan, Gmail Add-on diganti menjadi `g1.ai.pro`, waktu mulai berlaku (Ultra langsung aktif), tagihan hari ini, tanggal tagihan gabungan pertama, dan total berikutnya.
- **Tahap 3 (`strip-base`)**: Periksa paket dasar dihapus sehingga hanya menyisakan `g1.ai.pro`, beserta total hari ini, tarif periode berikutnya, dan tanggal berlaku.
- **Konfirmasi Akhir**: Buka **Google Play Store → Pembayaran & langganan → Langganan**, pastikan **tagihan berikutnya hanya mencakup AI Ultra**, lalu periksa status paket aktif di [one.google.com](https://one.google.com).

---

## 4. Panduan Penggunaan Dasbor TUI & Pintasan Keyboard

### Alur Cepat & Pilih Langkah Manual

1. Pastikan **VPN USA (WireGuard)** aktif dan kartu **Perangkat** di bagian atas menampilkan status hijau **`● TERHUBUNG`** (misalnya `127.0.0.1:16384 · Android 12`). Jika belum terhubung, klik **`⚡ ADB`** (atau tekan `a`).
2. Jalankan **`◎ Cek Lingkungan`** (atau `./run_mumu.sh envcheck`) untuk memastikan ADB, ROOT, Frida 16.x, Play Store, Google One, dan `modules/module_910.apk` siap.
3. Klik **`▶ Jalankan 3 Tahap Penuh (Plan A)`** (pintasan `r`) untuk menjalankan seluruh alur secara berurutan, atau klik **`⚙ Pilih Langkah Manual +`** untuk memilih dan menjalankan tahap tertentu secara terpisah:

![Panel Pilih Langkah Manual & Progres Tahapan](images/terminal-ui-step-picker.png)

4. Untuk mengelola banyak akun Google, klik **`◆ Akun`** (pintasan `k`) agar Anda dapat mengganti alias akun (file JSON terpisah), menetapkan SKU paket dasar opsional, atau memilih port/serial MuMu ADB.

### Pengaturan Bahasa MuMu Player (`🌐 Bahasa MuMu` / `m`)

MuMu Player di macOS secara bawaan sering tampil dalam bahasa Mandarin (`zh-Hans`) baik pada antarmuka aplikasi maupun sistem Android di dalamnya. Klik **`🌐 Bahasa MuMu`** di bilah kiri (atau tekan pintasan **`m`** di footer) untuk membuka modal pengaturan bahasa:

![Modal Pengaturan Bahasa MuMu Player](images/terminal-ui-mumu-language.png)

- **Bahasa Sistem Android di dalam MuMu**: Mendukung **Bahasa Indonesia (`id-ID`)**, **English (`en-US`)**, atau **中文 (`zh-CN`)** — diterapkan langsung melalui ADB Root (`persist.sys.locale`, `system_locales`, `cmd locale` / `LocalePicker` via Frida) lalu memuat ulang Google Play Store & Google One.
- **Bahasa Aplikasi MuMu Player macOS**: Mengatur `AppleLanguages` pada `com.netease.mumu.nemux` dan `com.netease.mumu.nemux.emulator` ke **English (`en`)** agar menu dan toolbar MuMu tidak lagi berbahasa Mandarin.

### Pintasan Keyboard di Dalam TUI

| Tombol | Aksi | Keterangan |
| :---: | :--- | :--- |
| **`g`** | **Panduan** | Membuka modal panduan penggunaan (tersedia di footer) |
| **`l`** | **Bahasa TUI (ID / EN)** | Ganti bahasa antarmuka **GToolKit** (`Indonesia ↔ English`) termasuk seluruh log realtime |
| **`m`** | **Bahasa MuMu** | Membuka modal pengaturan bahasa **MuMu Player** (aplikasi macOS & sistem Android) |
| **`a`** | **Sambung ADB** | Menyambungkan atau memulihkan koneksi **MuMu Player ADB** |
| **`k`** | **Akun & MuMu** | Membuka modal konfigurasi alias akun, status tersimpan, SKU dasar, dan port/perangkat |
| **`d`** | **Log Teknis** | Menampilkan atau menyembunyikan panel **Log Teknis Realtime** |
| **`r`** | **Jalankan** | Menjalankan alur 3 tahap penuh (**Plan A**) |
| **`q`** | **Keluar** | Keluar dari GToolKit dengan aman (terkunci saat tugas aktif berjalan) |

---

## 5. Mode CLI Lanjutan (`./run_mumu.sh`)

Selain dasbor TUI, seluruh operasi GToolKit dapat dijalankan langsung dari terminal:

```bash
# Membuka TUI dengan parameter awal
./run_mumu.sh tui --alias acc1 --base-sku g1.100gb --serial 127.0.0.1:16384 --lang id
./run_mumu.sh --en --alias acc2

# Pemeriksaan lingkungan, bahasa MuMu, & inspeksi tanpa transaksi
./run_mumu.sh envcheck
./run_mumu.sh envcheck --skip-device
./run_mumu.sh mumu-lang --android id-ID --host en
./run_mumu.sh mumu-lang --android en-US --host en
./run_mumu.sh inspect
./run_mumu.sh inspect --serial 127.0.0.1:16384

# Menjalankan tahapan Plan A via CLI
./run_mumu.sh auto --state multiline-ultra-report/acc1.json
./run_mumu.sh initial --state multiline-ultra-report/acc1.json
./run_mumu.sh add-ultra --state multiline-ultra-report/acc1.json
./run_mumu.sh strip-base --state multiline-ultra-report/acc1.json

# Uji mandiri offline & pembersihan cache/Frida
./run_mumu.sh selftest
./run_mumu.sh cleanup
```

> [!WARNING]
> **Jangan pernah membagikan berkas `multiline-ultra-report/*.json` secara publik** karena memuat `purchaseToken` dan `offer_tokens` milik akun Anda. Direktori `multiline-ultra-report/` dan `.runtime/` sudah dikecualikan otomatis melalui `.gitignore`.

---

## 6. Pemecahan Masalah Ringkas

- **Penawaran (Offer) tidak muncul / tidak sesuai region:** Pastikan **VPN USA (WireGuard)** sudah **Active** di komputer host sebelum membuka MuMu Player. Jika baru menyalakan VPN, tutup paksa dan buka ulang Google Play Store & Google One lalu ulangi `inspect`.
- **MuMu Player terdeteksi namun berstatus `stopped` / `offline`:** Pastikan emulator MuMu Player sudah menyala penuh dengan **ROOT** dan **ADB Debugging** aktif, lalu klik **`⚡ ADB`** (`a`) di dalam TUI atau jalankan `./run_mumu.sh envcheck`.
- **Gagal melampirkan Frida / proses Frida lama masih menggantung:** Jalankan `./run_mumu.sh cleanup` (atau tombol **`✦ Bersihkan Cache`** di bilah kiri) untuk menghentikan `frida-server` lama dan menghapus `library.db` sementara tanpa menghapus file status akun, lalu coba kembali.
- **Google Play Store belum berjalan:** Buka aplikasi **Google Play Store** dan **Google One** secara manual di MuMu Player, pastikan sudah login ke akun Google target, lalu ulangi perintah `inspect`.
- **Verifikasi integritas setelah kloning atau pindah komputer:** Jalankan `./run_mumu.sh selftest` untuk memastikan seluruh uji unit, kompilasi Python, dan integritas `modules/module_910.apk` lulus.

---

## 7. Struktur Proyek

```text
.
├── run_mumu.sh                     # Pintu masuk tunggal berbasis Bash (TUI & CLI)
├── requirements.txt                # Dependensi Python (frida>=16,<17, textual, rich)
├── README.md                       # Dokumentasi Bahasa Indonesia (default GitHub & TUI ID)
├── README.en.md                    # Dokumentasi Bahasa Inggris (GitHub & TUI EN)
├── gtoolkit/
│   ├── __init__.py                 # Ekspor paket GToolKit
│   ├── tui.py                      # Antarmuka TUI modern berbasis Textual (ID/EN)
│   ├── billing.py                  # Inti Billing 9.1.0, FridaBridge, StateStore, StageController
│   ├── device.py                   # Manajemen MuMu Player ADB, ROOT, frida-server, bahasa MuMu
│   └── tools.py                    # Utilitas envcheck, mumu-lang, selftest, dan cleanup
├── images/
│   ├── terminal-ui-overview.png            # Tangkapan layar dasbor utama GToolKit
│   ├── terminal-ui-mumu-language.png       # Tangkapan layar modal pengaturan bahasa MuMu
│   ├── terminal-ui-step-picker.png         # Tangkapan layar pemilih langkah manual
│   └── terminal-ui-checkout-confirm.png    # Tangkapan layar modal konfirmasi checkout
├── modules/
│   └── module_910.apk              # Modul Google Play Billing 9.1.0 lokal
└── tests/
    └── test_gtoolkit.py            # Suite uji unit offline (mock)
```

---

## 8. Kredit & Referensi

Proyek **GToolKit** ini merupakan hasil pengembangan & modifikasi yang terinspirasi serta merujuk pada karya dan panduan berikut:

| Sumber | Keterangan | Tautan |
| :--- | :--- | :--- |
| **Proyek Asal (Upstream)** | Basis skrip & konsep inti Google Play Billing 9.1.0 Multi-line Subscription yang dimodifikasi dan dikembangkan lebih lanjut pada repositori ini | [**florianjsun/google-one-multiline**](https://github.com/florianjsun/google-one-multiline) |
| **Tutorial & Panduan** | Panduan langkah demi langkah dan referensi alur kerja yang menjadi acuan penyusunan proyek ini | [**OpenOrigin — Tutorial (#620)**](https://openorigin.link/msg?id=620) |

> [!NOTE]
> Terima kasih sebesar-besarnya kepada pengembang asli [**florianjsun/google-one-multiline**](https://github.com/florianjsun/google-one-multiline) serta penyusun panduan di [**OpenOrigin (#620)**](https://openorigin.link/msg?id=620) atas kontribusi dan dokumentasinya.

