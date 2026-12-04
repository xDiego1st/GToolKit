# ✦ GToolKit (Pro) — Google AI Pro Free Trial Stacking

🌐 **Bahasa / Language:** [**🇮🇩 Bahasa Indonesia**](README.md) · **🇬🇧 English**

[Key Features](#key-features) · [Prerequisites](#1-prerequisites) · [Installation & Quick Start](#2-installation--quick-start) · [How It Works](#3-how-it-works--test-results) · [TUI Dashboard Guide](#4-tui-dashboard--keyboard-shortcuts) · [CLI & Launcher Scripts](#5-cli--quick-launchers) · [Verified SKUs & Management](#6-verified-trial-skus--subscription-management) · [Troubleshooting](#7-troubleshooting) · [Project Structure](#8-project-structure)

**GToolKit (`pro` branch)** is a modern **Textual** TUI and CLI utility that scans all available **Google AI Pro** free trial offers on a Google account, sorts them by duration (shortest first, longest last), and loads all of them into a **single Google Play Billing 9.1.0 checkout sheet** for **US$0.00 due today**.

> [!IMPORTANT]
> **Account & Network Requirements:** The target Google account **must have no active Google One subscription**, and your internet connection must remain stable (using a matching region VPN such as **USA WireGuard** is recommended). **Do NOT disconnect your network during the ~15 seconds of "Processing"**, or the order will be voided.

> [!CAUTION]
> **Safety Boundary — Not an official Google tool.** This utility **only builds Billing 9.1.0 `BillingFlowParams` and opens the Google Play checkout sheet on your emulator; it NEVER clicks Subscribe automatically**. Always verify **Today's total = US$0.00** on the Play checkout screen before tapping **[Subscribe]** manually, and cancel each trial before its renewal date so you are not billed ($19.99/month).

> [!TIP]
> `./run_tui.sh` (macOS/Linux) and `Buka_TUI.bat` (Windows) automatically manage the local `.venv` virtual environment and install `frida`, `textual`, and `rich` from `requirements.txt`. `frida-server` downloads use **8 parallel connections** and are cached locally in `_plan_a_lib/cache/`.

---

## Key Features

- **Modern *Cyber-Slate* Textual TUI (`pro_trials_tui.py`)** — Responsive GToolKit-style dashboard with device & SKU telemetry cards, left sidebar workflow checklist, live status card with spinner/timer, and color-coded realtime technical log.
- **Automatic Free Trial Discovery & Stacking (`US$0.00`)** — Queries 19 candidate Google AI Pro SKUs, filters genuine free trials (`phases[0].micros == 0`), sorts shortest-to-longest, and launches a single combined checkout via `BillingFlowParams.setProductDetailsParamsList()`.
- **Multi-Device ADB Safety (`◆ Perangkat` / `k`)** — Refuses to guess when multiple devices are online, requiring an explicit serial selection to prevent acting on the wrong account.
- **Fast Parallel `frida-server` Downloader + Local Cache** — Uses `aria2c` (if available) or 8-connection parallel `curl --http2` range downloads and caches the extracted binary in `_plan_a_lib/cache/`.
- **Built-in Checkout Confirmation & Guide Modals (`g`)** — Displays stacked trials with manual confirmation steps right after launching checkout, plus an in-app Markdown guide viewer.
- **Cross-Platform Support** — Includes TUI launchers (`run_tui.sh`, `Buka_TUI.bat`) and standalone CLI launchers for macOS, Linux, and Windows.

---

## 1. Prerequisites

| Component | Details |
| :--- | :--- |
| **OS & Python** | **macOS / Windows / Linux** with **Python 3.9+** (3.11+ recommended) |
| **Android Emulator (ROOT)** | **MuMu Player** or **LDPlayer** with **ROOT** and **ADB Debugging** enabled |
| **ADB (`platform-tools`)** | `adb` in `PATH` (e.g. `brew install android-platform-tools` on macOS) or set `ADB_PATH` |
| **Android Apps** | **Google Play Store** (`com.android.vending`) and **Google One** (`com.google.android.apps.subscriptions.red`) installed and signed in |
| **Account State** | Target Google account must have **no active Google One subscription** |
| **Python Dependencies** | `frida>=16,<17`, `textual>=0.80.0`, `rich>=13.7.0` (auto-installed via `requirements.txt`) |

---

## 2. Installation & Quick Start

```bash
git clone -b pro https://github.com/xDiego1st/GToolKit.git GToolKit-Pro
cd GToolKit-Pro
chmod +x run_tui.sh Aktifkan_Tumpuk_Uji_Coba_Pro.sh Pindai_Saja_Tanpa_Checkout.sh
./run_tui.sh
```

On **Windows**, double-click **`Buka_TUI.bat`**.

1. Start your rooted emulator with ADB Debugging enabled and sign into the target Google account.
2. Verify the top **Perangkat** card turns green (`● TERHUBUNG`), or click **`⚡ ADB`** (`a`).
3. Click **`▶ Pindai & Buka Checkout Tumpuk (US$0.00)`** (`r`).
4. Confirm **US$0.00 due today** on the emulator checkout sheet.
5. Tap **[Subscribe]** twice (initial sheet + final confirmation sheet) and keep internet stable during the 15-second processing phase.

---

## 3. How It Works & Test Results

Google Play Billing 9.1.0's `BillingFlowParams.setProductDetailsParamsList()` accepts multiple `ProductDetailsParams` items in one checkout flow. Trial offers contain **two pricing phases** (`phases[0]` with `micros == 0` for the free period, followed by `phases[1]` for recurring billing). Passing all eligible free-trial SKUs together activates them simultaneously for `$0.00` today:

```text
g1.play.2tb.ai.student   Expires 2027-12-04   12 months
g1.2tb.ai.6months_eft    Expires 2027-06-04    6 months
g1.2tb.ai.4months_eft    Expires 2027-04-04    4 months
g1.play.2tb.ai           Expires 2027-03-04    3 months
g1.2tb.ai.2months_eft    Expires 2027-02-04    2 months
───────────────────────────────────────────────────────
Charged today             US$0.00
Active Google One plan    Google AI Pro (5 TB)
Storage quota             5 TB (was 15 GB)
```

---

## 4. TUI Dashboard & Keyboard Shortcuts

| Key | Action | Description |
| :---: | :--- | :--- |
| **`g`** | **Guide** | Opens the in-app Markdown user guide |
| **`a`** | **Connect ADB** | Scans and connects online emulator ADB devices |
| **`k`** | **Device & SKUs** | Pick active ADB serial, custom port, or custom SKU list |
| **`s`** | **Scan Only** | Scans eligible free trials without opening checkout |
| **`r`** | **Run Stack** | Scans trials and opens the stacked US$0.00 checkout |
| **`d`** | **Tech Log** | Shows or hides the realtime technical log panel |
| **`q`** | **Quit** | Safely exits the TUI (locked while a task is running) |

---

## 5. CLI & Quick Launchers

```bash
./run_tui.sh --serial 127.0.0.1:16384
./Aktifkan_Tumpuk_Uji_Coba_Pro.sh
./Pindai_Saja_Tanpa_Checkout.sh

./.venv/bin/python pro_trials.py --list-devices
./.venv/bin/python pro_trials.py --scan --serial 127.0.0.1:16384
./.venv/bin/python pro_trials.py --serial 127.0.0.1:16384
```

---

## 6. Verified Trial SKUs & Subscription Management

Verified candidate SKUs: `g1.2tb.ai.18months_eft` (18m), `g1.2tb.ai.15months_eft` (15m), `g1.2tb.ai.12months_eft` (12m), `g1.2tb.ai.6months_eft` (6m), `g1.2tb.ai.4months_eft` (4m), `g1.2tb.ai.3months_eft` (3m), `g1.2tb.ai.2months_eft` (2m), `g1.2tb.ai.1month_eft` (1m), `g1.2tb.ai.subs_variant` (12m), `g1.play.2tb.ai` (3m), `g1.play.2tb.ai.student` (12m).

> [!WARNING]
> **Each trial renews independently** on its own expiration date. Cancel each subscription in **Google Play Store → Payments & subscriptions → Subscriptions** before its end date to avoid recurring charges. Cancelling keeps benefits active until each trial's expiry date.

---

## 7. Troubleshooting

- **"and N more" in checkout**: Normal; Play collapses items beyond the first 3, all are still included.
- **Second "Subscribe" screen**: Final confirmation page; tap Subscribe again.
- **"No internet connection" while processing**: Network dropped during checkout and voided the order; retry with a stable connection.
- **Google One still shows 15 GB**: Force-stop Google One, clear its cache, and reopen.
- **Frida attach errors**: Click **`✦ Bersihkan Cache`**, reopen Google One in the emulator, and retry.

---

## 8. Project Structure

```text
.
├── run_tui.sh                         # Modern TUI launcher (macOS / Linux)
├── Buka_TUI.bat                       # Modern TUI launcher (Windows)
├── pro_trials_tui.py                  # Textual TUI application (GToolKit style)
├── pro_trials.py                      # Core trial scanning & stacking logic
├── Aktifkan_Tumpuk_Uji_Coba_Pro.sh    # CLI stacking script (macOS / Linux)
├── Aktifkan_Tumpuk_Uji_Coba_Pro.bat   # CLI stacking script (Windows)
├── Pindai_Saja_Tanpa_Checkout.sh      # CLI scan-only script (macOS / Linux)
├── Pindai_Saja_Tanpa_Checkout.bat     # CLI scan-only script (Windows)
├── requirements.txt                   # Python dependencies (frida, textual, rich)
├── README.md                          # Indonesian documentation (default)
├── README.en.md                       # English documentation
├── Panduan_Penggunaan.md              # Concise Indonesian guide
└── _plan_a_lib/
    ├── multiline_ultra.py             # Frida & Google Play Billing 9.1.0 bridge
    ├── plan_a_device.py               # ADB, ROOT, & parallel frida-server downloader
    └── modules/
        └── module_910.apk             # Local Google Play Billing 9.1.0 module
```
