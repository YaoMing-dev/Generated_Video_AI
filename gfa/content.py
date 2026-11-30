"""Bước 1-2: Gemini viết kịch bản -> QC -> sửa, lặp tới khi đạt hoặc hết vòng."""
from __future__ import annotations

import json

from . import llm, prompts
from .config import settings
from .schemas import Brief, QCReport, Script


def _brief_text(b: Brief) -> str:
    return b.model_dump_json(indent=2)


def _fmt(b: Brief) -> dict:
    return dict(scene_seconds=b.scene_seconds, language=b.language, scene_count=b.scene_count,
                aspect_ratio=b.aspect_ratio, brief=_brief_text(b))


def write_script(b: Brief) -> Script:
    f = _fmt(b)
    return llm.generate_json(prompts.WRITER_TASK.format(**f), Script,
                             system=prompts.WRITER_SYSTEM.format(**f))


def revise_script(b: Brief, script: Script, qc: QCReport) -> Script:
    f = _fmt(b)
    task = prompts.REVISE_TASK.format(script=script.model_dump_json(indent=2),
                                      qc=qc.model_dump_json(indent=2), **f)
    return llm.generate_json(task, Script, system=prompts.WRITER_SYSTEM.format(**f), temperature=0.6)


def qc_script(b: Brief, script: Script) -> QCReport:
    f = _fmt(b)
    report = llm.generate_json(prompts.QC_TASK.format(script=script.model_dump_json(indent=2), **f),
                               QCReport, model=settings.qc_model,
                               system=prompts.QC_SYSTEM.format(**f), temperature=0.2)
    # Kiểm tra cứng, không phụ thuộc LLM
    hard = hard_checks(b, script)
    if hard:
        report.scene_issues = hard + report.scene_issues
        report.fix_instructions = "; ".join(hard) + ". " + report.fix_instructions
        for item in report.items:
            if item.criterion in ("brief_fit", "consistency"):
                item.score = min(item.score, settings.qc_min_score - 1)
    return report


def hard_checks(b: Brief, script: Script) -> list[str]:
    issues = []
    if len(script.scenes) != b.scene_count:
        issues.append(f"Cần đúng {b.scene_count} cảnh, đang có {len(script.scenes)}")
    bible = script.character_bible.strip()
    for s in script.scenes:
        if len(s.video_prompt.split()) < 25:
            issues.append(f"Cảnh {s.id}: video_prompt quá ngắn")
        if bible and b.characters and bible[:40].lower() not in s.video_prompt.lower():
            issues.append(f"Cảnh {s.id}: chưa lặp nguyên văn character_bible")
        low = s.video_prompt.lower()
        for bad in b.avoid:
            if bad and bad.lower() in low:
                issues.append(f"Cảnh {s.id}: chứa từ cần tránh '{bad}'")
    return issues


def generate_with_qc(b: Brief, log=print) -> tuple[Script, list[QCReport], bool]:
    log("→ Gemini viết kịch bản...")
    script = write_script(b)
    reports: list[QCReport] = []
    for rnd in range(1, settings.qc_max_rounds + 1):
        log(f"→ QC vòng {rnd}...")
        qc = qc_script(b, script)
        reports.append(qc)
        log("   " + ", ".join(f"{i.criterion}={i.score}" for i in qc.items))
        if qc.passed(settings.qc_min_score):
            log("✓ Content đạt QC")
            return script, reports, True
        if rnd < settings.qc_max_rounds:
            log("→ Sửa theo QC...")
            script = revise_script(b, script, qc)
    log("✗ Hết vòng QC mà chưa đạt — cần người xem lại")
    return script, reports, False


def script_markdown(script: Script, reports: list[QCReport]) -> str:
    lines = [f"# {script.title}", "", f"_{script.logline}_", "", "## Nhân vật", script.character_bible, ""]
    for s in script.scenes:
        lines += [f"## Cảnh {s.id} — {s.purpose}", f"**Lời thoại:** {s.narration or '—'}",
                  f"**Chữ trên màn hình:** {s.on_screen_text or '—'}", "", "```", s.video_prompt, "```", ""]
    lines += ["## Caption", script.caption, " ".join(script.hashtags), "", "## Lịch sử QC"]
    for n, r in enumerate(reports, 1):
        lines.append(f"### Vòng {n} (min={r.min_score()})")
        lines += [f"- **{i.criterion}**: {i.score} — {i.comment}" for i in r.items]
        lines += [f"- ⚠ {x}" for x in r.scene_issues]
        lines.append(f"- Sửa: {r.fix_instructions}")
    return "\n".join(lines)


def dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)
