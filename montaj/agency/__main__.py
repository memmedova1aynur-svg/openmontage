"""python -m montaj.agency <dna|tasks|report> — AGENCY 2027 köməkçi əmrləri (şəbəkəsiz; Drive agent tərəfindən)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from montaj.agency import dna, reports, tasks


def _ekspert(a: argparse.Namespace) -> int:
    from montaj.agency import ekspert as e

    if a.sub == "oyret":
        if not a.client:
            print("--client lazımdır", file=sys.stderr)
            return 2
        good, bad = [e.measure(v) for v in a.video], [e.measure(v) for v in a.pis]
        prof, r = e.learn(good), e.validate(good, bad)
        p = e.profile_path(a.client)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(prof, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(r, ensure_ascii=False, indent=1))
        print(f"profil: {p} | bəyənilən {len(good)}, yalan həyəcan {len(r['yalan_heyecan'])} | qaytarılmış {len(bad)}, tutulan {len(r['tutulan'])}")
        return 0
    prof, rc = e.load_profile(a.client), 0
    if a.client and not prof:
        print("müştərinin profili yoxdur — yalnız ümumi yoxlamalar (öyrətmək: ekspert oyret)")
    for v in a.video:
        m = e.measure(v)
        if a.sub == "xam":
            print(f"{m['fayl']}\n" + "\n".join("  • " + x for x in e.raw_advice(m, prof)))
            continue
        res = e.judge(m, prof, a.max_s)
        stop = [x for x in res if x["blok"]]
        rc |= bool(stop)
        print(f"{m['fayl']}: {'KEÇMƏDİ' if stop else 'KEÇDİ'}")
        for x in res:
            print(f"  {'✗' if x['blok'] else '!'} {x['t']:.1f} s — {x['ad']} → {x['duzelis']}")
        print("  gözlə/qulaqla bax: " + "; ".join(e.LOOK))
        if a.sekil:
            d = m["probe"]["dur"]
            e.sheet(v, [x["t"] for x in res] + [d * (i + 0.5) / 10 for i in range(10)], a.sekil)
            print(f"  şəkil: {a.sekil}")
    return rc


def _tez(a: argparse.Namespace) -> int:
    from montaj.agency import suretli, tez

    f = Path(a.fayl)
    if a.sub == "hazirla":
        out = Path(a.out or f.with_suffix("").name + "_is")
        p = tez.prepare(f, out, a.srift, a.client, a.start, a.end, a.sozler)
        print(json.dumps({"plan": str(out / "plan.json"), "uzunluq_s": p["son"], "hisse": len(p["hisseler"]), "subheli_sozler": p["_subheli"], "atilan_tekrar": p["_atilan_tekrar"], "meslehet": p["_meslehet"]}, ensure_ascii=False, indent=1))
    elif a.sub == "ses":
        print(tez.sound(json.loads(f.read_text(encoding="utf-8"))))
    elif a.sub == "yig":
        print(json.dumps(suretli.render(f, Path(a.out)), ensure_ascii=False))
    else:
        print("\n".join(suretli.still(f, [int(float(x) * suretli.F) for x in a.t.split(",")], a.out or "kadr")))
    return 0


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
    au = sub.add_parser("automation")
    au.add_argument("sub", choices=["ingest", "board", "next", "route", "complete", "revision", "sessions", "report", "oauth", "delivery", "compare", "dispatch-plan"])
    au.add_argument("--files")
    au.add_argument("--report", action="append")
    au.add_argument("--assignments")
    au.add_argument("--assignments-title", default="")
    au.add_argument("--direct-id", action="append")
    au.add_argument("--date", default="")
    au.add_argument("--client")
    au.add_argument("--task")
    au.add_argument("--status")
    au.add_argument("--link", default="")
    au.add_argument("--qc", help="JSON: {passed:bool, unverified:[…]}")
    au.add_argument("--duration", type=float)
    au.add_argument("--note", default="")
    au.add_argument("--existing", action="append")
    au.add_argument("--out")
    au.add_argument("--size", type=int, default=0)
    fb = sub.add_parser("feedback")
    fb.add_argument("sub", choices=["add", "rules", "promote"])
    fb.add_argument("--category", choices=["GLOBAL RULE", "CLIENT RULE", "VIDEO RULE"])
    fb.add_argument("--client")
    fb.add_argument("--file-id", default="")
    fb.add_argument("--type", default="other")
    fb.add_argument("--cause", default="")
    fb.add_argument("--fix", default="")
    fb.add_argument("--rule", default="")
    fb.add_argument("--id")
    fb.add_argument("--to", choices=["client", "global"])
    pg = sub.add_parser("drive")
    pg.add_argument("sub", choices=["merge"])
    pg.add_argument("--pages", nargs="+", required=True)
    pg.add_argument("--folders", help="JSON: {id:{title,parent}}")
    pg.add_argument("--out", required=True)
    gf = sub.add_parser("gflow", help="Drive OAuth iş axını (endirmə/yükləmə/növbə mübadiləsi)")
    gf.add_argument("sub", choices=["auth", "check-write", "register-folder", "enqueue", "claim", "download", "upload", "submit", "provision", "write-test", "x-publish", "x-open", "x-claim", "x-result", "x-fetch"])
    gf.add_argument("--client")
    gf.add_argument("--task")
    gf.add_argument("--agent", default="agent")
    gf.add_argument("--folder")
    gf.add_argument("--confirmed-by", default="")
    gf.add_argument("--source-id")
    gf.add_argument("--type", default="MONTAJ")
    gf.add_argument("--priority", default="P2")
    gf.add_argument("--file")
    gf.add_argument("--link", default="")
    gf.add_argument("--md5", default="")
    gf.add_argument("--status", default="WAITING APPROVAL")
    gf.add_argument("--qc", help="JSON: {passed:bool, unverified:[…]}")
    ek = sub.add_parser("ekspert", help="Video analizi: yoxla (hazır), xam (montajdan əvvəl), oyret (bəyənilənlərdən profil)")
    ek.add_argument("sub", choices=["yoxla", "xam", "oyret"])
    ek.add_argument("video", nargs="+", help="yoxla/xam: video; oyret: bəyənilən videolar")
    ek.add_argument("--client")
    ek.add_argument("--pis", nargs="*", default=[], help="oyret: qaytarılmış versiyalar (profilin sınağı)")
    ek.add_argument("--sekil", help="yoxla: gözlə baxmaq üçün kadr cədvəli (jpg)")
    ek.add_argument("--max-s", type=float, default=90)
    tz = sub.add_parser("tez", help="Sürətli montaj: hazirla (xam → plan), ses, yig, kadr")
    tz.add_argument("sub", choices=["hazirla", "ses", "yig", "kadr"])
    tz.add_argument("fayl", help="hazirla: xam video; digərləri: plan.json")
    tz.add_argument("--out", help="hazirla: iş qovluğu; yig: mp4; kadr: şəkil prefiksi")
    tz.add_argument("--client")
    tz.add_argument("--start", type=float, default=0)
    tz.add_argument("--end", type=float)
    tz.add_argument("--sozler", help="hazirla: müştərinin terminləri (tanınma üçün)")
    tz.add_argument("--t", help="kadr: saniyələr, vergüllə")
    tz.add_argument("--srift", default=str(Path(__file__).resolve().parents[1] / "assets/fonts/Onest.ttf"))
    a = ap.parse_args(argv)
    if a.cmd == "ekspert":
        return _ekspert(a)
    if a.cmd == "tez":
        return _tez(a)
    if a.cmd == "automation" and a.sub == "dispatch-plan":
        from montaj.agency import dispatch

        print(json.dumps(dispatch.plan(clients=[a.client] if a.client else None), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "gflow":
        from montaj.agency import drive_flow as df
        from montaj.agency import taskmodel

        try:
            if a.sub == "auth":
                res = df.auth_status()
            elif a.sub == "check-write":
                res = df.check_write(a.folder)
            elif a.sub == "register-folder":
                df.register_delivery_folder(a.client, a.folder, a.confirmed_by)
                res = {"registered": True}
            elif a.sub == "enqueue":
                res = df.enqueue(a.client, taskmodel.make(task_id=a.task, client=a.client, source_file_id=a.source_id, task_type=a.type, priority=a.priority, origin="direct", by=a.agent))
            elif a.sub == "claim":
                res = df.claim(a.client, a.agent) or {"claimed": None}
            elif a.sub == "download":
                res = df.download_for_task(a.client, a.task)
            elif a.sub == "upload":
                res = df.upload_result(a.client, a.task, Path(a.file))
            elif a.sub in ("provision", "x-publish", "x-open", "x-claim", "x-result", "x-fetch"):
                from montaj.agency import drive_exchange as dx

                if a.sub == "provision":
                    res = dx.provision(a.client, a.confirmed_by)
                elif a.sub == "x-publish":
                    res = dx.publish_task(a.client, taskmodel.make(task_id=a.task, client=a.client, source_file_id=a.source_id, task_type=a.type, priority=a.priority, origin="direct", by=a.agent))
                elif a.sub == "x-open":
                    res = dx.open_tasks(a.client)
                elif a.sub == "x-claim":
                    res = {"won": dx.claim_remote(a.client, a.task, a.agent)}
                elif a.sub == "x-result":
                    res = dx.post_result(a.client, a.task, a.agent, file_id=a.file, md5=a.md5)
                else:
                    res = dx.fetch_result(a.client, a.task) or {"result": None}
            elif a.sub == "write-test":
                res = df.write_test(a.client)
            else:
                res = df.submit_result(a.client, a.task, a.agent, link=a.link, md5=a.md5, status=a.status, qc=json.loads(a.qc) if a.qc else None)
        except (df.FlowError, ValueError) as e:
            print(f"XƏTA: {e}", file=sys.stderr)
            return 2
        print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
        return 0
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
    elif a.cmd == "automation":
        from montaj.agency import automation, mgmt

        if a.sub == "ingest":
            data = json.loads(Path(a.files).read_text(encoding="utf-8"))
            reps = [(x.split("=", 1)[0], Path(x.split("=", 1)[1]).read_text(encoding="utf-8")) for x in a.report or []]
            asg = mgmt.assignments(Path(a.assignments).read_text(encoding="utf-8"), a.assignments_title) if a.assignments else []
            rows = tasks.scan(data["files"], data["folders"], list(dna.PROFILE_OF), reps, asg, a.direct_id)
            print(json.dumps(automation.ingest(rows, a.date), ensure_ascii=False, indent=1))
        elif a.sub == "compare":
            from montaj.agency import workspace

            print(json.dumps(workspace.compare(), ensure_ascii=False, indent=1))
        elif a.sub == "oauth":
            from montaj.agency import gdrive_auth

            env = __import__("os").environ
            print(json.dumps({k: bool(env.get(k)) for k in ("GDRIVE_CLIENT_ID", "GDRIVE_CLIENT_SECRET", "GDRIVE_REFRESH_TOKEN")}
                             | {"configured": gdrive_auth.TokenManager().configured()}, ensure_ascii=False))
        elif a.sub == "delivery":
            print(json.dumps(automation.delivery_plan(a.size), ensure_ascii=False, indent=1))
        elif a.sub == "report":
            rows = automation.report_rows(a.date)
            bad = reports.validate(rows)
            if bad:
                print("\n".join("! " + b for b in bad), file=sys.stderr)
                return 2
            v = reports.next_version(a.date, a.existing or [])
            Path(a.out).write_text(reports.build_html(a.date, rows, version=v), encoding="utf-8")
            print(a.out, "←", reports.title(a.date, version=v), f"({len(rows)} sətir)")
        elif a.sub == "sessions":
            from montaj.agency import workspace

            print(json.dumps(workspace.readiness(), ensure_ascii=False, indent=1))
        elif a.sub == "board":
            print(json.dumps(automation.board(), ensure_ascii=False, indent=1))
        elif a.sub == "next":
            print(json.dumps(automation.next_tasks(a.client), ensure_ascii=False, indent=1))
        elif a.sub == "route":
            for t in automation.next_tasks(a.client):
                print(json.dumps(automation.route(t), ensure_ascii=False, indent=1))
        elif a.sub == "revision":
            print(json.dumps(automation.revision(a.client, a.task, a.note), ensure_ascii=False, indent=1))
        else:
            qc = json.loads(a.qc) if a.qc else None
            print(json.dumps(automation.complete(a.client, a.task, a.status, link=a.link, qc=qc, duration_s=a.duration, date=a.date), ensure_ascii=False, indent=1))
    elif a.cmd == "feedback":
        from montaj.agency import feedback

        if a.sub == "add":
            print(json.dumps(feedback.record(category=a.category, client=a.client, type=a.type, cause=a.cause, fix=a.fix, rule=a.rule, source_file_id=a.file_id), ensure_ascii=False, indent=1))
        elif a.sub == "promote":
            print(json.dumps(feedback.promote(a.client, a.id, a.to), ensure_ascii=False, indent=1))
        else:
            print(json.dumps(feedback.rules_for(a.client, a.file_id), ensure_ascii=False, indent=1))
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
