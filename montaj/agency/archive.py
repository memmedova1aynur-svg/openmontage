"""Arxiv siyasəti (istifadəçi qaydası, 2026-12-02 — DAİMİ).

Drive-dakı mövcud videoların (298) böyük əksəriyyəti artıq montaj edilmiş videoların xam materialıdır və arxiv kimi saxlanır.
  * Fayl yalnız ayrıca icazə ilə montaj tapşırığı olur: (a) istifadəçinin BİRBAŞA tapşırığı (konkret fayl ID-ləri) və ya
    (b) Management departamentinin TƏSDİQLƏNMİŞ iş növbəsi (konkret fayl ID-ləri). Qovluq/müştəri adı icazə DEYİL.
  * «Montaj ✅» işarəsinin OLMAMASI montaj edilmədiyini göstərmir; işarənin olması da tamamlanma sübutu deyil.
  * Montaj vəziyyəti bilinməyən hər şey `ARCHIVE — UNVERIFIED`-dır: avtomatik növbəyə düşmür, təkrar montaj olunmur, toxunulmur.
  * AGENCY 2027 avtomatik dövrü 01.12.2026-dan başlayır; amma bu tarixdən sonra yüklənən fayl da avtomatik «montaj edilməmiş» sayılmır —
    yeni material yalnız 3 yoxlamadan keçəndən sonra `NEW — VERIFIED (təyinat gözləyir)` olur və YENƏ DƏ icazəsiz icra olunmur:
    (1) yükləmə tamamlanıb (ölçü>0, video, son dəyişiklikdən ≥15 dəq keçib), (2) müştəriyə uyğunluq təsdiqlənib (təsdiqli xəritə),
    (3) əvvəl montaj edilməyib (hesabatlarda/yaddaşda/reyestrdə iz yoxdur).
  * Kütləvi montaj yoxdur: bir icrada ən çoxu `MAX_PER_RUN` (3) tapşırıq; avtomatik icra deaktivdir (yalnız dry-run).
"""

from __future__ import annotations

import datetime as dt
from typing import Any

ARCHIVE = "ARCHIVE — UNVERIFIED"
CYCLE_START = "2026-12-01"
SETTLE_MINUTES = 15
MAX_PER_RUN = 3
NEW_VERIFIED = "NEW — VERIFIED (təyinat gözləyir)"
NEW_UNVERIFIED = "NEW — UNVERIFIED"


def _parse(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def is_archive(created: str, cycle_start: str = CYCLE_START) -> bool:
    return created[:10] < cycle_start


def upload_complete(f: dict[str, Any], now: dt.datetime | None = None) -> tuple[bool, str]:
    """Yükləmənin tamamlandığını yoxlayır: ölçü>0, video, son dəyişikliyindən SETTLE_MINUTES keçib (yarımçıq/davam edən yükləmə deyil)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    if int(f.get("fileSize") or 0) <= 0:
        return False, "ölçü məlum deyil/0"
    if not str(f.get("mimeType", "video/")).startswith("video/"):
        return False, "video deyil"
    mod = f.get("modifiedTime") or f.get("createdTime")
    if mod and (now - _parse(mod)) < dt.timedelta(minutes=SETTLE_MINUTES):
        return False, f"son dəyişiklikdən {SETTLE_MINUTES} dəq keçməyib (yükləmə davam edə bilər)"
    return True, "ok"


def classify(f: dict[str, Any], *, authorized: bool, state: str, client_confirmed: bool, in_memory_edited: bool = False,
             now: dt.datetime | None = None, cycle_start: str = CYCLE_START) -> dict[str, Any]:
    """Bir faylın sinfi. state: tasks.file_state nəticəsi ('done'|'active'|'retry'|'new')."""
    if state == "done" or in_memory_edited:
        return {"cls": "ALREADY_PROCESSED", "executable": False, "why": "hesabat/yaddaşda montaj izi var"}
    if state == "active":
        return {"cls": "IN_PROGRESS", "executable": False, "why": "IN PROGRESS — təkrar başlamır"}
    if authorized:
        return {"cls": "AUTHORIZED", "executable": True, "retry": state == "retry", "why": "birbaşa/Management təsdiqli tapşırıq"}
    if is_archive(f["createdTime"], cycle_start):
        return {"cls": "ARCHIVE_UNVERIFIED", "executable": False, "why": f"{ARCHIVE}: 01.12.2026-dan əvvəl"}
    ok, why = upload_complete(f, now)
    checks = {"upload_complete": ok, "client_confirmed": client_confirmed, "not_previously_edited": True}
    failed = [k for k, v in checks.items() if not v]
    cls = "NEW_VERIFIED" if not failed else "NEW_UNVERIFIED"
    return {"cls": cls, "executable": False, "checks": checks, "failed": failed, "why": why if not ok else ("müştəri təsdiqlənməyib" if failed else "yoxlamalar keçdi; icazə gözlənilir")}
