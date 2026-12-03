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
    gf.add_argument("sub", choices=["auth", "check-write", "register-folder", "enqueue", "claim", "download", "upload", "submit", "provision", "write-test", "x-publish", "x-open", "x-claim", "x-result", "x-fetch", "shoot-register"])
    gf.add_argument("--client")
    gf.add_argument("--date", help="çəkiliş tarixi YYYY-MM-DD (shoot-register)")
    gf.add_argument("--files", nargs="+", help="Drive fayl ID-ləri (shoot-register)")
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
    lc = sub.add_parser("lifecycle", help="çəkiliş aşkarlanması, montaj qovluğu, baxış/düzəliş/təsdiq (Drive)")
    lc.add_argument("sub", choices=["scan", "provision-montage", "submit", "list", "revise", "approve", "behind", "reopen", "plan-tasks"])
    lc.add_argument("--client")
    lc.add_argument("--date", help="ISO tarix YYYY-MM-DD")
    lc.add_argument("--task")
    lc.add_argument("--file")
    lc.add_argument("--qc", help="JSON: {passed:bool}")
    lc.add_argument("--video", nargs="+", help="video_id-lər və ya: all")
    lc.add_argument("--note", default="")
    lc.add_argument("--by", default="")
    lc.add_argument("--category", default="VIDEO RULE")
    lc.add_argument("--confirmation", default="", help="istifadəçinin təsdiq sözləri (approve üçün məcburi)")
    lc.add_argument("--dry", action="store_true", help="scan: qeydiyyat etmə")
    sv = sub.add_parser("services", help="AGENCY 2027 paket/qiymət/əlavə xidmət idarəetməsi və Drive dərci")
    sv.add_argument("sub", choices=["show", "terms", "add-client", "change-package", "set-price", "addon-on", "addon-off", "pause", "resume", "commitment-add", "commitment-end",
                                    "verify", "export", "publish", "check-drive", "allowed"])
    sv.add_argument("--client")
    sv.add_argument("--month")
    sv.add_argument("--package")
    sv.add_argument("--segment", default="CONTENT_PRODUCTION")
    sv.add_argument("--client-id")
    sv.add_argument("--price", help="AZN tam ədəd; 'none' = fərdi qiyməti götür")
    sv.add_argument("--addon")
    sv.add_argument("--service")
    sv.add_argument("--text")
    sv.add_argument("--by", default="")
    sv.add_argument("--confirmation", default="")
    sv.add_argument("--note", default="")
    sv.add_argument("--out")
    sv.add_argument("--dry", action="store_true")
    rdp = sub.add_parser("readiness", help="müştəri üzrə avtomatik icraya hazırlıq (blokerlər); intake: giriş qovluğu")
    rdp.add_argument("sub", choices=["all", "client", "intake"])
    rdp.add_argument("--client")
    a = ap.parse_args(argv)
    if a.cmd == "readiness":
        import json as _j

        from montaj.agency import intake as _in
        from montaj.agency import readiness as _rd
        out = _in.load() if a.sub == "intake" else (_rd.check(a.client) if a.sub == "client" else _rd.all_clients())
        print(_j.dumps(out, ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "services":
        from montaj.agency import registry_drive as rd
        from montaj.agency import services as sv_

        try:
            kw = {"by": a.by, "confirmation": a.confirmation, "effective_month": a.month, "note": a.note}
            if a.sub == "show":
                d = sv_.load()
                res = {n: {k: v for k, v in sv_.terms_for(n, a.month or sv_.current_month(), d).items() if k in ("segment", "package", "status", "price_azn", "addons")} for n in d["clients"]}
            elif a.sub == "terms":
                res = sv_.terms_for(a.client, a.month or sv_.current_month())
            elif a.sub == "allowed":
                res = dict(zip(("allowed", "why"), sv_.is_service_allowed(a.client, a.service, a.month), strict=True))
            elif a.sub == "add-client":
                res = sv_.add_client(a.client, segment=a.segment, package=a.package, by=a.by, client_id=a.client_id, effective_month=a.month, note=a.note)
            elif a.sub == "change-package":
                res = sv_.change_package(a.client, a.package, **kw)
            elif a.sub == "set-price":
                res = sv_.set_price(a.client, None if a.price == "none" else int(a.price), **kw)
            elif a.sub in ("addon-on", "addon-off"):
                res = sv_.set_addon(a.client, a.addon, a.sub == "addon-on", **kw)
            elif a.sub == "pause":
                res = sv_.pause(a.client, **kw)
            elif a.sub == "resume":
                res = sv_.resume(a.client, **kw)
            elif a.sub == "commitment-add":
                res = sv_.add_commitment(a.client, a.text, by=a.by, note=a.note)
            elif a.sub == "commitment-end":
                res = sv_.end_commitment(a.client, a.text, by=a.by, confirmation=a.confirmation)
            elif a.sub == "verify":
                res = {"problems": sv_.verify_integrity()}
            elif a.sub == "export":
                out = Path(a.out or ".")
                out.mkdir(parents=True, exist_ok=True)
                for name, rows in rd.build(sv_.load(), a.month or sv_.current_month()).items():
                    (out / f"{name}.csv").write_text(rd.to_csv(rows), encoding="utf-8")
                res = {"exported_to": str(out)}
            elif a.sub == "check-drive":
                res = rd.check_readonly(rd.RealSheets())
            else:
                res = rd.publish(rd.RealSheets(), sv_.load(), a.month or sv_.current_month(), dry=a.dry)
        except (sv_.ServiceError, ValueError, KeyError) as e:
            print(f"XƏTA: {e}", file=sys.stderr)
            return 2
        print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
        return 0
    if a.cmd == "lifecycle":
        from montaj.agency import drive_flow as df
        from montaj.agency import lifecycle

        ops = lifecycle.RealOps()
        try:
            if a.sub == "scan":
                res = lifecycle.scan(ops, register=not a.dry)
            elif a.sub == "provision-montage":
                res = lifecycle.provision_montage(ops, a.client, a.date)
            elif a.sub == "submit":
                res = lifecycle.submit_version(ops, a.client, a.task, Path(a.file), json.loads(a.qc or "{}"))
            elif a.sub == "list":
                res = lifecycle.review_list(a.client)
            elif a.sub == "revise":
                res = lifecycle.request_revision(ops, a.client, a.video[0], a.note, a.by, a.category)
            elif a.sub == "approve":
                res = lifecycle.approve(ops, a.client, "all" if a.video == ["all"] else a.video, approved_by=a.by, confirmation=a.confirmation)
            elif a.sub == "reopen":
                res = lifecycle.reopen(ops, a.client, a.video[0], a.note, a.by, a.category)
            elif a.sub == "plan-tasks":
                from montaj.agency import package_tasks

                res = package_tasks.plan(lifecycle.scan(ops, register=False))
            else:
                res = lifecycle.behind_the_scenes(ops, a.client, a.date, Path(a.file), note=a.note)
        except (df.FlowError, ValueError) as e:
            print(f"XƏTA: {e}", file=sys.stderr)
            return 2
        print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
        return 0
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
                    from montaj.agency import dispatch

                    res = dispatch.publish_checked(a.client, taskmodel.make(task_id=a.task, client=a.client, source_file_id=a.source_id, task_type=a.type, priority=a.priority, origin="direct", by=a.agent))
                elif a.sub == "x-open":
                    res = dx.open_tasks(a.client)
                elif a.sub == "x-claim":
                    res = {"won": dx.claim_remote(a.client, a.task, a.agent)}
                elif a.sub == "x-result":
                    res = dx.post_result(a.client, a.task, a.agent, file_id=a.file, md5=a.md5)
                else:
                    res = dx.fetch_result(a.client, a.task) or {"result": None}
            elif a.sub == "shoot-register":
                from montaj.agency import identity

                res = identity.register(a.client, a.date, a.folder, [{"id": i} for i in (a.files or [])], a.confirmed_by)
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
