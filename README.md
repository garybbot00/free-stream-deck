[README.md](https://github.com/user-attachments/files/36709233/README.md)
# Free Stream Deck (Windows + macOS + iPhone)

[![MIT License](https://img.shields.io/github/license/garybbot00/free-stream-deck?style=flat-square)](https://github.com/garybbot00/free-stream-deck/blob/main/LICENSE)
[![Python 3 Stdlib](https://img.shields.io/badge/Python-3%20stdlib%20(zero%20deps)-3776AB?style=flat-square&logo=python&logoColor=white)](https://github.com/garybbot00/free-stream-deck)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20iPhone%20PWA-111827?style=flat-square&logo=apple&logoColor=white)](https://github.com/garybbot00/free-stream-deck)

> **무료 · 무설치(Zero-Dependency) · Apple iOS 프로스트 글래스 스타일 Windows / macOS + iPhone 가로형 스트림 덱**  
> A free, zero-dependency, Apple iOS frosted-glass Stream Deck web dashboard for Windows 10/11 and macOS controlled from an iPhone in landscape mode.

Repository: **https://github.com/garybbot00/free-stream-deck**

---

## 주요 기능 / Highlights

- **Apple iOS Frosted-Glass `6 × 3` Bento Grid:** Locked 6-column × 3-row landscape layout with deep charcoal ambient orbs, `backdrop-filter` blur, bare SF-Symbol-inspired monochrome icons (no clunky inner boxes), squircle/round/sharp shapes, and 4 built-in themes.
- **Left `2 × 3` Desk Info Zone:** Live tabular Clock & Date, Open-Meteo Weather (defaults to **Seoul** — customizable in Settings or `config.json`), and a toggleable rotating AI News headline strip (`GET /api/news` with 20-minute cache).
- **Zero-Dependency Cross-Platform Server (`server.py`):** Uses Python 3 stdlib only (`ThreadingHTTPServer`). On **Windows**, uses native `ctypes` keys/window focus; on **macOS**, uses `osascript`, `open -a`, `pmset`, `screencapture`, and `pgrep` — **no `pip install` needed**. Automatically creates `config.json` from `config.example.json` on first run.
- **Full Edit Mode (Saved in `localStorage`):** Free per-tile resizing (`1–6 × 1–3`), drag-to-swap, page switching, delete with 4-second undo toast, and `+ 추가` categorized picker.
- **SBS Gorilla Radio Card:** Borderless split-half tile with a real **ON / OFF** toggle (`EnumWindows`/`tasklist` + `WM_CLOSE` on Windows, `pgrep`/`osascript` quit on macOS) and **채널 바꾸기** cycling `러브FM → 파워FM → 고릴라M → 픽` with 3-second mouse-hover tab calibration (no download-page redirects).
- **Local App Switchers (Desktop-Only):** Built-in buttons for **Naver Whale** (`open_whale`), **KakaoTalk** (`open_kakaotalk`), and 4 desktop AI agent switchers (**ChatGPT**, **Gemini**, **Hermes Agent**, **OpenBot**) that focus/launch `.exe`/`.lnk` on Windows or `.app` bundles in `/Applications` & `~/Applications` on macOS — never falling back to websites.
- **Locale-Safe Launchers:** Pure ASCII CRLF `start_deck.bat` & `allow_firewall.bat` for Windows CMD, plus executable LF `start_deck.command` for macOS.

---

## 빠른 시작 / Quick Start

### Windows (10 / 11)
1. Clone or download from [https://github.com/garybbot00/free-stream-deck](https://github.com/garybbot00/free-stream-deck) and extract.
2. Double-click **`start_deck.bat`** (auto-creates `config.json` and prints your local Wi-Fi URL like `http://192.168.0.12:5000`).
3. *(If iPhone cannot connect)* Right-click **`allow_firewall.bat`** → **Run as administrator (`관리자 권한으로 실행`)** to allow TCP **Port 5000** on your Private network.

### macOS 시작 방법 (macOS Quick Start)
1. Clone or download and extract the repository.
2. *(If downloaded as a ZIP via browser)* Run once in Terminal to make the launcher executable:
   ```bash
   chmod +x start_deck.command
   ```
3. Double-click **`start_deck.command`** (auto-creates `config.json` and prints your Mac's local Wi-Fi URL).
4. **Firewall:** If macOS asks whether to allow incoming network connections for Python, click **Allow (`허용`)**.
5. **Accessibility (`손쉬운 사용`):** System shortcuts (`Cmd+Tab`, copy/paste/undo) and Gorilla tab clicking require Accessibility permission in **System Settings → Privacy & Security → Accessibility** (allow Terminal / Python).

### iPhone Safari (Home Screen PWA)
1. Connect your iPhone to the **same Wi-Fi router** as your PC/Mac.
2. Open the printed URL (e.g. `http://192.168.0.12:5000`) in **Safari**.
3. Tap **Share (`공유`) → Add to Home Screen (`홈 화면에 추가`)** and rotate to landscape.

---

## SBS 고릴라 3초 좌표 설정 / Gorilla 3-Second Tab Calibration

1. Open **Settings (⚙)** → **고릴라 프로그램 경로** and tap **자동 찾기** (or paste your `Gorilla.exe` / `.app` path).
2. *(Windows)* Tap any coordinate button (`러브FM`, `파워FM`, `고릴라M`, `픽`, `재생`), then hover your mouse over that tab inside the Gorilla window within **3 seconds**.
3. Coordinates are saved automatically to `config.json`. *(On macOS, Gorilla launching/quitting works out of the box via `open -a` / `osascript`; automated tab clicks require Accessibility permission.)*

---

## AI 에이전트 · 웨일 · 카카오톡 앱 설정 / App Switcher Setup

1. Open **Settings (⚙)** → **에이전트 프로그램 경로**.
2. Use **자동 찾기** or paste the local executable/bundle path (`.exe`/`.lnk` on Windows, `.app` on macOS) for **지피티 (ChatGPT)**, **제미나이 (Gemini)**, **에르메스 에이전트**, **오픈봇**, and **네이버 웨일**.
3. Tap **설정 저장** to persist them into `config.json`.
4. All 4 AI agent buttons sit on **Page 2 Row 1** by default and are also available in **+ 추가** so you can move them to Page 1 anytime.

---

## 보안 및 개인정보 안내 / Security & Privacy

- Designed for **local home Wi-Fi networks only** (`0.0.0.0:5000` inside your private router). **Do NOT port-forward port 5000 to the public internet.**
- Your personal settings (`config.json`, custom paths, weather location, optional private Google Calendar iCal URL) stay strictly on your own computer and are excluded from Git via `.gitignore`.
- No analytics, no telemetry, no external accounts, and no third-party Python packages are used.

---

## 라이선스 / License

Released under the [MIT License](https://github.com/garybbot00/free-stream-deck/blob/main/LICENSE) © 2026 [garybbot00](https://github.com/garybbot00).
