"""Gemini -> QC -> Google Flow pipeline controller."""
import sys

# Windows console/pipe mặc định cp1252 -> in tiếng Việt bị crash. Ép UTF-8 cho mọi entry point.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
