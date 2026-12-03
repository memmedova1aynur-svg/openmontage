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


_JSON_BLOCK = re.compile(r"ASSIGNMENTS\\?_JSON\s*(.*?)\s*END\\?_ASSIGNMENTS\\?_JSON", re.DOTALL)
_AUTH_OK = {"APPROVED", "AUTHORIZED", "TƏSDİQLƏNİB", "TESDIQLENIB", "TRUE", "YES"}
_J_FIELDS = ("task_id", "client_id", "client_name", "source_file_ids", "upload_verified", "prior_edit_checked", "authorization",
             "priority", "editing_instructions", "status", "output_url")


def _unescape(s: str) -> str:
    """Drive/Docs mətn çıxışı Markdown qaçışları əlavə edir (`\\_`, `\\[`, `\\]`) — JSON-dan əvvəl təmizlənir."""
    return re.sub(r"\\([_\[\]{}*#()<>.!+-])", r"\1", s)


def parse_report(text: str, doc_title: str) -> dict[str, Any]:
    """Faktiki Management formatı (2026-12-02 v1): `ASSIGNMENTS_JSON … END_ASSIGNMENTS_JSON` arasında JSON
    {schema_version, date, execution_enabled, assignments:[…]}. Boş siyahı = SIFIR tapşırıq (xəta deyil).
    Qaytarır: {format: json|table|none, meta, items, errors}. JSON bloku yoxdursa köhnə cədvəl formatına düşür."""
    import json

    out: dict[str, Any] = {"format": "none", "meta": {}, "items": [], "errors": []}
    if department_of(doc_title) != "Management":
        out["errors"].append("başlıq `YYYY-MM-DD — Management` deyil")
        return out
    m = _JSON_BLOCK.search(text)
    if not m:
        rows = parse_table(text)
        out.update(format="table" if rows else "none")
        return out
    out["format"] = "json"
    try:
        data = json.loads(_unescape(m.group(1)))
    except ValueError as e:
        out["errors"].append(f"JSON oxunmadı: {e}")
        return out
    out["meta"] = {k: data.get(k) for k in ("schema_version", "date", "execution_enabled")}
    if data.get("schema_version") != "1.0":
        out["errors"].append(f"naməlum schema_version: {data.get('schema_version')}")
    t = re.match(r"^(\d{4}-\d{2}-\d{2})", doc_title.strip())
    if t and data.get("date") and data["date"] != t.group(1):
        out["errors"].append("hesabat tarixi başlıqdakı tarixlə üst-üstə düşmür")
    items = data.get("assignments")
    if not isinstance(items, list):
        out["errors"].append("`assignments` siyahı deyil")
        return out
    out["items"] = items
    return out


_TABLE_FLAG = re.compile(r"execution[\\_\s-]*enabled\s*[:=]\s*true\b", re.IGNORECASE)   # köhnə cədvəl formatında açıq bayraq sətri


def _gate(items: list[dict[str, Any]], enabled: bool) -> list[dict[str, Any]]:
    """İSTİFADƏÇİ QAYDASI (2026-12-03): hesabatda `execution_enabled` açıq `true` deyilsə (false / yoxdur / etibarsız tip) HEÇ BİR tapşırıq icazəli sayılmır."""
    if enabled:
        return items
    return [{**x, "approved": False, "why_not": x.get("why_not") or "hesabatda execution_enabled=true yoxdur (false/yoxdur/etibarsız) — icra qadağandır"} for x in items]


def _json_assignment(a: dict[str, Any], names: list[str]) -> dict[str, Any]:
    client = canonical(a.get("client_name") or "")
    if client not in names:
        found = dna.find_clients(a.get("client_name") or "", names)
        client = found[0] if len(found) == 1 else None
    ids = [x for x in (a.get("source_file_ids") or []) if isinstance(x, str) and re.match(r"^[A-Za-z0-9_-]{25,}$", x)]
    status = str(a.get("status", "")).strip()
    auth = str(a.get("authorization", "")).strip().upper() in _AUTH_OK
    why = (None if client else "müştəri tanınmadı", None if ids else "konkret fayl ID yoxdur",
           None if status in AUTHORIZING else f"status {status} icazə vermir", None if auth else "authorization təsdiqlənməyib",
           None if a.get("upload_verified") is True else "upload_verified deyil", None if a.get("prior_edit_checked") is True else "prior_edit_checked deyil")
    why_not = next((w for w in why if w), None)
    return {"client": client, "ids": ids, "status": status, "task_id": a.get("task_id"), "client_id": a.get("client_id"),
            "priority": a.get("priority"), "instructions": a.get("editing_instructions"), "approved": why_not is None, "why_not": why_not}


def assignments(text: str, doc_title: str) -> list[dict[str, Any]]:
    """Management hesabatından icazəli montaj tapşırıqları (yalnız Management başlıqlı sənəd; konkret fayl ID; icazəli status).
    Faktiki JSON formatı (ASSIGNMENTS_JSON) üstündür; yoxdursa köhnə cədvəl formatı."""
    if department_of(doc_title) != "Management":
        return []
    rep = parse_report(text, doc_title)
    if rep["format"] == "json":
        if rep["errors"]:
            return []   # səhv formatlı hesabatdan heç nə icazəli sayılmır
        names = list(dna.PROFILE_OF)
        return _gate([_json_assignment(a, names) for a in rep["items"] if isinstance(a, dict)], rep["meta"].get("execution_enabled") is True)
    out = []
    names = list(dna.PROFILE_OF)
    enabled = bool(_TABLE_FLAG.search(text))
    for r in parse_table(text):
        client = canonical(r.get("client", ""))
        if client not in names:
            found = dna.find_clients(r.get("client", ""), names)
            client = found[0] if len(found) == 1 else None
        ok = bool(client and r["file_ids"] and r["status"] in AUTHORIZING)
        out.append({"client": client, "ids": r["file_ids"], "status": r["status"], "task_id": r.get("task_id"), "approved": ok,
                    "why_not": None if ok else ("müştəri tanınmadı" if not client else "konkret fayl ID yoxdur" if not r["file_ids"] else f"status {r['status']} icazə vermir")})
    return _gate(out, enabled)


parse_assignments = assignments   # ad: istifadəçi/Management sənədində `parse_assignments`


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
