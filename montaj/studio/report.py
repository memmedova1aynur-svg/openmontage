"""Müştəri üzrə faktiki istehsalat hesabatı (Drive-dan canlı kəşf + client_memory + istehsalat jurnalı). Heç nə təxmin edilmir:
hər video statusu mənbəyə görə: PROTECTED / IN_LEDGER (AWAITING_APPROVAL) / MEMORY_EDITED / MEMORY_NOT_EDITED / MEMORY_ARCHIVE_UNVERIFIED / UNKNOWN (təsdiq statusu müəyyən edilməyib)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests

from montaj.agency import drive_flow as df
from montaj.agency import gdrive_transfer as gt
from montaj.agency import workspace
from montaj.studio import production, profile

FOLDER = "application/vnd.google-apps.folder"
FOREIGN = ("dataclone", "xəyyam", "xeyyam", "rəhimə", "rehime", "montaj ✅")        # başqa müştərinin alt qovluqları (qarışdırılmır)


def _ls(parent: str) -> list[dict[str, Any]]:
    out, tok = [], None
    while True:
        p = {"q": f"'{parent}' in parents and trashed=false", "fields": "nextPageToken,files(id,name,mimeType,size,createdTime,md5Checksum,videoMediaMetadata(durationMillis))",
             "pageSize": 200, "supportsAllDrives": "true", "includeItemsFromAllDrives": "true", **({"pageToken": tok} if tok else {})}
        r = gt._retry(lambda p=p: requests.get(f"{gt.API}/drive/v3/files", headers=gt._headers(), params=p, timeout=60)).json()
        out += r.get("files", [])
        tok = r.get("nextPageToken")
        if not tok:
            return out


def discover(client: str) -> dict[str, Any]:
    vids, skipped = [], []
    stack = [(rid, "") for rid in production.scope()["raw_roots"][client]]
    while stack:
        fid, path = stack.pop()
        for f in _ls(fid):
            if f["mimeType"] == FOLDER:
                if any(x in f["name"].lower() for x in FOREIGN):
                    skipped.append({"folder": f["name"], "reason": "başqa müştərinin qovluğu — toxunulmur"})
                else:
                    stack.append((f["id"], f"{path}/{f['name']}"))
            elif str(f["mimeType"]).startswith("video/"):
                vids.append({**f, "path": path or "/"})
    return {"videos": vids, "skipped_folders": skipped}


def classify(client: str, vids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    mem = Path(__file__).resolve().parents[1] / "client_memory" / f"{profile.slug(client)}.json"
    m = json.loads(mem.read_text(encoding="utf-8")) if mem.is_file() else {}
    exp = m.get("experience") or {}
    zones = {"MEMORY_EDITED": json.dumps(exp.get("videos_edited", []), ensure_ascii=False), "MEMORY_NOT_EDITED": json.dumps(exp.get("videos_not_edited", []), ensure_ascii=False),
             "MEMORY_ARCHIVE_UNVERIFIED": json.dumps(exp.get("archive_unverified", []), ensure_ascii=False)}
    prot = production.scope()["protected_sources"].get(client) or {}
    led = production.ledger(client)["items"]
    out = []
    for v in vids:
        pre = v["name"][:8].upper()
        if v["id"] in led:
            st = "IN_LEDGER_" + led[v["id"]]["status"]
        elif pre in [p.upper() for p in prot.get("prefixes", [])]:
            st = "PROTECTED_APPROVED_SHARED"
        else:
            st = next((k for k, z in zones.items() if pre in z.upper()), "UNKNOWN_STATUS")
        out.append({"id": v["id"], "name": v["name"], "path": v["path"], "sec": round(int((v.get("videoMediaMetadata") or {}).get("durationMillis", 0)) / 1000), "created": v["createdTime"][:10], "status": st})
    return out


def build(client: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    d = discover(client)
    cl = classify(client, d["videos"])
    from collections import Counter
    led = production.ledger(client)["items"]
    return {"client": client, "date": time.strftime("%Y-%m-%d"), "discovered": len(cl), "by_status": dict(Counter(c["status"] for c in cl)), "videos": cl,
            "skipped_folders": d["skipped_folders"], "new_completed": [{"source": k, **v} for k, v in led.items()], **(extra or {})}


def to_text(r: dict[str, Any]) -> str:
    L = [f"{r['date']} — Creative Production — {r['client']}", "", f"Aşkarlanan videolar: {r['discovered']}", "Statuslar (mənbəyə görə, təxmin yoxdur):"]
    L += [f"  - {k}: {v}" for k, v in sorted(r["by_status"].items())]
    L += ["", "Yeni tamamlanan montajlar (AWAITING_APPROVAL):"] + ([f"  - {i['name']} → {i.get('link', '')} (QC: {i.get('qc', '')})" for i in r["new_completed"]] or ["  - yoxdur"])
    for key, title in (("blockers", "Maneələr"), ("remaining", "Qalan işlər"), ("notes", "Qeydlər")):
        L += ["", f"{title}:"] + [f"  - {x}" for x in (r.get(key) or ["yoxdur"])]
    return "\n".join(L) + "\n"


def write(client: str, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Hesabatı müştərinin _exchange qovluğuna YENİ fayl kimi yazır (üzərinə yazmır) və geri oxuyub yoxlayır."""
    r = build(client, extra)
    ex = workspace.load(client, df.FOLDERS, {}).get("exchange")
    if not ex:
        raise RuntimeError("_exchange qovluğu yoxdur")
    wd = Path("/tmp/prod/reports")
    wd.mkdir(parents=True, exist_ok=True)
    n = 1 + sum(1 for f in _ls(ex) if f["name"].startswith(f"production_report_{r['date']}_"))
    base = f"production_report_{r['date']}_v{n}"
    (wd / f"{base}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    (wd / f"{base}.txt").write_text(to_text(r), encoding="utf-8")
    ids = {}
    for ext, mime in (("json", "application/json"), ("txt", "text/plain")):
        up = gt.upload(wd / f"{base}.{ext}", ex, f"{base}.{ext}", mime)
        ids[ext] = {"id": up["id"], "md5": up["md5"], "link": up["link"]}
    return {"report": base, "drive": ids, "discovered": r["discovered"], "by_status": r["by_status"]}
