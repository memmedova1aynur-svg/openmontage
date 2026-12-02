"""Avtomatik montaj növbəsi — YALNIZ DRY-RUN (mərhələ 3, istifadəçi qaydası).

Növbəyə yalnız icazəli fayllar düşür: istifadəçinin birbaşa tapşırığı və ya Management-in TƏSDİQLƏNMİŞ növbəsi (konkret fayl ID-ləri).
Arxiv (`ARCHIVE — UNVERIFIED`), yeni-amma-icazəsiz material, `IN PROGRESS` və artıq işlənmiş fayllar növbəyə düşmür.
`BLOCKED`/`FAILED` əvvəlki cəhdlər maneə aradan qalxdıqda yenidən növbəyə düşə bilər. Kütləvi montaj qadağandır: bir icrada ≤ MAX_PER_RUN.
`execute` qəsdən deaktivdir — real montaj yalnız agent tərəfindən, hər tapşırıq üçün istifadəçi icazəsi ilə başlayır.
"""

from __future__ import annotations

from typing import Any

from montaj.agency import archive


def plan(scan_rows: list[dict[str, Any]], limit: int = archive.MAX_PER_RUN) -> dict[str, Any]:
    cands = [{"source_file_id": fid, "client": r["client"], "folder": r["folder"], "authority": r["authority"].get(fid),
              "retry": r["retry"] > 0} for r in scan_rows for fid in r["executable_ids"]]
    chosen = cands[: max(0, min(limit, archive.MAX_PER_RUN))]
    return {"mode": "dry-run", "tasks": chosen, "deferred": len(cands) - len(chosen),
            "mass_guard": len(cands) > len(chosen), "archive_untouched": sum(r["counts"].get("ARCHIVE_UNVERIFIED", 0) for r in scan_rows),
            "note": "Heç nə icra olunmur; real montaj hər tapşırıq üçün ayrıca istifadəçi icazəsi ilə."}


def execute(*_a: Any, **_k: Any) -> None:
    raise PermissionError("Avtomatik/kütləvi montaj deaktivdir (arxiv siyasəti): yalnız dry-run; real montaj ayrıca istifadəçi icazəsi ilə.")
