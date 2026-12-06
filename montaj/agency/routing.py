"""Management tapşırığı → DÜZGÜN müştəri sessiyası yönləndirməsi (quru yoxlama; heç nə göndərmir, heç nə yaratmır).

Zəncir: Management hesabatı (mgmt.assignments) → müştəri (dəqiq ad/ID) → readiness (aktiv paket, identifikasiya, VERIFIED bağlantı, qovluqlar)
→ sessiya (reyestrdəki yeganə session_id; texniki/arxivlənmiş/təkrarlanan deyil) → dispatch.wake_spec (tək-atımlıq persistent-session trigger planı).
Bağlantısı təsdiqlənməmiş sessiyaya yönləndirmə BLOKLANIR.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from montaj.agency import dispatch, mgmt, readiness, technical, workspace

URL = "https://claude.ai/code/{sid}"


def _sessions() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for name, w in workspace.registry().items():
        if w.get("session_id"):
            out.setdefault(w["session_id"], []).append(name)
    return out


def route(client: str, now: dt.datetime | None = None) -> dict[str, Any]:
    now = now or dt.datetime.now(dt.timezone.utc)
    c = workspace.canonical(client) or client
    w = workspace.registry().get(c)
    if not w:
        return {"client": client, "action": "BLOCKED", "blockers": ["müştəri iş sahəsində yoxdur"]}
    rd = readiness.check(c)
    blockers = list(rd["blockers"])
    sid = w.get("session_id")
    if sid and len(_sessions().get(sid, [])) > 1:
        blockers.append(f"sessiya bir neçə müştəriyə bağlıdır: {_sessions()[sid]}")
    if sid and w.get("session_archived"):
        blockers.append("sessiya ARXİV statusundadır (unarchive edilmir)")
    if sid and technical.is_technical(sid):
        blockers.append("texniki sınaq sessiyası")
    out = {"client": c, "client_id": w["client_id"], "session_id": sid, "session_url": URL.format(sid=sid) if sid else None}
    if blockers:
        return {**out, "action": "BLOCKED", "blockers": blockers}
    return {**out, "action": "WAKE_ONE_SHOT", "wake": {k: v for k, v in dispatch.wake_spec(sid, c, now).items() if k != "prompt"}}


def route_assignments(text: str, title: str, now: dt.datetime | None = None) -> list[dict[str, Any]]:
    """Management hesabatındakı İCAZƏLİ tapşırıqları müştəri sessiyasına yönləndirmə planı (icazəsizlər səbəblə atlanır)."""
    out = []
    for a in mgmt.assignments(text, title):
        if not a["approved"]:
            out.append({"task_id": a["task_id"], "client": a["client"], "action": "SKIPPED", "why": a["why_not"]})
            continue
        r = {"task_id": a["task_id"], "source_file_ids": a["ids"], **route(a["client"], now)}
        cr = readiness.creative(a["client"])
        if r["action"] == "WAKE_ONE_SHOT" and not cr["complete"]:      # texniki bağlantı hazırdır, lakin istehsalat DNA tələb edir
            r = {**{k: v for k, v in r.items() if k != "wake"}, "action": "BLOCKED", "blockers": ["yaradıcı məlumat çatışmır (" + ", ".join(cr["missing_labels"]) + "): istehsalat tapşırığı bloklanıb"], "technical_link": "VERIFIED"}
        out.append(r)
    return out


def session_map() -> list[dict[str, Any]]:
    return [route(n) for n in workspace.registry()]
