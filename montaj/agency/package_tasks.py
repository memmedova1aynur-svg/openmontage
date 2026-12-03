"""READY çəkilişlər üçün PAKETƏ UYĞUN tapşırıq planı. İcra YALNIZ avtomatik icra qapısı açılandan sonra (`queue.can_enable`); indi hər zaman dry-run.

Qaydalar: müştəri ACTIVE olmalı; xidmət paketdə (və ya təsdiqlənmiş əlavə xidmət) olmalı; aylıq Reels kvotası aşılmamalı (çəkilişin ayı üzrə);
mənbədən artıq video/tapşırıq varsa təkrar yoxdur; fərdi/daxili paketlərdə (qaydalar təyin olunmayıb) tapşırıq yaranmır. Tapşırıq paketdən kənar (karusel, poster, ssenari, reklam, story, DM) növ yaratmır.
Müştərinin fərdi qaydaları/DNA hər tapşırıqda məcburidir (`requires`).
"""

from __future__ import annotations

import hashlib
from typing import Any

from montaj.agency import (
    dispatch,
    identity,
    lifecycle,
    queue,
    readiness,
    services,
    taskmodel,
    workspace,
)
from montaj.agency import drive_flow as df

ACTIVE_BLOCKED = ("BLOCKED", "FAILED")
AUTO_BY = "auto:package-plan (istifadəçi qaydası 2026-12-03)"


def _used_reels(client: str, month: str) -> set[str]:
    src = {v["source_file_id"] for v in workspace.load(client, lifecycle.APPROVALS, {"videos": {}})["videos"].values() if v["shoot_date"][:7] == month}
    for t in df._queue(client):
        s = identity.owner_of(t["source_file_id"])
        if t["task_type"] == "MONTAJ" and t["status"] not in ACTIVE_BLOCKED and s and s["shoot_date"][:7] == month:
            src.add(t["source_file_id"])
    return src


def plan(scan_results: list[dict[str, Any]]) -> dict[str, Any]:
    tasks: list[dict[str, Any]] = []
    blocked: list[dict[str, str]] = []
    reg = services.load()
    for r in scan_results:
        if r.get("status") != "READY":
            continue
        c, iso = r["client"], r["shoot_date"]
        month = iso[:7]
        if c not in reg["clients"]:
            blocked.append({"client": c, "shoot_date": iso, "why": "müştəri xidmət reyestrində yoxdur"})
            continue
        ok, why = services.is_service_allowed(c, "Montaj", month, reg)
        if not ok:
            blocked.append({"client": c, "shoot_date": iso, "why": f"Montaj: {why}"})
            continue
        rd = readiness.check(c, month)
        if not rd["ready"]:
            blocked.append({"client": c, "shoot_date": iso, "why": "avtomatik icra bloklanıb: " + "; ".join(rd["blockers"])})
            continue
        cr = readiness.creative(c)
        if not cr["complete"]:
            blocked.append({"client": c, "shoot_date": iso, "why": "yaradıcı məlumat çatışmır (" + ", ".join(cr["missing_labels"]) + ") — istehsalat tapşırığı bloklanıb"})
            continue
        t = services.terms_for(c, month, reg)
        quota = t["quota"].get("reels")
        if quota is None:
            blocked.append({"client": c, "shoot_date": iso, "why": "paketdə Reels kvotası təyin olunmayıb"})
            continue
        used = _used_reels(c, month)
        shoot = next((s for s in workspace.load(c, identity.SHOOTS, {}).values() if s["folder_id"] == r["folder_id"] and s["shoot_date"] == iso), None)
        for f in (shoot or {"files": []})["files"]:
            if f["id"] in used:
                continue                                                       # artıq video/tapşırıq var — təkrar montaj yoxdur
            if len(used) >= quota:
                blocked.append({"client": c, "shoot_date": iso, "source_file_id": f["id"], "why": f"aylıq Reels kvotası dolub ({quota}); əlavə Reels paketdən kənardır"})
                continue
            used.add(f["id"])
            tasks.append({"client": c, "client_id": r["client_id"], "shoot_id": shoot["shoot_id"], "source_file_id": f["id"], "task_type": "MONTAJ", "priority": "P2",
                          "month": month, "package": t["package"], "requires": ["dna brief", "müştərinin fərdi qaydaları"]})
    return {"mode": "dry-run", "would_create": tasks, "blocked": blocked, "automation_enabled": queue.can_enable()}


def create(scan_results: list[dict[str, Any]], *, meta_fn=None) -> dict[str, Any]:
    """Qapı bağlıdırsa HEÇ NƏ yaradılmır. Açıqdırsa: hər tapşırıq `publish_checked` (identifikasiya + təkrar yoxlaması) ilə növbəyə düşür."""
    p = plan(scan_results)
    if not p["automation_enabled"]:
        return {**p, "created": [], "note": "avtomatik icra aktiv deyil — tapşırıq yaradılmadı"}
    created = []
    for t in p["would_create"]:
        task = taskmodel.make(task_id=f"PK-{t['shoot_id'][-8:]}-{hashlib.sha1(t['source_file_id'].encode()).hexdigest()[:8]}", client=t["client"], source_file_id=t["source_file_id"],
                              task_type=t["task_type"], priority=t["priority"], origin="direct", by=AUTO_BY)
        kw = {"meta_fn": meta_fn} if meta_fn else {}
        dispatch.publish_checked(t["client"], task, **kw)
        df.enqueue(t["client"], task)
        created.append(task["task_id"])
    return {**p, "created": created}
