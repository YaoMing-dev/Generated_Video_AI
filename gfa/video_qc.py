"""Bước 5: cho Gemini xem clip đã render và chấm."""
from __future__ import annotations

from pathlib import Path

from . import llm, prompts
from .config import settings
from .schemas import VideoQC


def review(video: Path, prompt: str, character_bible: str) -> VideoQC:
    f = llm.upload_video(video)
    result = llm.generate_json(
        prompts.VIDEO_QC_TASK.format(prompt=prompt, character_bible=character_bible or "(không có)"),
        VideoQC, model=settings.qc_model, files=[f], temperature=0.2,
        system=prompts.VIDEO_QC_SYSTEM.format(min_score=settings.qc_min_score),
    )
    try:
        llm.client().files.delete(name=f.name)
    except Exception:
        pass
    # Chuẩn hoá verdict theo ngưỡng, không tin tuyệt đối vào LLM
    scores = (result.matches_prompt, result.visual_quality, result.character_consistency)
    result.verdict = "pass" if min(scores) >= settings.qc_min_score and result.verdict.lower().startswith("pass") else "rerender"
    return result
