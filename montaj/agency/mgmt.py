"""Control Center ↔ Management ↔ Creative Production məlumat ötürməsi (Phase 4 §5).

DİQQƏT — format statusu: Drive-da real Management hesabatı HƏLƏ YOXDUR (axtarış: Management/Strategy/Intelligence/Quality başlıqlı sənəd tapılmadı).
Parser Control Center-in hər hesabat üçün tələb etdiyi sahələrə görə yazılıb (tarix, departament, müştəri, tapşırıq ID, giriş mənbəyi, nəticə, fayl linki,
status, növbəti addım) və başlıq-əsaslıdır (sütun adı ilə). Real hesabat gələndə `format_verified` YALNIZ ilk real sənədlə yoxlanandan sonra True olur.
İcazə qaydası (Control Center-dən çıxarılıb, fərziyyə): sənəd başlığı `YYYY-MM-DD — Management…`; sətirdə müştəri + KONKRET fayl ID + status ∈
{PENDING, IN PROGRESS, REVISION}. `WAITING APPROVAL` = hələ təsdiqlənməyib → icazə DEYİL; qovluq ID-si və ya yalnız müştəri adı icazə DEYİL.
"""

from __future__ import annotations

import re
from typing import Any

from montaj.agency import dna
from montaj.agency.names import canonical

HEADERS = {
    "date": ("tarix", "date"), "department": ("departament", "department"), "client": ("müştəri", "client"),
    "task_id": ("tapşırıq id", "task id", "task_id", "tapşırıq"), "source": ("giriş mənbəyi", "source", "mənbə"),
    "source_file_id": ("mənbə fayl id", "source file id", "fayl id"), "result": ("nəticə", "result"), "file_link": ("fayl linki", "link", "file link"),
    "status": ("status",), "next_step": ("növbəti addım", "next step"),
}
AUTHORIZING = {"PENDING", "IN PROGRESS", "REVISION"}
_TAGGED = re.compile(r"(?:\[file:|/file/d/)([A-Za-z0-9_-]{25,})")   # yalnız AÇIQ fayl işarəsi: [file:ID] və ya /file/d/ID (çılpaq token qovluq ola bilər)
_BARE = re.compile(r"\b([A-Za-z0-9_-]{25,})\b")
_STATUSES = ("ARCHIVE — UNVERIFIED", "WAITING APPROVAL", "IN PROGRESS", "COMPLETED", "REVISION", "BLOCKED", "PENDING", "FAILED")


def _cells(line: str) -> list[str]:
    return [c.strip().replace("\\", "") for c in line.strip().strip("|").split("|")]


def parse_table(text: str) -> list[dict[str, Any]]:
    """Markdown cədvəli (Drive-dan oxunan) → sətirlər; başlıq sətri sütun adına görə tapılır."""
    lines = [ln for ln in text.splitlines() if ln.count("|") >= 3]
    head = None
    rows: list[dict[str, Any]] = []
    for ln in lines:
        cells = _cells(ln)
        low = [c.lower() for c in cells]
        if head is None and sum(1 for c in low if any(c == h for hs in HEADERS.values() for h in hs)) >= 4:
            head = {i: k for i, c in enumerate(low) for k, hs in HEADERS.items() if c in hs}
            continue
        if head is None or set("".join(cells)) <= set(":- "):
            continue
        r = {k: cells[i] for i, k in head.items() if i < len(cells)}
        tagged = _TAGGED.findall(" ".join([r.get("source", ""), r.get("file_link", "")]))
        col = [x for x in _BARE.findall(r.get("source_file_id", "")) if not x.startswith("CP-")]   # xüsusi «Mənbə fayl ID» sütunu
        r["file_ids"] = sorted(set(tagged) | set(col))
        r["status"] = next((s for s in _STATUSES if s == r.get("status", "").strip()), r.get("status", "").strip())
        rows.append(r)
    return rows


def department_of(title: str) -> str | None:
    m = re.match(r"^\d{4}-\d{2}-\d{2}\s*[—-]\s*(\w+(?: \w+)*?)(?: v\d+)?$", title.strip())
    return m.group(1) if m else None


def assignments(text: str, doc_title: str) -> list[dict[str, Any]]:
    """Management hesabatından icazəli montaj tapşırıqları (yalnız Management başlıqlı sənəd; konkret fayl ID; icazəli status)."""
    if department_of(doc_title) != "Management":
        return []
    out = []
    names = list(dna.PROFILE_OF)
    for r in parse_table(text):
        client = canonical(r.get("client", ""))
        if client not in names:
            found = dna.find_clients(r.get("client", ""), names)
            client = found[0] if len(found) == 1 else None
        ok = bool(client and r["file_ids"] and r["status"] in AUTHORIZING)
        out.append({"client": client, "ids": r["file_ids"], "status": r["status"], "task_id": r.get("task_id"), "approved": ok,
                    "why_not": None if ok else ("müştəri tanınmadı" if not client else "konkret fayl ID yoxdur" if not r["file_ids"] else f"status {r['status']} icazə vermir")})
    return out


def handoff_check(mgmt_text: str, mgmt_title: str, cp_text: str) -> list[str]:
    """Management → Creative Production: hər icazəli tapşırığın CP hesabatında eyni fayl ID/müştəri/tapşırıq/status/link ilə izi varmı? Uyğunsuzluqlar."""
    cp = parse_table(cp_text)
    bad = []
    for a in (x for x in assignments(mgmt_text, mgmt_title) if x["approved"]):
        for fid in a["ids"]:
            hit = next((r for r in cp if fid in r["file_ids"] or (a["task_id"] and r.get("task_id") == a["task_id"])), None)
            if not hit:
                bad.append(f"{a['task_id']}: CP hesabatında izi yoxdur (fayl {fid[:8]}…)")
                continue
            if canonical(hit.get("client", "")) != a["client"]:
                bad.append(f"{a['task_id']}: müştəri uyğun deyil ({hit.get('client')} ≠ {a['client']})")
            if hit["status"] == "COMPLETED" and not re.search(r"https?://", hit.get("file_link", "")):
                bad.append(f"{a['task_id']}: COMPLETED, amma nəticə linki yoxdur")
    return bad
