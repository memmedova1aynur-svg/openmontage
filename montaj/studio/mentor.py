"""Mentor idarəetmə sistemi: mentor = strateji rəhbər (yalnız oxu/hesabat), istifadəçi = icraçı/kreativ direktor.

Mentor YALNIZ ağ siyahıdakı sahələri görür (strateji tapşırıqlar, müştəri üzrə nəticə, prioritet, təsdiq gözləyənlər, icra statusu, həftəlik/aylıq hesabat).
Xam çəkiliş, BTS, texniki infrastruktur, istehsalat qovluqları, daxili fayllar, token/yol/ID-lər — QADAĞANDIR (redaksiya + yoxlama).
Avtomatik e-poçt YOXDUR; giriş icazəsi YARADILMIR (`mentor_access.json` grants boş; yalnız hesabat faylı hazırlanır).
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

ACCESS_FILE = Path(__file__).resolve().parent / "mentor_access.json"
ALLOWED_KEYS = ("strategic_tasks", "per_client_results", "priorities", "awaiting_approvals", "execution_status", "period", "generated", "kind", "notes")
FORBIDDEN = (re.compile(r"\.(mp4|mov|mkv|wav|mp3)\b", re.IGNORECASE), re.compile(r"/home/|/tmp/|montaj/|client_workspaces|_exchange|processed\.json"), re.compile(r"\b[0-9A-Za-z_-]{28,}\b"),
             re.compile(r"ya29\.|1//0|Bearer\s|refresh_token|client_secret|AIza"), re.compile(r"\bbts\b|kamera arxası|blooper|raw footage|xam çəkiliş", re.IGNORECASE),
             re.compile(r"session_[0-9A-Za-z]+"), re.compile(r"drive\.google\.com|docs\.google\.com"))


def access() -> dict[str, Any]:
    if ACCESS_FILE.is_file():
        return json.loads(ACCESS_FILE.read_text(encoding="utf-8"))
    return {"mentor": "təyin olunmayıb", "grants": [], "auto_email": False, "allowed_fields": list(ALLOWED_KEYS), "forbidden": ["xam çəkiliş", "BTS", "texniki infrastruktur", "istehsalat qovluqları", "daxili fayllar"],
            "note": "giriş icazəsi YARADILMAYIB; hesabat faylı istifadəçi tərəfindən əl ilə ötürülür"}


def leaks(obj: Any) -> list[str]:
    txt = json.dumps(obj, ensure_ascii=False)
    return [f"{p.pattern[:40]} → {m.group(0)[:40]}" for p in FORBIDDEN for m in [p.search(txt)] if m]


def build(kind: str, jobs: list[dict[str, Any]], dept_records: list[dict[str, Any]], *, pending: list[dict[str, Any]] | None = None, period: str | None = None) -> dict[str, Any]:
    """jobs — arxiv manifestləri; dept_records — vahid format qeydləri; pending — gözləyən qərarlar. Yalnız ağ siyahı sahələri."""
    if kind not in ("weekly", "monthly"):
        raise ValueError("kind: weekly|monthly")
    per: dict[str, dict[str, Any]] = {}
    for j in jobs:
        c = per.setdefault(j["client"], {"completed": 0, "awaiting_review": 0, "blocked": 0, "last_decision": None})
        d = (j.get("qc") or {}).get("decision")
        if d in ("PRESENT_FOR_APPROVAL",):
            c["completed"] += 1
        elif d in ("AWAITING_HUMAN_REVIEW", "REVISE_AND_RECHECK"):
            c["awaiting_review"] += 1
        elif d in ("BLOCKED", "REDO"):
            c["blocked"] += 1
        c["last_decision"] = d
    tasks = [{"task_id": r["task_id"], "client_id": r["client_id"], "status": r["status"], "priority": r["priority"], "next_stage": r["next_stage"]} for r in dept_records if r["record_type"] == "TASK"]
    aw = [{"task_id": r["task_id"], "client_id": r["client_id"], "approval": r["approval"]} for r in dept_records if r["approval"] == "PENDING"]
    rep = {"kind": kind, "period": period or time.strftime("%Y-%m-%d"), "generated": time.strftime("%Y-%m-%d"), "strategic_tasks": tasks, "per_client_results": per,
           "priorities": sorted({t["priority"] for t in tasks}, reverse=True), "awaiting_approvals": aw,
           "execution_status": {"total_tasks": len(tasks), "blocked": sum(1 for t in tasks if t["status"] == "BLOCKED"), "pending_user_decisions": len(pending or [])},
           "notes": ["mentor yalnız oxuyur; icra istifadəçidədir", "istehsalat və texniki məlumat bu hesabata daxil edilmir"]}
    bad = set(rep) - set(ALLOWED_KEYS)
    if bad:
        raise ValueError(f"ağ siyahıdan kənar sahələr: {bad}")
    lk = leaks(rep)
    if lk:
        raise ValueError("hesabatda qadağan məlumat aşkarlandı: " + "; ".join(lk))
    return rep


def to_text(rep: dict[str, Any]) -> str:
    lines = [f"MENTOR HESABATI ({'həftəlik' if rep['kind'] == 'weekly' else 'aylıq'}) — {rep['period']}", ""]
    lines.append(f"İcra: {rep['execution_status']['total_tasks']} tapşırıq, {rep['execution_status']['blocked']} bloklanmış, istifadəçi qərarı gözləyən: {rep['execution_status']['pending_user_decisions']}")
    for c, v in sorted(rep["per_client_results"].items()):
        lines.append(f"- {c}: hazır {v['completed']}, baxış gözləyir {v['awaiting_review']}, problem {v['blocked']}")
    lines.append(f"Təsdiq gözləyən: {len(rep['awaiting_approvals'])}")
    return "\n".join(lines)
