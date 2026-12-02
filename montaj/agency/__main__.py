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
    t.add_argument("sub", choices=["scan", "queue", "id"])
    t.add_argument("--files", help="JSON: {files:[…], folders:{id:{title,parent}}}")
    t.add_argument("--report", action="append", help="TARİX=fayl (Daily Reports-dan oxunmuş mətn; təkrarlana bilər)")
    t.add_argument("--assignments", help="Management hesabatı mətni (fayl)")
    t.add_argument("--assignments-title", default="", help="Management sənədinin başlığı (YYYY-MM-DD — Management)")
    t.add_argument("--direct-id", action="append", help="istifadəçinin birbaşa montaj tapşırığı verdiyi KONKRET fayl ID-si (təkrarlana bilər)")
    t.add_argument("--date")
    t.add_argument("--client")
    t.add_argument("--source", action="append")
    r = sub.add_parser("report")
    r.add_argument("sub", choices=["build", "verify", "title"])
    r.add_argument("--rows")
    r.add_argument("--existing", action="append", help="Daily Reports-dakı mövcud sənəd başlıqları")
    r.add_argument("--previous-link", default="")
    r.add_argument("--date")
    r.add_argument("--out")
    r.add_argument("--readback")
    md = sub.add_parser("mode")
    md.add_argument("sub", choices=["status", "stamp", "plan"])
    md.add_argument("--client")
    md.add_argument("--passed", type=int, default=0)
    md.add_argument("--js", type=int, default=0)
    mm = sub.add_parser("memory")
    mm.add_argument("sub", choices=["summary", "show", "conflicts"])
    mm.add_argument("--client")
    pg = sub.add_parser("drive")
    pg.add_argument("sub", choices=["merge"])
    pg.add_argument("--pages", nargs="+", required=True)
    pg.add_argument("--folders", help="JSON: {id:{title,parent}}")
    pg.add_argument("--out", required=True)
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
        else:  # scan | queue (queue yalnız dry-run)
            data = json.loads(Path(a.files).read_text(encoding="utf-8"))
            reps = [(x.split("=", 1)[0], Path(x.split("=", 1)[1]).read_text(encoding="utf-8")) for x in a.report or []]
            from montaj.agency import mgmt

            asg = mgmt.assignments(Path(a.assignments).read_text(encoding="utf-8"), a.assignments_title) if a.assignments else []
            rows = tasks.scan(data["files"], data["folders"], list(dna.PROFILE_OF), reps, asg, a.direct_id)
            for c in rows:
                who = c["client"] or ("QEYRİ-MÜƏYYƏN: " + ", ".join(c["client_candidates"]) if c["client_candidates"] else "registry-də YOXDUR")
                cnt = ", ".join(f"{k}={v}" for k, v in sorted(c["counts"].items()))
                print(f"{c['status']:30} {c['folder']} — {who} — {c['total']} fayl ({cnt})")
            if a.sub == "queue":
                from montaj.agency import queue

                print(json.dumps(queue.plan(rows), ensure_ascii=False, indent=1))
    elif a.cmd == "mode":
        from montaj.agency import mode

        if a.sub == "stamp":
            print(json.dumps(mode.stamp(a.passed, 0, a.js), ensure_ascii=False))
        elif a.sub == "plan":
            print(json.dumps(mode.production_plan(a.client or ""), ensure_ascii=False, indent=1))
        else:
            print(f"rejim: {mode.current_mode()}; tam test lazımdır: {mode.needs_full_tests()}")
    elif a.cmd == "memory":
        from montaj.agency import clientmem

        if a.sub == "conflicts":
            for c in clientmem.open_conflicts():
                print(f"[{c['client']}] {c.get('topic')}: {c.get('note')}")
        elif a.sub == "show":
            print(json.dumps(clientmem.load(a.client), ensure_ascii=False, indent=1))
        else:
            for f in sorted(x for x in clientmem.root().glob("*.json") if not x.name.startswith("_")):
                s = clientmem.summary(json.loads(f.read_text(encoding="utf-8"))["client"])
                print(f"{s['client']}: montaj {s['edited']}, edilməyib {s['not_edited']}, düzəliş {s['corrections']} (təsdiqli {s['confirmed']}), açıq ziddiyyət {s['open_conflicts']}")
    elif a.cmd == "drive":
        from montaj.agency import drive_pages

        m = drive_pages.merge_pages(a.pages)
        folders = json.loads(Path(a.folders).read_text(encoding="utf-8")) if a.folders else {}
        Path(a.out).write_text(json.dumps({"files": m["files"], "folders": folders}, ensure_ascii=False), encoding="utf-8")
        print(f"{len(m['files'])} fayl, {m['pages']} səhifə, dublikat {m['duplicates']}, tam={m['complete']}")
        return 0 if m["complete"] else 1
    elif a.cmd == "report" and a.sub == "title":
        v = reports.next_version(a.date, a.existing or [])
        print(reports.title(a.date, version=v))
    else:
        rows = json.loads(Path(a.rows).read_text(encoding="utf-8"))
        if a.sub == "build":
            bad = reports.validate(rows)
            if bad:
                print("\n".join("! " + b for b in bad), file=sys.stderr)
                return 2
            v = reports.next_version(a.date, a.existing or [])
            Path(a.out).write_text(reports.build_html(a.date, rows, version=v, previous_link=a.previous_link), encoding="utf-8")
            print(a.out, "←", reports.title(a.date, version=v))
        else:
            miss = reports.verify_readback(rows, Path(a.readback).read_text(encoding="utf-8"))
            print("təsdiqləndi" if not miss else "\n".join("! " + m for m in miss))
            return 1 if miss else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
