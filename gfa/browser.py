"""Cửa sổ Chrome riêng của app để người dùng TỰ đăng nhập Google.

- Dùng profile riêng (thư mục browser-profile/), không đụng Chrome chính của bạn.
- App không bao giờ thấy mật khẩu: bạn gõ thẳng vào trang của Google.
- App chỉ hỏi Chrome (qua cổng debug nội bộ 127.0.0.1) xem đã có cookie đăng nhập Google chưa.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .config import settings


def _profile() -> Path:
    return settings.profile_dir


def _state_file() -> Path:
    return settings.base_dir / "browser-profile.json"

CDP_PORT = int(os.getenv("GFA_CDP_PORT", "9333"))
FLOW_URL = "https://labs.google/fx/tools/flow"
LOGIN_URL = "https://accounts.google.com/ServiceLogin?continue=" + urllib.parse.quote(FLOW_URL)
LOGOUT_URL = "https://accounts.google.com/Logout"

_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
]


def find_browser() -> str | None:
    if settings.browser_path and Path(settings.browser_path).exists():
        return settings.browser_path
    for c in _CANDIDATES:
        if c and Path(c).exists():
            return c
    return shutil.which("chrome") or shutil.which("google-chrome") or shutil.which("msedge")


def _http(path: str, method: str = "GET", timeout: float = 3):
    req = urllib.request.Request(f"http://127.0.0.1:{CDP_PORT}{path}", method=method)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # bỏ qua proxy hệ thống
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "null")


def is_running() -> bool:
    import socket
    # Windows chờ ~2s khi cổng đóng; thử TCP nhanh trước rồi mới gọi HTTP
    with socket.socket() as sock:
        sock.settimeout(0.3)
        if sock.connect_ex(("127.0.0.1", CDP_PORT)) != 0:
            return False
    try:
        _http("/json/version")
        return True
    except Exception:
        return False


def open_url(url: str) -> dict:
    """Mở url trong cửa sổ Chrome của app (khởi động nếu chưa chạy)."""
    if is_running():
        try:
            _http("/json/new?" + urllib.parse.quote(url, safe=":/?&=%"), method="PUT")
            return {"ok": True, "started": False}
        except Exception:
            pass
    exe = find_browser()
    if not exe:
        raise RuntimeError("Không tìm thấy Chrome/Edge. Cài Chrome hoặc đặt đường dẫn trong Cài đặt.")
    _profile().mkdir(parents=True, exist_ok=True)
    subprocess.Popen(
        [exe, f"--user-data-dir={_profile()}", f"--remote-debugging-port={CDP_PORT}",
         "--remote-allow-origins=http://127.0.0.1", "--no-first-run", "--no-default-browser-check", url],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        if is_running():
            break
        time.sleep(0.3)
    return {"ok": True, "started": True}


def _cdp_call(method: str, params: dict | None = None):
    import websocket  # websocket-client

    ws_url = _http("/json/version")["webSocketDebuggerUrl"]
    ws = websocket.create_connection(ws_url, timeout=5, suppress_origin=True)
    try:
        ws.send(json.dumps({"id": 1, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == 1:
                if "error" in msg:
                    raise RuntimeError(msg["error"].get("message"))
                return msg.get("result", {})
    finally:
        ws.close()


def _remember(**kw) -> None:
    data = _saved()
    data.update(kw)
    _state_file().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _saved() -> dict:
    try:
        return json.loads(_state_file().read_text(encoding="utf-8"))
    except Exception:
        return {}


def status() -> dict:
    exe = find_browser()
    base = {"browser": exe, "profile_exists": _profile().exists(), "running": False}
    if not is_running():
        saved = _saved()
        return {**base, "logged_in": saved.get("logged_in", False), "checked_at": saved.get("checked_at"),
                "note": "Cửa sổ Chrome của app đang đóng. Trạng thái là lần kiểm tra gần nhất."}
    try:
        cookies = _cdp_call("Storage.getCookies").get("cookies", [])
    except Exception as e:
        return {**base, "running": True, "logged_in": None, "note": f"Không đọc được trạng thái: {e}"}
    names = {c["name"] for c in cookies if c.get("domain", "").endswith("google.com")}
    logged = bool(names & {"SID", "__Secure-1PSID", "__Secure-3PSID"})
    labs = any(c.get("domain", "").endswith("labs.google") for c in cookies)
    _remember(logged_in=logged, checked_at=time.strftime("%Y-%m-%d %H:%M:%S"))
    return {**base, "running": True, "logged_in": logged, "flow_visited": labs,
            "checked_at": _saved().get("checked_at")}


def close() -> None:
    if is_running():
        try:
            _cdp_call("Browser.close")
        except Exception:
            pass


def reset_profile() -> None:
    """Xoá toàn bộ phiên đăng nhập của cửa sổ app (không ảnh hưởng Chrome chính)."""
    close()
    for _ in range(20):
        if not is_running():
            break
        time.sleep(0.3)
    time.sleep(1)
    shutil.rmtree(_profile(), ignore_errors=True)
    _state_file().unlink(missing_ok=True)
