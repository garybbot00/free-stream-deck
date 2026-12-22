[README.md](https://github.com/user-attachments/files/36707913/README.md)
# Free Stream Deck (Windows PC + iPhone)

[![MIT License](https://img.shields.io/github/license/garybbot00/free-stream-deck?style=flat-square)](https://github.com/garybbot00/free-stream-deck/blob/main/LICENSE)
[![Python 3 Stdlib](https://img.shields.io/badge/Python-3%20stdlib%20(zero%20deps)-3776AB?style=flat-square&logo=python&logoColor=white)](https://github.com/garybbot00/free-stream-deck)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%2B%20iPhone%20PWA-111827?style=flat-square&logo=apple&logoColor=white)](https://github.com/garybbot00/free-stream-deck)

> **무료 · 무설치(Zero-Dependency) · Apple iOS 프로스트 글래스 스타일 Windows PC + iPhone 가로형 스트림 덱**  
> A free, zero-dependency, Apple iOS frosted-glass Stream Deck web dashboard for Windows 10/11 controlled from an iPhone in landscape mode.

Repository: **https://github.com/garybbot00/free-stream-deck**

---

## 주요 기능 / Highlights

- **Apple iOS Frosted-Glass `6 × 3` Bento Grid:** Locked 6-column × 3-row landscape layout with deep charcoal ambient orbs, `backdrop-filter` blur, bare SF-Symbol-inspired monochrome icons (no clunky inner boxes), squircle/round/sharp shapes, and 4 built-in themes.
- **Left `2 × 3` Desk Info Zone:** Live tabular Clock & Date, Open-Meteo Weather (defaults to **Seoul** — customizable in Settings or `config.json`), and a toggleable rotating AI News headline strip (`GET /api/news` with 20-minute cache).
- **Zero-Dependency Windows Server (`server.py`):** Uses Python stdlib only (`ThreadingHTTPServer` + `ctypes` native Windows keys/window focus) — **no `pip install` needed**. Automatically creates `config.json` from `config.example.json` on first run.
- **Full Edit Mode (Saved in `localStorage`):** Free per-tile resizing (`1–6 × 1–3`), drag-to-swap, page switching, delete with 4-second undo toast, and `+ 추가` categorized picker.
- **SBS Gorilla Radio Card:** Borderless split-half tile with a real **ON / OFF** toggle (`EnumWindows`/`tasklist` + `WM_CLOSE`/`taskkill`) and **채널 바꾸기** cycling `러브FM → 파워FM → 고릴라M → 픽` with 3-second mouse-hover tab calibration (no download-page redirects).
- **Local App Switchers (Desktop-Only):** Built-in buttons for **Naver Whale** (`open_whale`), **KakaoTalk** (`open_kakaotalk`), and 4 desktop AI agent switchers (**ChatGPT**, **Gemini**, **Hermes Agent**, **OpenBot**) that focus existing windows or launch `.exe`/`.lnk` shortcuts directly—never falling back to websites.
- **Pure ASCII CRLF Batch Scripts:** `start_deck.bat` and `allow_firewall.bat` use 100% pure ASCII and Windows CRLF line endings to prevent Korean/non-English CMD encoding errors.

---

## 빠른 시작 (3단계) / Quick Start (3 Steps)

### 1. Download & Extract
Clone or download the repository ZIP from [https://github.com/garybbot00/free-stream-deck](https://github.com/garybbot00/free-stream-deck) and extract it to a folder on your Windows 10/11 PC:

```bash
git clone https://github.com/garybbot00/free-stream-deck.git
cd free-stream-deck
```

### 2. Start the Local Server
Double-click **`start_deck.bat`**.  
On first run, `server.py` automatically creates `config.json` from `config.example.json` and prints your PC's local Wi-Fi URL (for example: `http://192.168.0.12:5000`).

*(If Python 3 isn't installed, install it from [python.org](https://www.python.org/downloads/) and check **"Add Python to PATH"**.)*

### 3. Open on iPhone Safari (Home Screen PWA)
1. Connect your iPhone to the **same Wi-Fi router** as your PC.
2. Open the printed URL (e.g. `http://192.168.0.12:5000`) in **Safari**.
3. Tap **Share (`공유`) → Add to Home Screen (`홈 화면에 추가`)** and rotate to landscape for a full-screen Stream Deck experience.

---

## Windows 방화벽 허용 / Windows Firewall (Port 5000)

If your iPhone cannot connect to the PC IP address:
1. Right-click **`allow_firewall.bat`** → **Run as administrator (`관리자 권한으로 실행`)**.
2. It adds an inbound rule allowing TCP **Port 5000** on your **Private** home network profile.

---

## SBS 고릴라 3초 좌표 설정 / Gorilla 3-Second Tab Calibration

SBS Gorilla PC desktop app has no public CLI shortcuts for switching channels, so this dashboard clicks the exact window-relative tab coordinates:
1. Open the **Settings (⚙)** drawer on the dashboard and find **고릴라 프로그램 경로**.
2. Tap **자동 찾기** (or paste your `Gorilla.exe` / `.lnk` path).
3. Tap any coordinate button (`러브FM`, `파워FM`, `고릴라M`, `픽`, `재생`), then hover your PC mouse over that tab inside the Gorilla window within **3 seconds**.
4. Coordinates are saved automatically to `config.json`!

---

## AI 에이전트 · 웨일 · 카카오톡 앱 설정 / App Switcher Setup

1. Open **Settings (⚙)** → **에이전트 프로그램 경로**.
2. Use **자동 찾기** or paste the local `.exe` / `.lnk` path for **지피티 (ChatGPT)**, **제미나이 (Gemini)**, **에르메스 에이전트**, **오픈봇**, and **네이버 웨일**.
3. Tap **설정 저장** to persist them into `config.json`.
4. All 4 AI agent buttons sit on **Page 2 Row 1** by default and are also available in **+ 추가** so you can move them to Page 1 anytime.

---

## 보안 및 개인정보 안내 / Security & Privacy

- This server is designed for **local home Wi-Fi networks only** (`0.0.0.0:5000` inside your private router). **Do NOT port-forward port 5000 to the public internet.**
- Your personal settings (`config.json`, custom paths, weather location, optional private Google Calendar iCal URL) stay strictly on your own PC and are excluded from Git via `.gitignore`.
- No analytics, no telemetry, no external accounts, and no third-party Python packages are used.

---

## 라이선스 / License

Released under the [MIT License](https://github.com/garybbot00/free-stream-deck/blob/main/LICENSE) © 2026 [garybbot00](https://github.com/garybbot00).
