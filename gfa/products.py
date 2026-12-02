"""Kho sản phẩm: <thư mục lưu>/products/<id>/product.json + ảnh."""
from __future__ import annotations

import re
import shutil
import time
import uuid
from pathlib import Path

from .config import settings
from .schemas import Product

IMAGE_EXT = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
MAX_IMAGE_BYTES = 10_000_000
MAX_IMAGES = 8


class ProductError(Exception):
    pass


def root() -> Path:
    return settings.base_dir / "products"


def _dir(pid: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]{4,64}", pid or ""):
        raise ProductError("Mã sản phẩm không hợp lệ")
    return root() / pid


def get(pid: str) -> Product:
    f = _dir(pid) / "product.json"
    if not f.exists():
        raise ProductError("Không tìm thấy sản phẩm")
    return Product.model_validate_json(f.read_text(encoding="utf-8"))


def list_all() -> list[Product]:
    if not root().exists():
        return []
    items = []
    for f in root().glob("*/product.json"):
        try:
            items.append(Product.model_validate_json(f.read_text(encoding="utf-8")))
        except Exception:
            continue
    return sorted(items, key=lambda p: p.updated_at, reverse=True)


def save(p: Product) -> Product:
    if not p.name.strip():
        raise ProductError("Cần nhập tên sản phẩm")
    if not p.id:
        p.id = time.strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:8]
        p.images = []
    else:
        p.images = get(p.id).images  # ảnh chỉ đổi qua API ảnh
    p.features = [x.strip() for x in p.features if x.strip()]
    p.updated_at = time.time()
    d = _dir(p.id)
    d.mkdir(parents=True, exist_ok=True)
    (d / "product.json").write_text(p.model_dump_json(indent=2), encoding="utf-8")
    return p


def _write(p: Product) -> None:
    p.updated_at = time.time()
    (_dir(p.id) / "product.json").write_text(p.model_dump_json(indent=2), encoding="utf-8")


def delete(pid: str) -> None:
    shutil.rmtree(_dir(pid), ignore_errors=True)


def add_image(pid: str, filename: str, data: bytes) -> Product:
    p = get(pid)
    ext = Path(filename or "").suffix.lower()
    if ext not in IMAGE_EXT:
        raise ProductError("Chỉ nhận ảnh JPG, PNG, WebP")
    if len(data) > MAX_IMAGE_BYTES:
        raise ProductError("Ảnh tối đa 10MB")
    if len(p.images) >= MAX_IMAGES:
        raise ProductError(f"Tối đa {MAX_IMAGES} ảnh mỗi sản phẩm")
    name = f"img_{uuid.uuid4().hex[:8]}{ext}"
    (_dir(pid) / name).write_bytes(data)
    p.images.append(name)
    _write(p)
    return p


def image_path(pid: str, name: str) -> Path:
    if not re.fullmatch(r"img_[0-9a-f]{8}\.(jpg|jpeg|png|webp)", name or ""):
        raise ProductError("Tên ảnh không hợp lệ")
    f = _dir(pid) / name
    if not f.exists():
        raise ProductError("Không có ảnh")
    return f


def remove_image(pid: str, name: str) -> Product:
    p = get(pid)
    image_path(pid, name).unlink(missing_ok=True)
    p.images = [x for x in p.images if x != name]
    _write(p)
    return p


def snapshot_into(pid: str, dest: Path) -> Product:
    """Chép sản phẩm vào thư mục run để run tự đủ dữ liệu, kể cả khi sau này sản phẩm bị sửa/xoá."""
    p = get(pid)
    dest.mkdir(parents=True, exist_ok=True)
    for name in p.images:
        src = _dir(pid) / name
        if src.exists():
            shutil.copy2(src, dest / name)
    (dest / "product.json").write_text(p.model_dump_json(indent=2), encoding="utf-8")
    return p
