#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GToolKit — Antarmuka Textual modern (ID / EN) terinspirasi dari desain XToolKit.

Menyediakan otomasi 3 tahap Google One Multi-line (Billing 9.1.0 / Plan A)
dengan integrasi MuMu Player ADB, log teknis realtime, modal konfigurasi akun,
pemilih langkah manual, tombol Panduan di footer, dan pergantian bahasa ID/EN.
"""

from __future__ import annotations

import argparse
import io
import os
import re
import subprocess
import sys
import threading
import time
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path

_BASE_DIR = Path(__file__).resolve().parent.parent


def _ensure_venv_python():
    """Jika dijalankan dengan Python global tanpa textual/rich, otomatis alihkan ke .venv lokal."""
    venv_candidates = (
        _BASE_DIR / ".venv" / "bin" / "python",
        _BASE_DIR / ".venv" / "Scripts" / "python.exe",
    )
    current = Path(sys.executable).resolve()
    for candidate in venv_candidates:
        if candidate.is_file() and candidate.resolve() != current:
            try:
                import rich  # noqa: F401
                import textual  # noqa: F401
                return
            except ModuleNotFoundError:
                os.execv(str(candidate), [str(candidate), "-m", "gtoolkit.tui", *sys.argv[1:]])


_ensure_venv_python()

from rich.markup import escape
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Header,
    Input,
    Label,
    Markdown,
    OptionList,
    RichLog,
    Select,
    Static,
)
from textual.widgets.option_list import Option

from gtoolkit import billing as mu, device

BASE = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE / "multiline-ultra-report"
GUIDE_PATH = BASE / "README.md"
GUIDE_EN_PATH = BASE / "README.en.md"
ALIAS_RULE = r"[A-Za-z0-9_-]+"
DEFAULT_ALIAS = "acc1"
DEFAULT_MUMU_PORT = "16384"
SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


# --------------------------------------------------------------------------- Terjemahan ID / EN

TRANSLATIONS = {
    "id": {
        "subtitle": "Ultra Subscription Swapper (1 Month)",
        "topbar_badge": "macOS · Native ADB/Frida · Billing 9.1.0" if sys.platform == "darwin" else "Native ADB/Frida · Billing 9.1.0",
        "pill_connected": "● TERHUBUNG",
        "pill_disconnected": "○ TERPUTUS",
        "pill_busy": "◌ BERJALAN",
        "device_prefix": "Perangkat",
        "device_disconnected": "Belum terhubung · klik ⚡ ADB",
        "btn_adb_quick": "⚡ ADB",
        "account_prefix": "Akun",
        "account_interactive": "Interaktif",
        "btn_account_quick": "◆ Akun",
        "sec_stages": "TAHAPAN PROSES",
        "sec_tools": "ALAT & KONTROL",
        "wf_0": "0. Cek Lingkungan",
        "wf_1": "1. Cek Penawaran",
        "wf_2": "2. Dasar + Gmail",
        "wf_3": "3. Ganti ke AI Ultra",
        "wf_4": "4. Hapus Paket Dasar",
        "btn_connect_mumu": "⚡ Sambung MuMu",
        "btn_mumu_lang": "🌐 Bahasa MuMu",
        "btn_envcheck": "◎ Cek Lingkungan",
        "btn_hide_log": "▤ Sembunyikan Log",
        "btn_show_log": "▤ Tampilkan Log",
        "btn_cleanup": "✦ Bersihkan Cache",
        "btn_reload": "↻ Muat Ulang",
        "btn_exit": "⏻ Keluar",
        "ctrl_header": "KONTROL UTAMA · PROSES CEPAT",
        "btn_quickstart": "▶  Jalankan 3 Tahap Penuh (Plan A)",
        "btn_inspect": "◎  Cek Offer & Langganan",
        "btn_manual_open": "⚙  Pilih Langkah Manual  +",
        "btn_manual_close": "⚙  Sembunyikan Langkah  -",
        "lbl_pick_step": "Pilih langkah",
        "btn_run_step": "▶  Jalankan Langkah Ini",
        "step_options": [
            ("0. Cek & Perbaiki Lingkungan (envcheck)", "envcheck"),
            ("1. Cek Offer & Langganan (inspect)", "inspect"),
            ("2. Tahap 1 · Paket Dasar + Gmail (initial)", "initial"),
            ("3. Tahap 2 · Ganti Gmail ke AI Ultra (add-ultra)", "add-ultra"),
            ("4. Tahap 3 · Hapus Paket Dasar (strip-base)", "strip-base"),
            ("5. Uji Mandiri Offline (selftest)", "selftest"),
        ],
        "status_title": "● STATUS LANGSUNG",
        "status_idle_activity": "Menunggu perintah Anda.",
        "status_idle_state": "Siap — belum ada proses berjalan",
        "status_idle_msg": "Tekan 'Jalankan 3 Tahap Penuh' untuk memulai, atau '⚡ ADB' jika MuMu belum terhubung.",
        "status_history_none": "Riwayat akun: {alias}.json (baru) · belum ada tahap selesai.",
        "status_history_ok": "Riwayat akun: {alias}.json · tahap terakhir: {stage} · dasar: {base} · produk: {prods}",
        "console_title": "◎ LOG TEKNIS REALTIME",
        "lines_unit": "baris",
        "btn_clear": "Bersihkan",
        "footer_guide": "Panduan",
        "footer_lang": "TUI: ID",
        "footer_mumu_lang": "Bahasa MuMu",
        "footer_log": "Log Teknis",
        "footer_adb": "Sambung ADB",
        "footer_account": "Akun",
        "footer_run": "Jalankan",
        "footer_quit": "Keluar",
        "log_ready": "GToolKit siap. Log teknis realtime aktif otomatis. Batas keamanan: tidak pernah mengklik beli otomatis.",
        "log_lang_switched": "Bahasa antarmuka diubah ke Bahasa Indonesia.",
        "log_busy_wait": "Tunggu proses yang sedang berjalan selesai terlebih dahulu.",
        "log_busy_quit": "Tunggu proses selesai sebelum keluar.",
        "log_connecting": "Menghubungkan ADB ke MuMu Player…",
        "log_scanning": "Memindai status perangkat ADB…",
        "log_adb_ready": "ADB aktif — {serial} · Android {ver} ({abi}) · ROOT={root} · Play={play} · GoogleOne={g1}",
        "log_account_updated": "Konfigurasi diperbarui — Akun: {alias} · Base SKU: {sku} · MuMu Port: {port}",
        "yes": "Ya",
        "no": "Tidak",
        "task_done": "{title} selesai.",
        "task_exit": "{title} selesai dengan kode keluar {rc}.",
        "stopped": "Dihentikan: {msg}",
        "error": "Kesalahan: {msg}",
        "unexpected_error": "Kesalahan tak terduga: {msg}",
        "stage_labels": {
            mu.STAGE_INITIAL: "Tahap 1 — Paket Dasar + Gmail Add-on",
            mu.STAGE_ADD_ULTRA: "Tahap 2 — Ganti Gmail ke AI Ultra",
            mu.STAGE_STRIP_BASE: "Tahap 3 — Hapus Paket Dasar → AI Ultra",
            mu.STAGE_AUTO: "3 Tahap Penuh (Plan A)",
            mu.STAGE_INSPECT: "Cek Offer & Langganan",
        },
        # Account Config Modal
        "acc_modal_title": "◆ Konfigurasi Akun & Perangkat MuMu",
        "acc_modal_desc": "Atur alias akun (untuk file status JSON terpisah), SKU paket dasar opsional, serta port/perangkat MuMu ADB.",
        "acc_lbl_alias": "Alias Akun (huruf, angka, _, -):",
        "acc_lbl_saved": "Atau pilih dari status tersimpan:",
        "acc_ph_saved": "— Pilih alias tersimpan —",
        "acc_lbl_sku": "SKU Paket Dasar Opsional (kosong = pilih interaktif):",
        "acc_ph_sku": "mis. g1.100gb",
        "acc_lbl_port": "Port / Alamat MuMu ADB:",
        "acc_lbl_dev": "Perangkat ADB Aktif:",
        "acc_ph_dev": "— Otomatis pilih MuMu —",
        "acc_err_alias": "Alias tidak valid. Gunakan huruf, angka, garis bawah (_), atau tanda hubung (-).",
        "acc_btn_save": "Simpan & Terapkan",
        "acc_btn_cancel": "Batal",
        # SKU Modal
        "sku_title": "◆ Pilih Paket Penyimpanan Dasar (Tahap 1)",
        "sku_sub": "Pilih paket bulanan yang tersedia (termurah ke termahal) atau ketik SKU kustom:",
        "sku_empty": "Tidak ditemukan paket bulanan pada kandidat default ({cands}). Ketik SKU kustom:",
        "sku_ph": "Opsional: ketik SKU kustom (mis. g1.100gb)",
        "sku_ok": "Gunakan Pilihan",
        "sku_cancel": "Batal",
        "sku_err_empty": "Pilih paket dari daftar atau isi SKU kustom.",
        "sku_err_reserved": "Paket dasar tidak boleh {gmail} atau {ultra}.",
        "sku_err_invalid": "Format SKU tidak valid.",
        # Confirm Modal
        "confirm_title": "⚠ Konfirmasi Checkout Google Play",
        "confirm_stage": "Tahap",
        "confirm_items": "Item pada layar checkout:",
        "confirm_keep": "[PERTAHANKAN]",
        "confirm_add": "[TAMBAH/GANTI]",
        "confirm_check": "Poin Pengecekan Manual:",
        "confirm_warn": "GToolKit TIDAK pernah mengklik beli otomatis. Selesaikan pembelian manual di MuMu Player lalu klik Ya, Verifikasi Pesanan.",
        "confirm_yes": "Ya, Verifikasi Pesanan",
        "confirm_no": "Batal / Berhenti",
        # Guide Modal
        "guide_title": "📖 Panduan Penggunaan GToolKit (Bahasa Indonesia)",
        "guide_close": "Tutup (Esc)",
        # MuMu Language Modal
        "mlang_title": "🌐 Pengaturan Bahasa MuMu Player",
        "mlang_desc": "Ubah bahasa antarmuka aplikasi MuMu Player macOS (Mandarin → English) dan bahasa sistem Android di dalam MuMu (Play Store, Google One, Settings).",
        "mlang_current": "Status saat ini — Aplikasi macOS: {host} · Android MuMu: {android}",
        "mlang_disconnected": "belum terhubung",
        "mlang_lbl_android": "Bahasa Sistem Android di dalam MuMu (via ADB Root):",
        "mlang_lbl_host": "Bahasa Aplikasi MuMu Player macOS (AppleLanguages):",
        "mlang_android_opts": [
            ("Bahasa Indonesia (id-ID) — Disarankan", "id-ID"),
            ("English — United States (en-US)", "en-US"),
            ("中文 — Simplified Chinese (zh-CN)", "zh-CN"),
            ("Jangan ubah bahasa Android", "skip"),
        ],
        "mlang_host_opts": [
            ("English (en) — Ganti UI Mandarin ke English", "en"),
            ("中文 — Simplified Chinese (zh-Hans)", "zh-Hans"),
            ("日本語 — Japanese (ja)", "ja"),
            ("한국어 — Korean (ko)", "ko"),
            ("Jangan ubah bahasa aplikasi macOS", "skip"),
        ],
        "mlang_btn_apply": "Terapkan Bahasa MuMu",
        "mlang_btn_cancel": "Batal",
        "mlang_activity": "Mengatur bahasa MuMu Player…",
        "mlang_noop": "Tidak ada perubahan bahasa yang dipilih.",
    },
    "en": {
        "subtitle": "Ultra Subscription Swapper (1 Month)",
        "topbar_badge": "macOS · Native ADB/Frida · Billing 9.1.0" if sys.platform == "darwin" else "Native ADB/Frida · Billing 9.1.0",
        "pill_connected": "● CONNECTED",
        "pill_disconnected": "○ DISCONNECTED",
        "pill_busy": "◌ RUNNING",
        "device_prefix": "Device",
        "device_disconnected": "Not connected · click ⚡ ADB",
        "btn_adb_quick": "⚡ ADB",
        "account_prefix": "Account",
        "account_interactive": "Interactive",
        "btn_account_quick": "◆ Account",
        "sec_stages": "PROCESS STAGES",
        "sec_tools": "TOOLS & CONTROLS",
        "wf_0": "0. Check Environment",
        "wf_1": "1. Inspect Offers",
        "wf_2": "2. Base + Gmail",
        "wf_3": "3. Swap to AI Ultra",
        "wf_4": "4. Strip Base Plan",
        "btn_connect_mumu": "⚡ Connect MuMu",
        "btn_mumu_lang": "🌐 MuMu Language",
        "btn_envcheck": "◎ Check Environment",
        "btn_hide_log": "▤ Hide Log",
        "btn_show_log": "▤ Show Log",
        "btn_cleanup": "✦ Clean Cache",
        "btn_reload": "↻ Reload",
        "btn_exit": "⏻ Quit",
        "ctrl_header": "PRIMARY CONTROLS · QUICK RUN",
        "btn_quickstart": "▶  Run All 3 Stages (Plan A)",
        "btn_inspect": "◎  Inspect Offers & Subs",
        "btn_manual_open": "⚙  Choose Manual Step  +",
        "btn_manual_close": "⚙  Hide Manual Step  -",
        "lbl_pick_step": "Choose step",
        "btn_run_step": "▶  Run This Step",
        "step_options": [
            ("0. Check & Fix Environment (envcheck)", "envcheck"),
            ("1. Inspect Offers & Subs (inspect)", "inspect"),
            ("2. Stage 1 · Base Plan + Gmail (initial)", "initial"),
            ("3. Stage 2 · Swap Gmail to AI Ultra (add-ultra)", "add-ultra"),
            ("4. Stage 3 · Strip Base Plan (strip-base)", "strip-base"),
            ("5. Offline Self-Test (selftest)", "selftest"),
        ],
        "status_title": "● LIVE STATUS",
        "status_idle_activity": "Waiting for your command.",
        "status_idle_state": "Ready — no task running",
        "status_idle_msg": "Click 'Run All 3 Stages' to begin, or click '⚡ ADB' if MuMu Player is not connected yet.",
        "status_history_none": "Account state: {alias}.json (new) · no stages completed yet.",
        "status_history_ok": "Account state: {alias}.json · last stage: {stage} · base: {base} · active: {prods}",
        "console_title": "◎ REALTIME TECHNICAL LOG",
        "lines_unit": "lines",
        "btn_clear": "Clear",
        "footer_guide": "Guide",
        "footer_lang": "TUI: EN",
        "footer_mumu_lang": "MuMu Lang",
        "footer_log": "Tech Log",
        "footer_adb": "Connect ADB",
        "footer_account": "Account",
        "footer_run": "Run",
        "footer_quit": "Quit",
        "log_ready": "GToolKit ready. Realtime technical log is active. Safety boundary: never auto-clicks purchase.",
        "log_lang_switched": "Interface language switched to English.",
        "log_busy_wait": "Please wait for the current task to finish first.",
        "log_busy_quit": "Wait for the running task to complete before quitting.",
        "log_connecting": "Connecting ADB to MuMu Player…",
        "log_scanning": "Scanning ADB device status…",
        "log_adb_ready": "ADB active — {serial} · Android {ver} ({abi}) · ROOT={root} · Play={play} · GoogleOne={g1}",
        "log_account_updated": "Configuration saved — Account: {alias} · Base SKU: {sku} · MuMu Port: {port}",
        "yes": "Yes",
        "no": "No",
        "task_done": "{title} completed.",
        "task_exit": "{title} finished with exit code {rc}.",
        "stopped": "Stopped: {msg}",
        "error": "Error: {msg}",
        "unexpected_error": "Unexpected error: {msg}",
        "stage_labels": {
            mu.STAGE_INITIAL: "Stage 1 — Base Plan + Gmail Add-on",
            mu.STAGE_ADD_ULTRA: "Stage 2 — Swap Gmail to AI Ultra",
            mu.STAGE_STRIP_BASE: "Stage 3 — Strip Base → AI Ultra Only",
            mu.STAGE_AUTO: "All 3 Stages (Plan A)",
            mu.STAGE_INSPECT: "Inspect Offers & Subscriptions",
        },
        # Account Config Modal
        "acc_modal_title": "◆ Account & MuMu Device Settings",
        "acc_modal_desc": "Configure account alias (for isolated JSON state), optional base storage SKU, and MuMu ADB port/device.",
        "acc_lbl_alias": "Account Alias (letters, digits, _, -):",
        "acc_lbl_saved": "Or pick from saved states:",
        "acc_ph_saved": "— Choose saved alias —",
        "acc_lbl_sku": "Optional Base Storage SKU (empty = interactive):",
        "acc_ph_sku": "e.g. g1.100gb",
        "acc_lbl_port": "MuMu ADB Port / Address:",
        "acc_lbl_dev": "Active ADB Device:",
        "acc_ph_dev": "— Auto-select MuMu —",
        "acc_err_alias": "Invalid alias. Use letters, digits, underscore (_), or hyphen (-) only.",
        "acc_btn_save": "Save & Apply",
        "acc_btn_cancel": "Cancel",
        # SKU Modal
        "sku_title": "◆ Select Base Storage Plan (Stage 1)",
        "sku_sub": "Choose an available monthly base plan (lowest to highest) or enter a custom SKU:",
        "sku_empty": "No regular monthly plan found in default candidates ({cands}). Enter a custom SKU:",
        "sku_ph": "Optional: enter custom SKU (e.g. g1.100gb)",
        "sku_ok": "Use Selection",
        "sku_cancel": "Cancel",
        "sku_err_empty": "Select a plan from the list or type a custom SKU.",
        "sku_err_reserved": "Base plan cannot be {gmail} or {ultra}.",
        "sku_err_invalid": "Invalid SKU format.",
        # Confirm Modal
        "confirm_title": "⚠ Confirm Google Play Checkout",
        "confirm_stage": "Stage",
        "confirm_items": "Items in checkout sheet:",
        "confirm_keep": "[KEEP]",
        "confirm_add": "[ADD/REPLACE]",
        "confirm_check": "Manual Verification Checklist:",
        "confirm_warn": "GToolKit NEVER auto-clicks subscribe. Complete the purchase manually in MuMu Player, then click Yes, Verify Order.",
        "confirm_yes": "Yes, Verify Order",
        "confirm_no": "Cancel / Stop",
        # Guide Modal
        "guide_title": "📖 GToolKit User Guide (English)",
        "guide_close": "Close (Esc)",
        # MuMu Language Modal
        "mlang_title": "🌐 MuMu Player Language Settings",
        "mlang_desc": "Switch MuMu Player macOS app UI language (Chinese → English) and the Android system locale inside MuMu (Play Store, Google One, Settings).",
        "mlang_current": "Current — macOS App: {host} · MuMu Android: {android}",
        "mlang_disconnected": "not connected",
        "mlang_lbl_android": "Android System Language inside MuMu (via ADB Root):",
        "mlang_lbl_host": "MuMu Player macOS App UI Language (AppleLanguages):",
        "mlang_android_opts": [
            ("English — United States (en-US)", "en-US"),
            ("Bahasa Indonesia (id-ID)", "id-ID"),
            ("中文 — Simplified Chinese (zh-CN)", "zh-CN"),
            ("Skip Android language", "skip"),
        ],
        "mlang_host_opts": [
            ("English (en) — Replace Chinese UI with English", "en"),
            ("中文 — Simplified Chinese (zh-Hans)", "zh-Hans"),
            ("日本語 — Japanese (ja)", "ja"),
            ("한국어 — Korean (ko)", "ko"),
            ("Skip macOS app language", "skip"),
        ],
        "mlang_btn_apply": "Apply MuMu Language",
        "mlang_btn_cancel": "Cancel",
        "mlang_activity": "Updating MuMu Player language…",
        "mlang_noop": "No language changes selected.",
    },
}

ENGLISH_GUIDE_MD = """# GToolKit — User Guide

A 3-stage assistant based on **Google Play Billing 9.1.0** multi-line subscriptions and item-level replacement APIs.

> **Safety Boundary**: GToolKit only constructs Billing 9.1.0 parameters and launches the Google Play checkout sheet. It **never** clicks subscribe automatically.

## 1. Prerequisites
- **MuMu Player** running with **ROOT** and **ADB Debugging** enabled.
- **Google Play Store** (`com.android.vending`) and **Google One** (`com.google.android.apps.subscriptions.red`) installed and signed into your target Google account with a payment method attached.
- Click **⚡ ADB** (or press `a`) to connect MuMu Player ADB automatically (default port `16384`).

## 2. Recommended Workflow
1. **0. Check Environment**: Verifies Python, Frida 16.x, ADB, MuMu connection, ROOT, Play Store, Google One, and `modules/module_910.apk`.
2. **1. Inspect Offers**: Read-only check to confirm available base storage plans, Gmail Add-on, and AI Ultra offers.
3. **Run All 3 Stages (Plan A)** — or open **⚙ Choose Manual Step** to run individual steps:
   - **Stage 1 (`initial`)**: Pick a base storage plan + `g1.workspace_addon`. Verify pricing, subscribe manually, then confirm.
   - **Stage 2 (`add-ultra`)**: Keeps base plan (`KEEP_EXISTING`) and replaces Gmail Add-on with `g1.ai.pro` (`WITHOUT_PRORATION`).
   - **Stage 3 (`strip-base`)**: Removes the base storage plan so only `g1.ai.pro` remains.
4. **Final Verification**: Open **Google Play Store → Payments & subscriptions → Subscriptions** and verify the next renewal only includes AI Ultra.

## 3. Multi-Account, MuMu Language & Shortcuts
- Click **🌐 MuMu Language** (or press `m`) to switch both MuMu Player macOS UI (Chinese → English) and Android system language inside MuMu (`id-ID` / `en-US`).
- Click **◆ Account** (or press `k`) to switch account aliases, set an optional base SKU, or pick a MuMu ADB port/device.
- **Footer Shortcuts**: `g` Guide · `l` TUI Lang (ID/EN) · `m` MuMu Lang · `d` Toggle Log · `a` Connect ADB · `k` Account · `r` Run · `q` Quit.
"""


def describe_confirm_checklist_i18n(message: dict, lang: str) -> str:
    if lang == "id":
        return mu.describe_confirm_checklist(message)
    base_label = message.get("baseSku") or "base storage plan"
    stage = message.get("stage", "")
    if stage == mu.STAGE_INITIAL:
        return (
            f"Stage 1: Verify today's charge, individual promos/discounts, and recurring total "
            f"for {base_label} and Gmail Add-on."
        )
    if stage == mu.STAGE_ADD_ULTRA:
        return (
            f"Stage 2: Verify {base_label} is kept, Gmail Add-on is replaced with Ultra, "
            f"Ultra activates immediately, today's total, first combined billing date, and recurring total."
        )
    if stage == mu.STAGE_STRIP_BASE:
        return (
            f"Stage 3: Verify {base_label} is removed leaving Ultra only, along with today's total, "
            f"next price, and effective date. Afterwards, check Play Subscriptions to confirm next charge is Ultra only."
        )
    return f"Unknown confirmation stage: {stage}"


class TechnicalLog(RichLog):
    """Menjaga output teknis terbaru selalu terlihat dan auto-scroll ke bawah."""

    def on_resize(self, event) -> None:
        super().on_resize(event)
        if self.display:
            self.scroll_end(animate=False, immediate=True, x_axis=False)


class LineCallbackWriter(io.TextIOBase):
    """Mengarahkan stdout/stderr per baris ke callback UI secara aman."""

    def __init__(self, emit_line):
        self._emit = emit_line
        self._buffer = ""

    def write(self, text):
        if not text:
            return 0
        self._buffer += text
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            self._emit(line.rstrip("\r"))
        return len(text)

    def flush(self):
        if self._buffer:
            self._emit(self._buffer.rstrip("\r"))
            self._buffer = ""


def _timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")


_LOG_EXACT_EN = {
    "Ketersediaan pip": "pip Availability",
    "Frida (Komputer)": "Frida (Host)",
    "Direktori Kerja": "Working Directory",
    "Modul Billing 9.1.0": "Billing 9.1.0 Module",
    "Koneksi Perangkat (MuMu Player / ADB)": "Device Connection (MuMu Player / ADB)",
    "Akses ROOT": "ROOT Access",
    "Google Play Store / Google One": "Google Play Store / Google One",
    "frida-server (Perangkat, Unduh Awal Opsional)": "frida-server (Device, Optional Prefetch)",
    "Proses Play Store sedang berjalan": "Google Play Store process is running",
    "Play Store belum berjalan; skrip akan membuka otomatis, atau buka manual jika gagal.":
        "Play Store is not running yet; it will be launched automatically, or open it manually if needed.",
    "Google Play Store belum berjalan. Silakan buka Play Store secara manual lalu coba lagi.":
        "Google Play Store is not running. Please open Play Store manually and try again.",
    "Tidak ada perangkat terdeteksi. Jalankan MuMu Player lalu aktifkan Debugging ADB & ROOT.":
        "No device detected. Start MuMu Player and enable ADB Debugging & ROOT.",
    "Perangkat tidak terdeteksi. Jalankan MuMu Player dan aktifkan Debugging ADB.":
        "No device detected. Start MuMu Player and enable ADB Debugging.",
    "Perangkat belum memiliki akses ROOT. Aktifkan ROOT di pengaturan MuMu Player lalu mulai ulang.":
        "Device does not have ROOT access. Enable ROOT in MuMu Player settings and restart.",
    "Perangkat tidak memiliki akses root. Aktifkan ROOT di pengaturan emulator lalu mulai ulang.":
        "Device does not have ROOT access. Enable ROOT in emulator settings and restart.",
    "ADB tidak ditemukan. Pasang Android platform-tools atau atur variabel lingkungan ADB_PATH.":
        "ADB not found. Install Android platform-tools or set the ADB_PATH environment variable.",
    "ADB tidak ditemukan. Silakan pasang Android platform-tools dan tambahkan ke PATH.":
        "ADB not found. Install Android platform-tools and add it to PATH.",
    "ADB tidak ditemukan": "ADB not found",
    "Belum ada perangkat ADB terhubung": "No ADB device connected",
    "Frida belum terpasang di lingkungan Python ini": "Frida is not installed in this Python environment",
    "Frida belum terpasang di komputer. Jalankan: pip install -r requirements.txt":
        "Frida is not installed on this host. Run: pip install -r requirements.txt",
    "Gagal menjalankan frida-server. Periksa akses root dan status port perangkat.":
        "Failed to start frida-server. Check device root access and port status.",
    "Gagal menjalankan proses aplikasi Google One": "Failed to launch Google One app process",
    "Tidak ditemukan langganan aktif.": "No active subscriptions found.",
    "Pembelian tidak dikonfirmasi, proses dihentikan": "Purchase not confirmed, flow stopped",
    "Paket penyimpanan dasar belum dipilih, proses dihentikan": "Base storage plan not selected, flow stopped",
    "Tidak ditemukan pesanan baru yang cocok dengan produk tahap ini; tidak melanjutkan ke tahap berikutnya":
        "No matching new order found for this stage; stopping before next stage",
    "Koneksi perangkat belum terbentuk": "Device connection is not established",
    "Dibatalkan oleh pengguna.": "Cancelled by user.",
    "Lingkungan siap. Langkah berikutnya: jalankan Cek Offer & Langganan (Read-Only).":
        "Environment is ready. Next step: run Inspect Offers & Subs (Read-Only).",
    "Perangkat belum memiliki frida-server (akan diunduh otomatis saat skrip dijalankan pertama kali)":
        "Device does not have frida-server yet (it will be downloaded automatically on first run).",
    "07 Uji Mandiri Offline (Tanpa Perangkat)": "07 Offline Self-Test (No Device Required)",
    "Uji unit + kompilasi sintaks Python + integritas APK modul Billing":
        "Unit tests + Python syntax compilation + Billing module APK integrity",
    "Jalankan ini setelah pindah komputer, mengubah skrip, atau memastikan file utuh":
        "Run after switching machines, editing scripts, or verifying package integrity",
    "[1/3] Uji unit": "[1/3] Unit tests",
    "[2/3] Kompilasi sintaks Python": "[2/3] Python syntax compilation",
    "[3/3] Integritas APK Modul Billing": "[3/3] Billing Module APK Integrity",
    "Seluruh uji mandiri offline lulus. Untuk memeriksa perangkat, jalankan ./run_mumu.sh envcheck.":
        "All offline self-tests passed. To check your device, run ./run_mumu.sh envcheck.",
    "99 Pembersihan & Reset Sementara": "99 Cleanup & Temporary Reset",
    "Menghentikan proses frida di perangkat, menghapus library.db sementara, dan membersihkan cache lokal":
        "Stops device frida processes, removes temporary library.db, and cleans local cache",
    "File status akun (multiline-ultra-report/*.json) TIDAK akan dihapus":
        "Account state files (multiline-ultra-report/*.json) will NOT be deleted",
    "Gunakan jika skrip sebelumnya terhenti paksa atau frida-server gagal dijalankan":
        "Use if a previous run was killed or frida-server failed to start",
    "Tidak ada perangkat online terdeteksi, pembersihan sisi perangkat dilewati.":
        "No online device detected; skipping device-side cleanup.",
    "Proses frida dihentikan dan library.db sementara dihapus":
        "Frida processes stopped and temporary library.db removed",
    "Pembersihan cache lokal:": "Local cache cleanup:",
    "__pycache__ dan library-live.db lokal dibersihkan (cache .runtime tetap dipertahankan)":
        "__pycache__ and local library-live.db cleaned (.runtime cache preserved)",
    "Pembersihan selesai.": "Cleanup complete.",
    "Detail Produk / Daftar Offer": "Product Details / Offers",
    "Langganan Aktif": "Active Subscriptions",
    "Pemeriksaan perangkat dilewati (--skip-device)": "Device checks skipped (--skip-device)",
    "Dilewati: versi frida dan koneksi perangkat harus siap terlebih dahulu.":
        "Skipped: Frida version and device connection must be ready first.",
    "Perbaiki item di atas lalu jalankan pemeriksaan ini kembali hingga semua [OK].":
        "Fix the items above and run this check again until everything shows [OK].",
}

_LOG_PATTERNS_EN = [
    (re.compile(r"^Pemeriksaan Lingkungan Plan A \(Mode Perbaikan Otomatis\)$"), "Plan A Environment Check (Auto-Fix Mode)"),
    (re.compile(r"^Pemeriksaan Lingkungan Plan A \(Hanya Periksa\)$"), "Plan A Environment Check (Check Only)"),
    (re.compile(r"^frida ([\d.]+) sesuai persyaratan \(16\.x\)$"), r"frida \1 meets requirements (16.x)"),
    (re.compile(r"^Direktori status dapat ditulis: (.+)$"), r"State directory writable: \1"),
    (re.compile(r"^Direktori program: (.+)$"), r"Program directory: \1"),
    (re.compile(r"^modules/module_910\.apk utuh \((\d+) byte\)$"), r"modules/module_910.apk intact (\1 bytes)"),
    (re.compile(r"^MuMu Player terdeteksi: (.+) \((.+)\)$"), r"MuMu Player detected: \1 (\2)"),
    (re.compile(r"^MuMu Player terdeteksi \((.+)\) namun sedang berhenti \(stopped\)\. Nyalakan MuMu Player lalu klik Sambung\.$"),
     r"MuMu Player detected (\1) but currently stopped. Start MuMu Player then click Connect."),
    (re.compile(r"^Sudah terhubung ke MuMu Player \((.+)\)$"), r"Already connected to MuMu Player (\1)"),
    (re.compile(r"^Berhasil terhubung ke MuMu Player \((.+)\)$"), r"Connected to MuMu Player (\1)"),
    (re.compile(r"^Terhubung ke perangkat aktif \((.+)\)$"), r"Connected to active device (\1)"),
    (re.compile(r"^Terhubung ke (.+)$"), r"Connected to \1"),
    (re.compile(r"^Perangkat terpilih: (.+) \(terdeteksi (\d+) perangkat: (.+)\)$"), r"Selected device: \1 (\2 devices detected: \3)"),
    (re.compile(r"^Perangkat terhubung: (.+)$"), r"Device connected: \1"),
    (re.compile(r"^Perangkat (.+)$"), r"Device \1"),
    (re.compile(r"^Akses root aktif: (.+)$"), r"Root access active: \1"),
    (re.compile(r"^Google Play Store \((.+)\) terpasang$"), r"Google Play Store (\1) installed"),
    (re.compile(r"^Google One \((.+)\) terpasang$"), r"Google One (\1) installed"),
    (re.compile(r"^Perangkat sudah memiliki (.+), tidak perlu mengunduh\.$"), r"Device already has \1, no download needed."),
    (re.compile(r"^Berhasil diunduh dan diekstrak \((\d+) byte\)$"), r"Downloaded and extracted (\1 bytes)"),
    (re.compile(r"^Berhasil dikirim ke (.+)$"), r"Pushed to \1"),
    (re.compile(r"^Mengunduh (.+)$"), r"Downloading \1"),
    (re.compile(r"^frida-server ([\d.]+) aktif di port (\d+)$"), r"frida-server \1 listening on port \2"),
    (re.compile(r"^Lulus, namun ada (\d+) peringatan:$"), r"Passed with \1 warning(s):"),
    (re.compile(r"^Gagal pada (\d+) item:$"), r"Failed on \1 item(s):"),
    (re.compile(r"^Seluruh (\d+) file Python berhasil dikompilasi$"), r"All \1 Python files compiled successfully"),
    (re.compile(r"^File status yang dipertahankan: \(tidak ada\)$"), "Preserved state files: (none)"),
    (re.compile(r"^File status yang dipertahankan: (.+)$"), r"Preserved state files: \1"),
    (re.compile(r"^\[host\] kueri (.+)$"), r"[host] querying \1"),
    (re.compile(r"^\[host\] ditemukan (\d+) offer$"), r"[host] found \1 offer(s)"),
    (re.compile(r"^\[host\] membuka checkout tahap (.+)$"), r"[host] launching checkout for stage \1"),
    (re.compile(r"^\[verifikasi\] Memeriksa pesanan ke-(\d+)/(\d+)…$"), r"[verify] Checking order \1/\2…"),
    (re.compile(r"^\[sync\] Status (.+) berhasil dipulihkan dari langganan aktif perangkat: (.+)$"),
     r"[sync] Recovered \1 state from active device subscription: \2"),
    (re.compile(r"^Tahap ini berhasil diverifikasi dan disimpan\. File status: (.+)$"),
     r"Stage verified and saved. State file: \1"),
    (re.compile(r"^Menghubungkan otomatis ke MuMu Player (.+)$"), r"Auto-connecting to MuMu Player \1"),
    (re.compile(r"^Terhubung ke emulator MuMu (.+)$"), r"Connected to MuMu emulator \1"),
    (re.compile(r"^Proxy perangkat dibersihkan \(sebelumnya: (.+)\)$"), r"Device proxy cleared (was: \1)"),
    (re.compile(r"^Menghentikan sementara (.+)$"), r"Temporarily stopping \1"),
    (re.compile(r"^produk=(.+) \| token=(.+) \| waktu=(.+) \| status=(.+)$"), r"products=\1 | token=\2 | time=\3 | state=\4"),
    (re.compile(r"^Batas waktu menunggu event Frida habis: (.+)$"), r"Timed out waiting for Frida event: \1"),
    (re.compile(r"^Gagal membuka layar checkout Google Play: (.+)$"), r"Failed to launch Google Play checkout: \1"),
    (re.compile(r"^Tidak ada purchaseToken dari tahap sebelumnya; selesaikan tahap sebelumnya terlebih dahulu$"),
     "No purchaseToken from previous stage; complete the prior stage first"),
    (re.compile(r"^Status tidak cocok dengan tahap (.+); selesaikan (.+) dan verifikasi produk (.+) terlebih dahulu$"),
     r"State does not match stage \1; complete \2 and verify products \3 first"),
    (re.compile(r"^Dihentikan: (.+)$"), r"Stopped: \1"),
    (re.compile(r"^Kesalahan: (.+)$"), r"Error: \1"),
]


def translate_runtime_log_en(text: str) -> str:
    """Menerjemahkan baris log runtime dari modul CLI/device ke Bahasa Inggris saat mode EN aktif."""
    s = text.strip()
    if not s:
        return ""
    lead = ""
    if s.startswith("... "):
        lead = "... "
        s = s[4:].strip()
    elif s.startswith("- "):
        lead = "- "
        s = s[2:].strip()

    if s in _LOG_EXACT_EN:
        return lead + _LOG_EXACT_EN[s]
    for pattern, repl in _LOG_PATTERNS_EN:
        if pattern.match(s):
            return lead + pattern.sub(repl, s)
    return lead + s


def format_technical_line(line: str, level: str = "", lang: str = "id", timestamp: str = "") -> str:
    """Format baris log bergaya XToolKit: `08:30:01 [OK   ] pesan`."""
    stripped = line.strip()
    if not stripped:
        return ""
    if set(stripped) <= {"=", "-", "─", "═"} and len(stripped) >= 8:
        return ""
    ts = f"[#64748b]{timestamp or _timestamp()}[/]"
    clean = stripped
    tag = level.upper()
    if not tag:
        if "[OK]" in stripped or stripped.startswith(("Tahap ini berhasil", "Stage verified")):
            tag = "OK"
            clean = stripped.replace("[OK]", "").strip()
        elif "[X]" in stripped or stripped.startswith(("Kesalahan:", "Error:", "Gagal", "Failed", "ERROR")):
            tag = "ERR"
            clean = stripped.replace("[X]", "").strip()
        elif "[!]" in stripped or stripped.startswith(("Dihentikan:", "Stopped:")):
            tag = "WARN"
            clean = stripped.replace("[!]", "").strip()
        elif stripped.startswith(("== ", "=== ", "─── ")) and stripped.endswith((" ==", " ===", " ───")):
            tag = "STEP"
            clean = stripped.strip("=─ ")
        elif any(tok in stripped for tok in ("[host]", "[launch]", "[verifikasi]", "[verify]", "[sync]", "[MuMu]")):
            tag = "INFO"
        else:
            tag = "INFO"

    if lang == "en":
        clean = translate_runtime_log_en(clean)

    colors = {
        "OK": "#34d399",
        "INFO": "#38bdf8",
        "WARN": "#fbbf24",
        "ERR": "#fb7185",
        "STEP": "#7dd3fc",
    }
    col = colors.get(tag, "#94a3b8")
    padded = f"{tag:<5}"
    return f"{ts} [bold {col}]\\[{padded}][/] [#e2e8f0]{escape(clean)}[/]"


def list_state_aliases() -> list[str]:
    if not REPORT_DIR.is_dir():
        return []
    return [path.stem for path in sorted(REPORT_DIR.glob("*.json")) if not path.stem.startswith("_")]


# --------------------------------------------------------------------------- Modal Dialogs

class AccountConfigModal(ModalScreen[dict | None]):
    """Modal konfigurasi Akun (Alias, SKU Paket Dasar) dan Port/Perangkat MuMu ADB."""

    BINDINGS = [Binding("escape", "cancel_modal", "Close")]

    CSS = """
    AccountConfigModal {
        align: center middle;
        background: #050a14 82%;
    }
    #acc_card {
        width: 70;
        max-width: 94%;
        height: auto;
        max-height: 92%;
        padding: 1 3;
        background: #0f1b30;
        border: round #38bdf8;
    }
    #acc_title { text-style: bold; color: #7dd3fc; margin-bottom: 1; }
    #acc_desc { color: #94a3b8; margin-bottom: 1; }
    .acc_lbl { color: #cbd5e1; height: 1; margin-top: 1; }
    #acc_card Input {
        background: #080e1a;
        border: round #2c3e5e;
        color: #f8fafc;
        height: 3;
    }
    #acc_card Input:focus { border: round #38bdf8; }
    #acc_err { color: #fb7185; height: auto; margin-top: 1; }
    #acc_actions { height: 3; min-height: 3; align-horizontal: right; margin-top: 1; }
    #acc_actions Button {
        height: 3; min-height: 3; margin-left: 1;
        content-align: center middle; text-align: center;
    }
    #acc_cancel { background: #162238; color: #cbd5e1; border: round #334a6e; }
    #acc_cancel:hover { background: #1f304d; color: #ffffff; }
    #acc_save { background: #0284c7; color: #ffffff; border: round #38bdf8; text-style: bold; }
    #acc_save:hover { background: #0ea5e9; }
    """

    def __init__(
        self,
        *,
        alias: str,
        base_sku: str,
        mumu_port: str,
        selected_serial: str,
        devices: list[dict],
        mumu_instances: list[dict],
        lang: str = "id",
    ) -> None:
        super().__init__()
        self.alias = alias
        self.base_sku = base_sku
        self.mumu_port = mumu_port
        self.selected_serial = selected_serial
        self.devices = devices
        self.mumu_instances = mumu_instances
        self.lang = lang

    def compose(self) -> ComposeResult:
        t = TRANSLATIONS[self.lang]
        saved_opts = [(name, name) for name in list_state_aliases()]

        mumu_by_serial = {
            inst["serial"]: inst for inst in self.mumu_instances if inst.get("serial")
        }
        dev_opts = []
        for d in self.devices:
            serial = d["serial"]
            if serial in mumu_by_serial:
                inst = mumu_by_serial[serial]
                label = f"{serial} · {inst.get('name', 'MuMu')} (#{inst.get('index', 0)})"
            else:
                label = f"{serial} · {d.get('model') or 'Android'}"
            dev_opts.append((label, serial))

        with Vertical(id="acc_card"):
            yield Static(t["acc_modal_title"], id="acc_title")
            yield Static(t["acc_modal_desc"], id="acc_desc")
            with VerticalScroll():
                yield Label(t["acc_lbl_alias"], classes="acc_lbl")
                yield Input(value=self.alias, placeholder="acc1", id="modal_alias")
                yield Label(t["acc_lbl_saved"], classes="acc_lbl")
                yield Select(saved_opts, prompt=t["acc_ph_saved"], allow_blank=True, id="modal_saved_alias")
                yield Label(t["acc_lbl_sku"], classes="acc_lbl")
                yield Input(value=self.base_sku, placeholder=t["acc_ph_sku"], id="modal_sku")
                yield Label(t["acc_lbl_port"], classes="acc_lbl")
                yield Input(value=self.mumu_port, placeholder="16384", id="modal_port")
                yield Label(t["acc_lbl_dev"], classes="acc_lbl")
                sel_dev = Select(dev_opts, prompt=t["acc_ph_dev"], allow_blank=True, id="modal_device")
                if self.selected_serial and any(val == self.selected_serial for _, val in dev_opts):
                    sel_dev.value = self.selected_serial
                yield sel_dev
            yield Static("", id="acc_err")
            with Horizontal(id="acc_actions"):
                yield Button(t["acc_btn_cancel"], id="acc_cancel")
                yield Button(t["acc_btn_save"], id="acc_save")

    @on(Select.Changed, "#modal_saved_alias")
    def _pick_saved_alias(self, event: Select.Changed) -> None:
        if event.value and event.value != Select.BLANK:
            self.query_one("#modal_alias", Input).value = str(event.value)

    def action_cancel_modal(self) -> None:
        self.dismiss(None)

    @on(Button.Pressed, "#acc_actions Button")
    def _submit(self, event: Button.Pressed) -> None:
        if event.button.id != "acc_save":
            self.dismiss(None)
            return
        t = TRANSLATIONS[self.lang]
        alias = self.query_one("#modal_alias", Input).value.strip() or DEFAULT_ALIAS
        if not re.fullmatch(ALIAS_RULE, alias):
            self.query_one("#acc_err", Static).update(t["acc_err_alias"])
            return
        sku = self.query_one("#modal_sku", Input).value.strip()
        if sku:
            try:
                mu.validate_base_sku(sku)
            except mu.StateError as exc:
                self.query_one("#acc_err", Static).update(str(exc))
                return
        port = self.query_one("#modal_port", Input).value.strip() or DEFAULT_MUMU_PORT
        dev_val = self.query_one("#modal_device", Select).value
        chosen_serial = str(dev_val) if dev_val and dev_val != Select.BLANK else ""
        self.dismiss({
            "alias": alias,
            "base_sku": sku,
            "mumu_port": port,
            "serial": chosen_serial,
        })


class SelectBaseSkuModal(ModalScreen[str]):
    """Modal pemilihan paket penyimpanan dasar pada Tahap 1."""

    CSS = """
    SelectBaseSkuModal { align: center middle; background: #050a14 82%; }
    #sku_card {
        width: 76; max-width: 94%; height: auto; max-height: 88%;
        padding: 1 3; background: #0f1b30; border: round #38bdf8;
    }
    #sku_title { text-style: bold; color: #7dd3fc; margin-bottom: 1; }
    #sku_sub { color: #cbd5e1; margin-bottom: 1; }
    #sku_list {
        height: auto; max-height: 11; margin-bottom: 1;
        background: #080e1a; border: round #2c3e5e;
    }
    #sku_custom { background: #080e1a; border: round #2c3e5e; color: #f8fafc; margin-bottom: 1; }
    #sku_err { color: #fb7185; height: auto; margin-bottom: 1; }
    #sku_actions { height: 3; min-height: 3; align-horizontal: right; }
    #sku_actions Button {
        height: 3; min-height: 3; margin-left: 1;
        content-align: center middle; text-align: center;
    }
    #btn_sku_cancel { background: #162238; color: #cbd5e1; border: round #334a6e; }
    #btn_sku_ok { background: #059669; color: #ffffff; border: round #34d399; text-style: bold; }
    """

    def __init__(self, offers, lang: str = "id") -> None:
        super().__init__()
        self.offers = offers
        self.lang = lang
        self.available = mu.list_regular_base_offers(offers)

    def compose(self) -> ComposeResult:
        t = TRANSLATIONS[self.lang]
        with Vertical(id="sku_card"):
            yield Static(t["sku_title"], id="sku_title")
            if self.available:
                yield Static(t["sku_sub"], id="sku_sub")
                options = []
                for idx, row in enumerate(self.available, 1):
                    phase = row["phases"][0]
                    price = f"{phase.get('formatted') or phase.get('micros')}/{phase.get('period')}"
                    title = row.get("title") or ""
                    label = f"{idx}. {row['product']:<12} │ {price}" + (f" │ {title}" if title else "")
                    options.append(Option(label, id=row["product"]))
                yield OptionList(*options, id="sku_list")
            else:
                yield Static(
                    t["sku_empty"].format(cands=" / ".join(mu.BASE_SKU_CANDIDATES)),
                    id="sku_sub",
                )
            yield Input(placeholder=t["sku_ph"], id="sku_custom")
            yield Static("", id="sku_err")
            with Horizontal(id="sku_actions"):
                yield Button(t["sku_cancel"], id="btn_sku_cancel")
                yield Button(t["sku_ok"], id="btn_sku_ok")

    def on_mount(self) -> None:
        if self.available:
            ol = self.query_one("#sku_list", OptionList)
            ol.highlighted = 0
            ol.focus()
        else:
            self.query_one("#sku_custom", Input).focus()

    def _validate_and_dismiss(self, sku: str) -> None:
        t = TRANSLATIONS[self.lang]
        sku = sku.strip()
        if not sku:
            self.query_one("#sku_err", Static).update(t["sku_err_empty"])
            return
        if sku in (mu.GMAIL_SKU, mu.ULTRA_SKU):
            self.query_one("#sku_err", Static).update(
                t["sku_err_reserved"].format(gmail=mu.GMAIL_SKU, ultra=mu.ULTRA_SKU)
            )
            return
        if not re.fullmatch(mu.SKU_PATTERN, sku):
            self.query_one("#sku_err", Static).update(t["sku_err_invalid"])
            return
        self.dismiss(sku)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option.id:
            self._validate_and_dismiss(str(event.option.id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_sku_cancel":
            self.dismiss("")
            return
        custom = self.query_one("#sku_custom", Input).value.strip()
        if custom:
            self._validate_and_dismiss(custom)
            return
        if self.available:
            ol = self.query_one("#sku_list", OptionList)
            idx = ol.highlighted if ol.highlighted is not None else 0
            if 0 <= idx < len(self.available):
                self._validate_and_dismiss(self.available[idx]["product"])
                return
        self._validate_and_dismiss("")


class ConfirmCheckoutModal(ModalScreen[bool]):
    """Modal konfirmasi manual setelah layar checkout Google Play terbuka."""

    CSS = """
    ConfirmCheckoutModal { align: center middle; background: #050a14 82%; }
    #confirm_card {
        width: 78; max-width: 94%; height: auto; max-height: 90%;
        padding: 1 3; background: #0f1b30; border: round #f59e0b;
    }
    #confirm_title { text-style: bold; color: #fde68a; margin-bottom: 1; }
    #confirm_scroll {
        height: auto; max-height: 18; margin-bottom: 1;
        padding: 1; background: #080e1a; border: round #23324d;
    }
    #confirm_actions { height: 3; min-height: 3; align-horizontal: right; }
    #confirm_actions Button {
        height: 3; min-height: 3; margin-left: 1;
        content-align: center middle; text-align: center;
    }
    #btn_confirm_no { background: #162238; color: #cbd5e1; border: round #334a6e; }
    #btn_confirm_yes { background: #059669; color: #ffffff; border: round #34d399; text-style: bold; }
    """

    def __init__(self, message: dict, lang: str = "id") -> None:
        super().__init__()
        self.message = message
        self.lang = lang

    def compose(self) -> ComposeResult:
        t = TRANSLATIONS[self.lang]
        stage = self.message.get("stage", "")
        stage_title = t["stage_labels"].get(stage, stage)
        lines = [f"[bold #38bdf8]{t['confirm_stage']}:[/] {escape(stage_title)}", ""]
        lines.append(f"[bold #e2e8f0]{t['confirm_items']}[/]")
        for row in self.message.get("items") or []:
            raw_tag = t["confirm_keep"] if row.get("keep") else t["confirm_add"]
            safe_tag = raw_tag.replace("[", r"\[")
            tag = (
                f"[bold #34d399]{safe_tag}[/]"
                if row.get("keep")
                else f"[bold #38bdf8]{safe_tag}[/]"
            )
            lines.append(f"  {tag} {escape(str(row.get('product', '')))}")
        lines.append("")
        lines.append(f"[bold #fbbf24]{t['confirm_check']}[/]")
        lines.append(f"[#e2e8f0]{escape(describe_confirm_checklist_i18n(self.message, self.lang))}[/]")
        lines.append("")
        lines.append(f"[bold #fb7185]{escape(t['confirm_warn'])}[/]")

        with Vertical(id="confirm_card"):
            yield Static(t["confirm_title"], id="confirm_title")
            with VerticalScroll(id="confirm_scroll"):
                yield Static("\n".join(lines))
            with Horizontal(id="confirm_actions"):
                yield Button(t["confirm_no"], id="btn_confirm_no")
                yield Button(t["confirm_yes"], id="btn_confirm_yes")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "btn_confirm_yes")


class MuMuLanguageModal(ModalScreen[dict | None]):
    """Modal pengaturan bahasa MuMu Player (macOS Host App & sistem Android di dalam MuMu)."""

    BINDINGS = [Binding("escape", "cancel_modal", "Close")]

    CSS = """
    MuMuLanguageModal {
        align: center middle;
        background: #050a14 82%;
    }
    #mlang_card {
        width: 74;
        max-width: 94%;
        height: auto;
        max-height: 90%;
        padding: 1 3;
        background: #0f1b30;
        border: round #8b5cf6;
    }
    #mlang_title { text-style: bold; color: #ddd6fe; margin-bottom: 1; }
    #mlang_desc { color: #94a3b8; margin-bottom: 1; }
    #mlang_current {
        color: #7dd3fc;
        background: #080e1a;
        border: round #23324d;
        padding: 0 2;
        margin-bottom: 1;
    }
    .mlang_lbl { color: #cbd5e1; height: 1; margin-top: 1; }
    #mlang_actions { height: 3; min-height: 3; align-horizontal: right; margin-top: 1; }
    #mlang_actions Button {
        height: 3; min-height: 3; margin-left: 1;
        content-align: center middle; text-align: center;
    }
    #mlang_cancel { background: #162238; color: #cbd5e1; border: round #334a6e; }
    #mlang_cancel:hover { background: #1f304d; color: #ffffff; }
    #mlang_apply { background: #6d28d9; color: #ffffff; border: round #a78bfa; text-style: bold; }
    #mlang_apply:hover { background: #7c3aed; }
    """

    def __init__(
        self,
        *,
        host_lang: str = "",
        android_locale: str = "",
        connected: bool = False,
        lang: str = "id",
    ) -> None:
        super().__init__()
        self.host_lang = host_lang or "default (zh-Hans)"
        self.android_locale = android_locale
        self.connected = connected
        self.lang = lang

    def compose(self) -> ComposeResult:
        t = TRANSLATIONS[self.lang]
        android_cur = self.android_locale or (t["mlang_disconnected"] if not self.connected else "unknown")
        default_android = "id-ID" if self.lang == "id" else "en-US"
        default_host = "en" if sys.platform == "darwin" else "skip"

        with Vertical(id="mlang_card"):
            yield Static(t["mlang_title"], id="mlang_title")
            yield Static(t["mlang_desc"], id="mlang_desc")
            yield Static(
                t["mlang_current"].format(host=self.host_lang, android=android_cur),
                id="mlang_current",
            )
            yield Label(t["mlang_lbl_android"], classes="mlang_lbl")
            yield Select(
                t["mlang_android_opts"],
                value=default_android,
                allow_blank=False,
                id="mlang_android",
            )
            yield Label(t["mlang_lbl_host"], classes="mlang_lbl")
            yield Select(
                t["mlang_host_opts"],
                value=default_host,
                allow_blank=False,
                id="mlang_host",
            )
            with Horizontal(id="mlang_actions"):
                yield Button(t["mlang_btn_cancel"], id="mlang_cancel")
                yield Button(t["mlang_btn_apply"], id="mlang_apply")

    def action_cancel_modal(self) -> None:
        self.dismiss(None)

    @on(Button.Pressed, "#mlang_actions Button")
    def _submit(self, event: Button.Pressed) -> None:
        if event.button.id != "mlang_apply":
            self.dismiss(None)
            return
        android_val = str(self.query_one("#mlang_android", Select).value or "skip")
        host_val = str(self.query_one("#mlang_host", Select).value or "skip")
        self.dismiss({"android": android_val, "host": host_val})


class GuideModal(ModalScreen[None]):
    """Modal penampil panduan GToolKit (Bahasa Indonesia / English)."""

    BINDINGS = [Binding("escape", "close_guide", "Close")]

    CSS = """
    GuideModal { align: center middle; background: #050a14 82%; }
    #guide_card {
        width: 88%; height: 86%;
        padding: 1 3; background: #0f1b30; border: round #38bdf8;
    }
    #guide_title { text-style: bold; color: #7dd3fc; margin-bottom: 1; }
    #guide_scroll {
        height: 1fr; margin-bottom: 1;
        padding: 1 2; background: #080e1a; border: round #23324d;
    }
    #guide_actions { height: 3; align-horizontal: right; }
    #btn_guide_close {
        height: 3; min-height: 3; background: #162238; color: #e2e8f0; border: round #3b5278;
    }
    #btn_guide_close:hover { background: #1f304d; color: #ffffff; border: round #60a5fa; }
    """

    def __init__(self, lang: str = "id") -> None:
        super().__init__()
        self.lang = lang

    @staticmethod
    def _sanitize_markdown(raw: str, lang: str) -> str:
        # Bersihkan baris gambar & switcher bahasa GitHub agar rapi di terminal TUI
        content = re.sub(r"(?m)^\s*!\[[^\]]*\]\([^)]+\)\s*$\n?", "", raw)
        content = re.sub(r"(?m)^🌐 \*\*(?:Bahasa / Language|Language / Bahasa):\*\*.*$\n?", "", content)
        alert_map = (
            {
                "[!CAUTION]": "**CAUTION:**",
                "[!WARNING]": "**WARNING:**",
                "[!IMPORTANT]": "**IMPORTANT:**",
                "[!TIP]": "**TIP:**",
                "[!NOTE]": "**NOTE:**",
            }
            if lang == "en"
            else {
                "[!CAUTION]": "**PERHATIAN:**",
                "[!WARNING]": "**PERINGATAN:**",
                "[!IMPORTANT]": "**PENTING:**",
                "[!TIP]": "**TIPS:**",
                "[!NOTE]": "**CATATAN:**",
            }
        )
        for marker, label in alert_map.items():
            content = content.replace(f"> {marker}", f"> {label}")
        return content

    def compose(self) -> ComposeResult:
        t = TRANSLATIONS[self.lang]
        if self.lang == "en":
            if GUIDE_EN_PATH.is_file():
                content = self._sanitize_markdown(GUIDE_EN_PATH.read_text(encoding="utf-8"), "en")
            else:
                content = ENGLISH_GUIDE_MD
        elif GUIDE_PATH.is_file():
            content = self._sanitize_markdown(GUIDE_PATH.read_text(encoding="utf-8"), "id")
        else:
            content = "# Panduan tidak ditemukan\n\nFile `README.md` tidak ada."

        with Vertical(id="guide_card"):
            yield Static(t["guide_title"], id="guide_title")
            with VerticalScroll(id="guide_scroll"):
                yield Markdown(content)
            with Horizontal(id="guide_actions"):
                yield Button(t["guide_close"], id="btn_guide_close")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_guide_close":
            self.dismiss(None)

    def action_close_guide(self) -> None:
        self.dismiss(None)


# --------------------------------------------------------------------------- Main GToolKit App (XToolKit Style)

class GToolKitApp(App[None]):
    """Dasbor utama GToolKit bergaya XToolKit modern dengan bahasa ID/EN & MuMu ADB."""

    TITLE = "GToolkit"
    SUB_TITLE = "Ultra Subscription Swapper (1 Month)"

    BINDINGS = [
        Binding("g", "open_guide", "Panduan", show=False),
        Binding("l", "toggle_language", "ID/EN", show=False),
        Binding("m", "open_mumu_lang_modal", "Bahasa MuMu", show=False),
        Binding("d", "toggle_debug", "Log Teknis", show=False),
        Binding("a", "connect_mumu", "Sambung ADB", show=False),
        Binding("k", "open_account_modal", "Akun", show=False),
        Binding("r", "run_quickstart", "Jalankan", show=False),
        Binding("q", "quit_safely", "Keluar", show=False),
    ]

    CSS = """
    Screen {
        background: #080e1a;
        color: #e2e8f0;
    }
    Header {
        background: #0c1425;
        color: #38bdf8;
        text-style: bold;
    }
    #screen {
        height: 1fr;
        min-height: 0;
        padding: 0 1;
    }

    /* ─── Top Banner Modern (XToolKit Style) ─── */
    #topbar {
        height: 1;
        background: #0f1b33;
        padding: 0 2;
        align-vertical: middle;
        margin-bottom: 1;
    }
    #app_title {
        width: auto;
        color: #f8fafc;
        text-style: bold;
    }
    #app_badge {
        width: auto;
        color: #38bdf8;
        margin-left: 2;
    }
    #topbar_spacer {
        width: 1fr;
    }
    #top_pill {
        width: auto;
        color: #34d399;
        text-style: bold;
    }
    #top_pill.busy { color: #38bdf8; }
    #top_pill.warn { color: #fbbf24; }
    #top_pill.error { color: #fb7185; }

    /* ─── Telemetry Cards (Perangkat & Akun) ─── */
    #details {
        height: 3;
        margin-bottom: 1;
    }
    #device, #account {
        width: 1fr;
        height: 3;
        background: #0f172a;
        border: round #23324d;
        color: #e2e8f0;
        padding: 0 2;
        content-align: left middle;
    }
    #device.online { border: round #10b981; color: #a7f3d0; background: #0a1f1c; }
    #device.disconnected { border: round #f43f5e; color: #fecdd3; background: #240f17; }
    #account { margin-left: 1; }
    #account.verified { border: round #38bdf8; color: #bae6fd; background: #0b1c2e; }
    #fix_adb_quick {
        width: 14;
        min-width: 11;
        height: 3;
        margin-left: 1;
        background: #0e2a47;
        color: #7dd3fc;
        border: round #0284c7;
        text-style: bold;
    }
    #fix_adb_quick:hover { background: #143b61; color: #ffffff; border: round #38bdf8; }
    #choose_account {
        width: 15;
        min-width: 12;
        height: 3;
        margin-left: 1;
        background: #162238;
        color: #e2e8f0;
        border: round #3b5278;
        text-style: bold;
    }
    #choose_account:hover { background: #1f304d; color: #ffffff; border: round #60a5fa; }

    /* ─── Main Two-Column Body ─── */
    #content {
        height: 1fr;
        min-height: 0;
    }

    /* ─── Sidebar Kiri ─── */
    #controls {
        width: 30;
        min-width: 24;
        min-height: 0;
        border: round #1e304d;
        background: #0c1425;
        padding: 1 1 0 1;
        overflow-y: auto;
        scrollbar-size: 1 1;
    }
    .section {
        color: #38bdf8;
        text-style: bold;
        padding: 0 1;
        margin: 0;
    }
    .sidebar-divider {
        color: #1e304d;
        height: 1;
        margin: 0 1;
    }
    #workflow {
        height: auto;
        margin: 1 0 1 0;
    }
    .workflow-step {
        color: #94a3b8;
        height: 1;
        padding: 0 1;
    }
    .workflow-step.step-running {
        color: #38bdf8;
        text-style: bold;
        background: #122642;
    }
    .workflow-step.step-done {
        color: #34d399;
        text-style: bold;
    }
    .workflow-step.step-pending {
        color: #fbbf24;
        text-style: bold;
    }

    #recover_adb, #mumu_lang_btn, #envcheck_btn, #debug, #cleanup_btn, #reload, #exit {
        width: 100%;
        height: 3;
        min-height: 3;
        margin: 0;
        padding: 0 1;
        content-align: center middle;
        text-align: center;
    }
    #recover_adb {
        margin-top: 1;
        background: #0c2e4d;
        color: #7dd3fc;
        border: round #0ea5e9;
        text-style: bold;
    }
    #recover_adb:hover { background: #0f3f69; color: #ffffff; border: round #38bdf8; }
    #mumu_lang_btn {
        background: #1e1b4b;
        color: #ddd6fe;
        border: round #7c3aed;
        text-style: bold;
    }
    #mumu_lang_btn:hover { background: #2e1065; color: #ffffff; border: round #a78bfa; }
    #envcheck_btn {
        background: #102a38;
        color: #5eead4;
        border: round #0d9488;
        text-style: bold;
    }
    #envcheck_btn:hover { background: #14394c; color: #ccfbf1; border: round #2dd4bf; }
    #debug {
        background: #162238;
        color: #cbd5e1;
        border: round #334a6e;
    }
    #debug:hover { background: #1f304d; color: #f8fafc; border: round #60a5fa; }
    #cleanup_btn {
        background: #162033;
        color: #cbd5e1;
        border: round #2c3e5e;
    }
    #cleanup_btn:hover { background: #1f2d47; color: #f8fafc; border: round #64748b; }
    #reload {
        background: #162033;
        color: #cbd5e1;
        border: round #2c3e5e;
    }
    #reload:hover { background: #1f2d47; color: #f8fafc; border: round #64748b; }
    #exit {
        background: #2b121e;
        color: #fda4af;
        border: round #9f1239;
        text-style: bold;
    }
    #exit:hover { background: #45162b; color: #ffe4e6; border: round #f43f5e; }

    /* ─── Area Kerja Kanan ─── */
    #results {
        width: 1fr;
        min-width: 30;
        min-height: 0;
        margin-left: 1;
        overflow-y: auto;
        scrollbar-size: 1 1;
    }

    /* ─── Card 1: Kontrol Utama ─── */
    #welcome_panel {
        height: auto;
        max-height: 55%;
        min-height: 6;
        overflow-y: auto;
        scrollbar-size: 1 1;
        border: round #0ea5e9;
        background: #0f1b30;
        padding: 0 2;
        margin-bottom: 1;
    }
    #welcome {
        width: 1fr;
        color: #38bdf8;
        text-style: bold;
        height: 1;
    }
    #primary_actions {
        height: 3;
        margin-bottom: 0;
    }
    #quickstart {
        width: 1fr;
        height: 3;
        margin: 0;
        background: #059669;
        color: #ffffff;
        border: round #34d399;
        text-style: bold;
    }
    #quickstart:hover {
        background: #10b981;
        color: #ffffff;
        border: round #6ee7b7;
    }
    #secondary_actions {
        height: 3;
        margin-top: 0;
    }
    #inspect_btn {
        width: 1fr;
        height: 3;
        min-height: 3;
        padding: 0 2;
        margin: 0 1 0 0;
        background: #09352b;
        color: #6ee7b7;
        border: round #10b981;
        text-style: bold;
    }
    #inspect_btn:hover { background: #0d4a3c; color: #a7f3d0; }
    #advanced_toggle {
        width: 1fr;
        height: 3;
        min-height: 3;
        padding: 0 2;
        margin: 0;
        background: #162238;
        color: #cbd5e1;
        border: round #334a6e;
    }
    #advanced_toggle:hover { background: #1f304d; color: #f8fafc; border: round #60a5fa; }

    #workflow_actions {
        display: none;
        height: auto;
        margin-top: 1;
        border-top: solid #1e3a5f;
        padding-top: 1;
    }
    #step_label {
        color: #7dd3fc;
        text-style: bold;
        height: 1;
        margin-bottom: 1;
    }
    #step_select { width: 100%; margin-bottom: 1; }
    #run_step {
        width: 100%;
        height: 3;
        background: #0284c7;
        color: #ffffff;
        border: round #38bdf8;
        text-style: bold;
    }
    #run_step:hover { background: #0ea5e9; }

    /* ─── Card 2: Status Langsung ─── */
    #status_panel {
        height: auto;
        min-height: 6;
        max-height: 10;
        border: round #1e3a5f;
        background: #0c1527;
        padding: 0 2;
        margin-bottom: 1;
        overflow-y: auto;
        scrollbar-size: 1 1;
    }
    #status_header { height: 1; }
    #status_title { width: 1fr; color: #38bdf8; text-style: bold; }
    #elapsed { width: auto; color: #38bdf8; text-style: bold; }
    #activity { color: #67e8f9; text-style: bold; height: auto; }
    #state { color: #f8fafc; text-style: bold; margin: 0; }
    #message { color: #cbd5e1; height: auto; }
    #history { color: #64748b; height: auto; margin-top: 1; }

    /* ─── Card 3: Log Teknis Realtime ─── */
    #console_panel {
        height: 1fr;
        min-height: 6;
        border: round #2563eb;
        background: #060b16;
        padding: 0 1;
    }
    #console_panel.active { border: round #38bdf8; }
    #console_header {
        height: 1;
        padding: 0 1;
        background: #0e1d36;
    }
    #console_title { width: 1fr; color: #38bdf8; text-style: bold; }
    #log_meta { width: auto; color: #94a3b8; margin-right: 1; }
    #clear_log {
        width: auto;
        min-width: 11;
        height: 1;
        border: none;
        padding: 0 1;
        background: #1e293b;
        color: #cbd5e1;
    }
    #clear_log:hover { background: #334155; color: #ffffff; }
    #debug_log {
        height: 1fr;
        min-height: 4;
        background: #060b16;
        border: none;
        padding: 0 1;
        overflow-x: hidden;
        scrollbar-size: 1 1;
    }

    /* ─── Footer (Panduan & Bahasa ID/EN ditaruh di sini!) ─── */
    #app_footer {
        height: 1;
        background: #0c1425;
        padding: 0 1;
        align: left middle;
    }
    .foot-btn {
        width: auto;
        min-width: 6;
        height: 1;
        border: none;
        background: transparent;
        color: #cbd5e1;
        padding: 0 1;
        margin-right: 1;
    }
    .foot-btn:hover { background: #172542; color: #ffffff; }
    #foot_spacer { width: 1fr; }
    #foot_lang { color: #c084fc; }
    #foot_mumu_lang { color: #a78bfa; }
    #foot_guide { color: #38bdf8; }
    #foot_quit { color: #fda4af; margin-right: 0; }

    /* ─── Responsive Breakpoint untuk layar pendek ─── */
    Screen.compact #topbar { margin-bottom: 0; }
    Screen.compact #details { height: 1; margin-bottom: 0; }
    Screen.compact #device, Screen.compact #account,
    Screen.compact #fix_adb_quick, Screen.compact #choose_account {
        height: 1; min-height: 1; border: none; padding: 0 1;
    }
    Screen.compact #recover_adb, Screen.compact #mumu_lang_btn, Screen.compact #envcheck_btn, Screen.compact #debug,
    Screen.compact #cleanup_btn, Screen.compact #reload, Screen.compact #exit {
        height: 1; min-height: 1; border: none;
    }
    Screen.compact #welcome_panel { margin-bottom: 0; }
    Screen.compact #status_panel { margin-bottom: 0; }
    Screen.compact #history { display: none; }
    """

    def __init__(
        self,
        *,
        initial_alias: str = DEFAULT_ALIAS,
        initial_base_sku: str = "",
        initial_serial: str = "",
        initial_lang: str = "id",
        auto_connect: bool = True,
    ) -> None:
        super().__init__()
        self.alias = initial_alias or DEFAULT_ALIAS
        self.base_sku = initial_base_sku or ""
        self.mumu_port = DEFAULT_MUMU_PORT
        self.selected_serial = initial_serial or ""
        self.lang = initial_lang if initial_lang in TRANSLATIONS else "id"
        self.auto_connect = auto_connect

        self._busy = False
        self._busy_started: float | None = None
        self._spinner_idx = 0
        self._active_stage_key = ""
        self._debug_visible = True
        self._manual_open = False
        self._log_count = 0
        self._log_entries: list[tuple[str, str, str, dict | None]] = []
        self._selected_manual_step = "initial"

        self._adb_status = {
            "adb_path": "",
            "connected": False,
            "serial": self.selected_serial,
            "model": "",
            "android_version": "",
            "abi": "",
            "locale": "",
            "host_lang": device.get_mumu_host_language(),
            "root": False,
            "has_play": False,
            "has_g1": False,
            "mumu_instances": [],
            "devices": [],
            "message": "",
        }

    def _t(self, key: str):
        return TRANSLATIONS[self.lang][key]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="screen"):
            with Horizontal(id="topbar"):
                yield Static("✦ GToolkit – Ultra Subscription Swapper (1 Month)", id="app_title")
                yield Static("", id="app_badge")
                yield Static("", id="topbar_spacer")
                yield Static("", id="top_pill")

            with Horizontal(id="details"):
                yield Static("", id="device")
                yield Button("", id="fix_adb_quick")
                yield Static("", id="account")
                yield Button("", id="choose_account")

            with Horizontal(id="content"):
                with Vertical(id="controls"):
                    yield Static("", id="sec_stages", classes="section")
                    with Vertical(id="workflow"):
                        yield Static("", id="wf_envcheck", classes="workflow-step")
                        yield Static("", id="wf_inspect", classes="workflow-step")
                        yield Static("", id="wf_initial", classes="workflow-step")
                        yield Static("", id="wf_add_ultra", classes="workflow-step")
                        yield Static("", id="wf_strip_base", classes="workflow-step")
                    yield Static("────────────────────────", classes="sidebar-divider")
                    yield Static("", id="sec_tools", classes="section")
                    yield Button("", id="recover_adb")
                    yield Button("", id="mumu_lang_btn")
                    yield Button("", id="envcheck_btn")
                    yield Button("", id="debug")
                    yield Button("", id="cleanup_btn")
                    yield Button("", id="reload")
                    yield Button("", id="exit")

                with Vertical(id="results"):
                    with Vertical(id="welcome_panel"):
                        yield Static("", id="welcome")
                        with Horizontal(id="primary_actions"):
                            yield Button("", id="quickstart")
                        with Horizontal(id="secondary_actions"):
                            yield Button("", id="inspect_btn")
                            yield Button("", id="advanced_toggle")
                        with Vertical(id="workflow_actions"):
                            yield Label("", id="step_label")
                            yield Select(
                                TRANSLATIONS[self.lang]["step_options"],
                                value=self._selected_manual_step,
                                allow_blank=False,
                                id="step_select",
                            )
                            yield Button("", id="run_step")

                    with Vertical(id="status_panel"):
                        with Horizontal(id="status_header"):
                            yield Static("", id="status_title")
                            yield Static("⏱ --:--", id="elapsed")
                        yield Static("", id="activity")
                        yield Static("", id="state")
                        yield Static("", id="message")
                        yield Static("", id="history")

                    with Vertical(id="console_panel"):
                        with Horizontal(id="console_header"):
                            yield Static("", id="console_title")
                            yield Static("", id="log_meta")
                            yield Button("", id="clear_log", compact=True)
                        yield TechnicalLog(id="debug_log", highlight=False, markup=True, wrap=True)

        with Horizontal(id="app_footer"):
            yield Button("", id="foot_guide", compact=True, classes="foot-btn")
            yield Button("", id="foot_lang", compact=True, classes="foot-btn")
            yield Button("", id="foot_mumu_lang", compact=True, classes="foot-btn")
            yield Button("", id="foot_log", compact=True, classes="foot-btn")
            yield Button("", id="foot_adb", compact=True, classes="foot-btn")
            yield Button("", id="foot_account", compact=True, classes="foot-btn")
            yield Button("", id="foot_run", compact=True, classes="foot-btn")
            yield Static("", id="foot_spacer")
            yield Button("", id="foot_quit", compact=True, classes="foot-btn")

    def on_mount(self) -> None:
        self.query_one("#workflow_actions", Vertical).display = False
        self._apply_responsive_classes()
        self._apply_language_ui()
        self._append_i18n_log("log_ready", level="OK")
        self.set_interval(0.25, self._tick_timer)
        if self.auto_connect:
            self._start_mumu_probe(auto_connect=True, custom_port=self.mumu_port)

    def on_resize(self, event) -> None:
        self._apply_responsive_classes()

    def _apply_responsive_classes(self) -> None:
        if self.size.height < 30:
            self.screen.add_class("compact")
        else:
            self.screen.remove_class("compact")

    # ----------------------------------------------------------------------- Timer & Rendering

    def _tick_timer(self) -> None:
        if not self._busy or self._busy_started is None:
            return
        self._spinner_idx = (self._spinner_idx + 1) % len(SPINNER_FRAMES)
        elapsed = int(time.monotonic() - self._busy_started)
        mins, secs = divmod(elapsed, 60)
        frame = SPINNER_FRAMES[self._spinner_idx]
        self.query_one("#elapsed", Static).update(f"{frame} {mins:02d}:{secs:02d}")

    def _apply_language_ui(self) -> None:
        t = TRANSLATIONS[self.lang]
        self.sub_title = t["subtitle"]
        self.query_one("#app_badge", Static).update(f"|   {t['topbar_badge']}")
        self.query_one("#fix_adb_quick", Button).label = t["btn_adb_quick"]
        self.query_one("#choose_account", Button).label = t["btn_account_quick"]
        self.query_one("#sec_stages", Static).update(t["sec_stages"])
        self.query_one("#sec_tools", Static).update(t["sec_tools"])

        self.query_one("#recover_adb", Button).label = t["btn_connect_mumu"]
        self.query_one("#mumu_lang_btn", Button).label = t["btn_mumu_lang"]
        self.query_one("#envcheck_btn", Button).label = t["btn_envcheck"]
        self.query_one("#debug", Button).label = t["btn_hide_log"] if self._debug_visible else t["btn_show_log"]
        self.query_one("#cleanup_btn", Button).label = t["btn_cleanup"]
        self.query_one("#reload", Button).label = t["btn_reload"]
        self.query_one("#exit", Button).label = t["btn_exit"]

        self.query_one("#welcome", Static).update(t["ctrl_header"])
        self.query_one("#quickstart", Button).label = t["btn_quickstart"]
        self.query_one("#inspect_btn", Button).label = t["btn_inspect"]
        self.query_one("#advanced_toggle", Button).label = (
            t["btn_manual_close"] if self._manual_open else t["btn_manual_open"]
        )
        self.query_one("#step_label", Label).update(t["lbl_pick_step"])
        self.query_one("#run_step", Button).label = t["btn_run_step"]

        step_select = self.query_one("#step_select", Select)
        with step_select.prevent(Select.Changed):
            step_select.set_options(t["step_options"])
            step_select.value = self._selected_manual_step

        self.query_one("#status_title", Static).update(t["status_title"])
        self.query_one("#console_title", Static).update(t["console_title"])
        self.query_one("#clear_log", Button).label = t["btn_clear"]

        # Footer (Panduan, TUI ID/EN, & Bahasa MuMu lives right here!)
        self.query_one("#foot_guide", Button).label = f"[bold #fbbf24]g[/] 📖 {t['footer_guide']}"
        self.query_one("#foot_lang", Button).label = f"[bold #fbbf24]l[/] 🌐 {t['footer_lang']}"
        self.query_one("#foot_mumu_lang", Button).label = f"[bold #fbbf24]m[/] 🈯 {t['footer_mumu_lang']}"
        self.query_one("#foot_log", Button).label = f"[bold #fbbf24]d[/] {t['footer_log']}"
        self.query_one("#foot_adb", Button).label = f"[bold #fbbf24]a[/] {t['footer_adb']}"
        self.query_one("#foot_account", Button).label = f"[bold #fbbf24]k[/] {t['footer_account']}"
        self.query_one("#foot_run", Button).label = f"[bold #fbbf24]r[/] {t['footer_run']}"
        self.query_one("#foot_quit", Button).label = f"[bold #fbbf24]q[/] {t['footer_quit']}"

        self._render_all_status()

    def _render_all_status(self) -> None:
        t = TRANSLATIONS[self.lang]
        st = self._adb_status

        # Top pill
        pill = self.query_one("#top_pill", Static)
        pill.remove_class("busy", "warn", "error")
        if self._busy:
            pill.add_class("busy")
            pill.update(t["pill_busy"])
        elif st.get("connected"):
            pill.update(t["pill_connected"])
        else:
            pill.add_class("error")
            pill.update(t["pill_disconnected"])

        # Device telemetry card
        dev_box = self.query_one("#device", Static)
        dev_box.remove_class("online", "disconnected")
        if st.get("connected"):
            dev_box.add_class("online")
            ver = st.get("android_version") or "?"
            dev_box.update(
                f"● {t['device_prefix']}  ·  {escape(st.get('serial', ''))}  ·  Android {escape(ver)}"
            )
        else:
            dev_box.add_class("disconnected")
            raw_msg = st.get("message") or t["device_disconnected"]
            shown_msg = translate_runtime_log_en(raw_msg) if self.lang == "en" else raw_msg
            dev_box.update(f"○ {t['device_prefix']}  ·  {escape(shown_msg)}")

        # Account telemetry card & workflow checklist
        state_path = REPORT_DIR / f"{self.alias}.json"
        last_stage = ""
        products: list[str] = []
        recorded_base = ""
        has_state = False
        if state_path.is_file():
            try:
                loaded = mu.StateStore(state_path).load()
                last_stage = loaded.get("last_stage") or ""
                products = list(loaded.get("products") or [])
                recorded_base = mu.resolve_base_sku_from_state(loaded) or ""
                has_state = bool(last_stage or products)
            except Exception:
                pass

        acc_box = self.query_one("#account", Static)
        sku_display = self.base_sku or recorded_base or t["account_interactive"]
        if has_state:
            acc_box.add_class("verified")
        else:
            acc_box.remove_class("verified")
        acc_box.update(f"● {t['account_prefix']}  ·  {escape(self.alias)}  ·  {escape(sku_display)}")

        # Workflow checklist in left sidebar
        s1_done = last_stage in (mu.STAGE_INITIAL, mu.STAGE_ADD_ULTRA, mu.STAGE_STRIP_BASE)
        s2_done = last_stage in (mu.STAGE_ADD_ULTRA, mu.STAGE_STRIP_BASE)
        s3_done = last_stage == mu.STAGE_STRIP_BASE and set(products) == {mu.ULTRA_SKU}
        s3_pending = last_stage == mu.STAGE_STRIP_BASE and not s3_done

        wf_items = [
            ("wf_envcheck", "envcheck", t["wf_0"], st.get("connected") and st.get("root") and st.get("has_g1"), False),
            ("wf_inspect", "inspect", t["wf_1"], s1_done, False),
            ("wf_initial", mu.STAGE_INITIAL, t["wf_2"], s1_done, False),
            ("wf_add_ultra", mu.STAGE_ADD_ULTRA, t["wf_3"], s2_done, False),
            ("wf_strip_base", mu.STAGE_STRIP_BASE, t["wf_4"], s3_done, s3_pending),
        ]
        for wid, key, label, is_done, is_pending in wf_items:
            w = self.query_one(f"#{wid}", Static)
            w.remove_class("step-running", "step-done", "step-pending")
            if self._busy and self._active_stage_key == key:
                w.add_class("step-running")
                w.update(f"▶  {label}")
            elif is_done:
                w.add_class("step-done")
                w.update(f"✓  {label}")
            elif is_pending:
                w.add_class("step-pending")
                w.update(f"◐  {label}")
            else:
                w.update(f"○  {label}")

        # Live status card
        if not self._busy:
            self.query_one("#elapsed", Static).update("⏱ --:--")
            self.query_one("#activity", Static).update(t["status_idle_activity"])
            self.query_one("#state", Static).update(t["status_idle_state"])
            if st.get("connected"):
                root_b = "[#34d399]ROOT ✓[/]" if st.get("root") else "[#fb7185]ROOT ✗[/]"
                play_b = "[#34d399]Play Store ✓[/]" if st.get("has_play") else "[#fb7185]Play Store ✗[/]"
                g1_b = "[#34d399]Google One ✓[/]" if st.get("has_g1") else "[#fb7185]Google One ✗[/]"
                loc = st.get("locale") or ""
                loc_part = f"  ·  Locale: [#c4b5fd]{escape(loc)}[/]" if loc else ""
                self.query_one("#message", Static).update(
                    f"{root_b}  ·  {play_b}  ·  {g1_b}{loc_part}  ·  SKU: {escape(sku_display)}"
                )
            else:
                self.query_one("#message", Static).update(t["status_idle_msg"])

        if has_state:
            hist_text = t["status_history_ok"].format(
                alias=self.alias,
                stage=last_stage or "-",
                base=recorded_base or "-",
                prods=", ".join(products) if products else "-",
            )
        else:
            hist_text = t["status_history_none"].format(alias=self.alias)
        self.query_one("#history", Static).update(hist_text)

        # Log line count
        self.query_one("#log_meta", Static).update(f"{self._log_count} {t['lines_unit']}")

    def _set_busy(self, busy: bool, activity: str = "", stage_key: str = "") -> None:
        self._busy = busy
        self._active_stage_key = stage_key if busy else ""
        self._busy_started = time.monotonic() if busy else None

        console_panel = self.query_one("#console_panel", Vertical)
        if busy:
            console_panel.add_class("active")
            self.query_one("#activity", Static).update(activity or self._t("pill_busy"))
            self.query_one("#state", Static).update(self._t("pill_busy"))
        else:
            console_panel.remove_class("active")

        for btn_id in (
            "#fix_adb_quick", "#choose_account", "#recover_adb", "#mumu_lang_btn", "#envcheck_btn",
            "#cleanup_btn", "#reload", "#quickstart", "#inspect_btn", "#run_step",
        ):
            self.query_one(btn_id, Button).disabled = busy
        self._render_all_status()

    def _resolve_log_entry(self, ts: str, level: str, text_or_key: str, i18n_kwargs: dict | None) -> str:
        if i18n_kwargs is not None:
            template = TRANSLATIONS[self.lang].get(text_or_key, text_or_key)
            if text_or_key == "log_adb_ready":
                t = TRANSLATIONS[self.lang]
                rendered = template.format(
                    serial=i18n_kwargs.get("serial", ""),
                    ver=i18n_kwargs.get("ver", "?"),
                    abi=i18n_kwargs.get("abi", "?"),
                    root=t["yes"] if i18n_kwargs.get("root_bool") else t["no"],
                    play=t["yes"] if i18n_kwargs.get("play_bool") else t["no"],
                    g1=t["yes"] if i18n_kwargs.get("g1_bool") else t["no"],
                )
            elif i18n_kwargs:
                kwargs = dict(i18n_kwargs)
                if "msg" in kwargs and self.lang == "en":
                    kwargs["msg"] = translate_runtime_log_en(str(kwargs["msg"]))
                rendered = template.format(**kwargs)
            else:
                rendered = template
            return format_technical_line(rendered, level=level, lang="id", timestamp=ts)
        return format_technical_line(text_or_key, level=level, lang=self.lang, timestamp=ts)

    def _append_i18n_log(self, key: str, level: str = "INFO", **kwargs) -> None:
        ts = _timestamp()
        formatted = self._resolve_log_entry(ts, level, key, kwargs)
        if not formatted:
            return
        self._log_entries.append((ts, level, key, kwargs))
        if len(self._log_entries) > 500:
            self._log_entries = self._log_entries[-500:]
        self._log_count = len(self._log_entries)
        self.query_one("#debug_log", TechnicalLog).write(formatted)
        self.query_one("#log_meta", Static).update(f"{self._log_count} {self._t('lines_unit')}")

    def _append_log(self, line: str, level: str = "") -> None:
        ts = _timestamp()
        formatted = self._resolve_log_entry(ts, level, line, None)
        if not formatted:
            return
        self._log_entries.append((ts, level, line, None))
        if len(self._log_entries) > 500:
            self._log_entries = self._log_entries[-500:]
        self._log_count = len(self._log_entries)
        self.query_one("#debug_log", TechnicalLog).write(formatted)
        self.query_one("#log_meta", Static).update(f"{self._log_count} {self._t('lines_unit')}")

    def _rerender_logs(self) -> None:
        log_widget = self.query_one("#debug_log", TechnicalLog)
        log_widget.clear()
        for ts, level, text_or_key, i18n_kwargs in self._log_entries:
            formatted = self._resolve_log_entry(ts, level, text_or_key, i18n_kwargs)
            if formatted:
                log_widget.write(formatted)
        self._log_count = len(self._log_entries)
        self.query_one("#log_meta", Static).update(f"{self._log_count} {self._t('lines_unit')}")

    def _apply_adb_status(self, status: dict) -> None:
        self._adb_status = status
        if status.get("serial"):
            self.selected_serial = status["serial"]
            device.PREFERRED_SERIAL = self.selected_serial
        self._render_all_status()

    def _start_mumu_probe(self, auto_connect: bool, custom_port: str = "", preferred_serial: str = "") -> None:
        if self._busy:
            return
        msg = self._t("log_connecting") if auto_connect else self._t("log_scanning")
        self._set_busy(True, activity=msg, stage_key="envcheck")
        self._probe_mumu_worker(
            auto_connect=auto_connect,
            custom_port=custom_port,
            preferred_serial=preferred_serial,
        )

    # ----------------------------------------------------------------------- Event Handlers

    @on(Select.Changed, "#step_select")
    def _step_changed(self, event: Select.Changed) -> None:
        if event.value and event.value != Select.BLANK:
            self._selected_manual_step = str(event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        if bid in ("fix_adb_quick", "recover_adb", "foot_adb"):
            self.action_connect_mumu()
        elif bid in ("mumu_lang_btn", "foot_mumu_lang"):
            self.action_open_mumu_lang_modal()
        elif bid in ("choose_account", "foot_account"):
            self.action_open_account_modal()
        elif bid == "envcheck_btn":
            self._launch_task("envcheck")
        elif bid == "inspect_btn":
            self._launch_task("inspect")
        elif bid in ("quickstart", "foot_run"):
            self.action_run_quickstart()
        elif bid == "advanced_toggle":
            self._toggle_manual_picker()
        elif bid == "run_step":
            self._launch_task(self._selected_manual_step)
        elif bid in ("debug", "foot_log"):
            self.action_toggle_debug()
        elif bid == "cleanup_btn":
            self._launch_task("cleanup")
        elif bid == "reload":
            if not self._busy:
                self._start_mumu_probe(auto_connect=False, preferred_serial=self.selected_serial)
        elif bid == "clear_log":
            self.query_one("#debug_log", TechnicalLog).clear()
            self._log_entries.clear()
            self._log_count = 0
            self.query_one("#log_meta", Static).update(f"0 {self._t('lines_unit')}")
        elif bid == "foot_guide":
            self.action_open_guide()
        elif bid == "foot_lang":
            self.action_toggle_language()
        elif bid in ("exit", "foot_quit"):
            self.action_quit_safely()

    def _toggle_manual_picker(self) -> None:
        self._manual_open = not self._manual_open
        self.query_one("#workflow_actions", Vertical).display = self._manual_open
        t = TRANSLATIONS[self.lang]
        self.query_one("#advanced_toggle", Button).label = (
            t["btn_manual_close"] if self._manual_open else t["btn_manual_open"]
        )

    def action_open_guide(self) -> None:
        self.push_screen(GuideModal(lang=self.lang))

    def action_toggle_language(self) -> None:
        self.lang = "en" if self.lang == "id" else "id"
        self._apply_language_ui()
        self._rerender_logs()
        self._append_i18n_log("log_lang_switched", level="INFO")

    def action_toggle_debug(self) -> None:
        self._debug_visible = not self._debug_visible
        self.query_one("#console_panel", Vertical).display = self._debug_visible
        t = TRANSLATIONS[self.lang]
        self.query_one("#debug", Button).label = t["btn_hide_log"] if self._debug_visible else t["btn_show_log"]

    def action_connect_mumu(self) -> None:
        if self._busy:
            self._append_log(self._t("log_busy_wait"), level="WARN")
            return
        self._start_mumu_probe(auto_connect=True, custom_port=self.mumu_port)

    def action_open_mumu_lang_modal(self) -> None:
        if self._busy:
            self._append_log(self._t("log_busy_wait"), level="WARN")
            return
        modal = MuMuLanguageModal(
            host_lang=self._adb_status.get("host_lang") or device.get_mumu_host_language(),
            android_locale=self._adb_status.get("locale") or "",
            connected=bool(self._adb_status.get("connected")),
            lang=self.lang,
        )

        def _on_apply(result: dict | None) -> None:
            if not result:
                return
            android_loc = result.get("android") or "skip"
            host_lang = result.get("host") or "skip"
            if android_loc == "skip" and host_lang == "skip":
                self._append_log(self._t("mlang_noop"), level="INFO")
                return
            self._set_busy(True, activity=self._t("mlang_activity"), stage_key="envcheck")
            self._apply_mumu_lang_worker(android_loc, host_lang)

        self.push_screen(modal, _on_apply)

    def action_open_account_modal(self) -> None:
        if self._busy:
            self._append_log(self._t("log_busy_wait"), level="WARN")
            return
        modal = AccountConfigModal(
            alias=self.alias,
            base_sku=self.base_sku,
            mumu_port=self.mumu_port,
            selected_serial=self.selected_serial,
            devices=self._adb_status.get("devices") or [],
            mumu_instances=self._adb_status.get("mumu_instances") or [],
            lang=self.lang,
        )

        def _on_saved(result: dict | None) -> None:
            if not result:
                return
            self.alias = result["alias"]
            self.base_sku = result["base_sku"]
            self.mumu_port = result["mumu_port"]
            new_serial = result["serial"]
            serial_changed = bool(new_serial and new_serial != self.selected_serial)
            if new_serial:
                self.selected_serial = new_serial
                device.PREFERRED_SERIAL = new_serial
            self._append_log(
                self._t("log_account_updated").format(
                    alias=self.alias,
                    sku=self.base_sku or self._t("account_interactive"),
                    port=self.mumu_port,
                ),
                level="OK",
            )
            self._render_all_status()
            if serial_changed:
                self._start_mumu_probe(auto_connect=False, preferred_serial=self.selected_serial)

        self.push_screen(modal, _on_saved)

    def action_run_quickstart(self) -> None:
        self._launch_task(mu.STAGE_AUTO)

    def action_quit_safely(self) -> None:
        if self._busy:
            self._append_log(self._t("log_busy_quit"), level="WARN")
            return
        self.exit()

    def _launch_task(self, action: str) -> None:
        if self._busy:
            self._append_log(self._t("log_busy_wait"), level="WARN")
            return

        serial = (self.selected_serial or self._adb_status.get("serial") or "").strip()
        if action in (mu.STAGE_AUTO, mu.STAGE_INITIAL, mu.STAGE_ADD_ULTRA, mu.STAGE_STRIP_BASE):
            label = TRANSLATIONS[self.lang]["stage_labels"][action]
            self._set_busy(True, activity=label, stage_key=action)
            self._run_billing_stage(action, self.alias, self.base_sku, serial)
        elif action == mu.STAGE_INSPECT:
            label = TRANSLATIONS[self.lang]["stage_labels"][mu.STAGE_INSPECT]
            self._set_busy(True, activity=label, stage_key=mu.STAGE_INSPECT)
            self._run_billing_stage(mu.STAGE_INSPECT, "_inspect", self.base_sku, serial)
        elif action == "envcheck":
            cmd = [sys.executable, "-m", "gtoolkit.tools", "envcheck", "--fix", "--prefetch-frida-server"]
            if serial:
                cmd.extend(["--serial", serial])
            title = self._t("wf_0")
            self._set_busy(True, activity=title, stage_key="envcheck")
            self._run_subprocess_task(title, cmd)
        elif action == "selftest":
            title = "Offline Self-Test" if self.lang == "en" else "Uji Mandiri Offline"
            self._set_busy(True, activity=title, stage_key="")
            self._run_subprocess_task(
                title,
                [sys.executable, "-m", "gtoolkit.tools", "selftest"],
            )
        elif action == "cleanup":
            title = "Clean Frida & Cache" if self.lang == "en" else "Pembersihan Frida & Cache"
            self._set_busy(True, activity=title, stage_key="")
            self._run_subprocess_task(
                title,
                [sys.executable, "-m", "gtoolkit.tools", "cleanup"],
            )

    # ----------------------------------------------------------------------- Background Workers

    def _ask_modal_from_worker(self, modal_screen):
        done = threading.Event()
        holder = {"result": None}

        def _on_dismiss(result):
            holder["result"] = result
            done.set()

        self.call_from_thread(self.push_screen, modal_screen, _on_dismiss)
        done.wait()
        return holder["result"]

    @work(thread=True, exclusive=True, group="mumu_probe")
    def _probe_mumu_worker(self, auto_connect: bool, custom_port: str, preferred_serial: str = "") -> None:
        try:
            target_serial = preferred_serial
            connect_msg = ""
            if auto_connect:
                self.call_from_thread(self._append_i18n_log, "log_connecting", "INFO")
                ok_conn, msg, connected_serial = device.connect_mumu_adb(port=custom_port or None, lang=self.lang)
                connect_msg = msg
                if ok_conn:
                    self.call_from_thread(self._append_log, msg, "OK")
                    target_serial = connected_serial
                else:
                    self.call_from_thread(self._append_log, msg, "WARN")
            status = device.inspect_adb_status(
                preferred_serial=target_serial or None,
                auto_connect_mumu=False,
                lang=self.lang,
            )
            if not status.get("connected") and connect_msg:
                status["message"] = connect_msg
            self.call_from_thread(self._apply_adb_status, status)
            if status.get("connected"):
                self.call_from_thread(
                    self._append_i18n_log,
                    "log_adb_ready",
                    "OK",
                    serial=status.get("serial"),
                    ver=status.get("android_version") or "?",
                    abi=status.get("abi") or "?",
                    root_bool=bool(status.get("root")),
                    play_bool=bool(status.get("has_play")),
                    g1_bool=bool(status.get("has_g1")),
                )
        except Exception as exc:  # noqa: BLE001
            self.call_from_thread(self._append_i18n_log, "error", "ERR", msg=str(exc))
        finally:
            self.call_from_thread(self._set_busy, False)

    @work(thread=True, exclusive=True, group="main_task")
    def _apply_mumu_lang_worker(self, android_locale: str, host_lang: str) -> None:
        title = self._t("mlang_title")
        self.call_from_thread(
            self._append_log,
            f"{title} (macOS={host_lang}, Android={android_locale})",
            "STEP",
        )
        writer = LineCallbackWriter(lambda line: self.call_from_thread(self._append_log, line))
        serial = (self.selected_serial or self._adb_status.get("serial") or "").strip() or None
        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                res = device.configure_mumu_language(
                    android_locale=android_locale,
                    host_lang=host_lang,
                    preferred_serial=serial,
                    lang=self.lang,
                )
            writer.flush()
            if res["host_ok"] is not None:
                self.call_from_thread(self._append_log, res["host_msg"], "OK" if res["host_ok"] else "WARN")
            if res["android_ok"] is not None:
                self.call_from_thread(self._append_log, res["android_msg"], "OK" if res["android_ok"] else "WARN")

            status = device.inspect_adb_status(
                preferred_serial=serial,
                auto_connect_mumu=False,
                lang=self.lang,
            )
            self.call_from_thread(self._apply_adb_status, status)
        except Exception as exc:  # noqa: BLE001
            writer.flush()
            self.call_from_thread(self._append_i18n_log, "error", "ERR", msg=str(exc))
        finally:
            self.call_from_thread(self._set_busy, False)

    @work(thread=True, exclusive=True, group="main_task")
    def _run_subprocess_task(self, title: str, command: list[str]) -> None:
        self.call_from_thread(self._append_log, title, "STEP")
        rc = 1
        try:
            proc = subprocess.Popen(
                command,
                cwd=str(BASE),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self.call_from_thread(self._append_log, line.rstrip("\r\n"))
            rc = proc.wait()
        except Exception as exc:  # noqa: BLE001
            self.call_from_thread(self._append_log, self._t("error").format(msg=exc), "ERR")
        finally:
            if rc == 0:
                self.call_from_thread(self._append_log, self._t("task_done").format(title=title), "OK")
            else:
                self.call_from_thread(self._append_log, self._t("task_exit").format(title=title, rc=rc), "WARN")
            self.call_from_thread(self._set_busy, False)

    @work(thread=True, exclusive=True, group="main_task")
    def _run_billing_stage(self, stage: str, alias: str, base_sku: str, serial: str) -> None:
        label = TRANSLATIONS[self.lang]["stage_labels"].get(stage, stage)
        target_info = f" · MuMu: {serial}" if serial else ""
        self.call_from_thread(self._append_log, f"{label} ({alias}{target_info})", "STEP")

        writer = LineCallbackWriter(lambda line: self.call_from_thread(self._append_log, line))
        state_path = REPORT_DIR / f"{alias}.json"
        store = mu.StateStore(state_path)
        clean_base_sku = base_sku.strip() or None

        def _select_base(offers):
            return self._ask_modal_from_worker(SelectBaseSkuModal(offers, lang=self.lang)) or ""

        def _confirm(message):
            return bool(self._ask_modal_from_worker(ConfirmCheckoutModal(message, lang=self.lang)))

        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                with mu.FridaBridge(serial=serial or None) as bridge:
                    if stage == mu.STAGE_INSPECT:
                        print("=== ProductDetails / Offers ===")
                        mu.print_offers(bridge.query(mu.products_for_query(mu.STAGE_INSPECT, base_sku=clean_base_sku)))
                        print("\n=== Active Subscriptions ===")
                        mu.print_purchases(bridge.verify())
                    else:
                        controller = mu.StageController(
                            bridge,
                            store,
                            _confirm,
                            verify_retries=6,
                            retry_delay=5,
                            base_sku=clean_base_sku,
                            select_base=_select_base,
                        )
                        if stage == mu.STAGE_AUTO:
                            controller.run_auto()
                        else:
                            controller.run(stage)
                        if self.lang == "en":
                            print("Stage verified and saved. State file: %s" % store.path.resolve())
                        else:
                            print("Tahap ini berhasil diverifikasi dan disimpan. File status: %s" % store.path.resolve())
            writer.flush()
            self.call_from_thread(self._append_i18n_log, "task_done", "OK", title=label)
        except mu.UserAborted as exc:
            writer.flush()
            self.call_from_thread(self._append_i18n_log, "stopped", "WARN", msg=str(exc))
        except (mu.OfferSelectionError, mu.StateError, RuntimeError) as exc:
            writer.flush()
            self.call_from_thread(self._append_i18n_log, "error", "ERR", msg=str(exc))
        except SystemExit as exc:
            writer.flush()
            msg = str(exc) if exc.code not in (None, 0) else "Stopped."
            self.call_from_thread(self._append_log, msg, "ERR")
        except Exception as exc:  # noqa: BLE001
            writer.flush()
            self.call_from_thread(self._append_i18n_log, "unexpected_error", "ERR", msg=str(exc))
        finally:
            self.call_from_thread(self._set_busy, False)


# Alias kompatibilitas mundur
PlanATuiApp = GToolKitApp


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="GToolKit — TUI Google One Multi-line (ID / EN + MuMu ADB)")
    parser.add_argument("--alias", default=DEFAULT_ALIAS, help="Alias akun awal (default: acc1)")
    parser.add_argument("--base-sku", default="", help="Opsional: SKU paket dasar (mis. g1.100gb)")
    parser.add_argument("--serial", default="", help="Opsional: serial ADB target (mis. 127.0.0.1:16384)")
    parser.add_argument("--lang", default="id", choices=("id", "en"), help="Bahasa antarmuka: id atau en (default: id)")
    return parser.parse_args(argv)


def main(argv=None):
    mu.configure_console()
    args = parse_args(argv)
    app = GToolKitApp(
        initial_alias=args.alias.strip() or DEFAULT_ALIAS,
        initial_base_sku=args.base_sku.strip(),
        initial_serial=args.serial.strip(),
        initial_lang=args.lang,
    )
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
