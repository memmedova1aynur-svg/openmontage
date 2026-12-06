"""Creative Master Profile — hər müştəri üçün vahid, davamlı inkişaf edən yaradıcı profil.

Bölmələr: brand, editing, visual, content, copywriting, feed + təsdiqlənmiş/rədd edilmiş nümunələr + fərdi qaydalar + tarixçə.
Hər sahənin statusu: APPROVED (istifadəçi təsdiqli) | DERIVED (repo/registry v1-dən çıxarılıb, istifadəçi təsdiqi YOXDUR) | PENDING (boş).
Yazma yalnız əlavə edir (history append-only); DERIVED dəyər APPROVED-i əvəz edə bilmir; çatışan məlumat uydurulmur.
Natamam profil YALNIZ öz müştərisinin istehsalatını bloklayır (`production_gate`), başqalarını yox.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from montaj.master.errorlib import slug

SECTIONS = ("brand", "editing", "visual", "content", "copywriting", "feed")
STATUSES = ("APPROVED", "DERIVED", "PENDING")
GATE_DEFAULT = ("brand", "editing")                     # istehsalat üçün minimum (əvvəlki readiness.creative ilə eyni)
ROOT = Path(__file__).resolve().parents[1] / "client_profiles"
SCHEMA = "1.0"


def root() -> Path:
    return Path(os.environ.get("MONTAJ_PROFILES_DIR") or ROOT)


def path(client: str) -> Path:
    return root() / f"{slug(client)}.json"


def blank(client: str, client_id: str | None = None) -> dict[str, Any]:
    return {"schema": SCHEMA, "client": client, "client_id": client_id, "updated": None,
            "sections": {s: {"status": "PENDING", "data": {}, "source": None} for s in SECTIONS},
            "approved_examples": [], "rejected_examples": [], "custom_rules": [], "history": []}


def load(client: str) -> dict[str, Any]:
    p = path(client)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else blank(client)


def _save(p: dict[str, Any]) -> None:
    p["updated"] = time.strftime("%Y-%m-%d")
    f = path(p["client"])
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(f)                                       # atomik yazma: yarımçıq fayl qalmır


def _log(p: dict[str, Any], kind: str, by: str, detail: dict[str, Any]) -> None:
    p["history"].append({"n": len(p["history"]) + 1, "date": time.strftime("%Y-%m-%d"), "kind": kind, "by": by, **detail})


def set_section(client: str, section: str, data: dict[str, Any], *, by: str, source: str, status: str) -> dict[str, Any]:
    """Bölməyə dəyər əlavə/yenilə. DERIVED heç vaxt APPROVED-i əzmir; APPROVED yalnız by='istifadəçi...' ilə verilə bilər."""
    if section not in SECTIONS:
        raise ValueError(f"naməlum bölmə: {section}")
    if status not in STATUSES[:2]:
        raise ValueError("status APPROVED və ya DERIVED olmalıdır")
    if status == "APPROVED" and not by.lower().startswith("istifadəçi"):
        raise PermissionError("APPROVED yalnız istifadəçinin açıq təsdiqi ilə (by='istifadəçi …')")
    p = load(client)
    sec = p["sections"][section]
    if sec["status"] == "APPROVED" and status == "DERIVED":
        _log(p, "SKIPPED_DERIVED_OVER_APPROVED", by, {"section": section, "source": source, "keys": sorted(data)})
        _save(p)
        return p
    merged = {**sec["data"], **{k: v for k, v in data.items() if v not in (None, "", [], {})}}
    if merged != sec["data"] or sec["status"] != status:
        _log(p, "SECTION_SET", by, {"section": section, "status": status, "source": source, "before": sec["data"], "after": merged})
    sec.update({"status": status, "data": merged, "source": source})
    _save(p)
    return p


def add_example(client: str, kind: str, ref: str, note: str, *, by: str) -> dict[str, Any]:
    if kind not in ("approved", "rejected"):
        raise ValueError("kind: approved|rejected")
    p = load(client)
    key = "approved_examples" if kind == "approved" else "rejected_examples"
    if any(e["ref"] == ref for e in p[key]):
        return p
    p[key].append({"ref": ref, "note": note, "by": by, "date": time.strftime("%Y-%m-%d")})
    _log(p, f"EXAMPLE_{kind.upper()}", by, {"ref": ref})
    _save(p)
    return p


def add_rule(client: str, rule: str, *, by: str, scope: str = "client", confirmed: bool = False, source: str = "") -> dict[str, Any]:
    p = load(client)
    if any(r["rule"].strip().lower() == rule.strip().lower() for r in p["custom_rules"]):
        return p
    p["custom_rules"].append({"rule": rule, "scope": scope, "confirmed": bool(confirmed), "by": by, "source": source, "date": time.strftime("%Y-%m-%d")})
    _log(p, "RULE_ADDED", by, {"rule": rule, "confirmed": bool(confirmed)})
    _save(p)
    return p


def completeness(client: str) -> dict[str, Any]:
    p = load(client)
    st = {s: p["sections"][s]["status"] for s in SECTIONS}
    return {"client": client, "sections": st, "approved": [s for s, v in st.items() if v == "APPROVED"],
            "derived": [s for s, v in st.items() if v == "DERIVED"], "pending": [s for s, v in st.items() if v == "PENDING"],
            "examples": {"approved": len(p["approved_examples"]), "rejected": len(p["rejected_examples"])}}


def production_gate(client: str, needs: tuple[str, ...] = GATE_DEFAULT) -> dict[str, Any]:
    """Bu müştərinin istehsalatı üçün lazım olan bölmələr varmı? Başqa müştərilərə təsir etmir."""
    c = completeness(client)
    missing = [s for s in needs if c["sections"][s] == "PENDING"]
    return {"client": client, "ok": not missing, "missing": missing, "needs": list(needs),
            "provisional": [s for s in needs if c["sections"][s] == "DERIVED"]}


def visual_tokens(client: str) -> dict[str, Any]:
    """Dizayn üçün rəng/şrift: yalnız profildə olanlar; yoxdursa neytral + provisional=True (uydurma 'marka rəngi' yoxdur)."""
    d = load(client)["sections"]["visual"]
    data = d["data"]
    pal = data.get("palette") or {}
    ok = bool(pal.get("bg") and pal.get("fg") and pal.get("accent"))
    return {"palette": {"bg": pal.get("bg", "#F4F4F2"), "fg": pal.get("fg", "#1B1B1B"), "accent": pal.get("accent", "#4A5A6A")},
            "font": data.get("font") or "Inter", "provisional": not ok or d["status"] != "APPROVED", "status": d["status"]}


_HEX = re.compile(r"#[0-9A-Fa-f]{6}")


def bootstrap(client: str, client_id: str | None = None) -> dict[str, Any]:
    """Mövcud təsdiqləri (client_memory, registry DNA, təsdiqli korreksiyalar, ekspert profili) profilə köçür. Heç nə uydurmur."""
    from montaj.agency import clientmem, dna

    p = load(client)
    p["client_id"] = p.get("client_id") or client_id
    try:
        mem = clientmem.load(client)
    except Exception:  # noqa: BLE001 — yaddaş faylı yoxdursa yalnız boş profil
        mem = clientmem.blank(client)
    rd = mem.get("registry_dna") or {}
    if rd.get("brand"):
        set_section(client, "brand", {"summary": rd["brand"]}, by="sistem (bootstrap)", source="Registry v1 (ilkin; istifadəçi təsdiqi yoxdur)", status="DERIVED")
    if rd.get("editing"):
        set_section(client, "editing", {"summary": rd["editing"]}, by="sistem (bootstrap)", source="Registry v1 (ilkin; istifadəçi təsdiqi yoxdur)", status="DERIVED")
    st = mem.get("approved_style") or {}
    ed = {k: st[k] for k in ("captions", "music", "color", "transitions", "effects_sfx", "framing", "audio", "delivery") if st.get(k)}
    if ed:
        set_section(client, "editing", {"approved_style": ed}, by="sistem (bootstrap)", source="client_memory.approved_style (profil tarixçəsi; istifadəçi təsdiqi aydın deyil)", status="DERIVED")
    if st.get("hook_cta"):
        set_section(client, "copywriting", {"hook_cta": st["hook_cta"]}, by="sistem (bootstrap)", source="client_memory.approved_style.hook_cta", status="DERIVED")
    try:
        prof = dna.profile(client) or {}
    except Exception:  # noqa: BLE001
        prof = {}
    conf = (prof.get("palette") or {}).get("confirmed") or {}
    cols = [v for v in conf.values() if isinstance(v, str) and _HEX.fullmatch(v)]
    vis: dict[str, Any] = {}
    if prof.get("fonts"):
        vis["font_note"] = prof["fonts"]
    if cols:
        vis["palette_confirmed_in_profile_file"] = dict(conf)
    if vis:
        set_section(client, "visual", vis, by="sistem (bootstrap)", source="templates/expert-reels/experts profil faylı (repo; rəng-şrift təsdiqi aydın deyil)", status="DERIVED")
    for c in mem.get("corrections") or []:
        if isinstance(c, dict) and c.get("rule"):
            add_rule(client, c["rule"], by="sistem (bootstrap)", scope=c.get("scope", "client"), confirmed=c.get("confidence") == "user_confirmed", source=c.get("source", "client_memory.corrections"))
    p = load(client)
    for c in mem.get("conflicts") or []:
        if isinstance(c, dict) and c.get("status") == "open" and not any(h.get("kind") == "CONFLICT_OPEN" and h.get("topic") == c.get("topic") for h in p["history"]):
            _log(p, "CONFLICT_OPEN", "sistem (bootstrap)", {"topic": c.get("topic"), "note": c.get("note", "")})
    _save(p)
    return p
