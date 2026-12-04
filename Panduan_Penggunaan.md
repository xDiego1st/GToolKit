# Tumpuk Uji Coba Gratis Google AI Pro

## Fungsi

Memindai semua uji coba gratis Pro yang masih tersedia di akun, mengurutkannya berdasarkan durasi (terpendek di awal, terpanjang di akhir), memasukkannya sekaligus ke dalam satu halaman checkout Google Play, dan mengaktifkan semuanya bersamaan.

**Tagihan hari ini: US$0.00**

## Cara Menggunakan

1. Jalankan emulator (sudah di-ROOT dan terpasang Google One)
2. Login ke akun Google target
3. Jalankan antarmuka TUI (disarankan) atau skrip CLI:
   - **TUI Modern (macOS / Linux)**: jalankan **`./run_tui.sh`** (tanpa `sudo`)
   - **TUI Modern (Windows)**: klik dua kali **`Buka_TUI.bat`**
   - **CLI (Windows)**: klik dua kali **`Aktifkan_Tumpuk_Uji_Coba_Pro.bat`**
   - **CLI (macOS / Linux)**: jalankan **`./Aktifkan_Tumpuk_Uji_Coba_Pro.sh`** (tanpa `sudo`)
4. **Skrip akan menampilkan semua perangkat yang online; tempelkan nomor seri perangkat yang ingin diproses**
   (Contoh: `127.0.0.1:16448`)
   ⚠ Jika ada lebih dari satu perangkat yang online, **wajib menentukan nomor seri secara manual**, jika tidak skrip akan menolak berjalan demi mencegah salah akun
5. Periksa hasil pemindaian, pastikan "Total hari ini US$0.00"
6. Di emulator, ketuk **【Berlangganan】**
7. Halaman konfirmasi akhir akan muncul → **ketuk 【Berlangganan】 sekali lagi**
8. Tunggu hingga proses "Memproses" selesai (**jangan putuskan koneksi internet selama 15 detik ini**)

Jika hanya ingin melihat daftar uji coba yang tersedia tanpa membuka checkout, jalankan `Pindai_Saja_Tanpa_Checkout.bat` (Windows) atau `./Pindai_Saja_Tanpa_Checkout.sh` (macOS/Linux).

## Hasil Uji Coba (2026-12-04, Akun Wilayah AS)

```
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

## Prinsip Kerja

`BillingFlowParams.setProductDetailsParamsList()` milik Google Play menerima **beberapa** `ProductDetailsParams` sekaligus.

Dengan mengirimkan 5 SKU uji coba gratis sekaligus, Google Play menerima semuanya dengan total harga $0.00, dan kelima uji coba aktif secara bersamaan.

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

## Syarat Penyaringan Uji Coba yang Benar

Penawaran (offer) uji coba memiliki **dua fase** (masa gratis + masa berbayar berikutnya), bukan 1 fase:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah masa gratis, phases[1] adalah harga $19.99
    picked.append(...)
```

Jika ditulis `len(phases) == 1`, tidak ada satu pun uji coba yang akan terjaring.

## Kendala Umum & Solusi

| Gejala | Penyebab | Solusi |
|---|---|---|
| Checkout menampilkan "dan N lainnya" | Normal, hanya menampilkan 3 item secara terbuka | Abaikan saja, semua sudah terpilih |
| Setelah ketuk Berlangganan muncul tombol "Berlangganan" lagi | Itu adalah halaman konfirmasi akhir | Ketuk sekali lagi |
| "Memproses" → "Tidak terhubung ke internet" | **Koneksi terputus saat transaksi, pesanan batal** | Ulangi dari awal, pastikan internet stabil selama 15 detik tersebut |
| "Terjadi masalah di pihak kami" | Pop-up sisa dari percobaan sebelumnya yang gagal | Tekan tombol Kembali untuk menutup, lalu coba lagi |
| Halaman langganan menampilkan "Batalkan sebelum 4 Feb 2027" | Tanggal batas pembatalan dihitung dari paket **terpendek** | Normal |
| Beranda Google One masih menampilkan "Total 15 GB" | Cache aplikasi | Paksa berhenti (Force Stop) + hapus StorageDetailsCache lalu buka lagi |

## Pengelolaan Selanjutnya

Kelima uji coba **diperpanjang secara terpisah** dengan tanggal berakhir yang berbeda-beda:

```
2027-02-04  g1.2tb.ai.2months_eft     →  mulai ditagih $19.99/bulan
2027-03-04  g1.play.2tb.ai            →  mulai ditagih $19.99/bulan
2027-04-04  g1.2tb.ai.4months_eft     →  mulai ditagih $19.99/bulan
2027-06-04  g1.2tb.ai.6months_eft     →  mulai ditagih $19.99/bulan
2027-12-04  g1.play.2tb.ai.student    →  mulai ditagih $19.99/bulan
```

Agar tidak terkena tagihan: sebelum masing-masing paket berakhir, buka `Play Store → Pembayaran & langganan → Langganan` dan batalkan satu per satu paket yang bersangkutan.

**Membatalkan langganan ≠ langsung kehilangan manfaat**; layanan tetap dapat digunakan hingga tanggal berakhir masing-masing paket.

## Prasyarat

```
Windows / macOS + Python 3.9+
Emulator Android (MuMu/LDPlayer), sudah di-ROOT
Terpasang Google One dan Google Play Store di perangkat
Koneksi internet yang stabil ke Google (terutama selama 15 detik saat transaksi)
Akun wajib 【tidak memiliki langganan Google One aktif sama sekali】
```

## Struktur Direktori

```
免费区\
  run_tui.sh                         Antarmuka TUI modern (macOS/Linux)
  Buka_TUI.bat                       Antarmuka TUI modern (Windows)
  pro_trials_tui.py                  Aplikasi TUI berbasis Textual
  Aktifkan_Tumpuk_Uji_Coba_Pro.bat   Program utama CLI (Windows)
  Aktifkan_Tumpuk_Uji_Coba_Pro.sh    Program utama CLI (macOS/Linux)
  Pindai_Saja_Tanpa_Checkout.bat     Hanya memindai uji coba yang tersedia (Windows)
  Pindai_Saja_Tanpa_Checkout.sh      Hanya memindai uji coba yang tersedia (macOS/Linux)
  requirements.txt                   Dependensi Python (frida, textual, rich)
  Panduan_Penggunaan.md              Panduan penggunaan ini
  pro_trials.py                      Logika utama
  _plan_a_lib\                       Pustaka jembatan billing Frida (jangan diubah strukturnya)
    multiline_ultra.py
    plan_a_device.py
    modules\module_910.apk           Billing 9.1.0, wajib ada
```

## Daftar SKU Uji Coba Terverifikasi

```
g1.2tb.ai.18months_eft      18 bulan
g1.2tb.ai.15months_eft      15 bulan
g1.2tb.ai.12months_eft      12 bulan
g1.2tb.ai.6months_eft        6 bulan
g1.2tb.ai.4months_eft        4 bulan
g1.2tb.ai.3months_eft        3 bulan
g1.2tb.ai.2months_eft        2 bulan
g1.2tb.ai.1month_eft         1 bulan
g1.2tb.ai.subs_variant      12 bulan
g1.play.2tb.ai               3 bulan
g1.play.2tb.ai.student      12 bulan
```

Kombinasi yang didapat setiap akun bisa berbeda — paket yang sudah pernah digunakan tidak akan muncul dan akan dilewati otomatis oleh skrip.
