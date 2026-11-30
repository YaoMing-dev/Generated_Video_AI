"""Wrapper mỏng quanh Gemini API: gọi có retry, trả JSON theo schema pydantic."""
from __future__ import annotations

import time
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from .config import settings

T = TypeVar("T", bound=BaseModel)

_client = None


class MissingKey(RuntimeError):
    pass


def reset_client() -> None:
    global _client
    _client = None


def test_key(api_key: str) -> list[str]:
    """Thử key, trả về danh sách model Gemini dùng được. Ném lỗi nếu key sai."""
    from google import genai

    c = genai.Client(api_key=api_key)
    names = []
    for m in c.models.list():
        name = (m.name or "").removeprefix("models/")
        actions = getattr(m, "supported_actions", None) or []
        if name.startswith("gemini") and (not actions or "generateContent" in actions):
            names.append(name)
    return sorted(names)


def client():
    global _client
    if _client is None:
        if not settings.api_key:
            raise MissingKey("Chưa có Gemini API key. Vào Cài đặt để dán key (lấy free ở aistudio.google.com/apikey).")
        from google import genai

        _client = genai.Client(api_key=settings.api_key)
    return _client


def generate_json(prompt: str, schema: type[T], *, model: str | None = None,
                  system: str | None = None, files: list | None = None,
                  temperature: float = 0.8, retries: int = 4) -> T:
    from google.genai import types

    contents: list = [*(files or []), prompt]
    cfg = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=schema,
    )
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = client().models.generate_content(model=model or settings.model, contents=contents, config=cfg)
            if resp.parsed is not None:
                return resp.parsed  # type: ignore[return-value]
            return schema.model_validate_json(resp.text or "")
        except MissingKey:
            raise
        except Exception as e:  # rate limit (429), 5xx, JSON lỗi...
            if "API_KEY_INVALID" in str(e) or "PERMISSION_DENIED" in str(e):
                raise MissingKey("Gemini API key không hợp lệ hoặc không có quyền. Kiểm tra lại trong Cài đặt.") from e
            last_err = e
            wait = 2 ** attempt * 5
            print(f"  ! Gemini lỗi ({type(e).__name__}: {str(e)[:160]}), thử lại sau {wait}s")
            time.sleep(wait)
    raise RuntimeError(f"Gemini thất bại sau {retries} lần: {last_err}")


def upload_video(path: Path, timeout: int = 300):
    """Upload file video lên Gemini File API và chờ tới khi xử lý xong."""
    f = client().files.upload(file=str(path))
    start = time.time()
    while getattr(f.state, "name", str(f.state)) == "PROCESSING":
        if time.time() - start > timeout:
            raise TimeoutError(f"Gemini xử lý video quá lâu: {path.name}")
        time.sleep(3)
        f = client().files.get(name=f.name)
    if getattr(f.state, "name", "") == "FAILED":
        raise RuntimeError(f"Gemini không xử lý được video {path.name}")
    return f
