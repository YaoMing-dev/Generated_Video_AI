"""Đóng gói thành thư mục chạy độc lập (không cần cài Python) và nén ZIP.

    pip install -r requirements.txt pyinstaller
    python build.py            # -> dist/GeminiFlowStudio-windows.zip
"""
import shutil
import sys
import zipfile
from pathlib import Path

import PyInstaller.__main__

for _s in (sys.stdout, sys.stderr):  # console Windows mặc định cp1252
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent
NAME = "GeminiFlowStudio"
DIST = ROOT / "dist"
SEP = ";" if sys.platform == "win32" else ":"


def main() -> None:
    shutil.rmtree(DIST / NAME, ignore_errors=True)
    PyInstaller.__main__.run([
        str(ROOT / "launcher.py"),
        "--name", NAME,
        "--onedir",            # khởi động nhanh, ít bị antivirus nghi ngờ hơn onefile
        "--console",           # cửa sổ console = nút tắt app, kèm log khi lỗi
        "--noconfirm", "--clean",
        "--distpath", str(DIST),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        "--add-data", f"{ROOT / 'gfa' / 'static'}{SEP}gfa/static",
        "--collect-submodules", "uvicorn",
        "--collect-submodules", "gfa",
        *[a for m in ("tkinter", "PySide6", "PyQt5", "PyQt6", "IPython", "matplotlib", "numpy", "pandas",
                      "scipy", "notebook", "jupyter_client", "Cython", "pytest") for a in ("--exclude-module", m)],
        "--exclude-module", "PyInstaller",
    ])
    out_dir = DIST / NAME
    shutil.copy(ROOT / "README.md", out_dir / "README.md")
    (out_dir / "HUONG-DAN.txt").write_text(
        "Bấm đúp GeminiFlowStudio.exe để mở app.\r\n"
        "Lần đầu app sẽ yêu cầu: chọn chỗ lưu, đăng nhập Google, dán Gemini API key.\r\n"
        "Giữ cửa sổ đen mở trong lúc dùng. Đóng cửa sổ đó là tắt app.\r\n"
        "Hướng dẫn đầy đủ: README.md\r\n", encoding="utf-8-sig")

    suffix = "windows" if sys.platform == "win32" else sys.platform
    zip_path = DIST / f"{NAME}-{suffix}.zip"
    zip_path.unlink(missing_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in out_dir.rglob("*"):
            z.write(f, Path(NAME) / f.relative_to(out_dir))
    print(f"\nĐã tạo {zip_path} ({zip_path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
