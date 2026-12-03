"""Avtomatik montaj növbəsi — YALNIZ DRY-RUN (mərhələ 3, istifadəçi qaydası).

Növbəyə yalnız icazəli fayllar düşür: istifadəçinin birbaşa tapşırığı və ya Management-in TƏSDİQLƏNMİŞ növbəsi (konkret fayl ID-ləri).
Arxiv (`ARCHIVE — UNVERIFIED`), yeni-amma-icazəsiz material, `IN PROGRESS` və artıq işlənmiş fayllar növbəyə düşmür.
`BLOCKED`/`FAILED` əvvəlki cəhdlər maneə aradan qalxdıqda yenidən növbəyə düşə bilər. Kütləvi montaj qadağandır: bir icrada ≤ MAX_PER_RUN.
`execute` qəsdən deaktivdir — real montaj yalnız agent tərəfindən, hər tapşırıq üçün istifadəçi icazəsi ilə başlayır.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from montaj.agency import archive

GATE = Path(__file__).resolve().parent / "automation_gate.json"


def gate() -> dict[str, bool]:
    return {k: bool(v) for k, v in json.loads(GATE.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def pilot_requirement_satisfied(g: dict[str, bool] | None = None) -> bool:
    """Pilot tələbi: real pilot İCRA OLUNUB və ya istifadəçi tərəfindən LƏĞV EDİLİB. Waiver `real_pilot_performed`-i heç vaxt true etmir."""
    g = g or gate()
    return bool(g.get("real_pilot_performed") or g.get("real_pilot_waived_by_user"))


def can_enable() -> bool:
    """Avtomatik başlama yalnız 3 ayrı şərtlə: pilot tələbi ödənib (icra/ləğv) + Management formatı REAL hesabatda yoxlanıb + istifadəçi avtomatik icranı açıb."""
    g = gate()
    return pilot_requirement_satisfied(g) and bool(g.get("management_format_verified_on_real_report")) and bool(g.get("user_enabled_automation"))


def plan(scan_rows: list[dict[str, Any]], limit: int = archive.MAX_PER_RUN) -> dict[str, Any]:
    cands = [{"source_file_id": fid, "client": r["client"], "folder": r["folder"], "authority": r["authority"].get(fid),
              "retry": r["retry"] > 0} for r in scan_rows for fid in r["executable_ids"]]
    chosen = cands[: max(0, min(limit, archive.MAX_PER_RUN))]
    return {"mode": "dry-run", "tasks": chosen, "deferred": len(cands) - len(chosen),
            "mass_guard": len(cands) > len(chosen), "archive_untouched": sum(r["counts"].get("ARCHIVE_UNVERIFIED", 0) for r in scan_rows),
            "gate": gate(), "automation_enabled": can_enable(),
            "note": "Heç nə icra olunmur; real montaj hər tapşırıq üçün ayrıca istifadəçi icazəsi ilə."}


def execute(*_a: Any, **_k: Any) -> None:
    raise PermissionError("Avtomatik/kütləvi montaj deaktivdir (arxiv siyasəti): yalnız dry-run; real montaj ayrıca istifadəçi icazəsi ilə.")
