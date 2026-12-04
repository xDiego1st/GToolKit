#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ProTrials TUI — Antarmuka Textual modern bergaya GToolKit untuk Tumpuk Uji Coba Gratis Google AI Pro.

Menyediakan pemindaian SKU uji coba gratis Google AI Pro, pengurutan durasi otomatis,
pembukaan checkout Google Play tumpuk (US$0.00), integrasi ADB/MuMu Player,
log teknis realtime, modal konfigurasi perangkat & SKU, serta panduan penggunaan bawaan.
"""

from __future__ import annotations

import argparse
import io
import lzma
import os
import shutil
import subprocess
import sys
import time
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
LIB_DIR = BASE_DIR / "_plan_a_lib"
GUIDE_PATH = BASE_DIR / "README.md"
GUIDE_FALLBACK_PATH = BASE_DIR / "Panduan_Penggunaan.md"
CACHE_DIR = LIB_DIR / "cache"
MODULE_APK = LIB_DIR / "modules" / "module_910.apk"
SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


def _ensure_venv_python() -> None:
    """Jika dijalankan dengan Python global tanpa textual/rich, otomatis alihkan ke .venv lokal."""
    venv_candidates = (
        BASE_DIR / ".venv" / "bin" / "python",
        BASE_DIR / ".venv" / "Scripts" / "python.exe",
    )
    current = Path(sys.executable).resolve()
    for candidate in venv_candidates:
        if candidate.is_file() and candidate.resolve() != current:
            try:
                import rich  # noqa: F401
                import textual  # noqa: F401
                return
            except ModuleNotFoundError:
                cmd = [str(candidate), str(Path(__file__).resolve()), *sys.argv[1:]]
                if sys.platform == "win32":
                    sys.exit(subprocess.call(cmd))
                os.execv(str(candidate), cmd)


_ensure_venv_python()

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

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
    RichLog,
    Select,
    Static,
)

_SELECT_EMPTY = getattr(Select, "NULL", Select.BLANK)

import pro_trials as pt


# --------------------------------------------------------------------------- Utilitas Log & ADB

class TechnicalLog(RichLog):
    """Menjaga output teknis terbaru selalu terlihat dan auto-scroll ke bawah."""

    def on_resize(self, event) -> None:
        super().on_resize(event)
        if self.display:
            self.scroll_end(animate=False, immediate=True, x_axis=False)


class LineCallbackWriter(io.TextIOBase):
    """Mengarahkan stdout/stderr per baris ke callback UI secara aman."""

    def __init__(self, emit_line) -> None:
        self._emit = emit_line
        self._buffer = ""

    def write(self, text: str) -> int:
        if not text:
            return 0
        self._buffer += text
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            self._emit(line.rstrip("\r"))
        return len(text)

    def flush(self) -> None:
        if self._buffer:
            self._emit(self._buffer.rstrip("\r"))
            self._buffer = ""


def _timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")


def format_technical_line(line: str, level: str = "", timestamp: str = "") -> str:
    """Format baris log bergaya GToolKit: `08:30:01 [OK   ] pesan`."""
    stripped = line.strip()
    if not stripped:
        return ""
    if set(stripped) <= {"=", "-", "─", "═"} and len(stripped) >= 8:
        return ""
    ts = f"[#64748b]{timestamp or _timestamp()}[/]"
    clean = stripped
    tag = level.upper()
    if not tag:
        if "[OK]" in stripped or "✅" in stripped:
            tag = "OK"
            clean = stripped.replace("[OK]", "").replace("✅", "").strip()
        elif "[X]" in stripped or "❌" in stripped or stripped.startswith(("Kesalahan:", "Error:", "Gagal")):
            tag = "ERR"
            clean = stripped.replace("[X]", "").replace("❌", "").strip()
        elif "[!]" in stripped or "⚠" in stripped or stripped.startswith("Dihentikan:"):
            tag = "WARN"
            clean = stripped.replace("[!]", "").replace("⚠", "").strip()
        elif stripped.startswith(("[1/3]", "[2/3]", "[3/3]", "=== ", "== ")):
            tag = "STEP"
            clean = stripped.strip("=─ ")
        else:
            tag = "INFO"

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


def _adb_shell(adb: str, serial: str, *args: str, timeout: int = 12) -> str:
    cmd = [adb, "-s", serial, *args]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return res.stdout.strip()
    except Exception:
        return ""


def probe_adb_status(preferred_serial: str = "", custom_port: str = "16384") -> dict:
    """Memindai perangkat ADB online, status ROOT, Google Play, Google One, dan cache Frida."""
    status = {
        "adb_path": "",
        "connected": False,
        "serial": preferred_serial,
        "devices": [],
        "android_version": "",
        "abi": "",
        "root": False,
        "has_play": False,
        "has_g1": False,
        "frida_version": "",
        "frida_cached": False,
        "frida_on_device": False,
        "message": "",
    }

    try:
        import frida
        status["frida_version"] = frida.__version__
    except Exception:
        status["frida_version"] = ""

    adb = pt.adb_path()
    status["adb_path"] = adb
    try:
        subprocess.run([adb, "version"], capture_output=True, timeout=5, check=True)
    except Exception:
        status["message"] = "ADB tidak ditemukan · pasang Android platform-tools"
        return status

    if custom_port:
        target = custom_port if ":" in custom_port else f"127.0.0.1:{custom_port}"
        try:
            subprocess.run([adb, "connect", target], capture_output=True, timeout=6)
        except Exception:
            pass

    devices = pt.list_devices()
    status["devices"] = devices
    if not devices:
        status["message"] = "Tidak ada perangkat online · klik ⚡ ADB"
        return status

    serial = ""
    if preferred_serial and preferred_serial in devices:
        serial = preferred_serial
    elif len(devices) == 1:
        serial = devices[0]
    else:
        status["serial"] = ""
        status["message"] = f"Terdeteksi {len(devices)} perangkat · pilih di ◆ Perangkat"
        return status

    status["connected"] = True
    status["serial"] = serial
    status["android_version"] = _adb_shell(adb, serial, "shell", "getprop ro.build.version.release")
    abi = _adb_shell(adb, serial, "shell", "getprop ro.product.cpu.abi") or "arm64-v8a"
    status["abi"] = abi

    uid = _adb_shell(adb, serial, "shell", "id")
    if "uid=0" not in uid:
        uid = _adb_shell(adb, serial, "shell", "su -c id")
    status["root"] = "uid=0" in uid

    status["has_play"] = bool(_adb_shell(adb, serial, "shell", "pm path com.android.vending"))
    status["has_g1"] = bool(_adb_shell(adb, serial, "shell", "pm path com.google.android.apps.subscriptions.red"))

    ver = status["frida_version"]
    if ver:
        arch = {
            "arm64-v8a": "arm64",
            "armeabi-v7a": "arm",
            "armeabi": "arm",
            "x86_64": "x86_64",
            "x86": "x86",
        }.get(abi, "arm64")
        cached_bin = CACHE_DIR / f"frida-server-{ver}-android-{arch}"
        status["frida_cached"] = cached_bin.is_file() and cached_bin.stat().st_size > 0
        remote = f"/data/local/tmp/frida-server-{ver}"
        status["frida_on_device"] = bool(_adb_shell(adb, serial, "shell", f"ls {remote} 2>/dev/null"))

    return status


# --------------------------------------------------------------------------- Modal Dialogs

class DeviceSkuModal(ModalScreen[dict | None]):
    """Modal konfigurasi Perangkat ADB (Serial / Port) dan Daftar SKU Kustom."""

    BINDINGS = [Binding("escape", "cancel_modal", "Tutup")]

    CSS = """
    DeviceSkuModal {
        align: center middle;
        background: #050a14 82%;
    }
    #dev_card {
        width: 72;
        max-width: 94%;
        height: auto;
        max-height: 92%;
        padding: 1 3;
        background: #0f1b30;
        border: round #38bdf8;
    }
    #dev_title { text-style: bold; color: #7dd3fc; margin-bottom: 1; }
    #dev_desc { color: #94a3b8; margin-bottom: 1; }
    .dev_lbl { color: #cbd5e1; height: 1; margin-top: 1; }
    #dev_card Input {
        background: #080e1a;
        border: round #2c3e5e;
        color: #f8fafc;
        height: 3;
    }
    #dev_card Input:focus { border: round #38bdf8; }
    #dev_actions { height: 3; min-height: 3; align-horizontal: right; margin-top: 1; }
    #btn_dev_save {
        background: #059669;
        color: #ffffff;
        border: round #34d399;
        text-style: bold;
        margin-right: 1;
    }
    #btn_dev_save:hover { background: #10b981; }
    #btn_dev_cancel {
        background: #1e293b;
        color: #e2e8f0;
        border: round #475569;
    }
    """

    def __init__(self, devices: list[str], current_serial: str, custom_port: str, custom_skus: str) -> None:
        super().__init__()
        self.devices = list(devices)
        self.current_serial = current_serial
        self.custom_port = custom_port
        self.custom_skus = custom_skus

    def compose(self) -> ComposeResult:
        with Vertical(id="dev_card"):
            yield Static("◆ Konfigurasi Perangkat ADB & SKU", id="dev_title")
            yield Static(
                "Pilih perangkat emulator yang aktif (wajib dipilih jika lebih dari 1 perangkat online) "
                "atau masukkan daftar SKU kustom.",
                id="dev_desc",
            )
            yield Label("Perangkat ADB Online:", classes="dev_lbl")
            opts = [(d, d) for d in self.devices]
            yield Select(
                opts,
                value=self.current_serial if self.current_serial in self.devices else _SELECT_EMPTY,
                prompt="— Pilih perangkat online —",
                allow_blank=True,
                id="sel_device",
            )
            yield Label("Port / Alamat ADB Manual (contoh: 16384 atau 127.0.0.1:16448):", classes="dev_lbl")
            yield Input(value=self.custom_port, placeholder="16384", id="inp_port")
            yield Label("Daftar SKU Kustom Opsional (pisahkan dengan koma, kosong = semua 19 kandidat):", classes="dev_lbl")
            yield Input(
                value=self.custom_skus,
                placeholder="mis. g1.play.2tb.ai.student, g1.2tb.ai.6months_eft",
                id="inp_skus",
            )
            with Horizontal(id="dev_actions"):
                yield Button("Simpan & Terapkan", id="btn_dev_save")
                yield Button("Batal", id="btn_dev_cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_dev_cancel":
            self.dismiss(None)
            return
        if event.button.id == "btn_dev_save":
            sel = self.query_one("#sel_device", Select).value
            serial = "" if sel in (_SELECT_EMPTY, Select.BLANK, None) else str(sel)
            port = self.query_one("#inp_port", Input).value.strip()
            skus = self.query_one("#inp_skus", Input).value.strip()
            self.dismiss({"serial": serial, "port": port, "skus": skus})

    def action_cancel_modal(self) -> None:
        self.dismiss(None)


class CheckoutInfoModal(ModalScreen[None]):
    """Modal panduan konfirmasi manual setelah halaman checkout terbuka di emulator."""

    BINDINGS = [Binding("escape", "close_modal", "Tutup")]

    CSS = """
    CheckoutInfoModal {
        align: center middle;
        background: #050a14 82%;
    }
    #chk_card {
        width: 78;
        max-width: 94%;
        height: auto;
        max-height: 90%;
        padding: 1 3;
        background: #0f1b30;
        border: round #34d399;
    }
    #chk_title { text-style: bold; color: #34d399; margin-bottom: 1; }
    #chk_scroll { height: auto; max-height: 24; background: #080e1a; border: round #1e3a5f; padding: 1 2; }
    #chk_body { color: #e2e8f0; }
    #chk_actions { height: 3; align-horizontal: right; margin-top: 1; }
    #btn_chk_ok {
        background: #059669;
        color: #ffffff;
        border: round #34d399;
        text-style: bold;
    }
    #btn_chk_ok:hover { background: #10b981; }
    """

    def __init__(self, trials: list[dict]) -> None:
        super().__init__()
        self.trials = trials

    def compose(self) -> ComposeResult:
        lines = [
            f"[bold #38bdf8]Total {len(self.trials)} paket uji coba gratis dimasukkan ke 1 checkout:[/]",
            "",
        ]
        for idx, t in enumerate(self.trials, 1):
            dur = pt.months_label(t["months"])
            lines.append(
                f"  [bold #34d399]{idx}.[/] {escape(t['product'])}  "
                f"[#94a3b8]({escape(t['offerId'])})[/]  →  [bold #7dd3fc]{escape(dur)}[/]"
            )
        lines.extend([
            "",
            "[bold #fbbf24]Periksa halaman checkout di emulator:[/]",
            "  • Judul: [bold]Google AI Pro (5 TB) + N item lainnya[/]",
            "  • Total hari ini WAJIB: [bold #34d399]US$0.00[/]",
            "  • Tampilan 'dan N lainnya' hanya dilipat, semua sudah terpilih.",
            "",
            "[bold #38bdf8]Langkah manual di emulator:[/]",
            "  1. Ketuk [bold]【Berlangganan】[/]",
            "  2. Muncul halaman konfirmasi akhir → ketuk [bold]【Berlangganan】[/] sekali lagi",
            "  3. Tunggu hingga 'Memproses' selesai — [bold #fb7185]JANGAN putuskan internet selama 15 detik ini[/]",
        ])
        with Vertical(id="chk_card"):
            yield Static("✅ Halaman Checkout Google Play Berhasil Dibuka", id="chk_title")
            with VerticalScroll(id="chk_scroll"):
                yield Static("\n".join(lines), id="chk_body", markup=True)
            with Horizontal(id="chk_actions"):
                yield Button("Mengerti · Tutup (Esc)", id="btn_chk_ok")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_chk_ok":
            self.dismiss(None)

    def action_close_modal(self) -> None:
        self.dismiss(None)


class GuideModal(ModalScreen[None]):
    """Modal panduan penggunaan dari Panduan_Penggunaan.md."""

    BINDINGS = [Binding("escape", "close_guide", "Tutup")]

    CSS = """
    GuideModal {
        align: center middle;
        background: #050a14 82%;
    }
    #guide_card {
        width: 96;
        max-width: 96%;
        height: 88%;
        padding: 1 2;
        background: #0f1b30;
        border: round #38bdf8;
    }
    #guide_title { text-style: bold; color: #7dd3fc; margin-bottom: 1; }
    #guide_scroll {
        height: 1fr;
        background: #080e1a;
        border: round #1e3a5f;
        padding: 1 2;
        scrollbar-size: 1 1;
    }
    #guide_actions { height: 3; align-horizontal: right; margin-top: 1; }
    #btn_guide_close {
        background: #1e293b;
        color: #f8fafc;
        border: round #475569;
    }
    #btn_guide_close:hover { background: #334155; }
    """

    def compose(self) -> ComposeResult:
        if GUIDE_PATH.is_file():
            content = GUIDE_PATH.read_text(encoding="utf-8")
        elif GUIDE_FALLBACK_PATH.is_file():
            content = GUIDE_FALLBACK_PATH.read_text(encoding="utf-8")
        else:
            content = "# Panduan tidak ditemukan\n\nFile `README.md` belum tersedia."

        with Vertical(id="guide_card"):
            yield Static("📖 Panduan Penggunaan Tumpuk Uji Coba Pro (Bahasa Indonesia)", id="guide_title")
            with VerticalScroll(id="guide_scroll"):
                yield Markdown(content)
            with Horizontal(id="guide_actions"):
                yield Button("Tutup (Esc)", id="btn_guide_close")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_guide_close":
            self.dismiss(None)

    def action_close_guide(self) -> None:
        self.dismiss(None)


# --------------------------------------------------------------------------- Aplikasi Utama (Gaya GToolKit)

class ProTrialsApp(App[None]):
    """Dasbor utama ProTrials bergaya GToolKit modern (Bahasa Indonesia)."""

    TITLE = "ProTrials"
    SUB_TITLE = "Tumpuk Uji Coba Gratis Google AI Pro (US$0.00)"

    BINDINGS = [
        Binding("g", "open_guide", "Panduan", show=False),
        Binding("d", "toggle_debug", "Log Teknis", show=False),
        Binding("a", "connect_adb", "Sambung ADB", show=False),
        Binding("k", "open_device_modal", "Perangkat", show=False),
        Binding("s", "run_scan_only", "Pindai", show=False),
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

    /* ─── Top Banner Modern (GToolKit Style) ─── */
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
    #topbar_spacer { width: 1fr; }
    #top_pill {
        width: auto;
        color: #34d399;
        text-style: bold;
    }
    #top_pill.busy { color: #38bdf8; }
    #top_pill.warn { color: #fbbf24; }
    #top_pill.error { color: #fb7185; }

    /* ─── Telemetry Cards (Perangkat & Ringkasan SKU) ─── */
    #details {
        height: 3;
        margin-bottom: 1;
    }
    #device, #sku_summary {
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
    #sku_summary { margin-left: 1; }
    #sku_summary.ready { border: round #38bdf8; color: #bae6fd; background: #0b1c2e; }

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
    #choose_device {
        width: 16;
        min-width: 13;
        height: 3;
        margin-left: 1;
        background: #162238;
        color: #e2e8f0;
        border: round #3b5278;
        text-style: bold;
    }
    #choose_device:hover { background: #1f304d; color: #ffffff; border: round #60a5fa; }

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

    #recover_adb, #prefetch_btn, #envcheck_btn, #debug, #cleanup_btn, #reload, #exit {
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
    #prefetch_btn {
        background: #1e1b4b;
        color: #ddd6fe;
        border: round #7c3aed;
        text-style: bold;
    }
    #prefetch_btn:hover { background: #2e1065; color: #ffffff; border: round #a78bfa; }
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
    #scan_btn {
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
    #scan_btn:hover { background: #0d4a3c; color: #a7f3d0; }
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

    /* ─── Footer ─── */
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
    #foot_guide { color: #38bdf8; }
    #foot_quit { color: #fda4af; margin-right: 0; }

    /* ─── Responsive Breakpoint untuk layar pendek ─── */
    Screen.compact #topbar { margin-bottom: 0; }
    Screen.compact #details { height: 1; margin-bottom: 0; }
    Screen.compact #device, Screen.compact #sku_summary,
    Screen.compact #fix_adb_quick, Screen.compact #choose_device {
        height: 1; min-height: 1; border: none; padding: 0 1;
    }
    Screen.compact #recover_adb, Screen.compact #prefetch_btn, Screen.compact #envcheck_btn,
    Screen.compact #debug, Screen.compact #cleanup_btn, Screen.compact #reload, Screen.compact #exit {
        height: 1; min-height: 1; border: none;
    }
    Screen.compact #welcome_panel { margin-bottom: 0; }
    Screen.compact #status_panel { margin-bottom: 0; }
    Screen.compact #history { display: none; }
    """

    STEP_OPTIONS = [
        ("1. Pindai & Buka Checkout Tumpuk (US$0.00)", "stack"),
        ("2. Hanya Pindai Uji Coba Tersedia (--scan)", "scan"),
        ("3. Unduh Awal frida-server (8 Koneksi Paralel)", "prefetch"),
        ("4. Cek Lingkungan & Kesiapan Perangkat", "envcheck"),
        ("5. Bersihkan Proses Frida & Cache Sementara", "cleanup"),
    ]

    def __init__(self, *, initial_serial: str = "", initial_skus: str = "", auto_connect: bool = True) -> None:
        super().__init__()
        self.selected_serial = initial_serial
        self.custom_port = "16384"
        self.custom_skus = initial_skus
        self.auto_connect = auto_connect

        self._busy = False
        self._busy_started: float | None = None
        self._spinner_idx = 0
        self._active_stage_key = ""
        self._debug_visible = True
        self._manual_open = False
        self._log_count = 0
        self._selected_manual_step = "stack"

        self._done_stages: set[str] = set()
        self._last_trials: list[dict] = []
        self._adb_status: dict = {
            "adb_path": "",
            "connected": False,
            "serial": initial_serial,
            "devices": [],
            "android_version": "",
            "abi": "",
            "root": False,
            "has_play": False,
            "has_g1": False,
            "frida_version": "",
            "frida_cached": False,
            "frida_on_device": False,
            "message": "Belum terhubung · klik ⚡ ADB",
        }

    def compose(self) -> ComposeResult:
        badge = "macOS · Native ADB/Frida · Billing 9.1.0" if sys.platform == "darwin" else "Native ADB/Frida · Billing 9.1.0"
        yield Header(show_clock=True)
        with Vertical(id="screen"):
            with Horizontal(id="topbar"):
                yield Static("✦ ProTrials – Tumpuk Uji Coba Gratis Google AI Pro", id="app_title")
                yield Static(f"|   {badge}", id="app_badge")
                yield Static("", id="topbar_spacer")
                yield Static("○ TERPUTUS", id="top_pill")

            with Horizontal(id="details"):
                yield Static("", id="device")
                yield Button("⚡ ADB", id="fix_adb_quick")
                yield Static("", id="sku_summary")
                yield Button("◆ Perangkat", id="choose_device")

            with Horizontal(id="content"):
                with Vertical(id="controls"):
                    yield Static("TAHAPAN PROSES", id="sec_stages", classes="section")
                    with Vertical(id="workflow"):
                        yield Static("○  0. Sambung ADB", id="wf_adb", classes="workflow-step")
                        yield Static("○  1. Siapkan Frida", id="wf_frida", classes="workflow-step")
                        yield Static("○  2. Pindai Uji Coba", id="wf_scan", classes="workflow-step")
                        yield Static("○  3. Buka Checkout", id="wf_checkout", classes="workflow-step")
                    yield Static("────────────────────────", classes="sidebar-divider")
                    yield Static("ALAT & KONTROL", id="sec_tools", classes="section")
                    yield Button("⚡ Sambung ADB", id="recover_adb")
                    yield Button("⬇ Unduh Awal Frida", id="prefetch_btn")
                    yield Button("◎ Cek Lingkungan", id="envcheck_btn")
                    yield Button("▤ Sembunyikan Log", id="debug")
                    yield Button("✦ Bersihkan Cache", id="cleanup_btn")
                    yield Button("↻ Muat Ulang", id="reload")
                    yield Button("⏻ Keluar", id="exit")

                with Vertical(id="results"):
                    with Vertical(id="welcome_panel"):
                        yield Static("KONTROL UTAMA · PROSES CEPAT", id="welcome")
                        with Horizontal(id="primary_actions"):
                            yield Button("▶  Pindai & Buka Checkout Tumpuk (US$0.00)", id="quickstart")
                        with Horizontal(id="secondary_actions"):
                            yield Button("◎  Hanya Pindai Uji Coba", id="scan_btn")
                            yield Button("⚙  Opsi Lanjutan  +", id="advanced_toggle")
                        with Vertical(id="workflow_actions"):
                            yield Label("Pilih aksi manual", id="step_label")
                            yield Select(
                                self.STEP_OPTIONS,
                                value=self._selected_manual_step,
                                allow_blank=False,
                                id="step_select",
                            )
                            yield Button("▶  Jalankan Aksi Ini", id="run_step")

                    with Vertical(id="status_panel"):
                        with Horizontal(id="status_header"):
                            yield Static("● STATUS LANGSUNG", id="status_title")
                            yield Static("⏱ --:--", id="elapsed")
                        yield Static("Menunggu perintah Anda.", id="activity")
                        yield Static("Siap — belum ada proses berjalan", id="state")
                        yield Static("", id="message")
                        yield Static("", id="history")

                    with Vertical(id="console_panel"):
                        with Horizontal(id="console_header"):
                            yield Static("◎ LOG TEKNIS REALTIME", id="console_title")
                            yield Static("0 baris", id="log_meta")
                            yield Button("Bersihkan", id="clear_log", compact=True)
                        yield TechnicalLog(id="debug_log", highlight=False, markup=True, wrap=True)

        with Horizontal(id="app_footer"):
            yield Button("[bold #fbbf24]g[/] 📖 Panduan", id="foot_guide", compact=True, classes="foot-btn")
            yield Button("[bold #fbbf24]d[/] Log Teknis", id="foot_log", compact=True, classes="foot-btn")
            yield Button("[bold #fbbf24]a[/] Sambung ADB", id="foot_adb", compact=True, classes="foot-btn")
            yield Button("[bold #fbbf24]k[/] Perangkat", id="foot_device", compact=True, classes="foot-btn")
            yield Button("[bold #fbbf24]s[/] Pindai", id="foot_scan", compact=True, classes="foot-btn")
            yield Button("[bold #fbbf24]r[/] Jalankan", id="foot_run", compact=True, classes="foot-btn")
            yield Static("", id="foot_spacer")
            yield Button("[bold #fbbf24]q[/] Keluar", id="foot_quit", compact=True, classes="foot-btn")

    def on_mount(self) -> None:
        self.query_one("#workflow_actions", Vertical).display = False
        self._apply_responsive_classes()
        self._render_all_status()
        self._append_log("ProTrials TUI siap. Log teknis realtime aktif otomatis. Tagihan checkout target: US$0.00.", level="OK")
        self.set_interval(0.25, self._tick_timer)
        if self.auto_connect:
            self._start_adb_probe()

    def on_resize(self, event) -> None:
        self._apply_responsive_classes()

    def _apply_responsive_classes(self) -> None:
        if self.size.height < 30:
            self.screen.add_class("compact")
        else:
            self.screen.remove_class("compact")

    # ----------------------------------------------------------------------- Timer & Status Rendering

    def _tick_timer(self) -> None:
        if not self._busy or self._busy_started is None:
            return
        self._spinner_idx = (self._spinner_idx + 1) % len(SPINNER_FRAMES)
        elapsed = int(time.monotonic() - self._busy_started)
        mins, secs = divmod(elapsed, 60)
        frame = SPINNER_FRAMES[self._spinner_idx]
        self.query_one("#elapsed", Static).update(f"{frame} {mins:02d}:{secs:02d}")

    def _candidate_skus(self) -> list[str]:
        if self.custom_skus.strip():
            return [s.strip() for s in self.custom_skus.split(",") if s.strip()]
        return list(pt.CANDIDATE_SKUS)

    def _render_all_status(self) -> None:
        st = self._adb_status

        pill = self.query_one("#top_pill", Static)
        pill.remove_class("busy", "warn", "error")
        if self._busy:
            pill.add_class("busy")
            pill.update("◌ BERJALAN")
        elif st.get("connected"):
            pill.update("● TERHUBUNG")
        else:
            pill.add_class("error")
            pill.update("○ TERPUTUS")

        dev_box = self.query_one("#device", Static)
        dev_box.remove_class("online", "disconnected")
        if st.get("connected"):
            dev_box.add_class("online")
            ver = st.get("android_version") or "?"
            dev_box.update(f"● Perangkat  ·  {escape(st.get('serial', ''))}  ·  Android {escape(ver)}")
        else:
            dev_box.add_class("disconnected")
            dev_box.update(f"○ Perangkat  ·  {escape(st.get('message') or 'Belum terhubung · klik ⚡ ADB')}")

        sku_box = self.query_one("#sku_summary", Static)
        cands = self._candidate_skus()
        if self._last_trials:
            sku_box.add_class("ready")
            span = pt.months_label(self._last_trials[-1]["months"])
            sku_box.update(f"● Uji Coba  ·  {len(self._last_trials)} paket aktif  ·  maks {escape(span)}")
        else:
            sku_box.remove_class("ready")
            mode_lbl = "Kustom" if self.custom_skus.strip() else "Default"
            sku_box.update(f"● Kandidat SKU  ·  {len(cands)} SKU ({mode_lbl})  ·  US$0.00")

        frida_ready = bool(st.get("frida_on_device") or st.get("frida_cached"))
        wf_items = [
            ("wf_adb", "adb", "0. Sambung ADB", bool(st.get("connected"))),
            ("wf_frida", "frida", "1. Siapkan Frida", frida_ready or "frida" in self._done_stages),
            ("wf_scan", "scan", "2. Pindai Uji Coba", "scan" in self._done_stages),
            ("wf_checkout", "checkout", "3. Buka Checkout", "checkout" in self._done_stages),
        ]
        for wid, key, label, is_done in wf_items:
            w = self.query_one(f"#{wid}", Static)
            w.remove_class("step-running", "step-done")
            if self._busy and self._active_stage_key == key:
                w.add_class("step-running")
                w.update(f"▶  {label}")
            elif is_done:
                w.add_class("step-done")
                w.update(f"✓  {label}")
            else:
                w.update(f"○  {label}")

        if not self._busy:
            self.query_one("#elapsed", Static).update("⏱ --:--")
            self.query_one("#activity", Static).update("Menunggu perintah Anda.")
            self.query_one("#state", Static).update("Siap — belum ada proses berjalan")
            if st.get("connected"):
                root_b = "[#34d399]ROOT ✓[/]" if st.get("root") else "[#fb7185]ROOT ✗[/]"
                play_b = "[#34d399]Play Store ✓[/]" if st.get("has_play") else "[#fb7185]Play Store ✗[/]"
                g1_b = "[#34d399]Google One ✓[/]" if st.get("has_g1") else "[#fb7185]Google One ✗[/]"
                frida_b = (
                    "[#34d399]Frida Siap ✓[/]"
                    if frida_ready
                    else "[#fbbf24]Frida Belum di Cache[/]"
                )
                self.query_one("#message", Static).update(
                    f"{root_b}  ·  {play_b}  ·  {g1_b}  ·  {frida_b}"
                )
            else:
                self.query_one("#message", Static).update(
                    "Tekan 'Pindai & Buka Checkout Tumpuk' untuk memulai, atau '⚡ ADB' jika emulator belum terhubung."
                )

        if self._last_trials:
            span = pt.months_label(self._last_trials[-1]["months"])
            short = pt.months_label(self._last_trials[0]["months"])
            skus_txt = ", ".join(t["product"] for t in self._last_trials[:3])
            more = f" (+{len(self._last_trials) - 3} lainnya)" if len(self._last_trials) > 3 else ""
            self.query_one("#history", Static).update(
                f"Hasil pindai terakhir: {len(self._last_trials)} paket ({short} – {span}) · {skus_txt}{more}"
            )
        else:
            self.query_one("#history", Static).update(
                "Hasil pindai terakhir: belum ada · klik 'Hanya Pindai Uji Coba' atau 'Pindai & Buka Checkout'."
            )

        self.query_one("#log_meta", Static).update(f"{self._log_count} baris")

    def _set_busy(self, busy: bool, activity: str = "", stage_key: str = "") -> None:
        self._busy = busy
        self._active_stage_key = stage_key if busy else ""
        self._busy_started = time.monotonic() if busy else None

        console_panel = self.query_one("#console_panel", Vertical)
        if busy:
            console_panel.add_class("active")
            self.query_one("#activity", Static).update(activity or "Sedang berjalan…")
            self.query_one("#state", Static).update("◌ BERJALAN")
        else:
            console_panel.remove_class("active")

        for btn_id in (
            "#fix_adb_quick",
            "#choose_device",
            "#recover_adb",
            "#prefetch_btn",
            "#envcheck_btn",
            "#cleanup_btn",
            "#reload",
            "#quickstart",
            "#scan_btn",
            "#run_step",
        ):
            self.query_one(btn_id, Button).disabled = busy
        self._render_all_status()

    def _append_log(self, line: str, level: str = "") -> None:
        formatted = format_technical_line(line, level=level)
        if not formatted:
            return
        self._log_count += 1
        log_widget = self.query_one("#debug_log", TechnicalLog)
        log_widget.write(formatted)
        self.query_one("#log_meta", Static).update(f"{self._log_count} baris")

    def _append_log_threadsafe(self, line: str, level: str = "") -> None:
        self.call_from_thread(self._append_log, line, level)

    # ----------------------------------------------------------------------- Background Workers

    @work(thread=True)
    def _start_adb_probe(self) -> None:
        self.call_from_thread(self._set_busy, True, "Memindai koneksi perangkat ADB…", "adb")
        self._append_log_threadsafe("Memindai perangkat ADB online…", "INFO")
        try:
            st = probe_adb_status(self.selected_serial, self.custom_port)
            self._adb_status = st
            if st["connected"]:
                self.selected_serial = st["serial"]
                self._done_stages.add("adb")
                root_s = "Ya" if st["root"] else "Tidak"
                play_s = "Ya" if st["has_play"] else "Tidak"
                g1_s = "Ya" if st["has_g1"] else "Tidak"
                self._append_log_threadsafe(
                    f"ADB aktif — {st['serial']} · Android {st['android_version'] or '?'} ({st['abi']}) · "
                    f"ROOT={root_s} · Play={play_s} · GoogleOne={g1_s}",
                    "OK",
                )
            else:
                self._append_log_threadsafe(st["message"] or "Belum ada perangkat ADB terhubung.", "WARN")
        except Exception as exc:
            self._append_log_threadsafe(f"Gagal memindai ADB: {exc}", "ERR")
        finally:
            self.call_from_thread(self._set_busy, False)

    @work(thread=True)
    def _run_trials_worker(self, scan_only: bool) -> None:
        mode_name = "Pemindaian Uji Coba Gratis" if scan_only else "Tumpuk Uji Coba & Buka Checkout"
        self.call_from_thread(self._set_busy, True, f"Menjalankan {mode_name}…", "frida")
        writer = LineCallbackWriter(lambda line: self._append_log_threadsafe(line))
        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                serial, devices = pt.choose_serial(self.selected_serial or None)
                if not serial:
                    if not devices:
                        print("[X] Tidak ada perangkat online. Jalankan emulator dan aktifkan debugging ADB terlebih dahulu.")
                    else:
                        print(f"[X] Terdeteksi {len(devices)} perangkat; pilih satu di '◆ Perangkat' terlebih dahulu: {', '.join(devices)}")
                    return

                self.selected_serial = serial
                self._done_stages.add("adb")
                print(f"=== {mode_name} ({serial}) ===")

                candidates = self._candidate_skus()
                bridge_mod = pt.load_bridge(serial)
                with bridge_mod.FridaBridge() as bridge:
                    self._done_stages.add("frida")
                    self.call_from_thread(self._set_busy, True, "Memindai kandidat SKU uji coba gratis…", "scan")
                    trials = pt.scan_trials(bridge, candidates)
                    if trials is None:
                        return
                    pt.print_trials(trials)
                    self._last_trials = trials
                    self._done_stages.add("scan")
                    if scan_only:
                        print("[OK] Pemindaian selesai (mode hanya pindai, halaman checkout tidak dibuka).")
                        return
                    if not trials:
                        return
                    self.call_from_thread(self._set_busy, True, "Membuka halaman checkout Google Play…", "checkout")
                    ok = pt.launch_stack(bridge, trials)
                    if ok:
                        self._done_stages.add("checkout")
                        self.call_from_thread(self.push_screen, CheckoutInfoModal(trials))
        except Exception as exc:
            self._append_log_threadsafe(f"Kesalahan: {exc}", "ERR")
            self._append_log_threadsafe(
                "Jika terkait koneksi Frida, buka ulang aplikasi Google One di emulator lalu coba lagi.",
                "WARN",
            )
        finally:
            writer.flush()
            self._adb_status = probe_adb_status(self.selected_serial, self.custom_port)
            self.call_from_thread(self._set_busy, False)

    @work(thread=True)
    def _run_prefetch_frida(self) -> None:
        self.call_from_thread(self._set_busy, True, "Mengunduh frida-server (8 koneksi paralel)…", "frida")
        writer = LineCallbackWriter(lambda line: self._append_log_threadsafe(line))
        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                import frida
                import plan_a_device as device

                ver = frida.__version__
                abi = self._adb_status.get("abi") or "arm64-v8a"
                arch = {
                    "arm64-v8a": "arm64",
                    "armeabi-v7a": "arm",
                    "armeabi": "arm",
                    "x86_64": "x86_64",
                    "x86": "x86",
                }.get(abi, "arm64")

                CACHE_DIR.mkdir(parents=True, exist_ok=True)
                raw = CACHE_DIR / f"frida-server-{ver}-android-{arch}"
                if raw.is_file() and raw.stat().st_size > 0:
                    print(f"[OK] Cache lokal sudah tersedia: {raw.name} ({raw.stat().st_size} byte)")
                else:
                    url = (
                        f"https://github.com/frida/frida/releases/download/{ver}/"
                        f"frida-server-{ver}-android-{arch}.xz"
                    )
                    packed = CACHE_DIR / f"frida-server-{ver}-android-{arch}.xz"
                    device._download_fast(url, packed, connections=8)
                    print(f"Mengekstrak {packed.name} …")
                    with lzma.open(packed, "rb") as src, open(raw, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    packed.unlink(missing_ok=True)
                    print(f"[OK] Berhasil diunduh dan disimpan ke cache lokal: {raw.name}")

                if self._adb_status.get("connected") and self.selected_serial:
                    device.ADB = pt.adb_path()
                    device.SERIAL = self.selected_serial
                    remote = f"/data/local/tmp/frida-server-{ver}"
                    print(f"Mengirim ke perangkat {self.selected_serial} → {remote} …")
                    device.sh("push", str(raw), remote, timeout=180, check=True)
                    device.sh("shell", f"chmod 755 {remote}", check=True)
                    print(f"[OK] frida-server siap di perangkat {self.selected_serial}.")
                    self._done_stages.add("frida")
        except Exception as exc:
            self._append_log_threadsafe(f"Gagal mengunduh frida-server: {exc}", "ERR")
        finally:
            writer.flush()
            self._adb_status = probe_adb_status(self.selected_serial, self.custom_port)
            self.call_from_thread(self._set_busy, False)

    @work(thread=True)
    def _run_envcheck(self) -> None:
        self.call_from_thread(self._set_busy, True, "Memeriksa kesiapan lingkungan…", "adb")
        writer = LineCallbackWriter(lambda line: self._append_log_threadsafe(line))
        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                print("=== Pemeriksaan Lingkungan ProTrials ===")
                print(f"[OK] Python: {sys.version.split()[0]} ({sys.executable})")
                try:
                    import frida
                    if int(frida.__version__.split(".")[0]) == 16:
                        print(f"[OK] Frida host sesuai persyaratan (16.x): versi {frida.__version__}")
                    else:
                        print(f"[X] Frida versi {frida.__version__} tidak didukung (wajib 16.x agar Java bridge tersedia). Jalankan: pip install \"frida>=16,<17\"")
                except Exception:
                    print("[X] Modul frida belum terpasang di environment Python ini.")

                if MODULE_APK.is_file():
                    print(f"[OK] Modul Billing 9.1.0 utuh ({MODULE_APK.stat().st_size} byte)")
                else:
                    print(f"[X] Modul Billing 9.1.0 tidak ditemukan: {MODULE_APK}")

                st = probe_adb_status(self.selected_serial, self.custom_port)
                self._adb_status = st
                if st["connected"]:
                    self.selected_serial = st["serial"]
                    self._done_stages.add("adb")
                    print(f"[OK] Perangkat ADB terhubung: {st['serial']} (Android {st['android_version'] or '?'}, {st['abi']})")
                    print(f"[{'OK' if st['root'] else 'X'}] Akses ROOT: {'Aktif' if st['root'] else 'Belum aktif'}")
                    print(f"[{'OK' if st['has_play'] else 'X'}] Google Play Store: {'Terpasang' if st['has_play'] else 'Belum terpasang'}")
                    print(f"[{'OK' if st['has_g1'] else 'X'}] Google One: {'Terpasang' if st['has_g1'] else 'Belum terpasang'}")
                    if st["frida_on_device"]:
                        print("[OK] frida-server sudah terpasang di perangkat.")
                    elif st["frida_cached"]:
                        print("[OK] frida-server tersedia di cache lokal (_plan_a_lib/cache/).")
                    else:
                        print("[!] frida-server belum ada di perangkat/cache (klik '⬇ Unduh Awal Frida').")
                else:
                    print(f"[X] {st['message']}")
        except Exception as exc:
            self._append_log_threadsafe(f"Gagal memeriksa lingkungan: {exc}", "ERR")
        finally:
            writer.flush()
            self.call_from_thread(self._set_busy, False)

    @work(thread=True)
    def _run_cleanup(self) -> None:
        self.call_from_thread(self._set_busy, True, "Membersihkan proses Frida & cache sementara…", "")
        writer = LineCallbackWriter(lambda line: self._append_log_threadsafe(line))
        try:
            with redirect_stdout(writer), redirect_stderr(writer):
                print("=== Pembersihan & Reset Sementara ===")
                if self._adb_status.get("connected") and self.selected_serial:
                    import plan_a_device as device
                    device.ADB = pt.adb_path()
                    device.SERIAL = self.selected_serial
                    device.stop_frida_server()
                    print(f"[OK] Proses frida-server pada {self.selected_serial} dihentikan.")
                else:
                    print("[!] Tidak ada perangkat online; pembersihan sisi perangkat dilewati.")

                removed = 0
                if CACHE_DIR.is_dir():
                    for p in CACHE_DIR.glob("*.part*"):
                        p.unlink(missing_ok=True)
                        removed += 1
                    for p in CACHE_DIR.glob("*.xz"):
                        p.unlink(missing_ok=True)
                        removed += 1
                for pyc_dir in (BASE_DIR / "__pycache__", LIB_DIR / "__pycache__"):
                    if pyc_dir.is_dir():
                        shutil.rmtree(pyc_dir, ignore_errors=True)
                        removed += 1
                print(f"[OK] Pembersihan selesai ({removed} item sementara dihapus; cache biner frida-server tetap disimpan).")
        except Exception as exc:
            self._append_log_threadsafe(f"Kesalahan saat pembersihan: {exc}", "ERR")
        finally:
            writer.flush()
            self.call_from_thread(self._set_busy, False)

    # ----------------------------------------------------------------------- Actions & Event Handlers

    def _guard_not_busy(self) -> bool:
        if self._busy:
            self._append_log("Tunggu proses yang sedang berjalan selesai terlebih dahulu.", level="WARN")
            return False
        return True

    def action_open_guide(self) -> None:
        self.push_screen(GuideModal())

    def action_toggle_debug(self) -> None:
        self._debug_visible = not self._debug_visible
        self.query_one("#console_panel", Vertical).display = self._debug_visible
        self.query_one("#debug", Button).label = (
            "▤ Sembunyikan Log" if self._debug_visible else "▤ Tampilkan Log"
        )

    def action_connect_adb(self) -> None:
        if self._guard_not_busy():
            self._start_adb_probe()

    def action_open_device_modal(self) -> None:
        if not self._guard_not_busy():
            return
        modal = DeviceSkuModal(
            self._adb_status.get("devices") or [],
            self.selected_serial,
            self.custom_port,
            self.custom_skus,
        )

        def on_saved(result: dict | None) -> None:
            if not result:
                return
            self.selected_serial = result.get("serial") or ""
            self.custom_port = result.get("port") or "16384"
            self.custom_skus = result.get("skus") or ""
            self._append_log(
                f"Konfigurasi diperbarui — Serial: {self.selected_serial or 'otomatis'} · "
                f"Port: {self.custom_port} · SKU: {'kustom' if self.custom_skus else 'default (19)'}",
                level="OK",
            )
            self._start_adb_probe()

        self.push_screen(modal, on_saved)

    def action_run_scan_only(self) -> None:
        if self._guard_not_busy():
            self._run_trials_worker(scan_only=True)

    def action_run_quickstart(self) -> None:
        if self._guard_not_busy():
            self._run_trials_worker(scan_only=False)

    def action_quit_safely(self) -> None:
        if self._busy:
            self._append_log("Tunggu proses selesai sebelum keluar.", level="WARN")
            return
        self.exit()

    @on(Select.Changed, "#step_select")
    def _on_step_changed(self, event: Select.Changed) -> None:
        if event.value not in (_SELECT_EMPTY, Select.BLANK, None):
            self._selected_manual_step = str(event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid in ("fix_adb_quick", "recover_adb", "foot_adb", "reload"):
            self.action_connect_adb()
        elif bid in ("choose_device", "foot_device"):
            self.action_open_device_modal()
        elif bid in ("quickstart", "foot_run"):
            self.action_run_quickstart()
        elif bid in ("scan_btn", "foot_scan"):
            self.action_run_scan_only()
        elif bid == "prefetch_btn":
            if self._guard_not_busy():
                self._run_prefetch_frida()
        elif bid == "envcheck_btn":
            if self._guard_not_busy():
                self._run_envcheck()
        elif bid == "cleanup_btn":
            if self._guard_not_busy():
                self._run_cleanup()
        elif bid in ("debug", "foot_log"):
            self.action_toggle_debug()
        elif bid == "foot_guide":
            self.action_open_guide()
        elif bid == "clear_log":
            self.query_one("#debug_log", TechnicalLog).clear()
            self._log_count = 0
            self.query_one("#log_meta", Static).update("0 baris")
        elif bid == "advanced_toggle":
            self._manual_open = not self._manual_open
            self.query_one("#workflow_actions", Vertical).display = self._manual_open
            self.query_one("#advanced_toggle", Button).label = (
                "⚙  Sembunyikan Opsi  -" if self._manual_open else "⚙  Opsi Lanjutan  +"
            )
        elif bid == "run_step":
            if not self._guard_not_busy():
                return
            step = self._selected_manual_step
            if step == "stack":
                self._run_trials_worker(scan_only=False)
            elif step == "scan":
                self._run_trials_worker(scan_only=True)
            elif step == "prefetch":
                self._run_prefetch_frida()
            elif step == "envcheck":
                self._run_envcheck()
            elif step == "cleanup":
                self._run_cleanup()
        elif bid in ("exit", "foot_quit"):
            self.action_quit_safely()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ProTrials TUI — Tumpuk Uji Coba Gratis Google AI Pro")
    ap.add_argument("--serial", default="", help="Nomor seri perangkat ADB awal, contoh: 127.0.0.1:16384")
    ap.add_argument("--skus", default="", help="Daftar SKU kustom awal, dipisahkan koma")
    ap.add_argument("--no-auto-connect", action="store_true", help="Jangan otomatis memindai ADB saat startup")
    args = ap.parse_args(argv)

    app = ProTrialsApp(
        initial_serial=args.serial,
        initial_skus=args.skus,
        auto_connect=not args.no_auto_connect,
    )
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
