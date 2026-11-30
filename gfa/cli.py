"""CLI điều khiển pipeline (agent Antigravity dùng các lệnh này). Giao diện web: python -m gfa web

    python -m gfa web [--port 8765]                  # mở giao diện web
    python -m gfa new brief.yaml [--auto-approve]   # Gemini viết + QC content, tạo run
    python -m gfa approve [run] [--force]
    python -m gfa status [run]
    python -m gfa next [run]                         # agent: lấy cảnh cần render (JSON)
    python -m gfa done <scene> [run] --file latest   # agent: báo đã tải video về
    python -m gfa fail <scene> [run] --reason "..."  # agent: báo render lỗi
    python -m gfa qc-video [run]
    python -m gfa report [run] [--merge]
    python -m gfa list
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from . import service as svc
from . import state as S
from .llm import MissingKey
from .schemas import Brief


def out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_web(a):
    from .web import serve
    serve(port=a.port, open_browser=not a.no_open)


def cmd_new(a):
    brief = Brief.model_validate(yaml.safe_load(Path(a.brief).read_text(encoding="utf-8")))
    run_id = svc.create_run(brief, auto_approve=a.auto_approve)
    st = S.load(run_id)
    print(f"\nRUN_ID={run_id}")
    print(f"Xem kịch bản: {S.run_dir(run_id) / 'script.md'}")
    if not st.approved:
        print(f"Duyệt xong thì chạy: python -m gfa approve {run_id}")


def cmd_approve(a):
    st = svc.approve(S.resolve_run(a.run), force=a.force)
    print(f"✓ Đã duyệt {st.run_id}")


def cmd_status(a):
    st = S.load(S.resolve_run(a.run))
    out(json.loads(st.model_dump_json()))


def cmd_next(a):
    out(svc.next_task(S.resolve_run(a.run)))


def cmd_done(a):
    out(svc.mark_done(S.resolve_run(a.run), a.scene, a.file, a.skip_qc))


def cmd_fail(a):
    out(svc.mark_fail(S.resolve_run(a.run), a.scene, a.reason, a.new_prompt))


def cmd_qc_video(a):
    svc.qc_videos(S.resolve_run(a.run), a.scene)


def cmd_report(a):
    print(svc.report(S.resolve_run(a.run), merge=a.merge)["markdown"])


def cmd_list(a):
    rows = svc.list_runs()
    print("\n".join(f"{r['run_id']}  approved={r['approved']}  {r['done']}/{r['total']} done" for r in rows) or "Chưa có run nào.")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="gfa", description="Gemini → QC → Flow pipeline controller")
    sub = p.add_subparsers(dest="cmd", required=True)

    x = sub.add_parser("web"); x.add_argument("--port", type=int, default=8765); x.add_argument("--no-open", action="store_true"); x.set_defaults(f=cmd_web)
    x = sub.add_parser("new"); x.add_argument("brief"); x.add_argument("--auto-approve", action="store_true"); x.set_defaults(f=cmd_new)
    x = sub.add_parser("approve"); x.add_argument("run", nargs="?"); x.add_argument("--force", action="store_true"); x.set_defaults(f=cmd_approve)
    x = sub.add_parser("status"); x.add_argument("run", nargs="?"); x.set_defaults(f=cmd_status)
    x = sub.add_parser("next"); x.add_argument("run", nargs="?"); x.set_defaults(f=cmd_next)
    x = sub.add_parser("done"); x.add_argument("scene", type=int); x.add_argument("run", nargs="?")
    x.add_argument("--file", default="latest"); x.add_argument("--skip-qc", action="store_true"); x.set_defaults(f=cmd_done)
    x = sub.add_parser("fail"); x.add_argument("scene", type=int); x.add_argument("run", nargs="?")
    x.add_argument("--reason", default="unknown"); x.add_argument("--new-prompt", default=""); x.set_defaults(f=cmd_fail)
    x = sub.add_parser("qc-video"); x.add_argument("run", nargs="?"); x.add_argument("--scene", type=int); x.set_defaults(f=cmd_qc_video)
    x = sub.add_parser("report"); x.add_argument("run", nargs="?"); x.add_argument("--merge", action="store_true"); x.set_defaults(f=cmd_report)
    x = sub.add_parser("list"); x.set_defaults(f=cmd_list)

    a = p.parse_args(argv)
    try:
        a.f(a)
    except (svc.UserError, MissingKey) as e:
        raise SystemExit(f"✗ {e}")


if __name__ == "__main__":
    main()
