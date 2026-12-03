"""ChatGPT ↔ Claude ikitərəfli tapşırıq mübadiləsi (Drive `_exchange`). ZƏRƏRSİZ texniki yoxlama (TECH_CHECK) avtomatik icra olunur; qalan hər şey TƏHVİL GÖZLƏYİR.

Fayl adları (mövcud mexanizmlə eyni): task_<ID>.json (ChatGPT yazır), claim_<ID>__<agent>__<hex>.json (Claude), result_<ID>.json (Claude).
Poll: `python -m montaj.studio.exchange poll` — yeni task_* tapır, doğrulayır, iddia edir, icra edir, result_* yazır. İdempotent.
Qoruyucular: montaj/render/Drive yükləmə/paylaşım/silmə YOXDUR; mənbə fayl yalnız METAMƏLUMAT kimi oxunur (məzmun yüklənmir);
istənilən digər task_type → status NEEDS_OPERATOR (icra edilmir). Qapı açılmır, registry yazılmır.
"""

from __future__ import annotations

import json
import re
import secrets
import sys
import time
from pathlib import Path
from typing import Any

from montaj.agency import drive_exchange as dx

CFG = json.loads((Path(__file__).with_name("exchange_config.json")).read_text(encoding="utf-8"))
TASK_ID = re.compile(r"^[A-Z]{2,8}-\d{4}$")
PRIORITIES = ("P1", "P2", "P3")
REQUIRED = ("task_id", "client", "task_type", "priority", "status")
SECRET = re.compile(r"ya29\.|1//0|Bearer\s+[A-Za-z0-9._-]{20,}|refresh_token|client_secret|AIza[0-9A-Za-z_-]{20}")
RESULT_STATUSES = ("DONE", "FAILED", "REJECTED", "NEEDS_OPERATOR", "DUPLICATE")


def validate_task(t: dict[str, Any]) -> list[str]:
    e = [f"çatışmayan sahə: {k}" for k in REQUIRED if k not in t]
    if e:
        return e
    if not TASK_ID.match(str(t["task_id"])):
        e.append("task_id formatı: HƏRFLƏR-0000 (məs. TECH-0001)")
    if t["priority"] not in PRIORITIES:
        e.append(f"priority {PRIORITIES} olmalıdır")
    if t["status"] != "QUEUED":
        e.append("yeni tapşırığın status-u QUEUED olmalıdır")
    if SECRET.search(json.dumps(t, ensure_ascii=False)):
        e.append("tapşırıqda token/sirr aşkarlandı")
    return e


def _files(folder: str) -> list[dict[str, Any]]:
    return dx._q(folder)["files"]


def pending(folder: str | None = None) -> list[dict[str, Any]]:
    """Nəticəsi olmayan tapşırıq faylları (yalnız oxuma)."""
    folder = folder or CFG["shared_exchange_folder_id"]
    fs = _files(folder)
    done = {f["name"][len("result_"):-5] for f in fs if f["name"].startswith("result_") and f["name"].endswith(".json")}
    return sorted((f for f in fs if f["name"].startswith("task_") and f["name"].endswith(".json") and f["name"][5:-5] not in done), key=lambda f: f["createdTime"])


def _check(name: str, ok: bool, detail: str = "") -> dict[str, Any]:
    return {"check": name, "ok": bool(ok), "detail": detail}


def tech_check(folder: str, task: dict[str, Any]) -> dict[str, Any]:
    """Zərərsiz yoxlamalar: qovluq oxunur, mənbə fayl metadata ilə mövcuddur, gate bağlıdır. Heç nə yüklənmir/dəyişdirilmir."""
    from montaj.agency import queue
    checks = [_check("exchange_folder_readable", bool(dx._file_meta(folder)))]
    sid = task.get("source_file_id")
    if sid:
        m = dx.source_meta(sid)
        checks.append(_check("source_file_exists_metadata_only", bool(m) and not m.get("trashed"), f"mime={m.get('mimeType')} size={m.get('size')} md5={m.get('md5Checksum')}" if m else "tapılmadı/icazə yoxdur"))
    else:
        checks.append(_check("source_file_id_optional", True, "source_file_id verilməyib"))
    checks.append(_check("production_gate_closed", queue.can_enable() is False, "qapı bağlıdır; montaj icra edilmir"))
    checks.append(_check("no_montage_started", True, "bu tapşırıq növü montaj etmir"))
    return {"checks": checks, "all_ok": all(c["ok"] for c in checks)}


def handle(folder: str, f: dict[str, Any]) -> dict[str, Any]:
    task = dx._read(f["id"])
    tid = str(task.get("task_id", f["name"][5:-5]))
    base = {"schema": "1.0", "task_id": tid, "agent": CFG["agent"], "task_type": task.get("task_type"), "client": task.get("client"), "handled_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    errs = validate_task(task)
    if errs or tid != f["name"][5:-5]:
        res = {**base, "status": "REJECTED", "errors": errs or ["task_id fayl adı ilə uyğun deyil"], "next_stage": "ChatGPT: tapşırığı düzəldib yeni ID ilə yenidən yazsın"}
    elif task["task_type"] not in CFG["auto_executed_task_types"]:
        res = {**base, "status": "NEEDS_OPERATOR", "next_stage": "istifadəçi/Management qərarı; avtomatik icra edilmir (qapı bağlıdır)",
               "reason": f"{task['task_type']} avtomatik icra siyahısında deyil"}
    else:
        mine = dx._create_json(folder, f"claim_{tid}__{CFG['agent']}__{secrets.token_hex(3)}.json", {"task_id": tid, "agent": CFG["agent"], "t": time.time()})
        claims = sorted((x for x in _files(folder) if x["name"].startswith(f"claim_{tid}__")), key=lambda x: (x["createdTime"], x["id"]))
        if not claims or claims[0]["id"] != mine["id"]:
            return {"task_id": tid, "status": "DUPLICATE", "note": "başqa icraçı iddia qalibidir"}
        r = tech_check(folder, task)
        res = {**base, "status": "DONE" if r["all_ok"] else "FAILED", **r, "next_stage": "ChatGPT: nəticəni oxuyub növbəti tapşırığı yaza bilər"}
    if any(x["name"] == f"result_{tid}.json" for x in _files(folder)):     # yarış: başqası artıq yazıb
        return {"task_id": tid, "status": "DUPLICATE"}
    dx._create_json(folder, f"result_{tid}.json", res)
    return {"task_id": tid, "status": res["status"]}


def poll(folder: str | None = None) -> list[dict[str, Any]]:
    folder = folder or CFG["shared_exchange_folder_id"]
    return [handle(folder, f) for f in pending(folder)]


def main(argv: list[str] | None = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if a[:1] == ["poll"]:
        print(json.dumps(poll(), ensure_ascii=False, indent=1))
        return 0
    if a[:1] == ["pending"]:
        print(json.dumps([f["name"] for f in pending()], ensure_ascii=False))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
