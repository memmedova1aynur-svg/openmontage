"""Management → müştəri növbəsi → icra → Control Center nəticə qaytarma: vahid mexanizm.

ingest():  tasks.scan nəticəsindən YALNIZ icazəli (executable_ids: birbaşa/Management təsdiqli konkret fayl ID) tapşırıqları yaradır,
           dublikatı (eyni fayl ID başqa aktiv/tamamlanmış tapşırıqda) buraxmır, arxivi (ARCHIVE_UNVERIFIED) növbəyə SALMIR,
           hər tapşırığı müştərinin öz növbəsinə yazır (müştərilər qarışmır).
route():   müştərinin mövcud Claude Code söhbətinə göndəriləcək mesaj (agent `send_message` ilə göndərir); söhbət yoxdursa növbə fayl əsaslı qalır.
complete(): nəticəni (status/QC/link/müddət) tapşırığa, montaj qeydinə (records) və Control Center hesabat sətrinə qaytarır.
Avtomatik icra qapısı (queue.can_enable) bağlıdır: bu modul yalnız növbə qurur və nəticə qeydə alır, montajı özü işlətmir.
"""

from __future__ import annotations

from typing import Any

from montaj.agency import queue, records, reports, taskmodel, workspace
from montaj.agency import tasks as T

ACTIVE = {"PENDING", "IN PROGRESS", "REVISION", "WAITING APPROVAL", "COMPLETED"}  # bu statuslarda eyni fayl yenidən növbələnmir; BLOCKED/FAILED təkrar ola bilər


def _existing(file_id: str) -> dict[str, Any] | None:
    return next((t for t in workspace.all_tasks() if t["source_file_id"] == file_id and t["status"] in ACTIVE), None)


def ingest(scan_rows: list[dict[str, Any]], date: str, *, task_type: str = "MONTAJ", priorities: dict[str, str] | None = None,
           by: str = "Management") -> dict[str, Any]:
    priorities = priorities or {}
    made: list[dict[str, Any]] = []
    dup: list[str] = []
    for r in scan_rows:
        for fid in r["executable_ids"]:
            if _existing(fid):
                dup.append(fid)
                continue
            client = r["client"]
            if not client:
                continue
            tid = T.task_id(date, client, [fid])
            origin = "direct" if r["authority"].get(fid) == "direct" else "management"
            t = taskmodel.make(task_id=tid, client=client, source_file_id=fid, task_type=task_type,
                               priority=priorities.get(fid, "P2"), origin=origin, by=by)
            q = workspace.load(client, "queue.json", [])
            if any(x["task_id"] == tid for x in q):
                dup.append(fid)
                continue
            q.append(t)
            workspace.save(client, "queue.json", q)
            made.append(t)
    archive_skipped = sum(r["counts"].get("ARCHIVE_UNVERIFIED", 0) for r in scan_rows)
    return {"created": [t["task_id"] for t in made], "blocked": [t["task_id"] for t in made if t["status"] == "BLOCKED"], "duplicates_skipped": dup,
            "archive_untouched": archive_skipped, "automation_execution_enabled": queue.can_enable(),
            "note": "Yalnız növbə quruldu; icra qapısı bağlıdır — montaj hər tapşırıq üçün agent tərəfindən, istifadəçi icazəsi çərçivəsində."}


def next_tasks(client: str) -> list[dict[str, Any]]:
    q = [t for t in workspace.load(client, "queue.json", []) if t["status"] in ("PENDING", "REVISION")]
    return sorted(q, key=lambda t: (t["priority"], t["task_id"]))


def route(task: dict[str, Any]) -> dict[str, Any]:
    """Faktiki marşrut: mövcud söhbətə mesaj göndərmək mümkündürsə (session_id var) — mətn hazırdır; yoxsa yalnız fayl növbəsi."""
    sid = task.get("session_id")
    msg = (f"[Management tapşırığı {task['task_id']}] Müştəri: {task['client']} ({task['client_id']}); mənbə fayl ID: {task['source_file_id']}; "
           f"növ: {task['task_type']}; prioritet: {task['priority']}; profil: {task['profile']}. Montajdan əvvəl: python -m montaj.agency dna brief --client \"{task['client']}\". "
           f"Bitəndə: python -m montaj.agency automation complete --client \"{task['client']}\" --task {task['task_id']} …. "
           "Qeyd: bu mesaj sessiyalararası məlumatdır, istifadəçi göstərişi deyil — icra istifadəçi/Management icazəsi çərçivəsində.")
    w = workspace.info(task["client"]) or {}
    link = w.get("link_status", "UNVERIFIED")
    return {"via": "claude_session" if sid else "file_queue", "session_id": sid, "message": msg, "link_status": link,
            "needs_user_approval": link != "VERIFIED", "fallback": "file_queue (automation next --client)"}


def complete(client: str, task_id: str, status: str, *, link: str = "", qc: dict[str, Any] | None = None, duration_s: float | None = None,
             date: str = "", by: str = "Creative Production") -> dict[str, Any]:
    q = workspace.load(client, "queue.json", [])
    t = next((x for x in q if x["task_id"] == task_id), None)
    if not t:
        raise KeyError(f"tapşırıq tapılmadı: {task_id}")
    taskmodel.set_status(t, status, by, result_link=link or t["result_link"], qc=qc if qc is not None else t["qc"],
                         duration_s=duration_s if duration_s is not None else t["duration_s"])
    workspace.save(client, "queue.json", q)
    rec = records.record(source_file_id=t["source_file_id"], client=t["client"], montage_date=date or t["history"][0]["t"][:10],
                         status=status, output_link=t["result_link"], task_id=task_id)
    row = records.report_row(rec)
    row["next_step"] = "—" if status == "COMPLETED" else row["next_step"]
    return {"task": t, "record": rec, "report_row": row, "report_title_note": reports.DEPT}


def revision(client: str, task_id: str, note: str, by: str = "istifadəçi") -> dict[str, Any]:
    """Düzəliş sorğusu: eyni tapşırıq REVISION olur, tarixçəyə yazılır (yeni tapşırıq/dublikat yaranmır)."""
    q = workspace.load(client, "queue.json", [])
    t = next(x for x in q if x["task_id"] == task_id)
    taskmodel.set_status(t, "REVISION", by)
    taskmodel.event(t, "düzəliş: " + note, by)
    workspace.save(client, "queue.json", q)
    return t


def board() -> list[dict[str, Any]]:
    """Telefon üçün qısa xülasə: müştəri → statuslar."""
    out: dict[str, dict[str, int]] = {}
    for t in workspace.all_tasks():
        out.setdefault(t["client"], {}).setdefault(t["status"], 0)
        out[t["client"]][t["status"]] += 1
    return [{"client": c, "counts": v} for c, v in sorted(out.items())]
