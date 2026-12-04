"""Fungsi lingkungan ADB, root, Frida, dan Google One yang diperlukan untuk Plan A."""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PKG = "com.google.android.apps.subscriptions.red"
VENDING = "com.android.vending"
ADB = None
SERIAL = None
FRIDA_PROCESS = None

ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", ""),
    r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMu\emulator\nemu\vmonitor\bin\adb_server.exe",
    r"C:\Program Files\Netease\MuMu\nx_main\adb.exe",
    r"C:\Program Files (x86)\Netease\MuMuPlayer-12.0\shell\adb.exe",
    "adb.exe", "adb",
    os.path.expanduser("~/Library/Android/sdk/platform-tools/adb"),
    "/opt/homebrew/bin/adb", "/usr/local/bin/adb", "/usr/bin/adb",
]


def find_adb():
    for candidate in ADB_CANDIDATES:
        if not candidate:
            continue
        if candidate in ("adb", "adb.exe") or Path(candidate).exists():
            try:
                subprocess.run([candidate, "version"], capture_output=True, timeout=5)
                return candidate
            except Exception:
                continue
    sys.exit("adb tidak ditemukan; silakan pasang Android platform-tools dan tambahkan ke PATH")


def sh(*args, timeout=60, check=False):
    command = [ADB] + (["-s", SERIAL] if SERIAL else []) + list(args)
    result = subprocess.run(command, capture_output=True, timeout=timeout)
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "ignore")[:300])
    return result.stdout.decode("utf-8", "ignore").strip()


def note(message):
    print("   %s" % message, flush=True)


def ok(message):
    print("   [OK] %s" % message, flush=True)


def warn(message):
    print("   [!] %s" % message, flush=True)


def pick_device():
    global SERIAL
    output = sh("devices")
    lines = [line for line in output.splitlines()[1:] if "\tdevice" in line]
    if not lines:
        for port in ("16384", "7555", "16416", "62001", "21503"):
            try:
                sh("connect", "127.0.0.1:%s" % port, timeout=10)
            except Exception:
                pass
            output = sh("devices")
            lines = [line for line in output.splitlines()[1:] if "\tdevice" in line]
            if lines:
                note("Terhubung ke emulator 127.0.0.1:%s" % port)
                break
    if not lines:
        sys.exit("Tidak ada perangkat yang terdeteksi; silakan jalankan MuMu dan aktifkan debugging ADB")
    SERIAL = lines[0].split("\t")[0]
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
        sys.exit("Perangkat tidak memiliki akses root; silakan aktifkan ROOT di pengaturan MuMu lalu mulai ulang")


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


def _download_fast(url, target_path, connections=8):
    """Unduh cepat dengan aria2c (jika ada), atau curl paralel multi-koneksi, dengan fallback curl/urllib."""
    import shutil
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor

    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Jika aria2c tersedia, gunakan multi-koneksi langsung
    aria2 = shutil.which("aria2c")
    if aria2:
        note("Mengunduh dengan aria2c (%d koneksi)..." % connections)
        res = subprocess.run([
            aria2, "-x", str(connections), "-s", str(connections),
            "-k", "1M", "--allow-overwrite=true", "--auto-file-renaming=false",
            "-d", str(target_path.parent), "-o", target_path.name, url,
        ])
        if res.returncode == 0 and target_path.is_file() and target_path.stat().st_size > 0:
            return

    # 2. Gunakan curl paralel (range download) jika curl tersedia dan server mendukung Range
    curl = shutil.which("curl")
    if curl:
        curl_base = [curl] if sys.platform == "win32" else [curl, "--http2"]
        try:
            head = subprocess.run(
                [*curl_base, "-sIL", url],
                capture_output=True, text=True, timeout=30,
            ).stdout
            size = 0
            ranges_ok = False
            for line in head.splitlines():
                low = line.lower().strip()
                if low.startswith("content-length:"):
                    try:
                        size = int(low.split(":", 1)[1].strip())
                    except ValueError:
                        pass
                elif low.startswith("accept-ranges:") and "bytes" in low:
                    ranges_ok = True
            if ranges_ok and size > 1024 * 1024:
                note("Mengunduh paralel (%d koneksi, %.1f MB)..." % (connections, size / (1024 * 1024)))
                chunk = (size + connections - 1) // connections
                parts = []

                def fetch_part(idx, start, end):
                    part_file = target_path.with_suffix(".part%d" % idx)
                    r = subprocess.run([
                        *curl_base, "-sSL", "--retry", "3",
                        "--range", "%d-%d" % (start, end),
                        "-o", str(part_file), url,
                    ], timeout=300)
                    if r.returncode != 0 or not part_file.is_file():
                        raise RuntimeError("Bagian %d gagal diunduh" % idx)
                    return idx, part_file

                with ThreadPoolExecutor(max_workers=connections) as pool:
                    futures = []
                    for i in range(connections):
                        start = i * chunk
                        end = min(size - 1, start + chunk - 1)
                        if start > end:
                            break
                        futures.append(pool.submit(fetch_part, i, start, end))
                    done_count = 0
                    for fut in futures:
                        parts.append(fut.result())
                        done_count += 1
                        note("Progres unduhan: %d/%d bagian selesai" % (done_count, len(futures)))

                parts.sort(key=lambda item: item[0])
                with open(target_path, "wb") as out:
                    for _, part_file in parts:
                        with open(part_file, "rb") as src:
                            shutil.copyfileobj(src, out)
                        part_file.unlink(missing_ok=True)
                if target_path.stat().st_size == size:
                    return
        except Exception as exc:
            warn("Unduhan paralel gagal (%s), beralih ke curl tunggal..." % exc)
            for leftover in target_path.parent.glob(target_path.stem + ".part*"):
                leftover.unlink(missing_ok=True)

        # Fallback: curl tunggal dengan resume dan progress bar
        note("Mengunduh dengan curl (mendukung resume)...")
        res = subprocess.run([*curl_base, "-L", "-C", "-", "--progress-bar", "-o", str(target_path), url])
        if res.returncode == 0 and target_path.is_file() and target_path.stat().st_size > 0:
            return

    # 3. Fallback terakhir: urllib dengan streaming
    note("Mengunduh %s" % url)
    with urllib.request.urlopen(url, timeout=300) as response, open(target_path, "wb") as target:
        shutil.copyfileobj(response, target)


def ensure_frida_server(port=27042):
    """Menggunakan versi yang sama persis dengan host, dan menjaga layanan tetap aktif melalui sesi ADB persisten."""
    global FRIDA_PROCESS
    stop_frida_server()
    try:
        import frida
        version = frida.__version__
    except Exception:
        sys.exit("Frida belum terpasang di komputer; silakan jalankan pip install -r requirements.txt terlebih dahulu")
    if int(version.split(".")[0]) >= 17:
        sys.exit(
            "Frida %s tidak didukung (Frida 17+ menghapus global Java bridge). "
            "Jalankan: pip install \"frida>=16,<17\"" % version
        )
    remote = "/data/local/tmp/frida-server-%s" % version
    if not sh("shell", "ls %s 2>/dev/null" % remote):
        abi = sh("shell", "getprop ro.product.cpu.abi") or "arm64-v8a"
        arch = {
            "arm64-v8a": "arm64", "armeabi-v7a": "arm", "armeabi": "arm",
            "x86_64": "x86_64", "x86": "x86",
        }.get(abi, "arm64")
        import lzma
        cache_dir = Path(__file__).resolve().parent / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        raw = cache_dir / ("frida-server-%s-android-%s" % (version, arch))
        if not (raw.is_file() and raw.stat().st_size > 0):
            url = (
                "https://github.com/frida/frida/releases/download/%s/"
                "frida-server-%s-android-%s.xz" % (version, version, arch)
            )
            packed = cache_dir / ("frida-server-%s-android-%s.xz" % (version, arch))
            _download_fast(url, packed, connections=8)
            note("Mengekstrak %s ..." % packed.name)
            with lzma.open(packed, "rb") as source, open(raw, "wb") as target:
                import shutil
                shutil.copyfileobj(source, target)
            packed.unlink(missing_ok=True)
            ok("Tersimpan di cache lokal: %s" % raw)
        else:
            ok("Menggunakan cache lokal: %s" % raw.name)
        note("Mengirim frida-server ke perangkat...")
        sh("push", str(raw), remote, timeout=180, check=True)
        sh("shell", "chmod 755 %s" % remote, check=True)
    command = [ADB] + (["-s", SERIAL] if SERIAL else []) + [
        "shell", "%s -l 0.0.0.0:%d" % (remote, port),
    ]
    FRIDA_PROCESS = subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        if ":%d" % port in sh("shell", "ss -ltnp | grep %d" % port):
            ok("frida-server %s aktif pada port %d" % (version, port))
            return
        if FRIDA_PROCESS.poll() is not None:
            break
        time.sleep(0.5)
    stop_frida_server()
    sys.exit("Gagal menjalankan frida-server; silakan periksa akses root dan status port perangkat")


def ensure_vending():
    if sh("shell", "pidof %s" % VENDING):
        return
    sh("shell", "monkey -p %s -c android.intent.category.LAUNCHER 1" % VENDING, timeout=30)
    for _ in range(20):
        time.sleep(1)
        if sh("shell", "pidof %s" % VENDING):
            time.sleep(2)
            return
    warn("Play Store belum berjalan; silakan buka Play Store secara manual lalu coba lagi")


def ensure_network():
    proxy = sh("shell", "settings get global http_proxy")
    if proxy and proxy not in ("null", ":0"):
        sh("shell", "settings put global http_proxy :0")
        warn("Proxy perangkat telah dibersihkan (sebelumnya %s)" % proxy)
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
