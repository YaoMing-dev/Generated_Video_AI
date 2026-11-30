"""Quản lý thư mục run và state.json — 'bộ não' để agent Antigravity hỏi việc tiếp theo."""
from __future__ import annotations

import os
import re
import shutil
import time
import unicodedata
from pathlib import Path

from .config import settings
from .schemas import RunState, SceneState, SceneStatus, Script


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.replace("đ", "d").replace("Đ", "D"))
    text = text.encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()[:40] or "run"


def run_dir(run_id: str) -> Path:
    return settings.runs_dir / run_id


def new_run_id(topic: str) -> str:
    return time.strftime("%Y%m%d-%H%M%S-") + slugify(topic)


def resolve_run(run_id: str | None) -> str:
    """'latest' hoặc None -> run mới nhất."""
    if run_id and run_id != "latest":
        if not run_dir(run_id).exists():
            raise SystemExit(f"Không thấy run '{run_id}' trong {settings.runs_dir}")
        return run_id
    runs = sorted(p.name for p in settings.runs_dir.glob("*") if (p / "state.json").exists())
    if not runs:
        raise SystemExit("Chưa có run nào. Chạy: python -m gfa new brief.yaml")
    return runs[-1]


def load(run_id: str) -> RunState:
    return RunState.model_validate_json((run_dir(run_id) / "state.json").read_text(encoding="utf-8"))


def save(state: RunState) -> None:
    path = run_dir(state.run_id) / "state.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    os.replace(tmp, path)  # ghi atomic, agent đọc giữa chừng không bị hỏng file


def init_state(run_id: str, script: Script, aspect_ratio: str, qc_passed: bool) -> RunState:
    st = RunState(run_id=run_id, aspect_ratio=aspect_ratio, content_qc_passed=qc_passed,
                  scenes=[SceneState(id=s.id, prompt=s.video_prompt) for s in script.scenes])
    save(st)
    return st


def scene(st: RunState, scene_id: int) -> SceneState:
    for s in st.scenes:
        if s.id == scene_id:
            return s
    raise SystemExit(f"Run {st.run_id} không có cảnh {scene_id}")


def next_scene(st: RunState, stale_after: float = 1800) -> SceneState | None:
    """Cảnh pending đầu tiên; cảnh 'rendering' quá lâu (agent chết giữa chừng) cũng được trả lại."""
    now = time.time()
    for s in st.scenes:
        if s.status == SceneStatus.pending:
            return s
        if s.status == SceneStatus.rendering and s.started_at and now - s.started_at > stale_after:
            return s
    return None


def find_latest_download(since: float | None = None, exts=(".mp4", ".mov", ".webm")) -> Path | None:
    d = settings.downloads_dir
    if not d.exists():
        return None
    files = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in exts]
    if since:
        files = [p for p in files if p.stat().st_mtime >= since - 5]
    return max(files, key=lambda p: p.stat().st_mtime, default=None)


def import_video(st: RunState, s: SceneState, src: Path) -> Path:
    dest_dir = run_dir(st.run_id) / "videos"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"scene_{s.id:02d}_try{s.attempts}{src.suffix.lower()}"
    n = 2
    while dest.exists():
        dest = dest_dir / f"scene_{s.id:02d}_try{s.attempts}_{n}{src.suffix.lower()}"
        n += 1
    shutil.move(str(src), dest)
    return dest
