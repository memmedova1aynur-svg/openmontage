"""python -m montaj.agency <dna|tasks|report> — AGENCY 2027 köməkçi əmrləri (şəbəkəsiz; Drive agent tərəfindən)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from montaj.agency import dna, reports, tasks


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m montaj.agency")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dna")
    d.add_argument("sub", choices=["sync", "brief", "coverage"])
    d.add_argument("--file")
    d.add_argument("--client")
    t = sub.add_parser("tasks")
    t.add_argument("sub", choices=["scan", "id"])
    t.add_argument("--files", help="JSON: {files:[…], folders:{id:ad}}")
    t.add_argument("--reports-text")
    t.add_argument("--date")
    t.add_argument("--client")
    t.add_argument("--source", action="append")
    r = sub.add_parser("report")
    r.add_argument("sub", choices=["build", "verify"])
    r.add_argument("--rows", required=True)
    r.add_argument("--date")
    r.add_argument("--out")
    r.add_argument("--readback")
    a = ap.parse_args(argv)
    if a.cmd == "dna":
        if a.sub == "sync":
            txt = Path(a.file).read_text(encoding="utf-8")
            n = len(dna.parse_registry(txt))
            if not n:
                print("XƏTA: registry bölmələri tapılmadı", file=sys.stderr)
                return 2
            p = dna.registry_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
            print(f"{n} müştəri bölməsi → {p}")
        elif a.sub == "brief":
            print(json.dumps(dna.brief(a.client), ensure_ascii=False, indent=1))
        else:
            print(json.dumps(dna.coverage(), ensure_ascii=False, indent=1))
    elif a.cmd == "tasks":
        if a.sub == "id":
            print(tasks.task_id(a.date, a.client, a.source or []))
        else:
            data = json.loads(Path(a.files).read_text(encoding="utf-8"))
            rep = Path(a.reports_text).read_text(encoding="utf-8") if a.reports_text else ""
            for c in tasks.scan(data["files"], data["folders"], list(dna.load_registry() or dna.PROFILE_OF), None, rep):
                who = c["client"] or ("QEYRİ-MÜƏYYƏN: " + ", ".join(c["client_candidates"]) if c["client_candidates"] else "registry-də YOXDUR")
                print(f"{c['status']:11} {c['folder']} — {who} — {c['new']}/{c['total']} yeni")
    else:
        rows = json.loads(Path(a.rows).read_text(encoding="utf-8"))
        if a.sub == "build":
            bad = reports.validate(rows)
            if bad:
                print("\n".join("! " + b for b in bad), file=sys.stderr)
                return 2
            Path(a.out).write_text(reports.build_html(a.date, rows), encoding="utf-8")
            print(a.out, "←", reports.title(a.date))
        else:
            miss = reports.verify_readback(rows, Path(a.readback).read_text(encoding="utf-8"))
            print("təsdiqləndi" if not miss else "\n".join("! " + m for m in miss))
            return 1 if miss else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
