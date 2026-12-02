"""python -m montaj.master <alt-əmr> — Master Editing System əmrləri (mövcud `montaj.session`-a toxunmur)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from montaj import store
from montaj.errors import UserError
from montaj.master import errorlib, handoff, metadata, repurpose


def _words(pid: str, m: dict) -> list:
    from montaj import analysis

    an = analysis.analysis_path(store.project_dir(pid), m["id"])
    return json.loads(an.read_text(encoding="utf-8")).get("words") or [] if an.is_file() else []


def cmd_errors(a: argparse.Namespace) -> None:
    if a.sub == "add":
        e = errorlib.add(type=a.type, cause=a.cause, fix=a.fix, rule=a.rule, scope=a.scope, client=a.client, source=a.source)
        print(f"{e['id']} [{e['status']}] {e['scope']}: {e['rule']}")
    elif a.sub in ("approve", "retire"):
        e = (errorlib.approve if a.sub == "approve" else errorlib.retire)(a.id, a.client)
        print(f"{e['id']} → {e['status']}")
    elif a.sub == "rules":
        for e in errorlib.active_rules(a.client):
            print(f"{e['id']} ({e['type']}) {e['rule']}")
    else:
        for e in errorlib.list_all(a.client, a.status):
            print(f"{e['id']} [{e['status']}] {e['type']}: {e['rule']}")


def cmd_repurpose(a: argparse.Namespace) -> None:
    p = store.load(a.pid)
    used: dict[str, list] = {}
    for c in p.get("clips", []):
        if c.get("track", "").startswith("v"):
            used.setdefault(c["media"], []).append((c["srcIn"], c["srcOut"]))
    allc: list = []
    for m in p["media"]:
        if not m.get("hasVideo") or m.get("isImage"):
            continue
        src = store.project_dir(a.pid) / m["file"]
        cands = repurpose.scan_media(m, src, _words(a.pid, m), used.get(m["id"], []), use_audio=not a.no_audio)
        allc += cands
        if a.sheet and cands:
            print("kontakt şəkli:", repurpose.sheet(src, cands, Path(a.sheet) / f"{a.pid}_{m['id']}.jpg"))
    out = Path(a.out or store.project_dir(a.pid) / "repurpose.json")
    out.write_text(json.dumps({"project": a.pid, "categories": repurpose.CATEGORIES, "candidates": allc},
                              ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    priv = sum(c["private_flag"] for c in allc)
    print(f"{len(allc)} namizəd → {out}  (məxfi işarəli: {priv} — ictimai kontentə qoyulmur)")
    for c in allc:
        print(f"  {c['id']} {c['s']:.1f}–{c['e']:.1f}s {c['category'] or '?'} [{c['confidence']}]{' MƏXFİ?' if c['private_flag'] else ''}")


def cmd_meta(a: argparse.Namespace) -> None:
    d = Path(a.dir)
    if a.sub == "validate":
        bad = metadata.validate(json.loads(Path(a.file).read_text(encoding="utf-8")))
        print("hazırdır" if not bad else "\n".join("! " + b for b in bad))
        sys.exit(1 if bad else 0)
    jp, cp, notready = metadata.export_planner(d)
    print(f"{jp}\n{cp}")
    for n in notready:
        print("! hazır deyil —", n)


def cmd_handoff(a: argparse.Namespace) -> None:
    if a.sub == "init":
        print(handoff.init(a.client, a.batch))
    elif a.sub == "source":
        handoff.add_source(a.client, a.batch, a.ref, a.name, a.drive_id or "")
        print("mənbə qeydə alındı")
    elif a.sub == "place":
        qc = json.loads(a.qc) if a.qc else None
        print(handoff.place(a.client, a.batch, a.folder, Path(a.file), a.title or "", qc, a.approved, a.drive_link or ""))
    elif a.sub == "errorlib":
        print(handoff.export_errorlib(a.client, a.batch))
    elif a.sub == "drive-plan":
        print(handoff.drive_plan(a.client, a.batch))
    elif a.sub == "report":
        print(handoff.report(a.client, a.batch))


def cmd_ledger(a: argparse.Namespace) -> None:
    if a.sub == "check":
        print(json.dumps(handoff.ledger_check(a.key, a.client), ensure_ascii=False))
    else:
        handoff.ledger_mark(a.key, a.client, a.project or "", a.note or "")
        print("qeyd edildi")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m montaj.master")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("errors")
    e.add_argument("sub", choices=["add", "list", "rules", "approve", "retire"])
    e.add_argument("--type", default="other")
    for k in ("cause", "fix", "rule"):
        e.add_argument(f"--{k}", default="")
    e.add_argument("--scope", choices=list(errorlib.SCOPES), default="client")
    e.add_argument("--client")
    e.add_argument("--source", default="user", choices=["user", "qc", "seed"])
    e.add_argument("--status")
    e.add_argument("--id")
    r = sub.add_parser("repurpose")
    r.add_argument("pid")
    r.add_argument("--out")
    r.add_argument("--sheet", help="kontakt şəkli qovluğu")
    r.add_argument("--no-audio", action="store_true")
    m = sub.add_parser("meta")
    m.add_argument("sub", choices=["validate", "export"])
    m.add_argument("--file")
    m.add_argument("--dir")
    h = sub.add_parser("handoff")
    h.add_argument("sub", choices=["init", "source", "place", "errorlib", "drive-plan", "report"])
    h.add_argument("--client", required=True)
    h.add_argument("--batch", required=True)
    h.add_argument("--ref")
    h.add_argument("--name")
    h.add_argument("--drive-id")
    h.add_argument("--folder")
    h.add_argument("--file")
    h.add_argument("--title")
    h.add_argument("--qc", help='JSON: {"found":[],"fixed":[],"unverified":[]}')
    h.add_argument("--approved", action=argparse.BooleanOptionalAction, default=None)
    h.add_argument("--drive-link")
    lg = sub.add_parser("ledger")
    lg.add_argument("sub", choices=["check", "mark"])
    lg.add_argument("key")
    lg.add_argument("--client", required=True)
    lg.add_argument("--project")
    lg.add_argument("--note")
    a = ap.parse_args(argv)
    try:
        {"errors": cmd_errors, "repurpose": cmd_repurpose, "meta": cmd_meta, "handoff": cmd_handoff, "ledger": cmd_ledger}[a.cmd](a)
    except UserError as ex:
        print(f"XƏTA: {ex}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
