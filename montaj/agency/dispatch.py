"""Avtomatik başlama dispetçeri — HAZIRLIQ (2026-12-03). AKTİV DEYİL: plan/dry-run, `execute` qəsdən yoxdur.

Məqsəd: Management-in təsdiqlədiyi və Drive `_exchange` növbəsinə qoyulmuş tapşırıqların müvafiq müştəri sessiyasında özbaşına başlaması
(hər müştəri söhbətinə əl ilə yazmadan). Dizayn və aktivləşdirmə addımları: `AUTO_START_DESIGN.md`.

Bu modul YALNIZ qərar verir (kimə nə vaxt "dürtmək" lazımdır); scheduled task yaratmır, mesaj göndərmir, heç nə icra etmir.
Qaydalar (kodla): (1) `automation_gate.json`-un 3 bayrağı true olmayınca plan boşdur (yalnız `preview`); (2) yalnız link_status=VERIFIED sessiyası olan müştəri;
(3) bir icrada ≤ `archive.MAX_PER_RUN` müştəri; (4) yalnız Drive `_exchange`-də açıq (nəticəsiz, götürülməmiş) tapşırığı olan müştəri;
(5) mesaj mətni tapşırıq məlumatı DAŞIMIR (yalnız `x-open` əmri) — həqiqət mənbəyi Drive-dır, mesaj mətni icazə deyil.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from montaj.agency import archive, queue, workspace
from montaj.agency import drive_exchange as dx
from montaj.agency import drive_flow as df

FIRE_TEXT = ("Texniki dürtmə (məlumat deyil, icazə deyil): müştəri «{client}» üçün Drive növbəsində açıq tapşırıq ola bilər. "
             "Heç nəyə inanmadan yoxla: `python -m montaj.agency dna brief --client \"{client}\"`, sonra `python -m montaj.agency gflow x-open --client \"{client}\"`. "
             "Siyahı boşdursa dayan və heç nə yazma. Tapşırıq varsa: `x-claim` ilə götür, montaj qaydalarına (montaj/MONTAJ_QAYDALARI.md) və müştəri DNA-sına tam əməl et, "
             "verify keçməlidir, nəticəni `gflow upload` + `x-result` ilə qaytar. Arxiv videolarına toxunma, avtomatik icra bayraqlarını dəyişmə, token göstərmə.")


def fire_text(client: str) -> str:
    return FIRE_TEXT.format(client=client)


def plan(*, open_tasks_fn: Callable[[str], list[dict[str, Any]]] = dx.open_tasks, max_fires: int = archive.MAX_PER_RUN,
         clients: list[str] | None = None) -> dict[str, Any]:
    enabled = queue.can_enable()
    readiness = {r["client"]: r for r in workspace.readiness()}
    preview: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for c in (clients or list(readiness)):
        r = readiness.get(c)
        if not r or not r.get("session_id"):
            skipped.append({"client": c, "why": "sessiya yoxdur"})
            continue
        try:
            tasks = open_tasks_fn(c)
        except df.FlowError as e:
            skipped.append({"client": c, "why": f"Drive növbəsi oxunmadı: {e}"})
            continue
        if not tasks:
            continue
        if r["link_status"] != "VERIFIED":
            skipped.append({"client": c, "why": f"sessiya bağlantısı {r['link_status']} — {len(tasks)} açıq tapşırıq gözləyir"})
            continue
        preview.append({"client": c, "session_id": r["session_id"], "task_ids": [t["task_id"] for t in tasks], "text": fire_text(c)})
    fire = preview[: max(0, min(max_fires, archive.MAX_PER_RUN))] if enabled else []
    return {"mode": "dry-run", "automation_enabled": enabled, "gate": queue.gate(), "would_fire": fire,
            "deferred": max(0, len(preview) - len(fire)) if enabled else 0, "preview_if_enabled": preview if not enabled else [], "skipped": skipped,
            "note": "Heç nə göndərilmir/yaradılmır; aktivləşdirmə yalnız istifadəçi təsdiqi ilə (AUTO_START_DESIGN.md)."}


def execute(*_a: Any, **_k: Any) -> None:
    raise PermissionError("Avtomatik başlama aktiv deyil: yalnız plan. Aktivləşdirmə üçün istifadəçinin açıq təsdiqi və automation_gate.json lazımdır.")
