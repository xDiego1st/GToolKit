# ✦ GToolKit — Ultra Subscription Swapper (1 Month)

🌐 **Language / Bahasa:** [**🇮🇩 Bahasa Indonesia**](README.md) · **🇬🇧 English**

[Key Features](#key-features) · [Prerequisites](#1-prerequisites--requirements) · [USA VPN Setup & Quick Start](#2-installation-usa-vpn-setup--quick-start) · [3-Stage Plan A Flow](#3-3-stage-workflow-plan-a--manual-checkout-verification) · [TUI Dashboard Guide](#4-tui-dashboard-guide--keyboard-shortcuts) · [CLI Mode](#5-advanced-cli-mode-run_mumush) · [Troubleshooting](#6-quick-troubleshooting) · [Project Structure](#7-project-structure) · [Credits & Acknowledgements](#8-credits--acknowledgements)

**GToolKit** is a modern **Textual** terminal utility (bilingual **English / Bahasa Indonesia**) for executing a guided 3-stage (**Plan A**) workflow based on **Google Play Billing 9.1.0** *Multi-line Subscriptions* and item-level replacement APIs. It features automatic **MuMu Player ADB** detection & recovery, **Frida 16.x** integration, one-click MuMu Player language switching, isolated multi-account state management, and a realtime technical log console via a single Bash entrypoint (`./run_mumu.sh`).

![GToolKit Main Dashboard UI](images/terminal-ui-overview.png)

> [!IMPORTANT]
> **USA VPN is REQUIRED:** While using **GToolKit**, you **must connect to a United States (USA) VPN** before opening MuMu Player / Google Play Store so US regional offers and Billing 9.1.0 flows load properly. We recommend [**WireGuard**](https://www.wireguard.com/install/) ([Mac App Store](https://apps.apple.com/us/app/wireguard/id1451685025)) with a free US configuration from [**VPN Jantit — Free WireGuard United States**](https://www.vpnjantit.com/free-wireguard-united-states).

> [!CAUTION]
> **Safety & Payment Boundary — This is not an official Google tool and can trigger real paid transactions.** GToolKit **only constructs Google Play Billing 9.1.0 parameters and launches the Google Play checkout sheet on your Android/MuMu device; it NEVER auto-clicks Buy or Subscribe**. At every stage, carefully verify the active Google account, today's charge, promos/discounts, first combined billing date, and recurring renewal price directly on Google Play before completing the purchase manually, then confirm so GToolKit verifies the order against the device's `library.db`.

> [!TIP]
> The `./run_mumu.sh` launcher automatically manages a local `.venv` virtual environment and installs all packages from `requirements.txt` on first launch.

---

## Key Features

- **Modern *Cyber-Slate* TUI Dashboard (Bilingual ID / EN)** — Responsive Textual interface with live device & account telemetry cards, left-sidebar stage progress tracker, live status card, color-coded realtime technical console, and instant language switching (**Indonesia ↔ English**, hotkey `l`) including live runtime log translation.
- **Automatic MuMu Player ADB Detection & Recovery (`⚡ ADB` / `a`)** — Automatically discovers MuMu Player instances (via `mumutool` on macOS or emulator port scanning on `16384`, `16416`, `7555`, `5555`), recovers `offline` endpoints, verifies **ROOT** access, and provisions `frida-server` 16.x matching the device ABI.
- **One-Click MuMu Player Language Switcher (`🌐 MuMu Language` / `m`)** — Switches **MuMu Player macOS host UI** from Chinese (`zh-Hans`) to **English** via `AppleLanguages`, and switches the **Android system language inside MuMu** (**Bahasa Indonesia `id-ID`** / **English `en-US`**) live via ADB Root / Frida without hunting through Chinese settings menus.
- **Guided 3-Stage Billing 9.1.0 Automation (`Plan A`)** — Builds multi-line subscription requests (`initial` → `add-ultra` → `strip-base`) using the local `modules/module_910.apk`, verifies purchases directly in `library.db`, and automatically recovers prerequisite stage state (`[sync]`) from active device subscriptions.
- **Isolated Multi-Account Management (`◆ Account` / `k`)** — Stores per-account `purchaseToken`, `offer_tokens`, and stage history in separate `multiline-ultra-report/<alias>.json` files, with interactive or custom base storage SKU selection and custom MuMu ADB port/device targeting.
- **Environment Check & Offline Self-Test (`envcheck`, `selftest`, `cleanup`)** — Validates Python, Frida 16.x, ADB, MuMu Player, ROOT, Google Play Store, Google One, and `modules/module_910.apk` integrity, plus cleans up stale Frida processes and temporary caches without deleting account state files.

---

## Disclaimer

**GToolKit** is an independent project **not affiliated with, sponsored by, or endorsed by Google, Google One, Google Play, NetEase, or MuMu Player**. Software is provided *as is* without warranty of promo eligibility, subscription migration outcomes, or compatibility across all Android devices. Use only on accounts and devices you own or are authorized to manage.

---

## 1. Prerequisites & Requirements

| Component | Details |
| :--- | :--- |
| **USA VPN (REQUIRED)** | Must stay active while using GToolKit. Download [**WireGuard**](https://www.wireguard.com/install/) ([Mac App Store](https://apps.apple.com/us/app/wireguard/id1451685025)) and grab a free US config from [**VPN Jantit — Free WireGuard United States**](https://www.vpnjantit.com/free-wireguard-united-states) |
| **MuMu Player (Emulator)** | **MuMu Player** with **ROOT** & **ADB Debugging** enabled — download at [**xmac.store — MuMu Player**](https://xmac.store/app?keywords=mumu+player) |
| **Python** | **Python 3.9+** (3.11+ recommended); `.venv` and dependencies are managed automatically by `./run_mumu.sh` |
| **ADB (`platform-tools`)** | `adb` available in `PATH` (e.g. `brew install android-platform-tools` on macOS) or set the `ADB_PATH` environment variable |
| **Android Apps** | **Google Play Store** (`com.android.vending`) and **Google One** (`com.google.android.apps.subscriptions.red`) installed & signed into your target Google account |
| **Payment Method (Verified)** | Ensure your Google account is linked to an **active, verified payment method** — supports **all Google Play payment methods** including **DANA, ShopeePay, GoPay, VCC (*Virtual Credit Cards*), Debit/Credit Cards, etc.** |
| **Python Dependencies** | `frida>=16,<17`, `textual>=0.80.0`, `rich>=13.7.0` (auto-installed from `requirements.txt`) |
| **Primary Launcher** | `./run_mumu.sh` |

---

## 2. Installation, USA VPN Setup & Quick Start

### Step 1 — Download & Install MuMu Player

1. Download **MuMu Player** from [**xmac.store — MuMu Player**](https://xmac.store/app?keywords=mumu+player).
2. Open your MuMu Player Android device settings and enable **ROOT** and **ADB Debugging**.
3. Ensure **Google Play Store** and **Google One** are installed, signed into your target Google account, and linked to a **verified payment method** (supports all payment methods: **DANA, ShopeePay, GoPay, VCC, Debit/Credit Cards, etc.**).

### Step 2 — Connect to a USA VPN with WireGuard (Required)

1. Download and install the **WireGuard** client:
   - Official Downloads (macOS / Windows / Linux / Android): https://www.wireguard.com/install/
   - Mac App Store: https://apps.apple.com/us/app/wireguard/id1451685025
2. Generate and download a free **United States (USA)** `.conf` file at:
   - https://www.vpnjantit.com/free-wireguard-united-states
3. Open **WireGuard** on your host machine → click **Import Tunnel(s) from File** → select your USA `.conf` file → click **Activate**.
4. Confirm the tunnel is **Active** (US IP) **before** launching MuMu Player / Google Play Store and running GToolKit.

### Step 3 — Clone & Launch GToolKit

1. Clone this repository and enter the project directory:

   ```bash
   git clone https://github.com/xDiego1st/GToolKit.git
   cd GToolKit
   chmod +x run_mumu.sh
   ```

2. With **USA VPN (WireGuard)** active and **MuMu Player** running (**ROOT** & **ADB Debugging** enabled), launch GToolKit:

   ```bash
   ./run_mumu.sh --en
   ```

3. Quick `./run_mumu.sh` launcher options:

   ```bash
   ./run_mumu.sh                    # Open interactive TUI (default: Bahasa Indonesia)
   ./run_mumu.sh --en               # Open interactive TUI directly in English
   ./run_mumu.sh --id               # Open interactive TUI in Bahasa Indonesia
   ./run_mumu.sh envcheck           # Check & auto-fix environment (ADB, ROOT, Frida, APK)
   ./run_mumu.sh mumu-lang          # Set MuMu Player language (macOS -> EN & Android -> ID/EN)
   ./run_mumu.sh inspect            # Inspect available offers & active subscriptions (read-only)
   ./run_mumu.sh selftest           # Offline self-test (unit tests + syntax compile + APK integrity)
   ./run_mumu.sh cleanup            # Stop device Frida processes & clean temporary caches
   ./run_mumu.sh help               # Show full command reference
   ```

---

## 3. 3-Stage Workflow (Plan A) & Manual Checkout Verification

| Stage | Command | Subscription Change | Billing 9.1.0 Technical Details |
| :--- | :--- | :--- | :--- |
| **Stage 1** | `initial` | `Base Plan + g1.workspace_addon` | Lists available monthly base storage plans (`g1.30gb` / `g1.100gb` / `g1.200gb` / `g1.2tb` or custom SKU) sorted lowest to highest, chosen interactively before launching combined checkout |
| **Stage 2** | `add-ultra` | `Keep Base Plan + g1.ai.pro` | Item-level replacement API: base plan kept (`KEEP_EXISTING (6)`), `g1.workspace_addon` replaced with `g1.ai.pro` (`WITHOUT_PRORATION (3)`) |
| **Stage 3** | `strip-base` | `g1.ai.pro Only` | Retains only `g1.ai.pro` (`KEEP_EXISTING (6)`) and drops the base storage plan |

### Checkout Confirmation Modal & Manual Checklist

Once the Google Play checkout sheet opens in MuMu Player, GToolKit displays a manual confirmation modal detailing each item (`[KEEP]` / `[ADD/REPLACE]`) and verification points:

![Google Play Checkout Confirmation Modal](images/terminal-ui-checkout-confirm.png)

- **Stage 1 (`initial`)**: Verify today's charge, individual promos/discounts, and recurring renewal total for your chosen base plan and Gmail Add-on (`g1.workspace_addon`).
- **Stage 2 (`add-ultra`)**: Verify the base plan is kept, Gmail Add-on is replaced with `g1.ai.pro`, Ultra activates immediately, today's charge, first combined billing date, and next recurring total.
- **Stage 3 (`strip-base`)**: Verify the base plan is removed leaving only `g1.ai.pro`, along with today's total, next renewal price, and effective date.
- **Final Verification**: Open **Google Play Store → Payments & subscriptions → Subscriptions**, confirm **the next renewal charge only includes AI Ultra**, then verify active plan status at [one.google.com](https://one.google.com).

---

## 4. TUI Dashboard Guide & Keyboard Shortcuts

### Quick Run & Manual Step Picker

1. Ensure your **USA VPN (WireGuard)** is active and the top **Device** telemetry card shows green **`● CONNECTED`** (e.g. `127.0.0.1:16384 · Android 12`). If disconnected, click **`⚡ ADB`** (or press `a`).
2. Run **`◎ Check Environment`** (or `./run_mumu.sh envcheck`) to verify ADB, ROOT, Frida 16.x, Play Store, Google One, and `modules/module_910.apk`.
3. Click **`▶ Run All 3 Stages (Plan A)`** (hotkey `r`) to execute all stages sequentially, or click **`⚙ Choose Manual Step +`** to run an individual stage:

![Manual Step Picker & Stage Progress](images/terminal-ui-step-picker.png)

4. To manage multiple Google accounts, click **`◆ Account`** (hotkey `k`) to switch account aliases (isolated JSON state files), set an optional base storage SKU, or choose a specific MuMu ADB port/device.

### MuMu Player Language Settings (`🌐 MuMu Language` / `m`)

MuMu Player on macOS often defaults to Chinese (`zh-Hans`) for both its macOS app menus and the Android VM inside. Click **`🌐 MuMu Language`** in the left sidebar (or press **`m`**) to open the language modal:

![MuMu Player Language Settings Modal](images/terminal-ui-mumu-language.png)

- **Android System Language inside MuMu**: Supports **Bahasa Indonesia (`id-ID`)**, **English (`en-US`)**, or **中文 (`zh-CN`)** — applied live via ADB Root (`persist.sys.locale`, `system_locales`, `cmd locale` / `LocalePicker` via Frida) and reloads Google Play Store & Google One.
- **MuMu Player macOS Host UI**: Writes `AppleLanguages` for `com.netease.mumu.nemux` and `com.netease.mumu.nemux.emulator` to **English (`en`)** so MuMu menus and toolbars no longer display in Chinese.

### Keyboard Shortcuts Inside the TUI

| Key | Action | Description |
| :---: | :--- | :--- |
| **`g`** | **Guide** | Opens the built-in user guide modal (available in footer) |
| **`l`** | **TUI Lang (ID / EN)** | Switches **GToolKit** interface language (`Indonesia ↔ English`) including live logs |
| **`m`** | **MuMu Language** | Opens **MuMu Player** language settings (macOS app UI & Android system locale) |
| **`a`** | **Connect ADB** | Connects or recovers **MuMu Player ADB** |
| **`k`** | **Account & MuMu** | Opens account alias, saved states, optional base SKU, and MuMu port/device modal |
| **`d`** | **Tech Log** | Shows or hides the **Realtime Technical Log** console |
| **`r`** | **Run** | Starts the full 3-stage workflow (**Plan A**) |
| **`q`** | **Quit** | Exits GToolKit safely (locked while an active task is running) |

---

## 5. Advanced CLI Mode (`./run_mumu.sh`)

Every GToolKit operation can also be executed directly from the command line:

```bash
# Launch TUI with initial options
./run_mumu.sh tui --alias acc1 --base-sku g1.100gb --serial 127.0.0.1:16384 --lang en
./run_mumu.sh --en --alias acc2

# Environment check, MuMu language setup, & read-only inspection
./run_mumu.sh envcheck
./run_mumu.sh envcheck --skip-device
./run_mumu.sh mumu-lang --android en-US --host en
./run_mumu.sh mumu-lang --android id-ID --host en
./run_mumu.sh inspect
./run_mumu.sh inspect --serial 127.0.0.1:16384

# Run Plan A stages via CLI
./run_mumu.sh auto --state multiline-ultra-report/acc1.json
./run_mumu.sh initial --state multiline-ultra-report/acc1.json
./run_mumu.sh add-ultra --state multiline-ultra-report/acc1.json
./run_mumu.sh strip-base --state multiline-ultra-report/acc1.json

# Offline self-test & Frida/cache cleanup
./run_mumu.sh selftest
./run_mumu.sh cleanup
```

> [!WARNING]
> **Never share `multiline-ultra-report/*.json` files publicly**, as they contain your account's `purchaseToken` and `offer_tokens`. Both `multiline-ultra-report/` and `.runtime/` are already ignored via `.gitignore`.

---

## 6. Quick Troubleshooting

- **Offers missing or wrong region pricing:** Confirm your **USA VPN (WireGuard)** tunnel is **Active** on the host machine before starting MuMu Player. If you turned the VPN on afterward, force-stop and reopen Google Play Store & Google One, then rerun `inspect`.
- **MuMu Player detected as `stopped` / `offline`:** Ensure the MuMu Android VM is fully booted with **ROOT** and **ADB Debugging** enabled, then click **`⚡ ADB`** (`a`) or run `./run_mumu.sh envcheck`.
- **Frida attach fails / stale Frida process:** Run `./run_mumu.sh cleanup` (or click **`✦ Clean Cache`** in the sidebar) to stop old `frida-server` processes and clear temporary `library.db` without deleting account state files, then retry.
- **Google Play Store not running:** Open **Google Play Store** and **Google One** manually inside MuMu Player, verify the target Google account is signed in, and run `inspect` again.
- **Verify integrity after cloning or moving machines:** Run `./run_mumu.sh selftest` to verify all unit tests, Python compilation, and `modules/module_910.apk` integrity.

---

## 7. Project Structure

```text
.
├── run_mumu.sh                     # Single Bash entrypoint (TUI & CLI)
├── requirements.txt                # Python dependencies (frida>=16,<17, textual, rich)
├── README.md                       # Indonesian documentation (GitHub default & TUI ID)
├── README.en.md                    # English documentation (GitHub & TUI EN)
├── gtoolkit/
│   ├── __init__.py                 # GToolKit package exports
│   ├── tui.py                      # Modern Textual TUI dashboard (ID/EN)
│   ├── billing.py                  # Billing 9.1.0 core, FridaBridge, StateStore, StageController
│   ├── device.py                   # MuMu Player ADB, ROOT, frida-server, & language management
│   └── tools.py                    # envcheck, mumu-lang, selftest, and cleanup utilities
├── images/
│   ├── terminal-ui-overview.png            # Main GToolKit dashboard screenshot
│   ├── terminal-ui-mumu-language.png       # MuMu Player language settings modal screenshot
│   ├── terminal-ui-step-picker.png         # Manual step picker screenshot
│   └── terminal-ui-checkout-confirm.png    # Checkout confirmation modal screenshot
├── modules/
│   └── module_910.apk              # Local Google Play Billing 9.1.0 module
└── tests/
    └── test_gtoolkit.py            # Offline unit test suite (mocked)
```

---

## 8. Credits & Acknowledgements

**GToolKit** is a modified and extended project built upon the original work and reference tutorial below:

| Source | Description | Link |
| :--- | :--- | :--- |
| **Original Project (Upstream)** | Base Google Play Billing 9.1.0 Multi-line Subscription project modified and expanded into this toolkit | [**florianjsun/google-one-multiline**](https://github.com/florianjsun/google-one-multiline) |
| **Tutorial & Guide** | Reference walkthrough and tutorial used as the foundation for this workflow | [**OpenOrigin — Tutorial (#620)**](https://openorigin.link/msg?id=620) |

> [!NOTE]
> Special thanks to the original author of [**florianjsun/google-one-multiline**](https://github.com/florianjsun/google-one-multiline) and the tutorial author at [**OpenOrigin (#620)**](https://openorigin.link/msg?id=620) for sharing their work and documentation.

