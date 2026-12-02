"""Logic nghiệp vụ dùng chung cho CLI và web."""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Callable

import yaml

from . import state as S
from .config import settings
from .schemas import Brief, RunState, SceneStatus, Script

Log = Callable[[str], None]


class UserError(Exception):
    """Lỗi hiển thị thẳng cho người dùng."""


def load_script(run_id: str) -> Script:
    return Script.model_validate_json((S.run_dir(run_id) / "script.json").read_text(encoding="utf-8"))


def save_script(run_id: str, script: Script) -> None:
    (S.run_dir(run_id) / "script.json").write_text(script.model_dump_json(indent=2), encoding="utf-8")


# ---------- content ----------
def create_run(brief: Brief, auto_approve: bool = False, log: Log = print) -> str:
    from .content import generate_with_qc, script_markdown

    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    run_id = S.new_run_id(brief.topic)
    d = S.run_dir(run_id)
    d.mkdir(parents=True)
    (d / "brief.yaml").write_text(yaml.safe_dump(brief.model_dump(), allow_unicode=True, sort_keys=False), encoding="utf-8")

    from .content import ProductCtx
    ctx = ProductCtx()
    if brief.product_id:
        from . import products
        try:
            p = products.snapshot_into(brief.product_id, d / "product")
        except products.ProductError as e:
            raise UserError(str(e))
        ctx = ProductCtx(product=p, images=[d / "product" / n for n in p.images])

    script, reports, passed = generate_with_qc(brief, log=log, ctx=ctx)
    save_script(run_id, script)
    (d / "script.md").write_text(script_markdown(script, reports), encoding="utf-8")
    (d / "qc_content.json").write_text(json.dumps([r.model_dump() for r in reports], ensure_ascii=False, indent=2), encoding="utf-8")
    st = S.init_state(run_id, script, brief.aspect_ratio, passed)
    if auto_approve and passed:
        st.approved = True
        S.save(st)
    return run_id


def approve(run_id: str, force: bool = False) -> RunState:
    st = S.load(run_id)
    if not st.content_qc_passed and not force:
        raise UserError("Content chưa đạt QC. Sửa kịch bản rồi duyệt bắt buộc, hoặc tạo lại.")
    st.approved = True
    S.save(st)
    return st


def update_scene_prompt(run_id: str, scene_id: int, prompt: str) -> RunState:
    st = S.load(run_id)
    sc = S.scene(st, scene_id)
    if sc.status not in (SceneStatus.pending, SceneStatus.failed):
        raise UserError("Chỉ sửa được prompt của cảnh đang chờ hoặc đã thất bại.")
    sc.prompt = prompt.strip()
    if sc.status == SceneStatus.failed:
        sc.status, sc.attempts = SceneStatus.pending, 0
    S.save(st)
    script = load_script(run_id)
    for s in script.scenes:
        if s.id == scene_id:
            s.video_prompt = sc.prompt
    save_script(run_id, script)
    return st


# ---------- render ----------
def next_task(run_id: str, claim: bool = True) -> dict:
    st = S.load(run_id)
    if not st.approved:
        return {"action": "wait", "reason": f"Run chưa được duyệt. Chạy: python -m gfa approve {run_id}"}
    s = S.next_scene(st)
    if s is None:
        todo = [x.id for x in st.scenes if x.status == SceneStatus.rendered]
        busy = [x.id for x in st.scenes if x.status == SceneStatus.rendering]
        if todo:
            return {"action": "qc", "reason": f"Cảnh {todo} đã render, chạy: python -m gfa qc-video {run_id}"}
        if busy:
            return {"action": "wait", "reason": f"Cảnh {busy} đang render"}
        return {"action": "finished", "reason": f"Hết cảnh. Chạy: python -m gfa report {run_id}"}
    if claim:
        start_scene(st, s.id)
    return {"action": "render", "run_id": run_id, "scene_id": s.id, "attempt": s.attempts,
            "aspect_ratio": st.aspect_ratio, "prompt": s.prompt,
            "after_download": f"python -m gfa done {s.id} {run_id} --file latest",
            "on_error": f'python -m gfa fail {s.id} {run_id} --reason "<lý do>"'}


def start_scene(st: RunState | str, scene_id: int) -> RunState:
    st = S.load(st) if isinstance(st, str) else st
    s = S.scene(st, scene_id)
    if s.status == SceneStatus.rendering and s.started_at:
        return st  # đang render rồi, không tính thêm lần thử
    s.status = SceneStatus.rendering
    s.attempts += 1
    s.started_at = time.time()
    S.save(st)
    return st


def mark_done(run_id: str, scene_id: int, file: str | Path = "latest", skip_qc: bool = False) -> dict:
    st = S.load(run_id)
    s = S.scene(st, scene_id)
    if s.attempts == 0:
        s.attempts = 1
    if str(file) == "latest":
        src = S.find_latest_download(since=s.started_at)
        if not src:
            raise UserError(f"Không thấy video mới trong {settings.downloads_dir}. Tải xong chưa?")
    else:
        src = Path(file)
        if not src.exists():
            raise UserError(f"Không có file {src}")
    dest = S.import_video(st, s, src)
    s.video_file = str(dest)
    s.status = SceneStatus.done if skip_qc else SceneStatus.rendered
    s.last_error = ""
    S.save(st)
    return {"ok": True, "scene_id": s.id, "video": str(dest), "status": s.status.value}


def mark_fail(run_id: str, scene_id: int, reason: str, new_prompt: str = "") -> dict:
    st = S.load(run_id)
    s = S.scene(st, scene_id)
    s.last_error = reason
    s.status = SceneStatus.failed if s.attempts >= settings.max_render_attempts else SceneStatus.pending
    if new_prompt:
        s.prompt = new_prompt
    S.save(st)
    return {"ok": True, "scene_id": s.id, "status": s.status.value, "attempts": s.attempts}


def reset_scene(run_id: str, scene_id: int) -> RunState:
    """Đưa cảnh về hàng chờ để render lại (người dùng không ưng clip)."""
    st = S.load(run_id)
    s = S.scene(st, scene_id)
    s.status, s.started_at, s.last_error = SceneStatus.pending, None, ""
    S.save(st)
    return st


def qc_videos(run_id: str, scene_id: int | None = None, log: Log = print) -> int:
    from .video_qc import review

    st = S.load(run_id)
    sc = load_script(run_id)
    bible = sc.character_bible + (f"\nSẢN PHẨM (phải giống mô tả này): {sc.product_bible}" if sc.product_bible else "")
    targets = [s for s in st.scenes if s.status == SceneStatus.rendered and (scene_id is None or s.id == scene_id)]
    if not targets:
        log("Không có cảnh nào chờ QC video.")
        return 0
    for s in targets:
        log(f"→ QC video cảnh {s.id}: {Path(s.video_file).name}")
        r = review(Path(s.video_file), s.prompt, bible)
        st = S.load(run_id)  # đọc lại phòng khi agent vừa cập nhật cảnh khác
        s = S.scene(st, s.id)
        s.qc = r
        log(f"   khớp prompt={r.matches_prompt} chất lượng={r.visual_quality} nhất quán={r.character_consistency} → {r.verdict}")
        if r.artifacts:
            log("   lỗi: " + "; ".join(r.artifacts))
        if r.verdict == "pass":
            s.status = SceneStatus.done
        elif s.attempts >= settings.max_render_attempts:
            s.status = SceneStatus.failed
            s.last_error = "QC video không đạt sau nhiều lần: " + r.comment
        else:
            s.status = SceneStatus.pending
            s.last_error = "QC video: " + r.comment
            if r.revised_prompt:
                s.prompt = r.revised_prompt
        S.save(st)
    return len(targets)


def report(run_id: str, merge: bool = False, log: Log = print) -> dict:
    st = S.load(run_id)
    script = load_script(run_id)
    d = S.run_dir(run_id)
    lines = [f"# Báo cáo {run_id}", "", f"**{script.title}** — {script.logline}", ""]
    concat = []
    texts = {sc.id: sc.on_screen_text for sc in script.scenes}
    for s in st.scenes:
        mark = {"done": "✅", "failed": "❌"}.get(s.status.value, "⏳")
        lines.append(f"- {mark} Cảnh {s.id} ({s.status.value}, {s.attempts} lần) — {s.video_file or 'chưa có'}")
        if texts.get(s.id):
            lines.append(f"  - Chữ chèn khi dựng: {texts[s.id]}")
        if s.status == SceneStatus.done and s.video_file:
            concat.append(f"file '{Path(s.video_file).as_posix()}'")
    lines += ["", "## Caption", script.caption, " ".join(script.hashtags)]
    (d / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (d / "concat.txt").write_text("\n".join(concat), encoding="utf-8")
    final = None
    if merge:
        if len(concat) != len(st.scenes):
            raise UserError("Chưa đủ cảnh đạt (done) để ghép.")
        if not shutil.which("ffmpeg"):
            raise UserError("Không tìm thấy ffmpeg. Cài bằng: winget install ffmpeg rồi mở lại app.")
        final = d / "final.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", str(d / "concat.txt"), "-c", "copy", str(final)], check=True)
        log(f"✓ Đã ghép: {final}")
    return {"markdown": "\n".join(lines), "final": str(final) if final else None}


def run_product(run_id: str) -> dict | None:
    f = S.run_dir(run_id) / "product" / "product.json"
    if not f.exists():
        return None
    return json.loads(f.read_text(encoding="utf-8"))


def list_runs() -> list[dict]:
    rows = []
    if not settings.runs_dir.exists():
        return rows
    for p in sorted(settings.runs_dir.glob("*/state.json"), reverse=True):
        try:
            st = S.load(p.parent.name)
            title = load_script(st.run_id).title
        except Exception:
            continue
        rows.append({"run_id": st.run_id, "title": title, "approved": st.approved,
                     "qc_passed": st.content_qc_passed, "total": len(st.scenes),
                     "done": sum(s.status == SceneStatus.done for s in st.scenes),
                     "rendered": sum(s.status == SceneStatus.rendered for s in st.scenes),
                     "has_final": (p.parent / "final.mp4").exists(),
                     "failed": sum(s.status == SceneStatus.failed for s in st.scenes)})
    return rows
