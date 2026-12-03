"""Vahid tapşırıq modeli (AGENCY 2027 Management ↔ Open Montage).

Hər tapşırıq: task_id, client_id, client, source_file_id, task_type, priority, profile, status, result_link, qc, duration_s, history[].
Management tapşırığı yaradanda müştəri/profil/iş mühiti (workspace + mövcud söhbət) avtomatik müəyyən olunur; müəyyən olunmayanda tapşırıq BLOCKED olur (səbəbi ilə).
"""

from __future__ import annotations

import re
import time
from typing import Any

from montaj.agency import workspace
from montaj.agency.names import canonical
from montaj.agency.reports import STATUSES
from montaj.errors import UserError

TYPES = ("MONTAJ", "KORREKSIYA", "BTS_FUNNY", "CAPTION", "POST", "KARUSEL", "IDEYA")
PRIORITIES = ("P1", "P2", "P3")  # P1 təcili, P2 normal, P3 aşağı
_ID = re.compile(r"^[A-Za-z0-9_-]{25,}$")
FIELDS = ("task_id", "client_id", "client", "source_file_id", "task_type", "priority", "profile", "status", "result_link", "qc", "duration_s", "history")


def priority_of(text: str | None) -> str:
    t = (text or "").lower()
    if any(k in t for k in ("p1", "təcili", "tecili", "urgent", "yüksək", "yuksek", "high")):
        return "P1"
    if any(k in t for k in ("p3", "aşağı", "asagi", "low")):
        return "P3"
    return "P2"


def event(task: dict[str, Any], what: str, by: str, **extra: Any) -> None:
    task["history"].append({"t": time.strftime("%Y-%m-%d %H:%M"), "by": by, "what": what, **extra})


def make(*, task_id: str, client: str, source_file_id: str, task_type: str = "MONTAJ", priority: str = "P2",
         origin: str = "management", by: str = "Management") -> dict[str, Any]:
    if task_type not in TYPES:
        raise UserError(f"Tapşırıq növü etibarsızdır: {task_type}", ", ".join(TYPES))
    if priority not in PRIORITIES:
        raise UserError(f"Prioritet etibarsızdır: {priority}", ", ".join(PRIORITIES))
    if not _ID.match(source_file_id):
        raise UserError("Mənbə fayl ID-si etibarsızdır (konkret Drive fayl ID lazımdır).")
    c = canonical(client) or client
    w = workspace.info(c)
    why = None
    scope = workspace.scope_of(c)
    if scope == "unconfirmed" or (scope is None and w is not None):
        why = "xidmət həcmi/istiqaməti təsdiqlənməyib (Instagram reyestri)" if scope == "unconfirmed" else "Instagram reyestrində yoxdur"
    elif scope == "shoot_montage_only" and task_type not in workspace.instagram()["allowed_types_by_scope"]["shoot_montage_only"]:
        why = "bu müştəri üçün yalnız çəkiliş/montaj xidməti təsdiqlənib"
    if why:
        pass
    elif not w:
        why = "müştəri registry-də yoxdur"
    elif not w["profile"]:
        why = "montaj profili yoxdur (DNA/brif lazımdır)"
    t = {"task_id": task_id, "client_id": w["client_id"] if w else None, "client": c, "source_file_id": source_file_id,
         "task_type": task_type, "priority": priority, "profile": w["profile"] if w else None,
         "status": "BLOCKED" if why else "PENDING", "result_link": "", "qc": None, "duration_s": None, "history": [],
         "origin": origin, "workspace": w["slug"] if w else None, "session_id": w["session_id"] if w else None, "blocked_reason": why}
    event(t, "yaradıldı" + (f" — BLOCKED: {why}" if why else ""), by)
    return t


def set_status(task: dict[str, Any], status: str, by: str, **fields: Any) -> dict[str, Any]:
    if status not in STATUSES:
        raise UserError(f"Status etibarsızdır: {status}", ", ".join(STATUSES))
    if status == "COMPLETED":
        link = fields.get("result_link") or task.get("result_link", "")
        qc = fields.get("qc") if "qc" in fields else task.get("qc")
        if not str(link).startswith("http"):
            raise UserError("COMPLETED üçün nəticə linki lazımdır (Drive yükləməsi qaytarmayıbsa tamamlanmış sayılmır).")
        if not qc or qc.get("passed") is not True or qc.get("unverified"):
            raise UserError("COMPLETED üçün QC keçməli və yoxlanılmamış məqam qalmamalıdır.", "Əks halda WAITING APPROVAL yazın.")
    for k, v in fields.items():
        if k in ("result_link", "qc", "duration_s", "blocked_reason"):
            task[k] = v
    old = task["status"]
    task["status"] = status
    event(task, f"{old} → {status}", by, **{k: v for k, v in fields.items() if k in ("result_link", "duration_s")})
    return task
