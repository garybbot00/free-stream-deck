#!/usr/bin/env python3
"""
Lightweight, zero-dependency Windows & macOS + iPhone Landscape Stream Deck Server.
Uses only Python standard library (http.server, json, ctypes, urllib).
"""

import ctypes
import datetime
import json
import mimetypes
import os
import platform
import shutil
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import html
import webbrowser
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Ensure console output never crashes on Windows CP949/non-UTF-8 terminals
for _stream_name in ("stdout", "stderr"):
    _stream = getattr(sys, _stream_name, None)
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
CONFIG_PATH = BASE_DIR / "config.json"
CONFIG_EXAMPLE_PATH = BASE_DIR / "config.example.json"


def ensure_config_exists() -> None:
    if CONFIG_PATH.is_file():
        return
    try:
        if CONFIG_EXAMPLE_PATH.is_file():
            shutil.copy2(CONFIG_EXAMPLE_PATH, CONFIG_PATH)
        else:
            CONFIG_PATH.write_text(json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass
MANIFEST_PATH = BASE_DIR / "manifest.json"
IS_WINDOWS = platform.system() == "Windows"
IS_MAC = platform.system() == "Darwin"
IS_NATIVE = IS_WINDOWS or IS_MAC

GORILLA_KEYWORDS = ("gorilla", "gorealra", "고릴라")
GORILLA_WEB_URL = "https://www.sbs.co.kr/radio/gorealra.html"
_GORILLA_CACHE: dict = {"checked": False, "path": None, "source": "none"}

# Windows Virtual-Key Codes
VK_TAB = 0x09
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12  # Alt
VK_SPACE = 0x20
VK_LWIN = 0x5B
VK_C = 0x43
VK_D = 0x44
VK_S = 0x53
VK_V = 0x56
VK_Z = 0x5A
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_KEYUP = 0x0002
SW_RESTORE = 9
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
WM_CLOSE = 0x0010

GORILLA_CHANNEL_LABELS = {
    "lovefm": "러브FM",
    "powerfm": "파워FM",
    "gorillam": "고릴라M",
    "pick": "픽",
    "play": "재생/정지",
}
GORILLA_CHANNEL_ORDER = ["lovefm", "powerfm", "gorillam", "pick"]
_LAST_GORILLA_CHANNEL = None
_SIMULATED_GORILLA_RUNNING = False

AGENT_LABELS = {
    "chatgpt": "지피티 (ChatGPT)",
    "gemini": "제미나이 (Gemini)",
    "hermes": "에르메스 에이전트",
    "openbot": "오픈봇 (OpenBot)",
}
APP_DETECT_KEYWORDS = {
    "whale": ("whale", "웨일"),
    "chatgpt": ("chatgpt", "openai"),
    "gemini": ("gemini", "제미나이"),
    "hermes": ("hermes", "에르메스"),
    "openbot": ("openbot", "오픈봇"),
}

DEFAULT_CONFIG = {
    "host": "0.0.0.0",
    "port": 5000,
    "gorilla_path": "",
    "kakaotalk_path": "",
    "whale_path": "",
    "agents": {
        "chatgpt": "",
        "gemini": "",
        "hermes": "",
        "openbot": "",
    },
    "gorilla_channels": {"lovefm": "", "powerfm": "", "gorillam": "", "pick": ""},
    "gorilla_channel_coords": {"lovefm": None, "powerfm": None, "gorillam": None, "pick": None, "play": None},
    "weather": {
        "city": "Seoul",
        "latitude": 37.5665,
        "longitude": 126.9780,
        "timezone": "Asia/Seoul",
    },
    "calendar": {
        "ical_url": "",
        "max_events": 8,
    },
    "apps": {
        "gorilla": {
            "label": "SBS 고릴라",
            "paths": [
                "%LOCALAPPDATA%\\SBS\\Gorilla\\Gorilla.exe",
                "C:\\Program Files (x86)\\SBS\\Gorilla\\Gorilla.exe",
                "C:\\Program Files\\SBS\\Gorilla\\Gorilla.exe",
            ],
            
        },
        "chrome": {
            "label": "Chrome",
            "paths": [
                "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
            ],
            "fallback_url": "https://www.google.com",
        },
        "explorer": {"label": "파일 탐색기", "command": "explorer.exe"},
        "calculator": {"label": "계산기", "command": "calc.exe"},
        "notepad": {"label": "메모장", "command": "notepad.exe"},
        "taskmgr": {"label": "작업 관리자", "command": "taskmgr.exe"},
        "settings": {"label": "Windows 설정", "uri": "ms-settings:"},
    },
}


def load_config() -> dict:
    ensure_config_exists()
    if not CONFIG_PATH.exists():
        save_config(DEFAULT_CONFIG)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        merged = json.loads(json.dumps(DEFAULT_CONFIG))
        for k in ("host", "port", "gorilla_path", "kakaotalk_path", "whale_path"):
            if k in data:
                merged[k] = data[k]
        if isinstance(data.get("gorilla_channels"), dict):
            merged["gorilla_channels"].update(data["gorilla_channels"])
        if isinstance(data.get("gorilla_channel_coords"), dict):
            merged["gorilla_channel_coords"].update(data["gorilla_channel_coords"])
        if isinstance(data.get("weather"), dict):
            merged["weather"].update(data["weather"])
        if isinstance(data.get("calendar"), dict):
            merged["calendar"].update(data["calendar"])
        if isinstance(data.get("apps"), dict):
            merged["apps"].update(data["apps"])
        return merged
    except Exception as exc:
        print(f"[경고] config.json 읽기 실패, 기본값 사용: {exc}")
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(cfg: dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def clean_path_input(raw: str) -> str:
    return str(raw or "").strip().strip('"').strip("'").strip()


def get_lan_ip() -> str:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(1.0)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


# ---------------------------------------------------------------------------
# Smart SBS Gorilla discovery & control
# ---------------------------------------------------------------------------

def _matches_gorilla(name: str) -> bool:
    low = name.lower()
    if any(skip in low for skip in ("unins", "update", "crash", "setup", "installer")):
        return False
    return any(kw in low for kw in GORILLA_KEYWORDS)


def _shallow_scan(root_dir: str, ext: str, max_depth: int = 3) -> str | None:
    expanded = os.path.expandvars(root_dir)
    if not expanded or not os.path.isdir(expanded):
        return None
    root_depth = expanded.rstrip("\\/").count(os.sep)
    try:
        for dirpath, dirnames, filenames in os.walk(expanded):
            cur_depth = dirpath.rstrip("\\/").count(os.sep) - root_depth
            if cur_depth >= max_depth:
                dirnames[:] = []
            # Prioritize SBS/Gorilla folders
            dirnames.sort(key=lambda d: 0 if any(k in d.lower() for k in ("sbs", "gorilla", "gorealra", "고릴라")) else 1)
            for fname in filenames:
                if fname.lower().endswith(ext) and _matches_gorilla(fname):
                    return os.path.join(dirpath, fname)
    except Exception:
        return None
    return None


def find_gorilla(cfg: dict | None = None, use_cache: bool = True) -> tuple[str | None, str]:
    """Returns (path_or_none, source) where source in ('config', 'auto_exe', 'shortcut', 'none')."""
    if use_cache and _GORILLA_CACHE.get("checked"):
        cached = _GORILLA_CACHE.get("path")
        if cached is None or os.path.isfile(cached):
            return cached, str(_GORILLA_CACHE.get("source", "none"))

    cfg = cfg or load_config()

    # 1. Explicit gorilla_path from config.json
    custom_raw = clean_path_input(cfg.get("gorilla_path", ""))
    if custom_raw:
        expanded = os.path.expandvars(custom_raw)
        if os.path.isfile(expanded):
            _GORILLA_CACHE.update({"checked": True, "path": expanded, "source": "config"})
            return expanded, "config"

    # 2. Explicit apps.gorilla.paths hints
    g_entry = (cfg.get("apps") or {}).get("gorilla") or {}
    for p in g_entry.get("paths") or []:
        expanded = os.path.expandvars(clean_path_input(p))
        if expanded and os.path.isfile(expanded):
            _GORILLA_CACHE.update({"checked": True, "path": expanded, "source": "auto_exe"})
            return expanded, "auto_exe"

    # 3. Shallow scan common Windows install locations for .exe
    exe_roots = [
        r"C:\Program Files",
        r"C:\Program Files (x86)",
        "%LOCALAPPDATA%",
        r"%LOCALAPPDATA%\Programs",
        "%APPDATA%",
    ]
    for root in exe_roots:
        found = _shallow_scan(root, ".exe", max_depth=3)
        if found:
            _GORILLA_CACHE.update({"checked": True, "path": found, "source": "auto_exe"})
            return found, "auto_exe"

    # 4. Scan Start Menu & Desktop for .lnk shortcuts
    lnk_roots = [
        r"%APPDATA%\Microsoft\Windows\Start Menu\Programs",
        r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs",
        r"%USERPROFILE%\Desktop",
    ]
    for root in lnk_roots:
        found = _shallow_scan(root, ".lnk", max_depth=3)
        if found:
            _GORILLA_CACHE.update({"checked": True, "path": found, "source": "shortcut"})
            return found, "shortcut"

    _GORILLA_CACHE.update({"checked": True, "path": None, "source": "none"})
    return None, "none"


def clear_gorilla_cache() -> None:
    _GORILLA_CACHE.update({"checked": False, "path": None, "source": "none"})


def launch_gorilla(cfg: dict) -> dict:
    if IS_MAC:
        path = _find_mac_app(GORILLA_KEYWORDS, clean_path_input(cfg.get("gorilla_path", "")))
        if not path:
            return {
                "ok": False,
                "status": "not_found",
                "simulated": False,
                "message": "설치된 고릴라(.app)를 못 찾았어요. 설정에서 경로를 지정해 주세요",
            }
        ok, name_or_err = _mac_open_app(path)
        if ok:
            return {"ok": True, "status": "launched", "simulated": False, "message": f"{name_or_err}을 열었어요"}
        return {"ok": False, "status": "error", "simulated": False, "message": f"고릴라 실행 실패: {name_or_err}"}
    path, source = find_gorilla(cfg, use_cache=True)
    if not IS_WINDOWS:
        if path:
            return {
                "ok": True,
                "status": "simulated",
                "found_path": path,
                "source": source,
                "simulated": True,
                "message": f"[시뮬레이션] SBS 고릴라 실행: {path}",
            }
        return {
            "ok": False,
            "status": "not_found",
            "found_path": "",
            "source": "none",
            "simulated": True,
            "message": "설치된 고릴라를 못 찾았어요. 설정에서 경로를 지정해 주세요",
        }

    if path:
        try:
            if path.lower().endswith(".lnk"):
                os.startfile(path)  # type: ignore[attr-defined]
            else:
                subprocess.Popen([path], close_fds=True)
            src_label = {"config": "지정 경로", "auto_exe": "자동 탐색 EXE", "shortcut": "바로가기"}.get(source, source)
            return {
                "ok": True,
                "status": "launched",
                "found_path": path,
                "source": source,
                "simulated": False,
                "message": f"SBS 고릴라 실행됨 ({src_label})",
            }
        except Exception as exc:
            return {
                "ok": False,
                "status": "error",
                "found_path": path,
                "source": source,
                "simulated": False,
                "message": f"고릴라 실행 실패: {exc}",
            }

    return {
        "ok": False,
        "status": "not_found",
        "found_path": "",
        "source": "none",
        "simulated": False,
        "message": "설치된 고릴라를 못 찾았어요. 설정에서 경로를 지정해 주세요",
    }


def _find_gorilla_hwnd() -> int:
    if not IS_WINDOWS:
        return 0
    user32 = ctypes.windll.user32
    found_hwnd = 0

    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def callback(hwnd, _lparam):
        nonlocal found_hwnd
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip().lower()
        if title and any(kw in title for kw in GORILLA_KEYWORDS):
            # Prefer visible window, or minimized Gorilla window
            if user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                found_hwnd = hwnd
                return False
        return True

    try:
        user32.EnumWindows(EnumWindowsProc(callback), 0)
    except Exception:
        return 0
    return found_hwnd


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def _get_cursor_pos() -> tuple[int, int]:
    pt = _POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return int(pt.x), int(pt.y)


def _get_window_rect(hwnd: int) -> tuple[int, int, int, int]:
    rect = _RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return int(rect.left), int(rect.top), int(rect.right), int(rect.bottom)


def _focus_and_click_ratio(hwnd: int, rx: float, ry: float) -> tuple[int, int]:
    user32 = ctypes.windll.user32
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
        time.sleep(0.10)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.10)

    left, top, right, bottom = _get_window_rect(hwnd)
    width = max(1, right - left)
    height = max(1, bottom - top)
    tx = int(round(left + width * float(rx)))
    ty = int(round(top + height * float(ry)))

    old_x, old_y = _get_cursor_pos()
    try:
        user32.SetCursorPos(tx, ty)
        time.sleep(0.04)
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.04)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.04)
    finally:
        user32.SetCursorPos(old_x, old_y)
    return tx, ty


def _ensure_gorilla_hwnd(cfg: dict) -> tuple[int, dict | None]:
    hwnd = _find_gorilla_hwnd()
    if hwnd:
        return hwnd, None
    res = launch_gorilla(cfg)
    if not res.get("ok"):
        return 0, res
    # Wait up to 3 seconds for Gorilla window to appear
    for _ in range(15):
        time.sleep(0.2)
        hwnd = _find_gorilla_hwnd()
        if hwnd:
            return hwnd, None
    return 0, {
        "ok": False,
        "status": "window_not_found",
        "simulated": False,
        "message": "고릴라 창을 찾지 못했어요. 실행된 뒤 다시 눌러 주세요",
    }


def _parse_coord_entry(entry) -> tuple[float, float] | None:
    if isinstance(entry, dict) and "rx" in entry and "ry" in entry:
        try:
            rx, ry = float(entry["rx"]), float(entry["ry"])
            if 0.0 <= rx <= 1.0 and 0.0 <= ry <= 1.0:
                return rx, ry
        except Exception:
            return None
    if isinstance(entry, (list, tuple)) and len(entry) == 2:
        try:
            rx, ry = float(entry[0]), float(entry[1])
            if 0.0 <= rx <= 1.0 and 0.0 <= ry <= 1.0:
                return rx, ry
        except Exception:
            return None
    return None


def calibrate_gorilla_coord(channel_key: str, delay: float = 3.0) -> dict:
    if channel_key not in GORILLA_CHANNEL_LABELS:
        return {"ok": False, "status": "error", "message": f"알 수 없는 채널: {channel_key}"}
    label = GORILLA_CHANNEL_LABELS[channel_key]
    delay = max(1.0, min(10.0, float(delay or 3.0)))

    if not IS_WINDOWS:
        # Simulation fallback for preview/non-Windows tests
        cfg = load_config()
        sample = {"lovefm": (0.20, 0.14), "powerfm": (0.40, 0.14), "gorillam": (0.60, 0.14), "pick": (0.80, 0.14), "play": (0.50, 0.85)}
        rx, ry = sample.get(channel_key, (0.5, 0.5))
        cfg.setdefault("gorilla_channel_coords", {})[channel_key] = {"rx": rx, "ry": ry}
        save_config(cfg)
        return {
            "ok": True,
            "simulated": True,
            "channel": channel_key,
            "rx": rx,
            "ry": ry,
            "gorilla_channel_coords": cfg["gorilla_channel_coords"],
            "message": f"[시뮬레이션] {label} 좌표 저장됨 ({rx:.2f}, {ry:.2f})",
        }

    time.sleep(delay)
    hwnd = _find_gorilla_hwnd()
    if not hwnd:
        return {
            "ok": False,
            "status": "window_not_found",
            "channel": channel_key,
            "message": "고릴라 창을 찾지 못했어요. 먼저 고릴라 프로그램을 실행해 주세요",
        }
    cx, cy = _get_cursor_pos()
    left, top, right, bottom = _get_window_rect(hwnd)
    width = max(1, right - left)
    height = max(1, bottom - top)
    rx = round(max(0.0, min(1.0, (cx - left) / width)), 4)
    ry = round(max(0.0, min(1.0, (cy - top) / height)), 4)

    cfg = load_config()
    cfg.setdefault("gorilla_channel_coords", {})[channel_key] = {"rx": rx, "ry": ry}
    save_config(cfg)
    return {
        "ok": True,
        "simulated": False,
        "channel": channel_key,
        "rx": rx,
        "ry": ry,
        "gorilla_channel_coords": cfg["gorilla_channel_coords"],
        "message": f"{label} 좌표 저장 완료! ({rx:.2f}, {ry:.2f})",
    }


def toggle_gorilla_play(cfg: dict | None = None) -> dict:
    cfg = cfg or load_config()
    if not IS_WINDOWS:
        return {
            "ok": True,
            "status": "simulated",
            "simulated": True,
            "message": "[시뮬레이션] 고릴라 재생 / 정지",
        }

    play_coord = _parse_coord_entry((cfg.get("gorilla_channel_coords") or {}).get("play"))
    if play_coord:
        hwnd, err = _ensure_gorilla_hwnd(cfg)
        if not hwnd:
            return err or {"ok": False, "status": "error", "message": "고릴라 창을 찾지 못했어요"}
        try:
            _focus_and_click_ratio(hwnd, play_coord[0], play_coord[1])
            return {"ok": True, "status": "clicked", "simulated": False, "message": "고릴라 재생/정지를 눌렀어요"}
        except Exception as exc:
            return {"ok": False, "status": "error", "simulated": False, "message": f"재생 버튼 클릭 실패: {exc}"}

    hwnd = _find_gorilla_hwnd()
    user32 = ctypes.windll.user32
    if hwnd:
        try:
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, SW_RESTORE)
                time.sleep(0.08)
            user32.SetForegroundWindow(hwnd)
            time.sleep(0.08)
            press_vk(VK_SPACE)
            return {"ok": True, "status": "window_targeted", "simulated": False, "message": "고릴라 창에 재생/정지 전송됨"}
        except Exception:
            pass

    try:
        press_vk(VK_MEDIA_PLAY_PAUSE)
        return {"ok": True, "status": "media_key_fallback", "simulated": False, "message": "고릴라 창이 없어 미디어 재생/일시정지 키를 전송했습니다"}
    except Exception as exc:
        return {"ok": False, "status": "error", "simulated": False, "message": f"재생/일시정지 실패: {exc}"}


# ---------------------------------------------------------------------------
# Windows native key / launcher helpers
# ---------------------------------------------------------------------------

def press_vk(vk_code: int, repeat: int = 1) -> None:
    if not IS_WINDOWS:
        return
    user32 = ctypes.windll.user32
    for _ in range(max(1, repeat)):
        user32.keybd_event(vk_code, 0, 0, 0)
        time.sleep(0.02)
        user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
        if repeat > 1:
            time.sleep(0.03)


def press_combo(*vk_codes: int) -> None:
    if not IS_WINDOWS:
        return
    user32 = ctypes.windll.user32
    for code in vk_codes:
        user32.keybd_event(code, 0, 0, 0)
        time.sleep(0.02)
    for code in reversed(vk_codes):
        user32.keybd_event(code, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.02)


def launch_app_entry(entry: dict) -> tuple[bool, str]:
    label = entry.get("label", "앱")
    if not IS_WINDOWS:
        return True, f"[시뮬레이션] {label} 실행"

    uri = entry.get("uri")
    if uri:
        try:
            os.startfile(uri)  # type: ignore[attr-defined]
            return True, f"{label} 실행됨"
        except Exception as exc:
            return False, f"{label} 실행 실패: {exc}"

    paths = entry.get("paths") or []
    for raw_path in paths:
        expanded = os.path.expandvars(clean_path_input(raw_path))
        if os.path.isfile(expanded):
            try:
                subprocess.Popen([expanded], close_fds=True)
                return True, f"{label} 실행됨"
            except Exception as exc:
                return False, f"{label} 실행 실패: {exc}"

    cmd = entry.get("command")
    if cmd:
        try:
            subprocess.Popen(cmd, shell=isinstance(cmd, str), close_fds=True)
            return True, f"{label} 실행됨"
        except Exception as exc:
            return False, f"{label} 실행 실패: {exc}"

    fallback_url = entry.get("fallback_url")
    if fallback_url:
        parsed = urllib.parse.urlparse(fallback_url)
        if parsed.scheme in ("http", "https"):
            webbrowser.open(fallback_url)
            return True, f"{label} 웹 버전 열림"

    return False, f"{label} 실행 경로를 찾지 못했습니다 (config.json 확인)"


def switch_gorilla_channel(channel_key: str, cfg: dict) -> dict:
    label = GORILLA_CHANNEL_LABELS.get(channel_key, channel_key)
    custom = clean_path_input((cfg.get("gorilla_channels") or {}).get(channel_key, ""))
    if custom:
        parsed = urllib.parse.urlparse(custom)
        if not IS_WINDOWS:
            return {"ok": True, "status": "simulated", "channel": channel_key, "simulated": True, "message": f"[시뮬레이션] {label} 전환 ({custom})"}
        try:
            if parsed.scheme in ("http", "https"):
                webbrowser.open(custom)
            elif os.path.isfile(os.path.expandvars(custom)):
                subprocess.Popen([os.path.expandvars(custom)], close_fds=True)
            else:
                os.startfile(custom)  # type: ignore[attr-defined]
            return {"ok": True, "status": "channel_custom", "channel": channel_key, "simulated": False, "message": f"{label}으로 전환했어요"}
        except Exception as exc:
            return {"ok": False, "status": "error", "channel": channel_key, "simulated": False, "message": f"{label} 전환 실패: {exc}"}

    coord = _parse_coord_entry((cfg.get("gorilla_channel_coords") or {}).get(channel_key))
    if not coord:
        return {
            "ok": False,
            "status": "not_calibrated",
            "channel": channel_key,
            "simulated": not IS_WINDOWS,
            "message": "설정 → 고릴라 채널 좌표 저장에서 3초만 맞춰 주세요",
        }

    if IS_MAC:
        running, _h, _p = is_gorilla_running()
        if not running:
            launch_gorilla(cfg)
        return {
            "ok": False,
            "status": "mac_accessibility_needed",
            "channel": channel_key,
            "label": label,
            "simulated": False,
            "message": "macOS 자동 탭 클릭은 손쉬운 사용(Accessibility) 권한이 필요합니다. 고릴라 창을 열어두었습니다.",
        }
    if not IS_WINDOWS:
        return {"ok": True, "status": "simulated", "channel": channel_key, "label": label, "simulated": True, "message": f"[시뮬레이션] {label}으로 전환했어요 ({coord[0]:.2f}, {coord[1]:.2f})"}

    hwnd, err = _ensure_gorilla_hwnd(cfg)
    if not hwnd:
        return err or {"ok": False, "status": "error", "channel": channel_key, "message": "고릴라 창을 찾지 못했어요"}
    try:
        _focus_and_click_ratio(hwnd, coord[0], coord[1])
        return {"ok": True, "status": "clicked", "channel": channel_key, "label": label, "simulated": False, "message": f"{label}으로 전환했어요"}
    except Exception as exc:
        return {"ok": False, "status": "error", "channel": channel_key, "simulated": False, "message": f"{label} 전환 실패: {exc}"}



def cycle_gorilla_channel(cfg: dict, current_hint: str | None = None) -> dict:
    global _LAST_GORILLA_CHANNEL
    cur = (str(current_hint or "").strip().lower()) or _LAST_GORILLA_CHANNEL
    if cur in GORILLA_CHANNEL_ORDER:
        idx = (GORILLA_CHANNEL_ORDER.index(cur) + 1) % len(GORILLA_CHANNEL_ORDER)
    else:
        idx = 0
    next_ch = GORILLA_CHANNEL_ORDER[idx]
    res = switch_gorilla_channel(next_ch, cfg)
    label = GORILLA_CHANNEL_LABELS.get(next_ch, next_ch)
    res["channel"] = next_ch
    res["label"] = label
    if res.get("ok"):
        _LAST_GORILLA_CHANNEL = next_ch
        res["running"] = True
        res["gorilla_running"] = True
    return res


def find_kakaotalk(cfg: dict | None = None) -> str | None:
    cfg = cfg or {}
    if IS_MAC:
        return _find_mac_app(("kakaotalk", "kakao", "카카오톡"), clean_path_input(cfg.get("kakaotalk_path", "")))
    custom = clean_path_input(cfg.get("kakaotalk_path", ""))
    if custom:
        expanded = os.path.expandvars(custom)
        if os.path.isfile(expanded):
            return expanded

    common_paths = [
        r"C:\Program Files (x86)\Kakao\KakaoTalk\KakaoTalk.exe",
        r"C:\Program Files\Kakao\KakaoTalk\KakaoTalk.exe",
        r"%LOCALAPPDATA%\Kakao\KakaoTalk\KakaoTalk.exe",
    ]
    for raw in common_paths:
        expanded = os.path.expandvars(raw)
        if os.path.isfile(expanded):
            return expanded

    shortcut_dirs = [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%USERPROFILE%\Desktop"),
    ]
    keywords = ("kakaotalk", "kakao", "카카오톡")
    for base in shortcut_dirs:
        if not os.path.isdir(base):
            continue
        try:
            for root, _dirs, files in os.walk(base):
                depth = root[len(base):].count(os.sep)
                if depth > 2:
                    continue
                for fname in files:
                    low = fname.lower()
                    if low.endswith(".lnk") and any(k in low for k in keywords):
                        return os.path.join(root, fname)
        except OSError:
            continue
    return None


def launch_kakaotalk(cfg: dict) -> dict:
    if IS_MAC:
        path = find_kakaotalk(cfg)
        if not path:
            return {"ok": False, "status": "not_found", "simulated": False, "message": "설치된 KakaoTalk.app을 못 찾았어요. config.json의 kakaotalk_path를 지정해 주세요"}
        ok, res = _mac_open_app(path)
        return {"ok": ok, "status": "launched" if ok else "error", "simulated": False, "message": "카카오톡을 열었어요" if ok else f"카카오톡 실행 실패: {res}"}
    if not IS_WINDOWS:
        return {"ok": True, "status": "simulated", "simulated": True, "message": "[시뮬레이션] 카카오톡 실행"}
    path = find_kakaotalk(cfg)
    if not path:
        return {
            "ok": False,
            "status": "not_found",
            "simulated": False,
            "message": "설치된 카카오톡을 못 찾았어요. config.json의 kakaotalk_path를 지정해 주세요",
        }
    try:
        os.startfile(path)  # type: ignore[attr-defined]
        return {"ok": True, "status": "ok", "simulated": False, "message": "카카오톡을 열었어요"}
    except Exception as exc:
        return {"ok": False, "status": "error", "simulated": False, "message": f"카카오톡 실행 실패: {exc}"}



def _find_window_by_keywords(keywords: tuple[str, ...]) -> int:
    if not IS_WINDOWS:
        return 0
    user32 = ctypes.windll.user32
    found = [0]

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def enum_cb(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.lower()
        if any(k in title for k in keywords):
            found[0] = int(hwnd)
            return False
        return True

    try:
        user32.EnumWindows(enum_cb, 0)
    except Exception:
        pass
    return found[0]


def _bring_window_to_front(hwnd: int) -> bool:
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        user32 = ctypes.windll.user32
        user32.ShowWindow(hwnd, SW_RESTORE)
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False


def _scan_shortcuts_and_exes(keywords: tuple[str, ...], extra_paths: tuple[str, ...] = ()) -> str | None:
    for raw in extra_paths:
        expanded = os.path.expandvars(raw)
        if os.path.isfile(expanded):
            return expanded

    shortcut_dirs = [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%USERPROFILE%\Desktop"),
    ]
    for base in shortcut_dirs:
        if not os.path.isdir(base):
            continue
        try:
            for root, _dirs, files in os.walk(base):
                if root[len(base):].count(os.sep) > 2:
                    continue
                for fname in files:
                    low = fname.lower()
                    if low.endswith(".lnk") and any(k in low for k in keywords):
                        return os.path.join(root, fname)
        except OSError:
            continue

    install_dirs = [
        os.path.expandvars(r"%LOCALAPPDATA%\Programs"),
        os.path.expandvars(r"%LOCALAPPDATA%"),
        r"C:\Program Files",
        r"C:\Program Files (x86)",
    ]
    for base in install_dirs:
        if not os.path.isdir(base):
            continue
        try:
            for root, _dirs, files in os.walk(base):
                if root[len(base):].count(os.sep) > 2:
                    continue
                for fname in files:
                    low = fname.lower()
                    if low.endswith(".exe") and any(k in low for k in keywords):
                        return os.path.join(root, fname)
        except OSError:
            continue
    return None


def find_whale(cfg: dict | None = None) -> str | None:
    cfg = cfg or {}
    if IS_MAC:
        return _find_mac_app(APP_DETECT_KEYWORDS["whale"], clean_path_input(str(cfg.get("whale_path", ""))))
    custom = clean_path_input(str(cfg.get("whale_path", "")))
    if custom:
        expanded = os.path.expandvars(custom)
        if os.path.isfile(expanded):
            return expanded
    common_paths = (
        r"C:\Program Files\Naver\Naver Whale\Application\whale.exe",
        r"C:\Program Files (x86)\Naver\Naver Whale\Application\whale.exe",
        r"%LOCALAPPDATA%\Naver\Naver Whale\Application\whale.exe",
    )
    return _scan_shortcuts_and_exes(APP_DETECT_KEYWORDS["whale"], common_paths)


def launch_whale(cfg: dict | None = None) -> dict:
    cfg = cfg or {}
    if IS_MAC:
        path = find_whale(cfg)
        if not path:
            return {"ok": False, "status": "not_found", "simulated": False, "message": "설치된 Naver Whale.app을 못 찾았어요. 설정에서 경로를 지정해 주세요"}
        ok, res = _mac_open_app(path)
        return {"ok": ok, "status": "launched" if ok else "error", "simulated": False, "message": "웨일을 열었어요" if ok else f"웨일 실행 실패: {res}"}
    if not IS_WINDOWS:
        return {"ok": True, "status": "simulated", "simulated": True, "message": "[시뮬레이션] 네이버 웨일 실행"}
    hwnd = _find_window_by_keywords(APP_DETECT_KEYWORDS["whale"])
    if hwnd and _bring_window_to_front(hwnd):
        return {"ok": True, "status": "focused", "simulated": False, "message": "웨일 창을 앞으로 가져왔어요"}
    path = find_whale(cfg)
    if not path:
        return {
            "ok": False,
            "status": "not_found",
            "simulated": False,
            "message": "설치된 웨일을 못 찾았어요. 설정에서 whale.exe 경로를 지정해 주세요",
        }
    try:
        os.startfile(path)  # type: ignore[attr-defined]
        return {"ok": True, "status": "launched", "simulated": False, "message": "웨일을 열었어요"}
    except Exception as exc:
        return {"ok": False, "status": "error", "simulated": False, "message": f"웨일 실행 실패: {exc}"}


def find_agent_app(agent_key: str, cfg: dict | None = None) -> str | None:
    cfg = cfg or {}
    if IS_MAC:
        kws = APP_DETECT_KEYWORDS.get(agent_key, (agent_key,))
        return _find_mac_app(kws, clean_path_input(str((cfg.get("agents") or {}).get(agent_key, ""))))
    custom = clean_path_input(str((cfg.get("agents") or {}).get(agent_key, "")))
    if custom and not custom.lower().startswith(("http://", "https://")):
        expanded = os.path.expandvars(custom)
        if os.path.isfile(expanded):
            return expanded
    common_map = {
        "chatgpt": (
            r"%LOCALAPPDATA%\Programs\ChatGPT\ChatGPT.exe",
            r"C:\Program Files\ChatGPT\ChatGPT.exe",
            r"C:\Program Files (x86)\ChatGPT\ChatGPT.exe",
        ),
        "gemini": (
            r"%LOCALAPPDATA%\Programs\Gemini\Gemini.exe",
            r"C:\Program Files\Gemini\Gemini.exe",
        ),
        "hermes": (
            r"%LOCALAPPDATA%\Programs\Hermes\Hermes.exe",
            r"C:\Program Files\Hermes\Hermes.exe",
        ),
        "openbot": (
            r"%LOCALAPPDATA%\Programs\OpenBot\OpenBot.exe",
            r"C:\Program Files\OpenBot\OpenBot.exe",
        ),
    }
    kws = APP_DETECT_KEYWORDS.get(agent_key, (agent_key,))
    return _scan_shortcuts_and_exes(kws, common_map.get(agent_key, ()))


def launch_agent(agent_key: str, override_target=None, cfg: dict | None = None) -> dict:
    cfg = cfg or {}
    label = AGENT_LABELS.get(agent_key, agent_key)
    kws = APP_DETECT_KEYWORDS.get(agent_key, (agent_key,))

    # 1. If already running on Windows, restore and bring window to front
    if IS_WINDOWS:
        hwnd = _find_window_by_keywords(kws)
        if hwnd and _bring_window_to_front(hwnd):
            return {"ok": True, "status": "focused", "simulated": False, "message": f"{label} 창을 앞으로 가져왔어요"}

    # 2. Check override path (ignore bare action keys and web URLs)
    raw_override = clean_path_input(str(override_target or "")) if override_target not in (None, "", agent_key, f"agent_{agent_key}") else ""
    if raw_override.lower().startswith(("http://", "https://")):
        raw_override = ""
    cfg_target = clean_path_input(str((cfg.get("agents") or {}).get(agent_key, "")))
    if cfg_target.lower().startswith(("http://", "https://")):
        cfg_target = ""

    target = raw_override or cfg_target

    if IS_MAC:
        mac_path = None
        if target and not target.lower().startswith(("http://", "https://")):
            exp = os.path.expanduser(target)
            if os.path.exists(exp):
                mac_path = exp
        if not mac_path:
            mac_path = find_agent_app(agent_key, cfg)
        if not mac_path:
            return {
                "ok": False,
                "status": "not_found",
                "simulated": False,
                "message": "설정 → 에이전트 프로그램 경로에서 .app 실행 파일을 지정해 주세요",
            }
        ok, res = _mac_open_app(mac_path)
        return {"ok": ok, "status": "launched" if ok else "error", "simulated": False, "message": f"{label} 실행됨" if ok else f"{label} 실행 실패: {res}"}

    if not IS_WINDOWS:
        if target:
            return {"ok": True, "status": "simulated", "simulated": True, "message": f"[시뮬레이션] {label} 실행 ({target})"}
        return {
            "ok": False,
            "status": "not_found",
            "simulated": True,
            "message": "설정 → 에이전트 프로그램 경로에서 실행 파일을 지정해 주세요",
        }

    # 3. Auto-detect local executable / shortcut if not configured
    if not target or not os.path.isfile(os.path.expandvars(target)):
        detected = find_agent_app(agent_key, cfg)
        if detected:
            target = detected

    if not target or not os.path.isfile(os.path.expandvars(target)):
        return {
            "ok": False,
            "status": "not_found",
            "simulated": False,
            "message": "설정 → 에이전트 프로그램 경로에서 실행 파일을 지정해 주세요",
        }

    expanded = os.path.expandvars(target)
    try:
        os.startfile(expanded)  # type: ignore[attr-defined]
        return {"ok": True, "status": "launched", "simulated": False, "message": f"{label} 실행됨"}
    except Exception as exc:
        return {"ok": False, "status": "error", "simulated": False, "message": f"{label} 실행 실패: {exc}"}


def _find_gorilla_process_name() -> str | None:
    if not IS_WINDOWS:
        return None
    try:
        out = subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=3,
        )
        keywords = ("gorilla", "gorealra", "고릴라")
        for line in out.splitlines():
            parts = [p.strip().strip('"') for p in line.split('","')]
            if not parts:
                continue
            img = parts[0]
            if any(k in img.lower() for k in keywords):
                return img
    except Exception:
        pass
    return None


def is_gorilla_running() -> tuple[bool, int, str | None]:
    if IS_MAC:
        running, proc = _mac_is_app_running(GORILLA_KEYWORDS)
        return running, 0, proc
    if not IS_WINDOWS:
        return _SIMULATED_GORILLA_RUNNING, 0, None
    hwnd = _find_gorilla_hwnd()
    exe_name = _find_gorilla_process_name()
    return bool(hwnd or exe_name), hwnd, exe_name


def close_gorilla(hwnd: int = 0, exe_name: str | None = None) -> bool:
    if not IS_WINDOWS:
        return True
    user32 = ctypes.windll.user32
    if hwnd:
        try:
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            for _ in range(8):
                time.sleep(0.15)
                if not _find_gorilla_hwnd():
                    return True
        except Exception:
            pass
    target_exe = exe_name or _find_gorilla_process_name()
    if target_exe:
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", target_exe],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=4,
            )
            return True
        except Exception:
            return False
    return not bool(_find_gorilla_hwnd())


def toggle_gorilla(cfg: dict) -> dict:
    global _SIMULATED_GORILLA_RUNNING
    running, hwnd, exe_name = is_gorilla_running()
    if IS_MAC:
        if not running:
            res = launch_gorilla(cfg)
            res["running"] = bool(res.get("ok"))
            res["gorilla_running"] = bool(res.get("ok"))
            if res.get("ok"):
                res["message"] = "고릴라를 켰어요"
            return res
        app_path = _find_mac_app(GORILLA_KEYWORDS, clean_path_input(cfg.get("gorilla_path", "")))
        app_name = _mac_app_name(app_path) if app_path else (exe_name or "SBS Gorilla")
        ok, err = _mac_run_osascript(f'tell application "{app_name}" to quit')
        if ok:
            return {"ok": True, "status": "stopped", "running": False, "gorilla_running": False, "simulated": False, "message": "고릴라를 껐어요"}
        return {"ok": False, "status": "error", "running": True, "gorilla_running": True, "simulated": False, "message": f"고릴라 종료 실패: {err}"}
    if not IS_WINDOWS:
        _SIMULATED_GORILLA_RUNNING = not _SIMULATED_GORILLA_RUNNING
        if _SIMULATED_GORILLA_RUNNING:
            return {"ok": True, "status": "simulated", "running": True, "gorilla_running": True, "simulated": True, "message": "[시뮬레이션] 고릴라를 켰어요"}
        return {"ok": True, "status": "simulated", "running": False, "gorilla_running": False, "simulated": True, "message": "[시뮬레이션] 고릴라를 껐어요"}

    if not running:
        res = launch_gorilla(cfg)
        if not res.get("ok"):
            res["running"] = False
            res["gorilla_running"] = False
            return res
        return {"ok": True, "status": "started", "running": True, "gorilla_running": True, "simulated": False, "message": "고릴라를 켰어요"}

    closed = close_gorilla(hwnd, exe_name)
    if closed:
        return {"ok": True, "status": "stopped", "running": False, "gorilla_running": False, "simulated": False, "message": "고릴라를 껐어요"}
    return {"ok": False, "status": "error", "running": True, "gorilla_running": True, "simulated": False, "message": "고릴라를 종료하지 못했어요"}



# ---------------------------------------------------------------------------
# macOS Native Helpers (zero-dependency via osascript / open / pmset / pgrep)
# ---------------------------------------------------------------------------

def _mac_run_osascript(script: str, timeout: int = 4) -> tuple[bool, str]:
    try:
        res = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return res.returncode == 0, (res.stdout or res.stderr or "").strip()
    except Exception as exc:
        return False, str(exc)


def _find_mac_app(keywords: tuple[str, ...], custom_path: str = "") -> str | None:
    if custom_path:
        expanded = os.path.expanduser(clean_path_input(custom_path))
        if os.path.exists(expanded) and expanded.lower().endswith(".app"):
            return expanded
    search_roots = [
        "/Applications",
        "/System/Applications",
        os.path.expanduser("~/Applications"),
    ]
    for root_dir in search_roots:
        if not os.path.isdir(root_dir):
            continue
        try:
            for entry in os.listdir(root_dir):
                low = entry.lower()
                if low.endswith(".app") and any(k in low for k in keywords):
                    return os.path.join(root_dir, entry)
        except OSError:
            continue
        try:
            for sub in os.listdir(root_dir):
                sub_path = os.path.join(root_dir, sub)
                if not os.path.isdir(sub_path) or sub.lower().endswith(".app"):
                    continue
                for entry in os.listdir(sub_path):
                    low = entry.lower()
                    if low.endswith(".app") and any(k in low for k in keywords):
                        return os.path.join(sub_path, entry)
        except OSError:
            continue
    return None


def _mac_app_name(app_path_or_name: str) -> str:
    base = os.path.basename(app_path_or_name.rstrip("/"))
    if base.lower().endswith(".app"):
        return base[:-4]
    return base


def _mac_open_app(app_path: str) -> tuple[bool, str]:
    try:
        subprocess.Popen(["open", "-a", app_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, _mac_app_name(app_path)
    except Exception:
        try:
            subprocess.Popen(["open", app_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, _mac_app_name(app_path)
        except Exception as exc:
            return False, str(exc)


def _mac_is_app_running(keywords: tuple[str, ...]) -> tuple[bool, str | None]:
    ok, out = _mac_run_osascript(
        'tell application "System Events" to get name of every process whose background only is false'
    )
    if ok and out:
        for proc in [x.strip() for x in out.split(",")]:
            if any(k in proc.lower() for k in keywords):
                return True, proc
    for kw in keywords:
        try:
            res = subprocess.run(["pgrep", "-fi", kw], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
            if res.returncode == 0:
                return True, kw
        except Exception:
            pass
    return False, None


def _mac_volume_step(delta: int) -> tuple[bool, str]:
    ok, cur_s = _mac_run_osascript("output volume of (get volume settings)")
    try:
        cur = int(float(cur_s)) if ok else 50
    except ValueError:
        cur = 50
    nxt = max(0, min(100, cur + delta))
    ok2, err = _mac_run_osascript(f"set volume output volume {nxt}")
    if ok2:
        return True, f"볼륨 {nxt}%"
    return False, f"볼륨 조절 실패: {err}"


def _mac_toggle_mute() -> tuple[bool, str]:
    ok, cur_s = _mac_run_osascript("output muted of (get volume settings)")
    muted = ok and cur_s.strip().lower() == "true"
    nxt = "false" if muted else "true"
    ok2, err = _mac_run_osascript(f"set volume output muted {nxt}")
    if ok2:
        return True, "음소거 해제" if muted else "음소거 켜짐"
    return False, f"음소거 전환 실패: {err}"


def _mac_media_action(action: str) -> tuple[bool, str]:
    script_map = {
        "media_play_pause": (
            """if application "Spotify" is running then
  tell application "Spotify" to playpause
else if application "Music" is running then
  tell application "Music" to playpause
else
  error "실행 중인 음악 앱이 없습니다"
end if""",
            "재생 / 일시정지",
        ),
        "media_next": (
            """if application "Spotify" is running then
  tell application "Spotify" to next track
else if application "Music" is running then
  tell application "Music" to next track
else
  error "실행 중인 음악 앱이 없습니다"
end if""",
            "다음 곡",
        ),
        "media_prev": (
            """if application "Spotify" is running then
  tell application "Spotify" to previous track
else if application "Music" is running then
  tell application "Music" to previous track
else
  error "실행 중인 음악 앱이 없습니다"
end if""",
            "이전 곡",
        ),
        "media_stop": (
            """if application "Spotify" is running then
  tell application "Spotify" to pause
else if application "Music" is running then
  tell application "Music" to stop
else
  error "실행 중인 음악 앱이 없습니다"
end if""",
            "재생 정지",
        ),
    }
    script, label = script_map[action]
    ok, err = _mac_run_osascript(script)
    if ok:
        return True, label
    return False, f"{label}: {err or 'Music/Spotify 앱이 실행 중이 아닙니다'}"


def _mac_key_action(action: str) -> tuple[bool, str]:
    mapping = {
        "show_desktop": ('tell application "System Events" to key code 103', "바탕화면 보기"),
        "task_view": ('tell application "System Events" to key code 126 using control down', "Mission Control"),
        "alt_tab": ('tell application "System Events" to keystroke tab using command down', "앱 전환 (Cmd+Tab)"),
        "copy": ('tell application "System Events" to keystroke "c" using command down', "복사 (Cmd+C)"),
        "paste": ('tell application "System Events" to keystroke "v" using command down', "붙여넣기 (Cmd+V)"),
        "undo": ('tell application "System Events" to keystroke "z" using command down', "실행 취소 (Cmd+Z)"),
    }
    script, label = mapping[action]
    ok, err = _mac_run_osascript(script)
    if ok:
        return True, label
    if "not allowed" in err.lower() or "1002" in err:
        return False, "macOS 시스템 설정 → 개인정보 보호 및 보안 → 손쉬운 사용에서 터미널을 허용해 주세요"
    return False, f"{label} 실패: {err}"


def execute_action(action: str, value=None, cfg: dict | None = None) -> dict:
    cfg = cfg or load_config()
    action = (action or "").strip()

    if action == "gorilla":
        return launch_gorilla(cfg)

    if action == "gorilla_toggle":
        return toggle_gorilla(cfg)

    if action in ("gorilla_play_pause", "gorilla_play"):
        return toggle_gorilla_play(cfg)

    if action == "gorilla_lovefm":
        return switch_gorilla_channel("lovefm", cfg)

    if action == "gorilla_powerfm":
        return switch_gorilla_channel("powerfm", cfg)

    if action == "gorilla_gorillam":
        return switch_gorilla_channel("gorillam", cfg)

    if action == "gorilla_pick":
        return switch_gorilla_channel("pick", cfg)

    if action == "gorilla_next_channel":
        return cycle_gorilla_channel(cfg, value)

    if action in ("open_kakaotalk", "kakaotalk"):
        return launch_kakaotalk(cfg)

    if action in ("open_whale", "whale"):
        return launch_whale(cfg)

    if action in ("agent_chatgpt", "agent_gemini", "agent_hermes", "agent_openbot"):
        return launch_agent(action.replace("agent_", "", 1), value, cfg)

    key_actions = {
        "media_play_pause": (lambda: press_vk(VK_MEDIA_PLAY_PAUSE), "재생 / 일시정지"),
        "media_next": (lambda: press_vk(VK_MEDIA_NEXT_TRACK), "다음 곡"),
        "media_prev": (lambda: press_vk(VK_MEDIA_PREV_TRACK), "이전 곡"),
        "media_stop": (lambda: press_vk(VK_MEDIA_STOP), "재생 정지"),
        "vol_up": (lambda: press_vk(VK_VOLUME_UP, int(value) if str(value or "").isdigit() else 2), "볼륨 올림"),
        "vol_down": (lambda: press_vk(VK_VOLUME_DOWN, int(value) if str(value or "").isdigit() else 2), "볼륨 내림"),
        "vol_mute": (lambda: press_vk(VK_VOLUME_MUTE), "음소거 전환"),
        "screenshot": (lambda: press_combo(VK_LWIN, VK_SHIFT, VK_S), "화면 캡처 (Win+Shift+S)"),
        "show_desktop": (lambda: press_combo(VK_LWIN, VK_D), "바탕화면 보기 (Win+D)"),
        "task_view": (lambda: press_combo(VK_LWIN, VK_TAB), "작업 보기 (Win+Tab)"),
        "alt_tab": (lambda: press_combo(VK_MENU, VK_TAB), "창 전환 (Alt+Tab)"),
        "copy": (lambda: press_combo(VK_CONTROL, VK_C), "복사 (Ctrl+C)"),
        "paste": (lambda: press_combo(VK_CONTROL, VK_V), "붙여넣기 (Ctrl+V)"),
        "undo": (lambda: press_combo(VK_CONTROL, VK_Z), "실행 취소 (Ctrl+Z)"),
    }

    if action in key_actions:
        fn, label = key_actions[action]
        if IS_MAC:
            if action == "vol_up":
                step = int(value) if str(value or "").isdigit() else 6
                ok, msg = _mac_volume_step(step)
            elif action == "vol_down":
                step = int(value) if str(value or "").isdigit() else 6
                ok, msg = _mac_volume_step(-step)
            elif action == "vol_mute":
                ok, msg = _mac_toggle_mute()
            elif action == "screenshot":
                try:
                    subprocess.Popen(["screencapture", "-i", "-c"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    ok, msg = True, "영역 캡처 (클립보드 복사)"
                except Exception as exc:
                    ok, msg = False, f"화면 캡처 실패: {exc}"
            elif action in ("media_play_pause", "media_next", "media_prev", "media_stop"):
                ok, msg = _mac_media_action(action)
            else:
                ok, msg = _mac_key_action(action)
            return {"ok": ok, "status": "ok" if ok else "error", "message": msg, "simulated": False}
        if not IS_WINDOWS:
            return {"ok": True, "status": "simulated", "message": f"[시뮬레이션] {label}", "simulated": True}
        try:
            fn()
            return {"ok": True, "status": "ok", "message": label, "simulated": False}
        except Exception as exc:
            return {"ok": False, "status": "error", "message": f"{label} 실패: {exc}", "simulated": False}

    if action == "lock_pc":
        if IS_MAC:
            try:
                subprocess.Popen(["pmset", "displaysleepnow"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return {"ok": True, "status": "ok", "message": "화면 잠금 / 끄기", "simulated": False}
            except Exception as exc:
                return {"ok": False, "status": "error", "message": f"화면 잠금 실패: {exc}", "simulated": False}
        if not IS_WINDOWS:
            return {"ok": True, "status": "simulated", "message": "[시뮬레이션] PC 화면 잠금", "simulated": True}
        try:
            ctypes.windll.user32.LockWorkStation()
            return {"ok": True, "status": "ok", "message": "PC 화면 잠금", "simulated": False}
        except Exception as exc:
            return {"ok": False, "status": "error", "message": f"잠금 실패: {exc}", "simulated": False}

    if action == "open_url":
        target = str(value or "").strip()
        parsed = urllib.parse.urlparse(target)
        if parsed.scheme not in ("http", "https"):
            return {"ok": False, "status": "error", "message": "허용되지 않은 URL 형식입니다 (http/https만 가능)", "simulated": False}
        if not IS_WINDOWS:
            return {"ok": True, "status": "simulated", "message": f"[시뮬레이션] URL 열기: {target}", "simulated": True}
        webbrowser.open(target)
        return {"ok": True, "status": "ok", "message": "브라우저에서 열림", "simulated": False}

    if IS_MAC:
        mac_builtin = {
            "explorer": ("Finder", ["open", os.path.expanduser("~")]),
            "calculator": ("Calculator", ["open", "-a", "Calculator"]),
            "notepad": ("TextEdit", ["open", "-a", "TextEdit"]),
            "taskmgr": ("Activity Monitor", ["open", "-a", "Activity Monitor"]),
            "settings": ("System Settings", ["open", "-a", "System Settings"]),
        }
        if action in mac_builtin:
            m_label, m_cmd = mac_builtin[action]
            try:
                subprocess.Popen(m_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return {"ok": True, "status": "ok", "message": f"{m_label} 열림", "simulated": False}
            except Exception as exc:
                return {"ok": False, "status": "error", "message": f"{m_label} 실행 실패: {exc}", "simulated": False}

    apps = cfg.get("apps") or {}
    if action in apps and isinstance(apps[action], dict):
        ok, msg = launch_app_entry(apps[action])
        return {"ok": ok, "status": "ok" if ok else "error", "message": msg, "simulated": not IS_NATIVE}

    return {"ok": False, "status": "error", "message": f"알 수 없는 명령: {action}", "simulated": False}


# ---------------------------------------------------------------------------
# Lightweight RFC 5545 iCal parser (stdlib only)
# ---------------------------------------------------------------------------

def _unfold_ical_lines(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines: list[str] = []
    for line in text.split("\n"):
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    return lines


def _unescape_ical_text(val: str) -> str:
    return (
        val.replace("\\n", " ")
        .replace("\\N", " ")
        .replace("\\,", ",")
        .replace("\\;", ";")
        .replace("\\\\", "\\")
        .strip()
    )


def _parse_ical_dt(raw: str, tz_offset_hours: int = 9) -> tuple[datetime.datetime | None, bool]:
    val = raw.strip()
    local_tz = datetime.timezone(datetime.timedelta(hours=tz_offset_hours))
    if re.fullmatch(r"\d{8}", val):
        try:
            return datetime.datetime.strptime(val, "%Y%m%d").replace(tzinfo=local_tz), True
        except ValueError:
            return None, True
    if re.fullmatch(r"\d{8}T\d{6}Z", val):
        try:
            dt = datetime.datetime.strptime(val, "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc)
            return dt.astimezone(local_tz), False
        except ValueError:
            return None, False
    if re.fullmatch(r"\d{8}T\d{6}", val):
        try:
            return datetime.datetime.strptime(val, "%Y%m%dT%H%M%S").replace(tzinfo=local_tz), False
        except ValueError:
            return None, False
    return None, False


def fetch_calendar_events(cfg: dict) -> dict:
    cal_cfg = cfg.get("calendar") or {}
    ical_url = str(cal_cfg.get("ical_url") or "").strip()
    max_events = int(cal_cfg.get("max_events") or 8)

    if not ical_url:
        now = datetime.datetime.now()
        return {
            "ok": True,
            "configured": False,
            "demo": True,
            "events": [
                {
                    "title": "Google 캘린더 iCal 주소 미설정 (샘플)",
                    "start": now.replace(minute=0, second=0, microsecond=0).isoformat(),
                    "display_time": "안내",
                    "display_date": "오늘",
                    "location": "설정 > Google 캘린더 iCal 주소 입력",
                    "all_day": True,
                }
            ],
        }

    parsed = urllib.parse.urlparse(ical_url)
    if parsed.scheme not in ("http", "https"):
        return {
            "ok": False,
            "configured": True,
            "demo": False,
            "error": "iCal URL은 http:// 또는 https://로 시작해야 합니다.",
            "events": [],
        }

    try:
        req = urllib.request.Request(ical_url, headers={"User-Agent": "StreamDeckLocal/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "ok": False,
            "configured": True,
            "demo": False,
            "error": f"캘린더 불러오기 실패: {exc}",
            "events": [],
        }

    local_tz = datetime.timezone(datetime.timedelta(hours=9))
    now = datetime.datetime.now(tz=local_tz)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    horizon = today_start + datetime.timedelta(days=7)

    events: list[dict] = []
    in_event = False
    cur: dict[str, str] = {}

    for line in _unfold_ical_lines(raw_text):
        if line == "BEGIN:VEVENT":
            in_event = True
            cur = {}
            continue
        if line == "END:VEVENT":
            if in_event and cur.get("DTSTART"):
                dt_start, all_day = _parse_ical_dt(cur["DTSTART"])
                dt_end, _ = _parse_ical_dt(cur["DTEND"]) if cur.get("DTEND") else (None, all_day)
                if dt_start is not None:
                    effective_end = dt_end or (dt_start + datetime.timedelta(hours=24 if all_day else 1))
                    if effective_end >= today_start and dt_start <= horizon:
                        if dt_start.date() == now.date():
                            d_label = "오늘"
                        elif dt_start.date() == (now.date() + datetime.timedelta(days=1)):
                            d_label = "내일"
                        else:
                            d_label = f"{dt_start.month}/{dt_start.day}"
                        t_label = "종일" if all_day else dt_start.strftime("%H:%M")
                        events.append(
                            {
                                "title": _unescape_ical_text(cur.get("SUMMARY", "(제목 없음)")),
                                "start": dt_start.isoformat(),
                                "display_time": t_label,
                                "display_date": d_label,
                                "location": _unescape_ical_text(cur.get("LOCATION", "")),
                                "all_day": all_day,
                            }
                        )
            in_event = False
            cur = {}
            continue
        if in_event and ":" in line:
            key_part, val_part = line.split(":", 1)
            base_key = key_part.split(";", 1)[0].upper()
            if base_key in ("DTSTART", "DTEND", "SUMMARY", "LOCATION"):
                cur[base_key] = val_part

    events.sort(key=lambda e: e["start"])
    return {
        "ok": True,
        "configured": True,
        "demo": False,
        "events": events[:max_events],
    }



# ---------------------------------------------------------------------------
# Lightweight AI News RSS aggregator (stdlib only, 20-minute cache)
# ---------------------------------------------------------------------------

_NEWS_CACHE: dict[str, dict] = {}
_NEWS_TTL_SEC = 20 * 60

_NEWS_FEEDS = {
    "ko": [
        ("Google 뉴스", "https://news.google.com/rss/search?q=AI+%EC%9D%B8%EA%B3%B5%EC%A7%80%EB%8A%A5&hl=ko&gl=KR&ceid=KR:ko"),
    ],
    "en": [
        ("MIT Tech Review", "https://www.technologyreview.com/feed/"),
        ("The Verge AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
        ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ],
}


def _strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", html.unescape(text or "")).strip()


def _parse_rss_xml(raw_xml: str, default_source: str, limit: int = 4) -> list[dict]:
    items: list[dict] = []
    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError:
        return items

    # RSS 2.0 <item>
    for node in root.findall(".//item"):
        title = _strip_tags(node.findtext("title") or "")
        link = (node.findtext("link") or "").strip()
        src_el = node.find("source")
        source = _strip_tags(src_el.text) if (src_el is not None and src_el.text) else default_source
        # Clean Google News trailing " - Source"
        if " - " in title and default_source == "Google 뉴스":
            parts = title.rsplit(" - ", 1)
            title, source = parts[0].strip(), parts[1].strip() or source
        pub = (node.findtext("pubDate") or "").strip()
        if title and link.startswith(("http://", "https://")):
            items.append({"title": title, "source": source, "link": link, "pubDate": pub})
        if len(items) >= limit:
            return items

    # Atom <entry>
    atom_ns = "{http://www.w3.org/2005/Atom}"
    for entry in root.findall(f".//{atom_ns}entry"):
        title = _strip_tags(entry.findtext(f"{atom_ns}title") or "")
        link = ""
        link_el = entry.find(f"{atom_ns}link")
        if link_el is not None:
            link = (link_el.attrib.get("href") or "").strip()
        pub = (entry.findtext(f"{atom_ns}updated") or entry.findtext(f"{atom_ns}published") or "").strip()
        if title and link.startswith(("http://", "https://")):
            items.append({"title": title, "source": default_source, "link": link, "pubDate": pub})
        if len(items) >= limit:
            return items
    return items


def fetch_ai_news(mode: str = "ko") -> dict:
    mode = "en" if str(mode).lower() == "en" else "ko"
    now_ts = time.time()
    cached = _NEWS_CACHE.get(mode)
    if cached and (now_ts - cached["ts"]) < _NEWS_TTL_SEC:
        return cached["payload"]

    collected: list[dict] = []
    for source_name, url in _NEWS_FEEDS[mode]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 StreamDeckLocal/1.2"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                raw_xml = resp.read().decode("utf-8", errors="replace")
            collected.extend(_parse_rss_xml(raw_xml, source_name, limit=3 if mode == "en" else 6))
        except Exception:
            continue

    if not collected:
        sample = (
            [
                {"title": "오프라인 상태입니다 — 연결 시 최신 한국어 AI 뉴스가 표시돼요", "source": "안내", "link": "https://news.google.com", "pubDate": ""},
            ]
            if mode == "ko"
            else [
                {"title": "Offline — Connect to load latest AI headlines from MIT Tech Review, The Verge & TechCrunch", "source": "Info", "link": "https://www.technologyreview.com", "pubDate": ""},
            ]
        )
        payload = {"ok": True, "demo": True, "mode": mode, "items": sample}
        return payload

    payload = {"ok": True, "demo": False, "mode": mode, "items": collected[:6]}
    _NEWS_CACHE[mode] = {"ts": now_ts, "payload": payload}
    return payload


# ---------------------------------------------------------------------------
# HTTP Request Handler
# ---------------------------------------------------------------------------

class DeckHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {self.client_address[0]} - {format % args}")

    def _send_cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str | None = None) -> None:
        if not path.is_file():
            self._send_json({"ok": False, "error": "Not found"}, status=404)
            return
        data = path.read_bytes()
        ctype = content_type or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/json", "application/javascript"):
            ctype = f"{ctype}; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self._send_cors()
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._send_file(STATIC_DIR / "index.html", "text/html")
            return
        if path == "/manifest.json":
            self._send_file(MANIFEST_PATH, "application/manifest+json")
            return
        if path.startswith("/static/"):
            rel = path[len("/static/"):].lstrip("/\\")
            target = (STATIC_DIR / rel).resolve()
            if str(target).startswith(str(STATIC_DIR.resolve())) and target.is_file():
                self._send_file(target)
                return
            self._send_json({"ok": False, "error": "Not found"}, status=404)
            return

        if path == "/api/health":
            self._send_json(
                {
                    "ok": True,
                    "platform": sys.platform,
                    "windows_native": IS_WINDOWS,
                    "mac_native": IS_MAC,
                    "platform": platform.system().lower(),
                    "version": "1.1.0",
                }
            )
            return

        if path == "/api/gorilla/status":
            running, _hwnd, _exe = is_gorilla_running()
            self._send_json(
                {
                    "ok": True,
                    "running": running,
                    "gorilla_running": running,
                    "simulated": not IS_WINDOWS,
                }
            )
            return

        if path == "/api/config":
            cfg = load_config()
            ical = str(cfg.get("calendar", {}).get("ical_url", "")).strip()
            g_path, g_src = find_gorilla(cfg, use_cache=True)
            self._send_json(
                {
                    "ok": True,
                    "gorilla_path": clean_path_input(cfg.get("gorilla_path", "")),
                    "gorilla_detected_path": g_path or "",
                    "gorilla_detected_source": g_src,
                    "whale_path": clean_path_input(str(cfg.get("whale_path", ""))),
                    "agents": cfg.get("agents") or {},
                    "gorilla_running": is_gorilla_running()[0],
                    "gorilla_channel_coords": cfg.get("gorilla_channel_coords") or {},
                    "agents": cfg.get("agents") or {},
                    "weather": cfg.get("weather"),
                    "calendar": {
                        "configured": bool(ical),
                        "max_events": cfg.get("calendar", {}).get("max_events", 8),
                    },
                    "apps": {
                        k: {"label": v.get("label", k)}
                        for k, v in (cfg.get("apps") or {}).items()
                        if isinstance(v, dict)
                    },
                    "windows_native": IS_WINDOWS,
                }
            )
            return

        if path == "/api/news":
            qs = urllib.parse.parse_qs(parsed.query)
            mode = (qs.get("mode") or ["ko"])[0]
            self._send_json(fetch_ai_news(mode))
            return

        if path == "/api/calendar":
            self._send_json(fetch_calendar_events(load_config()))
            return

        self._send_json({"ok": False, "error": "Unknown endpoint"}, status=404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(length, 1024 * 128)) if length > 0 else b"{}"
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            self._send_json({"ok": False, "error": "잘못된 JSON 요청입니다."}, status=400)
            return

        if path == "/api/action":
            action = body.get("action", "")
            value = body.get("value")
            result = execute_action(action, value, load_config())
            result["action"] = action
            self._send_json(result, status=200 if result.get("ok") else 400)
            return

        if path == "/api/gorilla/calibrate":
            ch = str(body.get("channel", "")).strip().lower()
            delay = body.get("delay", 3)
            res = calibrate_gorilla_coord(ch, delay)
            self._send_json(res, status=200 if res.get("ok") else 400)
            return

        if path == "/api/app/detect":
            target = str(body.get("target") or "").strip().lower()
            cfg = load_config()
            if target == "whale":
                found = find_whale(cfg)
            elif target in ("chatgpt", "gemini", "hermes", "openbot"):
                found = find_agent_app(target, cfg)
            else:
                self._send_json({"ok": False, "path": "", "message": "지원하지 않는 앱입니다."}, status=400)
                return
            if found:
                self._send_json({"ok": True, "target": target, "path": found, "message": f"찾았어요: {found}"})
            else:
                self._send_json({"ok": False, "target": target, "path": "", "message": "설치 경로를 찾지 못했어요. 직접 입력해 주세요"})
            return

        if path == "/api/gorilla/detect":
            clear_gorilla_cache()
            found_path, source = find_gorilla(load_config(), use_cache=False)
            if found_path:
                src_label = {"config": "지정 경로", "auto_exe": "자동 탐색 EXE", "shortcut": "바로가기"}.get(source, source)
                msg = f"발견됨 ({src_label}): {found_path}"
            else:
                msg = "PC에서 고릴라 프로그램을 찾지 못했습니다. 경로를 직접 입력해 주세요."
            self._send_json(
                {
                    "ok": True,
                    "found": bool(found_path),
                    "path": found_path or "",
                    "source": source,
                    "message": msg,
                    "simulated": not IS_WINDOWS,
                }
            )
            return

        if path == "/api/config":
            cfg = load_config()
            if "gorilla_path" in body:
                cfg["gorilla_path"] = clean_path_input(body.get("gorilla_path", ""))
                clear_gorilla_cache()
            if "whale_path" in body:
                cfg["whale_path"] = clean_path_input(str(body.get("whale_path", "")))
            if isinstance(body.get("agents"), dict):
                cfg.setdefault("agents", {})
                for ak in ("chatgpt", "gemini", "hermes", "openbot"):
                    if ak in body["agents"]:
                        cfg["agents"][ak] = clean_path_input(str(body["agents"][ak] or ""))
            if isinstance(body.get("weather"), dict):
                w = body["weather"]
                if "city" in w:
                    cfg["weather"]["city"] = str(w["city"]).strip()[:40]
                if "latitude" in w:
                    cfg["weather"]["latitude"] = float(w["latitude"])
                if "longitude" in w:
                    cfg["weather"]["longitude"] = float(w["longitude"])
                if "timezone" in w:
                    cfg["weather"]["timezone"] = str(w["timezone"]).strip()[:40]
            if isinstance(body.get("calendar"), dict):
                c = body["calendar"]
                if "ical_url" in c:
                    url = str(c["ical_url"]).strip()
                    if url == "" or urllib.parse.urlparse(url).scheme in ("http", "https"):
                        cfg["calendar"]["ical_url"] = url
                    else:
                        self._send_json(
                            {"ok": False, "error": "iCal URL은 http:// 또는 https://로 시작해야 합니다."},
                            status=400,
                        )
                        return
                if "max_events" in c:
                    cfg["calendar"]["max_events"] = max(1, min(30, int(c["max_events"])))
            save_config(cfg)
            g_path, g_src = find_gorilla(cfg, use_cache=False)
            self._send_json(
                {
                    "ok": True,
                    "message": "설정이 config.json에 저장되었습니다.",
                    "gorilla_path": cfg.get("gorilla_path", ""),
                    "gorilla_detected_path": g_path or "",
                    "gorilla_detected_source": g_src,
                    "weather": cfg["weather"],
                    "calendar": {
                        "configured": bool(cfg["calendar"].get("ical_url")),
                        "max_events": cfg["calendar"].get("max_events", 8),
                    },
                }
            )
            return

        self._send_json({"ok": False, "error": "Unknown endpoint"}, status=404)


def main() -> None:
    cfg = load_config()
    host = str(cfg.get("host", "0.0.0.0"))
    port = int(cfg.get("port", 5000))
    lan_ip = get_lan_ip()
    cal_state = "연동됨" if cfg.get("calendar", {}).get("ical_url") else "미설정 (샘플 모드)"
    g_path, g_src = find_gorilla(cfg, use_cache=False)
    g_state = f"발견 ({g_src}): {g_path}" if g_path else "미발견 (설정에서 경로 지정 필요)"

    print("=" * 60)
    print("  Stream Deck PC + iPhone Dashboard Server")
    print("=" * 60)
    print(f"  PC 로컬 접속    : http://localhost:{port}")
    print(f"  iPhone 접속 주소: http://{lan_ip}:{port}")
    print(f"  Windows 키 제어 : {'활성화 (ctypes)' if IS_WINDOWS else '시뮬레이션 모드'}")
    print(f"  SBS 고릴라      : {g_state}")
    print(f"  Google 캘린더   : {cal_state}")
    print("-" * 60)
    print("  1) iPhone이 PC와 같은 Wi-Fi에 연결되어 있어야 합니다.")
    print("  2) Safari로 위 [iPhone 접속 주소]를 열고")
    print("     공유 → '홈 화면에 추가' 하면 전체 화면 앱으로 동작합니다.")
    print("  3) 종료하려면 이 창에서 Ctrl+C 를 누르세요.")
    print("=" * 60)

    server = ThreadingHTTPServer((host, port), DeckHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[안내] 서버를 종료합니다.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
