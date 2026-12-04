#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Utilitas GToolkit: Pemeriksaan Lingkungan (envcheck), Bahasa MuMu (mumu-lang), Uji Mandiri (selftest), dan Pembersihan (cleanup).

Penggunaan:
  python -m gtoolkit.tools envcheck [--fix] [--prefetch-frida-server] [--skip-device] [--serial ...]
  python -m gtoolkit.tools mumu-lang [--android id-ID|en-US|zh-CN|skip] [--host en|zh-Hans|zh-Hant|ja|ko|skip] [--serial ...]
  python -m gtoolkit.tools selftest
  python -m gtoolkit.tools cleanup
"""

import argparse
import lzma
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from gtoolkit import device

BASE = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE / "multiline-ultra-report"
RUNTIME_DIR = BASE / ".runtime"
MODULE_APK = BASE / "modules" / "module_910.apk"

PKG_ONE = device.PKG
PKG_PLAY = device.VENDING
FRIDA_SPEC = "frida>=16,<17"
FRIDA_MAJOR = 16
EMULATOR_PORTS = ("16384", "7555", "16416", "62001", "21503", "5555")

ADB = None
SERIAL = None
FAILS = []
WARNS = []


# --------------------------------------------------------------------------- Output

def ok(msg):
    print("   [OK] %s" % msg, flush=True)


def warn(msg):
    print("   [!]  %s" % msg, flush=True)
    WARNS.append(msg)


def bad(msg):
    print("   [X]  %s" % msg, flush=True)
    FAILS.append(msg)


def note(msg):
    print("   ... %s" % msg, flush=True)


def head(msg):
    print("\n== %s ==" % msg, flush=True)


def run(cmd, timeout=120):
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        return (
            proc.returncode,
            proc.stdout.decode("utf-8", "ignore").strip(),
            proc.stderr.decode("utf-8", "ignore").strip(),
        )
    except FileNotFoundError:
        return 127, "", "Perintah tidak ditemukan: %s" % cmd[0]
    except subprocess.TimeoutExpired:
        return 124, "", "Perintah melewati batas waktu: %s" % " ".join(cmd)
    except Exception as exc:  # noqa: BLE001
        return 1, "", str(exc)


def sh(*args, timeout=60):
    if not ADB:
        return ""
    cmd = [ADB] + (["-s", SERIAL] if SERIAL else []) + list(args)
    code, out, _err = run(cmd, timeout=timeout)
    return out if code == 0 else ""


# --------------------------------------------------------------------------- envcheck

def check_python():
    head("Python")
    version = "%d.%d.%d" % sys.version_info[:3]
    if sys.version_info < (3, 9):
        bad("Versi Python %s terlalu rendah (minimal 3.9+): %s" % (version, sys.executable))
        return False
    ok("Python %s (%s)" % (version, sys.executable))
    return True


def check_pip_health():
    head("Ketersediaan pip")
    code, out, _err = run([sys.executable, "-m", "pip", "--version"], timeout=120)
    if code == 0:
        ok(out.splitlines()[0])
        return True
    warn("pip tidak tersedia; jalankan: %s -m ensurepip --upgrade" % sys.executable)
    return False


def frida_version():
    code, out, _err = run([sys.executable, "-c", "import frida;print(frida.__version__)"], timeout=120)
    if code != 0 or not out:
        return ""
    return out.splitlines()[-1].strip()


def install_frida():
    variants = [
        ([], "Sumber default PyPI"),
        (["-i", "https://pypi.tuna.tsinghua.edu.cn/simple"], "Mirror Tsinghua"),
        (["-i", "https://mirrors.aliyun.com/pypi/simple/"], "Mirror Aliyun"),
    ]
    for extra, label in variants:
        note("pip install %s (%s)" % (FRIDA_SPEC, label))
        code, out, err = run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"] + extra + [FRIDA_SPEC],
            timeout=1800,
        )
        if code == 0:
            ok("Pemasangan frida selesai (%s)" % label)
            return True
        tail = (err or out).splitlines()[-3:]
        warn("Pemasangan gagal (%s): %s" % (label, " / ".join(tail)))
    return False


def check_frida(fix):
    head("Frida (Komputer)")
    version = frida_version()
    if version and version.split(".")[0] == str(FRIDA_MAJOR):
        ok("frida %s sesuai persyaratan (16.x)" % version)
        return version
    if version:
        bad("Versi frida saat ini %s tidak cocok (membutuhkan 16.x agar selaras dengan frida-server)" % version)
        if fix and install_frida():
            version = frida_version()
            if version and version.split(".")[0] == str(FRIDA_MAJOR):
                ok("Berhasil diperbaiki ke frida %s" % version)
                return version
        return ""
    bad("Frida belum terpasang di lingkungan Python ini")
    if fix and install_frida():
        version = frida_version()
        if version and version.split(".")[0] == str(FRIDA_MAJOR):
            ok("Berhasil memasang frida %s" % version)
            return version
        bad("Terpasang tetapi bukan versi 16.x: %s" % (version or "tidak diketahui"))
    return ""


def find_adb():
    global ADB
    head("ADB")
    found = device.find_adb(exit_on_fail=False)
    if not found:
        bad("ADB tidak ditemukan. Pasang Android platform-tools atau atur variabel lingkungan ADB_PATH.")
        return ""
    ADB = found
    ok("ADB: %s" % found)
    run([ADB, "start-server"], timeout=60)
    return found


def pick_device(fix, preferred_serial=""):
    global SERIAL
    head("Koneksi Perangkat (MuMu Player / ADB)")
    mumu_serials = []
    for inst in device.discover_mumu_instances():
        if inst.get("state") == "running" and inst.get("serial"):
            mumu_serials.append(inst["serial"])
            note("MuMu Player terdeteksi: %s (%s)" % (inst.get("name"), inst["serial"]))
            if fix:
                run([ADB, "connect", inst["serial"]], timeout=10)

    out = sh("devices", timeout=30)
    lines = [line for line in out.splitlines()[1:] if "\tdevice" in line]
    if not lines and fix:
        for port in EMULATOR_PORTS:
            note("Mencoba adb connect 127.0.0.1:%s" % port)
            run([ADB, "connect", "127.0.0.1:%s" % port], timeout=6)
        out = sh("devices", timeout=30)
        lines = [line for line in out.splitlines()[1:] if "\tdevice" in line]
    if not lines:
        bad("Tidak ada perangkat terdeteksi. Jalankan MuMu Player lalu aktifkan Debugging ADB & ROOT.")
        return False
    serials = [line.split("\t")[0] for line in lines]
    if preferred_serial and preferred_serial in serials:
        SERIAL = preferred_serial
    else:
        mumu_match = next((s for s in serials if s in mumu_serials), None)
        tcp_match = next((s for s in serials if s.startswith("127.0.0.1:")), None)
        SERIAL = mumu_match or tcp_match or serials[0]
    ok("Perangkat terpilih: %s (terdeteksi %d perangkat: %s)" % (SERIAL, len(serials), ", ".join(serials)))
    non_mumu_dups = [s for s in serials if s != SERIAL and not (SERIAL.startswith("127.0.0.1:") and s.startswith("emulator-"))]
    if non_mumu_dups:
        warn("Terdeteksi lebih dari satu perangkat; skrip akan memakai %s." % SERIAL)
    return True


def check_root():
    head("Akses ROOT")
    uid = sh("shell", "id", timeout=20)
    if "uid=0" not in uid:
        sh("root", timeout=25)
        time.sleep(2)
        uid = sh("shell", "id", timeout=20)
    if "uid=0" not in uid:
        uid = sh("shell", "su -c id", timeout=20)
    if "uid=0" in uid:
        ok("Akses root aktif: %s" % uid.split(" ")[0])
        return True
    bad("Perangkat tidak memiliki akses root. Aktifkan ROOT di pengaturan emulator lalu mulai ulang.")
    return False


def check_packages():
    head("Google Play Store / Google One")
    have = sh("shell", "pm list packages", timeout=60)
    if PKG_PLAY in have:
        ok("Google Play Store (%s) terpasang" % PKG_PLAY)
    else:
        bad("Google Play Store (%s) belum terpasang. Diperlukan perangkat/emulator dengan GMS." % PKG_PLAY)
    if PKG_ONE in have:
        ok("Google One (%s) terpasang" % PKG_ONE)
    else:
        bad(
            "Google One (%s) belum terpasang. Aplikasi ini wajib ada — "
            "pasang 'Google One' dari Play Store lalu coba lagi." % PKG_ONE
        )
        return False
    if sh("shell", "pidof %s" % PKG_PLAY, timeout=20):
        ok("Proses Play Store sedang berjalan")
    else:
        warn("Play Store belum berjalan; skrip akan membuka otomatis, atau buka manual jika gagal.")
    return True


def check_module():
    head("Modul Billing 9.1.0")
    if not MODULE_APK.is_file():
        bad("Modul lokal tidak ditemukan: %s" % MODULE_APK)
        return False
    size = MODULE_APK.stat().st_size
    try:
        with zipfile.ZipFile(MODULE_APK) as archive:
            broken = archive.testzip()
        if broken:
            bad("Berkas internal APK rusak: %s" % broken)
            return False
    except Exception as exc:  # noqa: BLE001
        bad("APK tidak dapat dibaca: %s" % exc)
        return False
    ok("modules/module_910.apk utuh (%d byte)" % size)
    return True


def check_dirs():
    head("Direktori Kerja")
    try:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        probe = REPORT_DIR / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        ok("Direktori status dapat ditulis: %s" % REPORT_DIR)
    except Exception as exc:  # noqa: BLE001
        bad("Direktori kerja tidak dapat ditulis (%s)." % exc)
        return False
    ok("Direktori program: %s" % BASE)
    return True


def prefetch_frida_server(version):
    head("frida-server (Perangkat, Unduh Awal Opsional)")
    if not version or not ADB or not SERIAL:
        warn("Dilewati: versi frida dan koneksi perangkat harus siap terlebih dahulu.")
        return False
    remote = "/data/local/tmp/frida-server-%s" % version
    if sh("shell", "ls %s 2>/dev/null" % remote, timeout=20):
        ok("Perangkat sudah memiliki %s, tidak perlu mengunduh." % remote)
        return True
    abi = sh("shell", "getprop ro.product.cpu.abi", timeout=20).strip() or "arm64-v8a"
    arch = {
        "arm64-v8a": "arm64", "armeabi-v7a": "arm", "armeabi": "arm",
        "x86_64": "x86_64", "x86": "x86",
    }.get(abi, "arm64")
    url = (
        "https://github.com/frida/frida/releases/download/%s/"
        "frida-server-%s-android-%s.xz" % (version, version, arch)
    )
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    packed = RUNTIME_DIR / ("frida-server-%s.xz" % version)
    raw = RUNTIME_DIR / ("frida-server-%s" % version)
    if not raw.is_file():
        note("Mengunduh %s" % url)
        try:
            with urllib.request.urlopen(url, timeout=180) as response, open(packed, "wb") as target:
                target.write(response.read())
            with lzma.open(packed, "rb") as source, open(raw, "wb") as target:
                target.write(source.read())
            packed.unlink(missing_ok=True)
            ok("Berhasil diunduh dan diekstrak (%d byte)" % raw.stat().st_size)
        except Exception as exc:  # noqa: BLE001
            bad("Gagal mengunduh: %s" % exc)
            return False
    code, out, err = run([ADB, "-s", SERIAL, "push", str(raw), remote], timeout=180)
    if code != 0:
        bad("Gagal mengirim ke perangkat: %s" % (err or out))
        return False
    sh("shell", "chmod 755 %s" % remote, timeout=30)
    ok("Berhasil dikirim ke %s (%s / %s)" % (remote, abi, arch))
    return True


def run_envcheck(fix=False, prefetch=False, skip_device=False, serial=""):
    global ADB, SERIAL
    ADB = None
    SERIAL = None
    FAILS.clear()
    WARNS.clear()

    print("=" * 64)
    print("  Pemeriksaan Lingkungan Plan A%s" % (" (Mode Perbaikan Otomatis)" if fix else " (Hanya Periksa)"))
    print("=" * 64)

    check_python()
    check_pip_health()
    version = check_frida(fix)
    adb_path = find_adb()
    check_dirs()
    check_module()

    if skip_device:
        warn("Pemeriksaan perangkat dilewati (--skip-device)")
    elif adb_path and pick_device(fix, preferred_serial=serial.strip()):
        check_root()
        check_packages()
        if prefetch:
            prefetch_frida_server(version)
        elif version and not sh("shell", "ls /data/local/tmp/frida-server-%s 2>/dev/null" % version, timeout=20):
            note("Perangkat belum memiliki frida-server (akan diunduh otomatis saat skrip dijalankan pertama kali)")

    print("\n" + "=" * 64)
    if FAILS:
        print("  Gagal pada %d item:" % len(FAILS))
        for item in FAILS:
            print("   - %s" % item)
        print("\n  Perbaiki item di atas lalu jalankan pemeriksaan ini kembali hingga semua [OK].")
        return 1
    if WARNS:
        print("  Lulus, namun ada %d peringatan:" % len(WARNS))
        for item in WARNS:
            print("   - %s" % item)
    print("  Lingkungan siap. Langkah berikutnya: jalankan Cek Offer & Langganan (Read-Only).")
    return 0


# --------------------------------------------------------------------------- selftest

def run_selftest():
    print("=" * 64)
    print("  07 Uji Mandiri Offline (Tanpa Perangkat)")
    print("-" * 64)
    print("  Uji unit + kompilasi sintaks Python + integritas APK modul Billing")
    print("=" * 64)

    print("[1/3] Uji unit", flush=True)
    rc = subprocess.call([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=str(BASE))
    if rc != 0:
        print("\n  [X] Uji unit gagal; periksa kembali kode program.")
        return rc

    print("\n[2/3] Kompilasi sintaks Python", flush=True)
    py_files = sorted(str(p.relative_to(BASE)) for p in (BASE / "gtoolkit").glob("*.py"))
    rc = subprocess.call([sys.executable, "-m", "py_compile", *py_files], cwd=str(BASE))
    if rc != 0:
        print("\n  [X] Kompilasi sintaks gagal; lihat nama file dan nomor baris di atas.")
        return rc
    print("      [OK] Seluruh %d file Python berhasil dikompilasi" % len(py_files))

    print("\n[3/3] Integritas APK Modul Billing", flush=True)
    if not MODULE_APK.is_file():
        print("  [X] File tidak ditemukan: %s" % MODULE_APK)
        return 1
    try:
        with zipfile.ZipFile(MODULE_APK) as archive:
            broken = archive.testzip()
    except Exception as exc:  # noqa: BLE001
        print("  [X] APK tidak dapat dibaca: %s" % exc)
        return 1
    if broken:
        print("  [X] Berkas internal APK rusak: %s" % broken)
        return 1
    print("      [OK] modules/module_910.apk utuh (%d byte)" % MODULE_APK.stat().st_size)

    print("\n  [OK] Seluruh uji mandiri offline lulus. Untuk memeriksa perangkat, jalankan ./run_mumu.sh envcheck.")
    return 0


# --------------------------------------------------------------------------- cleanup

def run_cleanup():
    print("=" * 64)
    print("  99 Pembersihan & Reset Sementara")
    print("-" * 64)
    print("  Menghentikan proses frida di perangkat, menghapus library.db sementara, dan membersihkan cache lokal")
    print("  File status akun (multiline-ultra-report/*.json) TIDAK akan dihapus")
    print("=" * 64)

    adb = device.find_adb(exit_on_fail=False)
    if adb:
        code, out, _err = run([adb, "devices"], timeout=30)
        serials = []
        if code == 0:
            for line in out.splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "device":
                    serials.append(parts[0])
        if not serials:
            print("  [!] Tidak ada perangkat online terdeteksi, pembersihan sisi perangkat dilewati.")
        for serial in serials:
            print("  Perangkat %s" % serial)
            run([adb, "-s", serial, "shell", "ps -A | grep frida | awk '{print $2}' | xargs -r kill -9"], timeout=30)
            run([adb, "-s", serial, "shell", "rm -f /data/local/tmp/plan_a_library_live.db"], timeout=30)
            print("      [OK] Proses frida dihentikan dan library.db sementara dihapus")
    else:
        print("  [!] ADB tidak ditemukan; hanya membersihkan cache lokal.")

    print("\n  Pembersihan cache lokal:")
    for path in (BASE / "__pycache__", BASE / "gtoolkit" / "__pycache__", BASE / "tests" / "__pycache__"):
        shutil.rmtree(path, ignore_errors=True)
    target = REPORT_DIR / "library-live.db"
    if target.exists():
        target.unlink()
    print("      [OK] __pycache__ dan library-live.db lokal dibersihkan (cache .runtime tetap dipertahankan)")

    names = sorted(p.name for p in REPORT_DIR.glob("*.json")) if REPORT_DIR.is_dir() else []
    print("\n  File status yang dipertahankan: %s" % (", ".join(names) if names else "(tidak ada)"))
    print("\n  [OK] Pembersihan selesai.")
    return 0


# --------------------------------------------------------------------------- mumu-lang

def run_mumu_lang(android_locale="id-ID", host_lang="en", serial=""):
    print("=" * 64)
    print("  Pengaturan Bahasa MuMu Player (macOS & Android)")
    print("-" * 64)
    print("  Host macOS : %s | Android VM : %s" % (host_lang, android_locale))
    print("=" * 64)

    res = device.configure_mumu_language(
        android_locale=android_locale,
        host_lang=host_lang,
        preferred_serial=serial.strip() or None,
        lang="id",
    )

    if res["host_ok"] is not None:
        head("Bahasa Aplikasi MuMu (macOS)")
        if res["host_ok"]:
            ok(res["host_msg"])
        else:
            warn(res["host_msg"])

    if res["android_ok"] is not None:
        head("Bahasa Sistem Android MuMu")
        if res["android_ok"]:
            ok(res["android_msg"])
        else:
            warn(res["android_msg"])

    return 0 if res["ok"] else 1


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="Utilitas GToolkit (envcheck / mumu-lang / selftest / cleanup)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_env = sub.add_parser("envcheck", help="Pemeriksaan & perbaikan lingkungan")
    p_env.add_argument("--fix", action="store_true", help="Perbaiki otomatis item yang memungkinkan")
    p_env.add_argument("--prefetch-frida-server", action="store_true", help="Unduh awal frida-server")
    p_env.add_argument("--skip-device", action="store_true", help="Lewati pemeriksaan perangkat")
    p_env.add_argument("--serial", default="", help="Target serial ADB")

    p_lang = sub.add_parser("mumu-lang", help="Atur bahasa aplikasi MuMu macOS & sistem Android di dalam MuMu")
    p_lang.add_argument(
        "--android",
        default="id-ID",
        choices=("id-ID", "en-US", "zh-CN", "skip"),
        help="Bahasa sistem Android di dalam MuMu (default: id-ID)",
    )
    p_lang.add_argument(
        "--host",
        default="en",
        choices=("en", "zh-Hans", "zh-Hant", "ja", "ko", "skip"),
        help="Bahasa antarmuka aplikasi MuMu macOS (default: en)",
    )
    p_lang.add_argument("--serial", default="", help="Target serial ADB opsional")

    sub.add_parser("selftest", help="Uji mandiri offline")
    sub.add_parser("cleanup", help="Bersihkan proses Frida & cache lokal")

    args = parser.parse_args(argv)
    if args.command == "envcheck":
        return run_envcheck(
            fix=args.fix,
            prefetch=args.prefetch_frida_server,
            skip_device=args.skip_device,
            serial=args.serial,
        )
    if args.command == "mumu-lang":
        return run_mumu_lang(
            android_locale=args.android,
            host_lang=args.host,
            serial=args.serial,
        )
    if args.command == "selftest":
        return run_selftest()
    if args.command == "cleanup":
        return run_cleanup()
    return 1


if __name__ == "__main__":
    sys.exit(main())
