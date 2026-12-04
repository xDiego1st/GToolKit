"""Fungsi manajemen perangkat (ADB, MuMu Player, ROOT, Frida, dan Google One) untuk Plan A."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

PKG = "com.google.android.apps.subscriptions.red"
VENDING = "com.android.vending"
ADB = None
SERIAL = None
PREFERRED_SERIAL = os.environ.get("ADB_SERIAL", "").strip() or None
FRIDA_PROCESS = None

MUMU_PORTS = ("16384", "16416", "16448", "7555", "5555", "62001", "21503")

MUMU_MAC_BUNDLES = (
    "com.netease.mumu.nemux",
    "com.netease.mumu.nemux.emulator",
)

ANDROID_LOCALE_PRESETS = {
    "id-ID": ("id", "ID", "id-ID,en-US"),
    "en-US": ("en", "US", "en-US"),
    "zh-CN": ("zh", "CN", "zh-CN"),
}

MUMU_HOST_LANGS = ("en", "zh-Hans", "zh-Hant", "ja", "ko")

ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", ""),
    os.path.expanduser("~/Library/Android/sdk/platform-tools/adb"),
    "/opt/homebrew/bin/adb",
    "/usr/local/bin/adb",
    "/usr/bin/adb",
    r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMu\emulator\nemu\vmonitor\bin\adb_server.exe",
    r"C:\Program Files\Netease\MuMu\nx_main\adb.exe",
    r"C:\Program Files (x86)\Netease\MuMuPlayer-12.0\shell\adb.exe",
    "adb.exe",
    "adb",
]

MUMUTOOL_CANDIDATES = [
    os.environ.get("MUMUTOOL_PATH", ""),
    "/Applications/MuMuPlayer.app/Contents/MacOS/mumutool",
    "/Applications/MuMuPlayerPro.app/Contents/MacOS/mumutool",
    os.path.expanduser("~/Applications/MuMuPlayer.app/Contents/MacOS/mumutool"),
]


def find_adb(exit_on_fail=True):
    which = shutil.which("adb")
    candidates = ([which] if which else []) + list(ADB_CANDIDATES)
    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        if candidate in ("adb", "adb.exe") or Path(candidate).exists():
            try:
                proc = subprocess.run(
                    [candidate, "version"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    timeout=5,
                )
                if proc.returncode == 0:
                    return candidate
            except Exception:
                continue
    if exit_on_fail:
        sys.exit("ADB tidak ditemukan. Silakan pasang Android platform-tools dan tambahkan ke PATH.")
    return ""


def find_mumutool():
    for candidate in MUMUTOOL_CANDIDATES:
        if candidate and Path(candidate).is_file():
            return candidate
    return ""


def discover_mumu_instances():
    """Membaca daftar instance MuMu Player yang aktif/tersedia melalui mumutool (macOS)."""
    tool = find_mumutool()
    if not tool:
        return []
    try:
        proc = subprocess.run(
            [tool, "info", "all"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=10,
        )
        if proc.returncode != 0:
            return []
        raw = proc.stdout.decode("utf-8", "ignore").strip()
        if not raw:
            return []
        payload = json.loads(raw)
    except Exception:
        return []

    results = (payload.get("return") or {}).get("results") or []
    instances = []
    for item in results:
        if not isinstance(item, dict):
            continue
        port = item.get("adb_port")
        serial = f"127.0.0.1:{port}" if port else ""
        instances.append({
            "index": item.get("index", 0),
            "name": item.get("name") or f"MuMu #{item.get('index', 0)}",
            "adb_port": int(port) if port else None,
            "serial": serial,
            "state": item.get("state") or "unknown",
            "pid": item.get("pid"),
        })
    return instances


def sh(*args, timeout=60, check=False):
    command = [ADB] + (["-s", SERIAL] if SERIAL else []) + list(args)
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "ignore")[:300])
    return result.stdout.decode("utf-8", "ignore").strip()


def _adb_raw(adb_path, *args, timeout=15):
    try:
        result = subprocess.run(
            [adb_path, *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout.decode("utf-8", "ignore").strip(), result.stderr.decode("utf-8", "ignore").strip()
    except Exception as exc:
        return 1, "", str(exc)


def list_adb_devices(adb_path=None):
    """Mengembalikan daftar perangkat ADB aktif dengan metadata model/produk."""
    adb = adb_path or ADB or find_adb(exit_on_fail=False)
    if not adb:
        return []
    code, out, _ = _adb_raw(adb, "devices", "-l", timeout=15)
    if code != 0:
        return []
    devices = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 2:
            continue
        serial, state = parts[0], parts[1]
        meta = {}
        for token in parts[2:]:
            if ":" in token:
                k, v = token.split(":", 1)
                meta[k] = v
        devices.append({
            "serial": serial,
            "state": state,
            "model": meta.get("model", ""),
            "product": meta.get("product", ""),
            "device": meta.get("device", ""),
            "is_mumu": serial.startswith("127.0.0.1:"),
        })
    return devices


def connect_mumu_adb(port=None, adb_path=None, lang="id"):
    """Menghubungkan ADB ke MuMu Player secara cepat tanpa looping panjang."""
    en = (lang == "en")
    adb = adb_path or ADB or find_adb(exit_on_fail=False)
    if not adb:
        msg = (
            "ADB not found. Please install Android platform-tools first."
            if en else
            "ADB tidak ditemukan. Pasang Android platform-tools terlebih dahulu."
        )
        return False, msg, ""

    _adb_raw(adb, "start-server", timeout=10)
    instances = discover_mumu_instances()
    running_ports = [
        str(inst["adb_port"])
        for inst in instances
        if inst.get("state") == "running" and inst.get("adb_port")
    ]

    ports = []
    custom_port = str(port).strip() if port else ""
    if custom_port:
        ports.append(custom_port)
    for p in running_ports:
        if p not in ports:
            ports.append(p)

    # Jika mumutool tersedia namun semua instance MuMu sedang berhenti dan tidak ada port custom lain,
    # langsung beri info jelas tanpa scan port mati.
    if not ports:
        if instances and not running_ports:
            stopped_names = ", ".join(
                f"{i.get('name', 'MuMu')} (#{i.get('index', 0)})" for i in instances
            )
            msg = (
                f"MuMu Player detected ({stopped_names}) but currently stopped. Start MuMu Player then click Connect."
                if en else
                f"MuMu Player terdeteksi ({stopped_names}) namun sedang berhenti (stopped). "
                "Nyalakan MuMu Player lalu klik Sambung."
            )
            return False, msg, ""
        ports.extend(("16384", "16416", "7555", "5555"))

    existing_devices = list_adb_devices(adb)
    existing_states = {d["serial"]: d["state"] for d in existing_devices}

    for candidate_port in ports:
        target = candidate_port if ":" in candidate_port else f"127.0.0.1:{candidate_port}"
        if existing_states.get(target) == "device":
            msg = (
                f"Already connected to MuMu Player ({target})"
                if en else
                f"Sudah terhubung ke MuMu Player ({target})"
            )
            return True, msg, target
        if existing_states.get(target) == "offline":
            _adb_raw(adb, "disconnect", target, timeout=4)
        code, out, err = _adb_raw(adb, "connect", target, timeout=4)
        combined = f"{out} {err}".lower()
        if code == 0 and ("connected to" in combined or "already connected" in combined):
            online = [d["serial"] for d in list_adb_devices(adb) if d["state"] == "device"]
            if target in online:
                msg = (
                    f"Connected to MuMu Player ({target})"
                    if en else
                    f"Berhasil terhubung ke MuMu Player ({target})"
                )
                return True, msg, target

    online = [d["serial"] for d in list_adb_devices(adb) if d["state"] == "device"]
    if online:
        msg = (
            f"Connected to active device ({online[0]})"
            if en else
            f"Terhubung ke perangkat aktif ({online[0]})"
        )
        return True, msg, online[0]
    stopped = [inst for inst in instances if inst.get("state") != "running"]
    if stopped:
        names = ", ".join(f"{i.get('name', 'MuMu')} (#{i.get('index', 0)})" for i in stopped)
        msg = (
            f"MuMu Player detected ({names}) but currently stopped. Start MuMu Player then click Connect."
            if en else
            f"MuMu Player terdeteksi ({names}) namun sedang berhenti (stopped). "
            "Nyalakan MuMu Player lalu klik Sambung."
        )
        return False, msg, ""
    msg = (
        "Failed to connect to MuMu Player. Make sure MuMu Player is running with ADB Debugging enabled."
        if en else
        "Gagal terhubung ke MuMu Player. Pastikan MuMu Player berjalan dan Debugging ADB aktif."
    )
    return False, msg, ""


def inspect_adb_status(preferred_serial=None, auto_connect_mumu=False, lang="id"):
    """Mengambil ringkasan status MuMu Player & ADB untuk tampilan TUI."""
    en = (lang == "en")
    adb = find_adb(exit_on_fail=False)
    instances = discover_mumu_instances()
    status = {
        "adb_path": adb,
        "connected": False,
        "serial": "",
        "model": "",
        "android_version": "",
        "abi": "",
        "locale": "",
        "host_lang": get_mumu_host_language(),
        "root": False,
        "has_play": False,
        "has_g1": False,
        "mumu_instances": instances,
        "devices": [],
        "message": "",
    }
    if not adb:
        status["message"] = "ADB not found" if en else "ADB tidak ditemukan"
        return status

    if auto_connect_mumu:
        _, msg, connected_serial = connect_mumu_adb(adb_path=adb, lang=lang)
        status["message"] = msg
        if connected_serial and not preferred_serial:
            preferred_serial = connected_serial

    devices = list_adb_devices(adb)
    online = [d for d in devices if d["state"] == "device"]
    status["devices"] = online

    if not online:
        if not status["message"]:
            status["message"] = "No ADB device connected" if en else "Belum ada perangkat ADB terhubung"
        return status

    mumu_ports = {f"127.0.0.1:{inst['adb_port']}" for inst in instances if inst.get("adb_port")}
    chosen = None
    if preferred_serial:
        for d in online:
            if d["serial"] == preferred_serial:
                chosen = d
                break
    if not chosen:
        for d in online:
            if d["serial"] in mumu_ports:
                chosen = d
                break
    if not chosen:
        for d in online:
            if d["serial"].startswith("127.0.0.1:"):
                chosen = d
                break
    if not chosen:
        chosen = online[0]

    serial = chosen["serial"]
    status["connected"] = True
    status["serial"] = serial
    status["model"] = chosen.get("model") or serial

    code, out, _ = _adb_raw(
        adb,
        "-s",
        serial,
        "shell",
        (
            "id; echo __SEP__; "
            "getprop ro.build.version.release; echo __SEP__; "
            "getprop ro.product.cpu.abi; echo __SEP__; "
            "pm list packages; echo __SEP__; "
            "getprop persist.sys.locale; echo __SEP__; "
            "getprop ro.product.locale"
        ),
        timeout=15,
    )
    if code == 0 and "__SEP__" in out:
        parts = [p.strip() for p in out.split("__SEP__")]
        if len(parts) >= 4:
            uid_out, rel_out, abi_out, pkg_out = parts[:4]
            status["root"] = "uid=0" in uid_out
            if not status["root"]:
                c2, su_out, _ = _adb_raw(adb, "-s", serial, "shell", "su -c id", timeout=10)
                status["root"] = c2 == 0 and "uid=0" in su_out
            status["android_version"] = rel_out
            status["abi"] = abi_out
            status["has_play"] = VENDING in pkg_out
            status["has_g1"] = PKG in pkg_out
        if len(parts) >= 6:
            persist_loc, prod_loc = parts[4], parts[5]
            status["locale"] = (persist_loc or prod_loc or "").strip()
    if not status["message"]:
        status["message"] = f"Connected to {serial}" if en else f"Terhubung ke {serial}"
    return status


def note(message):
    print("   %s" % message, flush=True)


def ok(message):
    print("   [OK] %s" % message, flush=True)


def warn(message):
    print("   [!] %s" % message, flush=True)


def pick_device(preferred_serial=None):
    global SERIAL
    target_preferred = (preferred_serial or PREFERRED_SERIAL or "").strip()

    # Pastikan instance MuMu Player yang sedang berjalan otomatis tersambung via ADB
    instances = discover_mumu_instances()
    running_mumu_serials = [
        inst["serial"]
        for inst in instances
        if inst.get("state") == "running" and inst.get("serial")
    ]

    output = sh("devices")
    online = [line.split("\t")[0] for line in output.splitlines()[1:] if "\tdevice" in line]

    if target_preferred and target_preferred not in online and ":" in target_preferred:
        try:
            sh("connect", target_preferred, timeout=10)
            output = sh("devices")
            online = [line.split("\t")[0] for line in output.splitlines()[1:] if "\tdevice" in line]
        except Exception:
            pass

    for mumu_serial in running_mumu_serials:
        if mumu_serial not in online:
            try:
                sh("connect", mumu_serial, timeout=10)
                note("Menghubungkan otomatis ke MuMu Player %s" % mumu_serial)
            except Exception:
                pass
    if running_mumu_serials:
        output = sh("devices")
        online = [line.split("\t")[0] for line in output.splitlines()[1:] if "\tdevice" in line]

    if not online:
        for port in MUMU_PORTS:
            try:
                sh("connect", "127.0.0.1:%s" % port, timeout=10)
            except Exception:
                pass
            output = sh("devices")
            online = [line.split("\t")[0] for line in output.splitlines()[1:] if "\tdevice" in line]
            if online:
                note("Terhubung ke emulator MuMu 127.0.0.1:%s" % port)
                break

    if not online:
        sys.exit("Perangkat tidak terdeteksi. Jalankan MuMu Player dan aktifkan Debugging ADB.")

    if target_preferred and target_preferred in online:
        SERIAL = target_preferred
    else:
        mumu_match = next((s for s in online if s in running_mumu_serials), None)
        tcp_match = next((s for s in online if s.startswith("127.0.0.1:")), None)
        SERIAL = mumu_match or tcp_match or online[0]
    ok("Perangkat terhubung: %s" % SERIAL)


def ensure_root():
    def current_id():
        try:
            return sh("shell", "id", timeout=15)
        except Exception:
            return ""

    uid = current_id()
    if "uid=0" not in uid:
        try:
            sh("root", timeout=20)
            time.sleep(2)
            uid = current_id()
        except Exception:
            pass
    if "uid=0" not in uid:
        try:
            uid = sh("shell", "su -c id", timeout=15)
        except Exception:
            uid = ""
    if "uid=0" not in uid:
        sys.exit("Perangkat belum memiliki akses ROOT. Aktifkan ROOT di pengaturan MuMu Player lalu mulai ulang.")


def kill_frida_processes():
    sh("shell", "ps -A | grep frida | awk '{print $2}' | xargs -r kill -9")


def stop_frida_server():
    global FRIDA_PROCESS
    if FRIDA_PROCESS and FRIDA_PROCESS.poll() is None:
        try:
            FRIDA_PROCESS.terminate()
            FRIDA_PROCESS.wait(timeout=3)
        except Exception:
            try:
                FRIDA_PROCESS.kill()
            except Exception:
                pass
    FRIDA_PROCESS = None
    kill_frida_processes()


def ensure_frida_server(port=27042):
    """Menggunakan versi yang sama persis dengan host dan menjaga sesi ADB tetap aktif."""
    global FRIDA_PROCESS
    stop_frida_server()
    try:
        import frida
        version = frida.__version__
    except Exception:
        sys.exit("Frida belum terpasang di komputer. Jalankan: pip install -r requirements.txt")
    remote = "/data/local/tmp/frida-server-%s" % version
    if not sh("shell", "ls %s 2>/dev/null" % remote):
        abi = sh("shell", "getprop ro.product.cpu.abi") or "arm64-v8a"
        arch = {
            "arm64-v8a": "arm64", "armeabi-v7a": "arm", "armeabi": "arm",
            "x86_64": "x86_64", "x86": "x86",
        }.get(abi, "arm64")
        import lzma
        import urllib.request
        url = (
            "https://github.com/frida/frida/releases/download/%s/"
            "frida-server-%s-android-%s.xz" % (version, version, arch)
        )
        note("Mengunduh %s" % url)
        packed = Path(tempfile.gettempdir()) / "plan-a-frida-server.xz"
        raw = Path(tempfile.gettempdir()) / "plan-a-frida-server"
        with urllib.request.urlopen(url, timeout=120) as response, open(packed, "wb") as target:
            target.write(response.read())
        with lzma.open(packed, "rb") as source, open(raw, "wb") as target:
            target.write(source.read())
        sh("push", str(raw), remote, timeout=180, check=True)
        sh("shell", "chmod 755 %s" % remote, check=True)
    command = [ADB] + (["-s", SERIAL] if SERIAL else []) + [
        "shell", "%s -l 0.0.0.0:%d" % (remote, port),
    ]
    FRIDA_PROCESS = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        if ":%d" % port in sh("shell", "ss -ltnp | grep %d" % port):
            ok("frida-server %s aktif di port %d" % (version, port))
            return
        if FRIDA_PROCESS.poll() is not None:
            break
        time.sleep(0.5)
    stop_frida_server()
    sys.exit("Gagal menjalankan frida-server. Periksa akses root dan status port perangkat.")


def ensure_vending():
    if sh("shell", "pidof %s" % VENDING):
        return
    sh("shell", "monkey -p %s -c android.intent.category.LAUNCHER 1" % VENDING, timeout=30)
    for _ in range(20):
        time.sleep(1)
        if sh("shell", "pidof %s" % VENDING):
            time.sleep(2)
            return
    warn("Google Play Store belum berjalan. Silakan buka Play Store secara manual lalu coba lagi.")


def ensure_network():
    proxy = sh("shell", "settings get global http_proxy")
    if proxy and proxy not in ("null", ":0"):
        sh("shell", "settings put global http_proxy :0")
        warn("Proxy perangkat dibersihkan (sebelumnya: %s)" % proxy)
    for package in ("com.github.metacubex.clash.meta", "com.github.kr328.clash"):
        if sh("shell", "pm list packages | grep -q %s && echo yes" % package):
            sh("shell", "am force-stop %s" % package)
            warn("Menghentikan sementara %s" % package)


def launch_app():
    sh("shell", "am force-stop %s" % PKG)
    time.sleep(1)
    sh("shell", "monkey -p %s -c android.intent.category.LAUNCHER 1" % PKG)
    for attempt in range(25):
        time.sleep(1)
        pid = sh("shell", "pidof %s" % PKG)
        if pid.strip().isdigit():
            if attempt >= 3:
                time.sleep(2)
            return int(pid)
    sh("shell", "am start -n %s/%s.LauncherActivity" % (PKG, PKG))
    for _ in range(10):
        time.sleep(1)
        pid = sh("shell", "pidof %s" % PKG)
        if pid.strip().isdigit():
            time.sleep(2)
            return int(pid)
    return 0


# --------------------------------------------------------------------------- MuMu Language Controls

def get_mumu_host_language():
    """Membaca pengaturan AppleLanguages MuMuPlayer pada macOS."""
    if sys.platform != "darwin":
        return "n/a"
    try:
        proc = subprocess.run(
            ["/usr/bin/defaults", "read", MUMU_MAC_BUNDLES[0], "AppleLanguages"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=5,
        )
        if proc.returncode != 0:
            return "default (zh-Hans)"
        out = proc.stdout.decode("utf-8", "ignore")
        for line in out.splitlines():
            token = line.strip().strip('",()')
            if token and token not in ("(", ")"):
                return token
    except Exception:
        pass
    return "default (zh-Hans)"


def set_mumu_host_language(lang_code="en", lang="id"):
    """Mengatur bahasa antarmuka aplikasi MuMuPlayer & MuMuEmulator di macOS (AppleLanguages)."""
    en = (lang == "en")
    if sys.platform != "darwin":
        msg = (
            "MuMu host app language setting is macOS-only."
            if en else
            "Pengaturan bahasa aplikasi host MuMu khusus macOS."
        )
        return False, msg

    code = (lang_code or "en").strip()
    if code not in MUMU_HOST_LANGS:
        msg = (
            f"Unsupported MuMu host language: {code}"
            if en else
            f"Bahasa aplikasi MuMu tidak didukung: {code}"
        )
        return False, msg

    errors = []
    for bundle in MUMU_MAC_BUNDLES:
        try:
            proc = subprocess.run(
                ["/usr/bin/defaults", "write", bundle, "AppleLanguages", "-array", code],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=8,
            )
            if proc.returncode != 0:
                err = proc.stderr.decode("utf-8", "ignore").strip()
                errors.append(f"{bundle}: {err or proc.returncode}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{bundle}: {exc}")

    if errors:
        joined = "; ".join(errors)
        msg = (
            f"Failed to set MuMu macOS language: {joined}"
            if en else
            f"Gagal mengatur bahasa MuMu macOS: {joined}"
        )
        return False, msg

    app_running = False
    try:
        pg = subprocess.run(
            ["/usr/bin/pgrep", "-x", "MuMuPlayer"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=5,
        )
        app_running = (pg.returncode == 0)
    except Exception:
        pass

    if app_running:
        msg = (
            f"MuMu Player macOS language set to '{code}'. Restart the MuMuPlayer app window to apply to menus."
            if en else
            f"Bahasa aplikasi MuMu Player macOS diatur ke '{code}'. Mulai ulang jendela MuMuPlayer agar menu berubah."
        )
    else:
        msg = (
            f"MuMu Player macOS language set to '{code}'. It will apply on next MuMuPlayer launch."
            if en else
            f"Bahasa aplikasi MuMu Player macOS diatur ke '{code}'. Akan langsung berlaku saat MuMuPlayer dibuka."
        )
    return True, msg


def _parse_android_locale(locale_tag):
    clean = (locale_tag or "id-ID").strip().replace("_", "-")
    if clean in ANDROID_LOCALE_PRESETS:
        return clean, ANDROID_LOCALE_PRESETS[clean]
    m = re.fullmatch(r"([a-zA-Z]{2,3})(?:-([a-zA-Z]{2}))?", clean)
    if not m:
        raise ValueError(f"Format locale Android tidak valid: {locale_tag}")
    lpart = m.group(1).lower()
    cpart = (m.group(2) or "").upper()
    primary = f"{lpart}-{cpart}" if cpart else lpart
    fallback_list = f"{primary},en-US" if primary != "en-US" else "en-US"
    return primary, (lpart, cpart, fallback_list)


def set_mumu_android_language(locale_tag="id-ID", preferred_serial=None, lang="id"):
    """Mengubah bahasa sistem Android di dalam emulator MuMu Player secara persisten & live (ADB Root / Frida)."""
    global ADB, SERIAL
    en = (lang == "en")
    try:
        primary, (lang_part, country_part, locale_list) = _parse_android_locale(locale_tag)
    except ValueError as exc:
        return False, str(exc)

    adb = find_adb(exit_on_fail=False)
    if not adb:
        msg = (
            "ADB not found. Install Android platform-tools first."
            if en else
            "ADB tidak ditemukan. Pasang Android platform-tools terlebih dahulu."
        )
        return False, msg

    pref = (preferred_serial or PREFERRED_SERIAL or "").strip()
    connect_port = pref if pref and ":" in pref else None
    connect_mumu_adb(port=connect_port, adb_path=adb, lang=lang)

    online = [d["serial"] for d in list_adb_devices(adb) if d["state"] == "device"]
    if not online:
        msg = (
            "No running MuMu Android device detected. Start MuMu Player first to change Android system language."
            if en else
            "Belum ada perangkat Android MuMu yang aktif. Nyalakan MuMu Player terlebih dahulu untuk mengubah bahasa Android."
        )
        return False, msg

    if pref and pref in online:
        serial = pref
    else:
        tcp = next((s for s in online if s.startswith("127.0.0.1:")), None)
        serial = tcp or online[0]

    # Cek dan siapkan akses root pada perangkat
    _, uid_out, _ = _adb_raw(adb, "-s", serial, "shell", "id", timeout=10)
    direct_root = "uid=0" in uid_out
    if not direct_root:
        _adb_raw(adb, "-s", serial, "root", timeout=15)
        time.sleep(1.5)
        _, uid_out, _ = _adb_raw(adb, "-s", serial, "shell", "id", timeout=10)
        direct_root = "uid=0" in uid_out

    use_su = False
    if not direct_root:
        c_su, su_out, _ = _adb_raw(adb, "-s", serial, "shell", "su -c id", timeout=10)
        if c_su == 0 and "uid=0" in su_out:
            use_su = True
        else:
            msg = (
                f"Device {serial} lacks ROOT access. Enable ROOT in MuMu Player settings and restart."
                if en else
                f"Perangkat {serial} belum memiliki akses ROOT. Aktifkan ROOT di pengaturan MuMu Player lalu mulai ulang."
            )
            return False, msg

    def _root_shell(cmd_str, timeout=20):
        if use_su:
            escaped = cmd_str.replace("'", "'\"'\"'")
            return _adb_raw(adb, "-s", serial, "shell", f"su -c '{escaped}'", timeout=timeout)
        return _adb_raw(adb, "-s", serial, "shell", cmd_str, timeout=timeout)

    # 1. Simpan properti & pengaturan locale secara persisten
    persist_cmds = [
        f"setprop persist.sys.locale {primary}",
        f"setprop persist.sys.language {lang_part}",
    ]
    if country_part:
        persist_cmds.append(f"setprop persist.sys.country {country_part}")
    persist_cmds.append(f"settings put system system_locales {locale_list}")
    code_p, _, err_p = _root_shell("; ".join(persist_cmds), timeout=20)
    if code_p != 0:
        msg = (
            f"Failed to write Android locale properties on {serial}: {err_p}"
            if en else
            f"Gagal menulis pengaturan locale Android pada {serial}: {err_p}"
        )
        return False, msg

    # 2. Terapkan langsung (live) tanpa reboot VM
    live_applied = False
    _, has_cmd_locale, _ = _root_shell("cmd -l 2>/dev/null | grep -q '^  locale$' && echo yes", timeout=10)
    if has_cmd_locale.strip() == "yes":
        c_live, _, _ = _root_shell(f"cmd locale set-system-locales {locale_list}", timeout=15)
        if c_live == 0:
            live_applied = True

    if not live_applied:
        # Android 12 (MuMu Player 12): panggil LocalePicker.updateLocales() langsung melalui Frida pada com.android.settings
        prev_adb, prev_serial = ADB, SERIAL
        session = None
        try:
            import frida

            ADB = adb
            SERIAL = serial
            ensure_frida_server(27042)
            _adb_raw(adb, "-s", serial, "forward", "tcp:27042", "tcp:27042", timeout=10)

            _, pid_out, _ = _adb_raw(adb, "-s", serial, "shell", "pidof com.android.settings", timeout=10)
            pid = int(pid_out.split()[0]) if pid_out.strip() and pid_out.split()[0].isdigit() else 0
            if not pid:
                _adb_raw(adb, "-s", serial, "shell", "am start -a android.settings.SETTINGS", timeout=10)
                for _ in range(16):
                    time.sleep(0.5)
                    _, pid_out, _ = _adb_raw(adb, "-s", serial, "shell", "pidof com.android.settings", timeout=10)
                    if pid_out.strip() and pid_out.split()[0].isdigit():
                        pid = int(pid_out.split()[0])
                        break

            if pid:
                dev = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
                session = dev.attach(pid)
                done = threading.Event()
                result_holder = {"ok": False}

                def _on_msg(message, _data):
                    if message.get("type") == "send" and isinstance(message.get("payload"), dict):
                        result_holder["ok"] = bool(message["payload"].get("ok"))
                        done.set()

                js = (
                    "Java.perform(function () {"
                    "  try {"
                    "    var LocaleList = Java.use('android.os.LocaleList');"
                    "    var LocalePicker = Java.use('com.android.internal.app.LocalePicker');"
                    f"    LocalePicker.updateLocales(LocaleList.forLanguageTags('{locale_list}'));"
                    "    send({ok: true});"
                    "  } catch (e) { send({ok: false, err: String(e)}); }"
                    "});"
                )
                script = session.create_script(js)
                script.on("message", _on_msg)
                script.load()
                done.wait(timeout=6)
                if result_holder["ok"]:
                    live_applied = True
                _adb_raw(adb, "-s", serial, "shell", "input keyevent 3", timeout=5)
        except Exception:
            pass
        finally:
            if session is not None:
                try:
                    session.detach()
                except Exception:
                    pass
            ADB, SERIAL = prev_adb, prev_serial

    # Muat ulang Play Store & Google One agar langsung memakai bahasa baru
    _root_shell(f"am force-stop {VENDING}; am force-stop {PKG}", timeout=15)

    if live_applied:
        msg = (
            f"MuMu Android ({serial}) language switched live to '{primary}' (Play Store & Google One reloaded)."
            if en else
            f"Bahasa Android MuMu ({serial}) langsung diubah ke '{primary}' (Play Store & Google One dimuat ulang)."
        )
    else:
        msg = (
            f"MuMu Android ({serial}) locale saved as '{primary}'. Restart the Android VM if system menus have not refreshed yet."
            if en else
            f"Locale Android MuMu ({serial}) disimpan ke '{primary}'. Mulai ulang Android VM bila menu sistem belum berubah."
        )
    return True, msg


def configure_mumu_language(android_locale="id-ID", host_lang="en", preferred_serial=None, lang="id"):
    """Mengatur bahasa aplikasi MuMu Player macOS dan/atau bahasa sistem Android di dalam MuMu."""
    result = {
        "ok": True,
        "host_ok": None,
        "host_msg": "",
        "android_ok": None,
        "android_msg": "",
    }
    if host_lang and host_lang != "skip":
        h_ok, h_msg = set_mumu_host_language(lang_code=host_lang, lang=lang)
        result["host_ok"] = h_ok
        result["host_msg"] = h_msg
        if not h_ok:
            result["ok"] = False

    if android_locale and android_locale != "skip":
        a_ok, a_msg = set_mumu_android_language(
            locale_tag=android_locale,
            preferred_serial=preferred_serial,
            lang=lang,
        )
        result["android_ok"] = a_ok
        result["android_msg"] = a_msg
        if not a_ok:
            result["ok"] = False

    return result
