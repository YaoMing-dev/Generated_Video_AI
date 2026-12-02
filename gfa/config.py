"""Cấu hình đọc từ .env. Web có thể sửa và reload lúc đang chạy."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field, fields
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

# Chạy dạng .exe (PyInstaller): .env nằm cạnh file exe. Chạy từ source: thư mục gốc project.
FROZEN = bool(getattr(sys, "frozen", False))
ROOT = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


@dataclass
class Settings:
    data_dir: Path | None = None        # chỗ lưu người dùng chọn lúc setup
    key_verified: str = ""               # dấu vân tay của key đã kiểm tra chạy được
    api_key: str = ""
    model: str = "gemini-flash-latest"
    qc_model: str = ""
    runs_dir: Path = field(default_factory=lambda: ROOT / "runs")
    downloads_dir: Path = field(default_factory=lambda: Path.home() / "Downloads")
    browser_path: str = ""
    qc_min_score: int = 4
    qc_max_rounds: int = 3
    max_render_attempts: int = 3

    def load(self) -> None:
        load_dotenv(ENV_FILE, override=True)
        dd = os.getenv("GFA_DATA_DIR", "").strip()
        self.data_dir = Path(dd) if dd else None
        self.key_verified = os.getenv("GFA_KEY_VERIFIED", "")
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model = os.getenv("GFA_MODEL", "") or "gemini-flash-latest"
        self.qc_model = os.getenv("GFA_QC_MODEL", "") or self.model
        self.runs_dir = Path(os.getenv("GFA_RUNS_DIR", "") or (self.data_dir or ROOT) / "runs")
        self.downloads_dir = Path(os.getenv("GFA_DOWNLOADS_DIR", "") or Path.home() / "Downloads")
        self.browser_path = os.getenv("GFA_BROWSER", "")
        self.qc_min_score = _int("GFA_QC_MIN_SCORE", 4)
        self.qc_max_rounds = _int("GFA_QC_MAX_ROUNDS", 3)
        self.max_render_attempts = _int("GFA_MAX_RENDER_ATTEMPTS", 3)


    @property
    def base_dir(self) -> Path:
        return self.data_dir or ROOT

    @property
    def icons_dir(self) -> Path:
        return self.base_dir / "icons"

    @property
    def profile_dir(self) -> Path:
        return self.base_dir / "browser-profile"


def key_fingerprint(key: str) -> str:
    import hashlib
    return hashlib.sha256(key.encode()).hexdigest()[:16] if key else ""


settings = Settings()
settings.load()


def save_env(updates: dict[str, str]) -> None:
    """Ghi/sửa key trong .env (giữ nguyên các dòng khác) rồi reload settings."""
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
    done = set()
    for i, line in enumerate(lines):
        key = line.split("=", 1)[0].strip()
        if key in updates and not line.lstrip().startswith("#"):
            lines[i] = f"{key}={updates[key]}"
            done.add(key)
    lines += [f"{k}={v}" for k, v in updates.items() if k not in done]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for k, v in updates.items():
        os.environ[k] = v
    settings.load()
    from . import llm
    llm.reset_client()
