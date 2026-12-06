"""5 şöbə arasında Google Drive üzərindən vahid format (v1.0).

Şöbələr: Intelligence, Management, Strategy, Creative Production, Quality & Growth.
Qeyd növləri: TASK | RESULT | APPROVAL | REPORT. Hər qeyd JSON-dur: record_id, record_type, task_id, client_id, source, status, priority,
department_from/to, result, approval, next_stage, created.

DÜRÜSTLÜK: bu modul formatı, doğrulamanı və fayl mübadiləsini (lokal outbox + istənilən halda Drive `_exchange`) hazırlayır.
ChatGPT tərəfinin bu qovluqları OXUDUĞU/YAZDIĞI faktiki yoxlanmayıb → `chatgpt_side_verified=False`. İşləyir kimi təqdim edilmir.
Heç bir registry yazılmır; heç nə paylaşılmır.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

SCHEMA = "1.0"
DEPARTMENTS = ("Intelligence", "Management", "Strategy", "Creative Production", "Quality & Growth")
TYPES = ("TASK", "RESULT", "APPROVAL", "REPORT")
STATUSES = ("NEW", "ASSIGNED", "IN_PROGRESS", "BLOCKED", "REVIEW", "AWAITING_APPROVAL", "APPROVED", "REJECTED", "COMPLETED", "FAILED")
PRIORITIES = ("LOW", "NORMAL", "HIGH", "URGENT")
APPROVALS = ("NOT_REQUIRED", "PENDING", "APPROVED", "REJECTED")
STATE = {"chatgpt_side_verified": False, "note": "ChatGPT şöbələrinin Drive-a faktiki giriş/yazma qabiliyyəti təsdiqlənməyib; interfeys və format hazırdır."}
REQUIRED = ("record_id", "record_type", "task_id", "client_id", "source", "status", "priority", "department_from", "department_to", "result", "approval", "next_stage", "created")
SECRET = re.compile(r"(ya29\.|1//0|Bearer\s+[A-Za-z0-9._-]{20,}|refresh_token|client_secret|AIza[0-9A-Za-z_-]{20})")


def make(record_type: str, task_id: str, client_id: str | None, source: str, department_from: str, department_to: str, *, status: str = "NEW",
         priority: str = "NORMAL", result: Any = None, approval: str = "NOT_REQUIRED", next_stage: str = "", seq: int = 1) -> dict[str, Any]:
    rec = {"schema": SCHEMA, "record_id": f"{task_id}-{record_type[:3]}-{seq:02d}", "record_type": record_type, "task_id": task_id, "client_id": client_id, "source": source,
           "status": status, "priority": priority, "department_from": department_from, "department_to": department_to, "result": result, "approval": approval,
           "next_stage": next_stage, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    errs = validate(rec)
    if errs:
        raise ValueError("; ".join(errs))
    return rec


def validate(rec: dict[str, Any]) -> list[str]:
    e = [f"çatışmayan sahə: {k}" for k in REQUIRED if k not in rec]
    if e:
        return e
    for k, allowed in (("record_type", TYPES), ("status", STATUSES), ("priority", PRIORITIES), ("approval", APPROVALS)):
        if rec[k] not in allowed:
            e.append(f"{k}={rec[k]!r} yolverilməzdir")
    for k in ("department_from", "department_to"):
        if rec[k] not in DEPARTMENTS:
            e.append(f"{k}={rec[k]!r} tanınmayan şöbədir")
    if rec["record_type"] == "TASK" and not rec["client_id"] and rec["source"] != "system":
        e.append("TASK üçün client_id məcburidir")
    if SECRET.search(json.dumps(rec, ensure_ascii=False)):
        e.append("qeyddə token/sirr aşkarlandı")
    return e


def filename(rec: dict[str, Any]) -> str:
    return f"{rec['record_id']}__{rec['department_from'].split()[0]}-to-{rec['department_to'].split()[0]}.json".replace("&", "and")


def write_outbox(rec: dict[str, Any], outbox: Path) -> Path:
    errs = validate(rec)
    if errs:
        raise ValueError("; ".join(errs))
    outbox.mkdir(parents=True, exist_ok=True)
    p = outbox / filename(rec)
    if p.exists():                                              # təkrar yazma = eyni qeyd (idempotent); fərqlidirsə xəta
        if json.loads(p.read_text(encoding="utf-8")) != rec:
            raise FileExistsError(f"qeyd mövcuddur və fərqlidir: {p.name}")
        return p
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)
    return p


def read_all(outbox: Path) -> list[dict[str, Any]]:
    out = []
    for f in sorted(Path(outbox).glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        r["_valid"] = not validate(r)
        out.append(r)
    return out


def chain(task_id: str, client_id: str, source: str, outbox: Path, *, result: Any = None) -> list[Path]:
    """Tipik axın: Management TASK → Creative Production RESULT → Quality & Growth APPROVAL(PENDING) → Management REPORT."""
    recs = [make("TASK", task_id, client_id, source, "Management", "Creative Production", status="ASSIGNED", priority="NORMAL", next_stage="istehsal", seq=1),
            make("RESULT", task_id, client_id, source, "Creative Production", "Quality & Growth", status="REVIEW", result=result, approval="PENDING", next_stage="QC", seq=2),
            make("APPROVAL", task_id, client_id, source, "Quality & Growth", "Management", status="AWAITING_APPROVAL", approval="PENDING", next_stage="istifadəçi təsdiqi", seq=3),
            make("REPORT", task_id, client_id, source, "Management", "Strategy", status="REVIEW", result={"summary": "nəticə təsdiq gözləyir"}, next_stage="həftəlik hesabat", seq=4)]
    return [write_outbox(r, outbox) for r in recs]


def drive_roundtrip(records: list[dict[str, Any]], parent_id: str, folder_name: str = "dept_exchange_selftest") -> dict[str, Any]:
    """TƏHLÜKƏSİZ real Drive testi: yalnız verilmiş TEXNİKİ qovluqda alt qovluq yaradır, yazır, geri oxuyur, müqayisə edir. Silmir."""
    from montaj.agency import drive_exchange as dx

    sub = dx.ensure_folder(parent_id, folder_name)["id"]
    ids = []
    for r in records:
        fid = dx._create_json(sub, filename(r), r)["id"]
        back: dict[str, Any] = {}
        for _ in range(6):                                      # Drive oxuma gecikməsi (eventual consistency)
            try:
                back = dx._read(fid)
                break
            except Exception:  # noqa: BLE001
                time.sleep(2)
        back.pop("_valid", None)
        ids.append({"name": filename(r), "id": fid, "match": back == {k: v for k, v in r.items() if k != "_valid"}})
    return {"folder_id": sub, "files": ids, "all_match": all(i["match"] for i in ids), "chatgpt_side_verified": False}
