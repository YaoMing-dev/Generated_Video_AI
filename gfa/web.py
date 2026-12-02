"""Giao diện web nội bộ (chỉ nghe trên 127.0.0.1). Chạy: python -m gfa web"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
import webbrowser
from pathlib import Path
from typing import Callable

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

from . import browser
from . import products as P
from . import service as svc
from . import state as S
from .config import ENV_FILE, key_fingerprint, save_env, settings
from .llm import MissingKey, test_key
from .schemas import Brief, Product

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Gemini Flow Studio", docs_url=None, redoc_url=None)


# ---------------- background jobs ----------------
class Job:
    def __init__(self, kind: str, run_id: str | None):
        self.id = uuid.uuid4().hex[:10]
        self.kind, self.run_id = kind, run_id
        self.status, self.logs, self.result, self.error = "running", [], None, None
        self.started = time.time()

    def log(self, msg: str) -> None:
        self.logs.append(f"{time.strftime('%H:%M:%S')}  {msg}")

    def to_dict(self) -> dict:
        return {k: getattr(self, k) for k in ("id", "kind", "run_id", "status", "logs", "result", "error", "started")}


JOBS: dict[str, Job] = {}


def start_job(kind: str, run_id: str | None, fn: Callable[[Job], object]) -> Job:
    busy = [j for j in JOBS.values() if j.status == "running" and j.kind == kind and j.run_id == run_id]
    if busy:
        return busy[0]
    job = Job(kind, run_id)
    JOBS[job.id] = job

    def runner():
        try:
            job.result = fn(job)
            job.status = "done"
        except (svc.UserError, MissingKey) as e:
            job.error, job.status = str(e), "error"
        except Exception as e:
            traceback.print_exc()
            job.error, job.status = f"{type(e).__name__}: {e}", "error"
        job.log("✓ Xong" if job.status == "done" else f"✗ {job.error}")

    threading.Thread(target=runner, daemon=True).start()
    return job


@app.middleware("http")
async def _local_only(request: Request, call_next):
    # Chặn web lạ gọi trộm API local (DNS rebinding / CSRF): đúng Host + header riêng cho lệnh ghi
    host = (request.headers.get("host") or "").split(":")[0]
    if host not in ("127.0.0.1", "localhost"):
        return JSONResponse({"detail": "Forbidden host"}, status_code=403)
    if request.method not in ("GET", "HEAD") and request.headers.get("x-gfa") != "1":
        return JSONResponse({"detail": "Missing X-GFA header"}, status_code=403)
    return await call_next(request)


@app.exception_handler(P.ProductError)
@app.exception_handler(svc.UserError)
@app.exception_handler(MissingKey)
@app.exception_handler(RuntimeError)
async def _user_err(_: Request, exc: Exception):
    return JSONResponse({"detail": str(exc)}, status_code=400)


def _run(run_id: str) -> str:
    if not run_id or "/" in run_id or "\\" in run_id or ".." in run_id or not (S.run_dir(run_id) / "state.json").exists():
        raise HTTPException(404, "Không tìm thấy run")
    return run_id


# ---------------- pages ----------------
@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")


# ---------------- settings / API key ----------------
def _mask(key: str) -> str:
    return "" if not key else (key[:4] + "•" * 8 + key[-4:] if len(key) > 10 else "•" * len(key))


@app.get("/api/settings")
def get_settings():
    return {"has_key": bool(settings.api_key), "key_masked": _mask(settings.api_key),
            "key_verified": _key_ok(), "data_dir": str(settings.data_dir or ""),
            "model": settings.model, "qc_model": settings.qc_model,
            "downloads_dir": str(settings.downloads_dir), "runs_dir": str(settings.runs_dir),
            "browser_path": settings.browser_path or (browser.find_browser() or ""),
            "qc_min_score": settings.qc_min_score, "qc_max_rounds": settings.qc_max_rounds,
            "max_render_attempts": settings.max_render_attempts, "env_file": str(ENV_FILE)}


class KeyIn(BaseModel):
    api_key: str


@app.post("/api/settings/test-key")
def api_test_key(body: KeyIn):
    key = body.api_key.strip() or settings.api_key
    if not key:
        raise HTTPException(400, "Chưa nhập key")
    try:
        models = test_key(key)
    except Exception as e:
        raise HTTPException(400, f"Key không dùng được: {str(e)[:200]}")
    return {"ok": True, "models": models}


class SettingsIn(BaseModel):
    api_key: str | None = None
    model: str | None = None
    qc_model: str | None = None
    downloads_dir: str | None = None
    browser_path: str | None = None
    qc_min_score: int | None = None
    qc_max_rounds: int | None = None
    max_render_attempts: int | None = None


@app.post("/api/settings")
def api_save_settings(body: SettingsIn):
    m = {"api_key": "GEMINI_API_KEY", "model": "GFA_MODEL", "qc_model": "GFA_QC_MODEL",
         "downloads_dir": "GFA_DOWNLOADS_DIR", "browser_path": "GFA_BROWSER",
         "qc_min_score": "GFA_QC_MIN_SCORE", "qc_max_rounds": "GFA_QC_MAX_ROUNDS",
         "max_render_attempts": "GFA_MAX_RENDER_ATTEMPTS"}
    updates = {m[k]: str(v).strip() for k, v in body.model_dump().items() if v is not None}
    if body.api_key is not None:
        key = body.api_key.strip()
        try:
            test_key(key)
        except Exception as e:
            raise HTTPException(400, f"Key không dùng được, chưa lưu: {str(e)[:200]}")
        updates["GFA_KEY_VERIFIED"] = key_fingerprint(key)
    if updates:
        save_env(updates)
    return get_settings()


@app.delete("/api/settings/key")
def api_remove_key():
    save_env({"GEMINI_API_KEY": "", "GFA_KEY_VERIFIED": ""})
    return get_settings()


# ---------------- setup (bắt buộc lần đầu) ----------------
def _key_ok() -> bool:
    return bool(settings.api_key) and settings.key_verified == key_fingerprint(settings.api_key)


def default_data_dir() -> str:
    docs = Path.home() / "Documents"
    return str((docs if docs.exists() else Path.home()) / "GeminiFlowStudio")


@app.get("/api/setup")
def setup_status():
    g = browser.status()
    storage = bool(settings.data_dir) and settings.data_dir.exists()
    google = bool(g.get("logged_in"))
    key = _key_ok()
    missing = [name for ok, name in ((storage, "chỗ lưu"), (google, "đăng nhập Google"), (key, "API key")) if not ok]
    return {"storage": storage, "data_dir": str(settings.data_dir or ""), "default_data_dir": default_data_dir(),
            "google": google, "google_detail": g, "key": key, "has_key": bool(settings.api_key),
            "key_masked": _mask(settings.api_key), "missing": missing, "complete": not missing}


class StorageIn(BaseModel):
    path: str


@app.post("/api/setup/storage")
def setup_storage(body: StorageIn):
    raw = body.path.strip().strip('"')
    if not raw:
        raise HTTPException(400, "Chưa chọn thư mục")
    p = Path(os.path.expandvars(os.path.expanduser(raw)))
    if not p.is_absolute():
        raise HTTPException(400, "Cần đường dẫn đầy đủ, ví dụ D:\\GeminiFlowStudio")
    try:
        for sub in ("", "runs", "icons"):
            (p / sub).mkdir(parents=True, exist_ok=True)
        probe = p / ".write-test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as e:
        raise HTTPException(400, f"Không ghi được vào thư mục này: {e}")
    if settings.data_dir != p:
        browser.close()  # profile Chrome nằm trong thư mục dữ liệu, đổi chỗ thì đóng cửa sổ cũ
    save_env({"GFA_DATA_DIR": str(p), "GFA_RUNS_DIR": ""})
    return setup_status()


@app.post("/api/setup/pick-folder")
def pick_folder():
    """Mở hộp thoại chọn thư mục của hệ điều hành, chạy process riêng để không chặn server."""
    if os.name == "nt":
        ps = ("Add-Type -AssemblyName System.Windows.Forms;"
              "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
              "$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
              "$d.Description='Chọn thư mục lưu dữ liệu';$d.ShowNewFolderButton=$true;"
              "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
              "if($d.ShowDialog($o) -eq 'OK'){Write-Output $d.SelectedPath}")
        cmd = ["powershell", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-Command", ps]
    elif not getattr(sys, "frozen", False):
        cmd = [sys.executable, "-c", "import tkinter as t; from tkinter import filedialog as f; r=t.Tk(); r.withdraw(); "
               "r.attributes('-topmost', True); print(f.askdirectory(title='Chọn thư mục lưu dữ liệu') or '', end='')"]
    else:
        raise HTTPException(400, "Hãy gõ đường dẫn thư mục vào ô.")
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:
        raise HTTPException(400, f"Không mở được hộp thoại, hãy gõ đường dẫn: {e}")
    path = out.stdout.strip()
    return {"path": str(Path(path)) if path else ""}


@app.post("/api/setup/recheck-key")
def recheck_key():
    if not settings.api_key:
        raise HTTPException(400, "Chưa có key")
    try:
        models = test_key(settings.api_key)
    except Exception as e:
        save_env({"GFA_KEY_VERIFIED": ""})
        raise HTTPException(400, f"Key không còn dùng được: {str(e)[:200]}")
    save_env({"GFA_KEY_VERIFIED": key_fingerprint(settings.api_key)})
    return {"ok": True, "models": models}


def _verify_key_on_start():
    """Mỗi lần mở app kiểm tra lại key; key bị thu hồi thì bắt setup lại."""
    if not settings.api_key:
        return
    try:
        test_key(settings.api_key)
        save_env({"GFA_KEY_VERIFIED": key_fingerprint(settings.api_key)})
    except Exception as e:
        msg = str(e)
        if any(x in msg for x in ("API_KEY_INVALID", "PERMISSION_DENIED", "API key not valid")):
            save_env({"GFA_KEY_VERIFIED": ""})


# ---------------- thư viện icon ----------------
ICON_EXT = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg", ".gif": "image/gif", ".ico": "image/x-icon"}


def _icon_path(name: str) -> Path:
    if not re.fullmatch(r"[\w\-. ]{1,120}", name) or name.startswith(".") or Path(name).suffix.lower() not in ICON_EXT:
        raise HTTPException(400, "Tên icon không hợp lệ")
    return settings.icons_dir / name


@app.get("/api/icons")
def icons_list():
    d = settings.icons_dir
    if not d.exists():
        return []
    items = [{"name": p.name, "stem": p.stem, "ext": p.suffix.lower()[1:], "size": p.stat().st_size}
             for p in d.iterdir() if p.is_file() and p.suffix.lower() in ICON_EXT]
    return sorted(items, key=lambda x: x["name"].lower())


@app.post("/api/icons")
async def icons_upload(files: list[UploadFile] = File(...)):
    settings.icons_dir.mkdir(parents=True, exist_ok=True)
    saved = []
    for f in files:
        name = re.sub(r"[^\w\-. ]", "_", Path(f.filename or "icon").name).lstrip(".") or "icon"
        if Path(name).suffix.lower() not in ICON_EXT:
            continue
        data = await f.read()
        if len(data) > 2_000_000:
            continue
        dest = settings.icons_dir / name
        n = 2
        while dest.exists():
            dest = settings.icons_dir / f"{Path(name).stem}-{n}{Path(name).suffix}"
            n += 1
        dest.write_bytes(data)
        saved.append(dest.name)
    if not saved:
        raise HTTPException(400, "Không có file hợp lệ (svg, png, webp, jpg, gif, ico; tối đa 2MB mỗi file)")
    return {"saved": saved}


@app.get("/api/icons/{name}")
def icon_get(name: str, download: bool = False):
    p = _icon_path(name)
    if not p.exists():
        raise HTTPException(404, "Không có icon")
    # SVG có thể chứa script: chặn chạy script khi mở trực tiếp
    headers = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
               "X-Content-Type-Options": "nosniff"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{p.name}"'
    return Response(p.read_bytes(), media_type=ICON_EXT[p.suffix.lower()], headers=headers)


@app.delete("/api/icons/{name}")
def icon_delete(name: str):
    _icon_path(name).unlink(missing_ok=True)
    return {"ok": True}


# ---------------- sản phẩm ----------------
@app.get("/api/products")
def products_list():
    return [p.model_dump() for p in P.list_all()]


@app.get("/api/products/{pid}")
def product_get(pid: str):
    return P.get(pid).model_dump()


@app.post("/api/products")
def product_create(body: Product):
    body.id = ""
    return P.save(body).model_dump()


@app.put("/api/products/{pid}")
def product_update(pid: str, body: Product):
    P.get(pid)
    body.id = pid
    return P.save(body).model_dump()


@app.delete("/api/products/{pid}")
def product_delete(pid: str):
    P.get(pid)
    P.delete(pid)
    return {"ok": True}


@app.post("/api/products/{pid}/images")
async def product_images_add(pid: str, files: list[UploadFile] = File(...)):
    p, errors = None, []
    for f in files:
        try:
            p = P.add_image(pid, f.filename or "", await f.read())
        except P.ProductError as e:
            errors.append(f"{f.filename}: {e}")
    if p is None:
        raise HTTPException(400, "; ".join(errors) or "Không có ảnh hợp lệ")
    return {**p.model_dump(), "errors": errors}


@app.delete("/api/products/{pid}/images/{name}")
def product_image_delete(pid: str, name: str):
    return P.remove_image(pid, name).model_dump()


@app.get("/api/products/{pid}/images/{name}")
def product_image(pid: str, name: str):
    return FileResponse(P.image_path(pid, name), headers={"X-Content-Type-Options": "nosniff"})


@app.get("/api/runs/{run_id}/product-images/{name}")
def run_product_image(run_id: str, name: str, download: bool = False):
    import re as _re
    if not _re.fullmatch(r"img_[0-9a-f]{8}\.(jpg|jpeg|png|webp)", name):
        raise HTTPException(400, "Tên ảnh không hợp lệ")
    f = S.run_dir(_run(run_id)) / "product" / name
    if not f.exists():
        raise HTTPException(404, "Không có ảnh")
    return FileResponse(f, filename=name if download else None)


# ---------------- Google account (browser) ----------------
@app.get("/api/google/status")
def google_status():
    return browser.status()


@app.post("/api/google/login")
def google_login():
    return browser.open_url(browser.LOGIN_URL)


@app.post("/api/google/open-flow")
def google_open_flow():
    return browser.open_url(browser.FLOW_URL)


@app.post("/api/google/logout")
def google_logout():
    return browser.open_url(browser.LOGOUT_URL)


@app.post("/api/google/close")
def google_close():
    browser.close()
    return {"ok": True}


@app.post("/api/google/reset")
def google_reset():
    browser.reset_profile()
    return {"ok": True}


# ---------------- runs ----------------
@app.get("/api/runs")
def runs():
    return svc.list_runs()


class CreateIn(BaseModel):
    brief: Brief
    auto_approve: bool = False


@app.post("/api/runs")
def create(body: CreateIn):
    missing = setup_status()["missing"]
    if missing:
        raise HTTPException(400, "Chưa setup xong: " + ", ".join(missing))

    def work(job: Job):
        rid = svc.create_run(body.brief, body.auto_approve, log=job.log)
        job.run_id = rid
        return {"run_id": rid}

    return start_job("create", None, work).to_dict()


@app.get("/api/runs/{run_id}")
def run_detail(run_id: str):
    rid = _run(run_id)
    st = S.load(rid)
    d = S.run_dir(rid)
    qc = json.loads((d / "qc_content.json").read_text(encoding="utf-8")) if (d / "qc_content.json").exists() else []
    jobs = [j.to_dict() for j in JOBS.values() if j.run_id == rid]
    return {"state": json.loads(st.model_dump_json()), "script": svc.load_script(rid).model_dump(),
            "qc_content": qc, "jobs": sorted(jobs, key=lambda j: j["started"])[-3:],
            "has_final": (d / "final.mp4").exists(), "downloads_dir": str(settings.downloads_dir),
            "product": svc.run_product(rid)}


class ApproveIn(BaseModel):
    force: bool = False


@app.post("/api/runs/{run_id}/approve")
def api_approve(run_id: str, body: ApproveIn):
    svc.approve(_run(run_id), body.force)
    return {"ok": True}


class PromptIn(BaseModel):
    prompt: str


@app.put("/api/runs/{run_id}/scenes/{scene_id}/prompt")
def api_prompt(run_id: str, scene_id: int, body: PromptIn):
    svc.update_scene_prompt(_run(run_id), scene_id, body.prompt)
    return {"ok": True}


@app.post("/api/runs/{run_id}/scenes/{scene_id}/start")
def api_start(run_id: str, scene_id: int, open_flow: bool = True):
    svc.start_scene(_run(run_id), scene_id)
    if open_flow:
        try:
            browser.open_url(browser.FLOW_URL)
        except RuntimeError:
            pass
    return {"ok": True}


@app.post("/api/runs/{run_id}/scenes/{scene_id}/import-latest")
def api_import_latest(run_id: str, scene_id: int):
    return svc.mark_done(_run(run_id), scene_id, "latest")


@app.post("/api/runs/{run_id}/scenes/{scene_id}/upload")
async def api_upload(run_id: str, scene_id: int, file: UploadFile = File(...)):
    rid = _run(run_id)
    suffix = Path(file.filename or "clip.mp4").suffix.lower() or ".mp4"
    if suffix not in (".mp4", ".mov", ".webm"):
        raise HTTPException(400, "Chỉ nhận file .mp4 / .mov / .webm")
    tmp = Path(tempfile.mkdtemp()) / f"upload{suffix}"
    with tmp.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return svc.mark_done(rid, scene_id, tmp)


class FailIn(BaseModel):
    reason: str = "Lỗi khi render"
    new_prompt: str = ""


@app.post("/api/runs/{run_id}/scenes/{scene_id}/fail")
def api_fail(run_id: str, scene_id: int, body: FailIn):
    return svc.mark_fail(_run(run_id), scene_id, body.reason, body.new_prompt)


@app.post("/api/runs/{run_id}/scenes/{scene_id}/reset")
def api_reset(run_id: str, scene_id: int):
    svc.reset_scene(_run(run_id), scene_id)
    return {"ok": True}


@app.post("/api/runs/{run_id}/scenes/{scene_id}/accept")
def api_accept(run_id: str, scene_id: int):
    """Người dùng tự duyệt clip, bỏ qua QC video."""
    rid = _run(run_id)
    st = S.load(rid)
    sc = S.scene(st, scene_id)
    if not sc.video_file:
        raise HTTPException(400, "Cảnh này chưa có video")
    sc.status = S.SceneStatus.done
    S.save(st)
    return {"ok": True}


@app.get("/api/runs/{run_id}/scenes/{scene_id}/video")
def api_video(run_id: str, scene_id: int):
    st = S.load(_run(run_id))
    sc = S.scene(st, scene_id)
    if not sc.video_file or not Path(sc.video_file).exists():
        raise HTTPException(404, "Chưa có video")
    return FileResponse(sc.video_file)


@app.post("/api/runs/{run_id}/qc-video")
def api_qc_video(run_id: str):
    rid = _run(run_id)
    return start_job("qc-video", rid, lambda job: svc.qc_videos(rid, log=job.log)).to_dict()


@app.post("/api/runs/{run_id}/report")
def api_report(run_id: str, merge: bool = False):
    return svc.report(_run(run_id), merge=merge)


@app.get("/api/runs/{run_id}/final")
def api_final(run_id: str):
    f = S.run_dir(_run(run_id)) / "final.mp4"
    if not f.exists():
        raise HTTPException(404, "Chưa ghép video")
    return FileResponse(f, filename=f"{run_id}.mp4")


@app.get("/api/jobs/{job_id}")
def job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Không có job")
    return JOBS[job_id].to_dict()


def _already_running(port: int) -> bool:
    import urllib.request
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/api/setup", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def serve(port: int = 8765, open_browser: bool = True) -> None:
    import socket

    import uvicorn

    url = f"http://127.0.0.1:{port}"
    if _already_running(port):
        print(f"Gemini Flow Studio đã đang chạy, mở lại {url}")
        if open_browser:
            webbrowser.open(url)
        return
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"Cổng {port} đang bị chương trình khác dùng. Tắt chương trình đó hoặc chạy với --port khác.")

    threading.Thread(target=_verify_key_on_start, daemon=True).start()
    print(f"Gemini Flow Studio đang chạy tại {url}  (Ctrl+C để tắt)")
    if open_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
