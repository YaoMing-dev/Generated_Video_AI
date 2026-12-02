"""Data model cho brief, kịch bản, QC và trạng thái render."""
from __future__ import annotations

import math
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------- Sản phẩm ----------
class Product(BaseModel):
    id: str = ""
    name: str
    category: str = ""
    description: str = ""
    features: list[str] = Field(default_factory=list, description="Điểm nổi bật / USP")
    price: str = ""
    offer: str = Field(default="", description="Khuyến mãi, ưu đãi")
    target_customer: str = ""
    link: str = ""
    notes: str = Field(default="", description="Lưu ý: điều không được nói, cách dùng, chất liệu...")
    images: list[str] = Field(default_factory=list, description="Tên file ảnh trong thư mục sản phẩm")
    updated_at: float = 0

    def as_text(self) -> str:
        rows = [("Tên sản phẩm", self.name), ("Loại", self.category), ("Mô tả", self.description),
                ("Điểm nổi bật", "; ".join(self.features)), ("Giá", self.price), ("Khuyến mãi", self.offer),
                ("Khách hàng mục tiêu", self.target_customer), ("Link", self.link), ("Lưu ý", self.notes)]
        return "\n".join(f"- {k}: {v}" for k, v in rows if v)


# ---------- Input ----------
class Brief(BaseModel):
    topic: str
    goal: str = "Video ngắn thu hút người xem"
    audience: str = "Người xem mạng xã hội Việt Nam"
    platform: str = "TikTok / Reels / Shorts"
    language: str = "vi"
    duration_seconds: int = 15
    scene_seconds: int = 8
    scenes: Optional[int] = Field(default=None, ge=1, le=20, description="Số cảnh; bỏ trống thì tự tính từ thời lượng")
    aspect_ratio: str = "9:16"
    style: str = "cinematic, ánh sáng tự nhiên"
    characters: list[str] = Field(default_factory=list, description="Mô tả cố định ngoại hình nhân vật")
    must_include: list[str] = Field(default_factory=list)
    avoid: list[str] = Field(default_factory=list)
    notes: str = ""
    product_id: str = Field(default="", description="Sản phẩm dùng cho video (tuỳ chọn)")

    @property
    def scene_count(self) -> int:
        if self.scenes:
            return self.scenes
        # mỗi cảnh tối đa scene_seconds (Veo ~8s) -> làm tròn lên để đủ thời lượng
        return max(1, math.ceil(self.duration_seconds / max(1, self.scene_seconds)))


# ---------- Gemini output ----------
class Scene(BaseModel):
    id: int
    purpose: str = Field(description="Vai trò cảnh: hook / body / CTA ...")
    narration: str = Field(description="Lời thoại / voice-over của cảnh, có thể rỗng")
    on_screen_text: str = ""
    video_prompt: str = Field(description="Prompt tiếng Anh gửi cho Veo/Flow, tự đủ nghĩa")


class Script(BaseModel):
    title: str
    logline: str
    character_bible: str = Field(description="Mô tả ngoại hình nhân vật, lặp nguyên văn trong mọi prompt")
    product_bible: str = Field(default="", description="Mô tả ngoại hình sản phẩm (tiếng Anh), lặp nguyên văn trong prompt có sản phẩm")
    scenes: list[Scene]
    caption: str = ""
    hashtags: list[str] = Field(default_factory=list)


class QCItem(BaseModel):
    criterion: str
    score: int = Field(ge=1, le=5)
    comment: str


class QCReport(BaseModel):
    items: list[QCItem]
    scene_issues: list[str] = Field(default_factory=list, description="Lỗi cụ thể theo từng cảnh")
    fix_instructions: str = Field(description="Hướng dẫn sửa ngắn gọn, rõ ràng")

    def min_score(self) -> int:
        return min((i.score for i in self.items), default=0)

    def passed(self, threshold: int) -> bool:
        return bool(self.items) and self.min_score() >= threshold


class VideoQC(BaseModel):
    matches_prompt: int = Field(ge=1, le=5)
    visual_quality: int = Field(ge=1, le=5)
    character_consistency: int = Field(ge=1, le=5)
    artifacts: list[str] = Field(default_factory=list, description="Lỗi thấy được: tay, mặt, chữ méo, vật thể biến dạng...")
    verdict: str = Field(description="pass hoặc rerender")
    revised_prompt: str = Field(default="", description="Prompt sửa lại nếu cần render lại")
    comment: str = ""


# ---------- State ----------
class SceneStatus(str, Enum):
    pending = "pending"          # chờ agent render
    rendering = "rendering"      # agent đang làm trên Flow
    rendered = "rendered"        # đã tải video về, chờ QC video
    done = "done"                # QC video đạt
    failed = "failed"            # quá số lần thử


class SceneState(BaseModel):
    id: int
    prompt: str
    status: SceneStatus = SceneStatus.pending
    attempts: int = 0
    started_at: Optional[float] = None
    video_file: Optional[str] = None
    last_error: str = ""
    qc: Optional[VideoQC] = None


class RunState(BaseModel):
    run_id: str
    approved: bool = False
    aspect_ratio: str = "9:16"
    content_qc_passed: bool = False
    scenes: list[SceneState] = Field(default_factory=list)
