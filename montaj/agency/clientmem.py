"""Müştəri üzrə daimi montaj yaddaşı (Master Editing System).

Fayl: montaj/client_memory/<müştəri>.json. Məzmun müxtəlif MƏNBƏLƏRDƏN toplanır (sessiya transkripti, git branch, profil, registry);
hər qeyd mənbəyini və etibar səviyyəsini daşıyır. Qaydalar:
  * YALNIZ ƏLAVƏ: `merge` heç bir mövcud qeydi silmir və ya üzərinə yazmır; eyni açar fərqli dəyərlə gəlsə — ZİDDİYYƏT yaranır;
  * etibar: `user_confirmed` (istifadəçi özü təsdiqləyib) > `reported` (transkriptdə qeyd olunub, təsdiq aydın deyil) > `inferred`;
  * ziddiyyət avtomatik həll olunmur — `conflicts` siyahısında `open` qalır (istifadəçi qərar verir);
  * məlumat uydurulmur: bilinməyən sahə `null`/boş qalır.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from montaj.agency.names import canonical
from montaj.master.errorlib import slug

ROOT = Path(__file__).resolve().parents[1] / "client_memory"
CONF = ("user_confirmed", "reported", "inferred")
STYLE_KEYS = ("captions", "music", "color", "transitions", "effects_sfx", "hook_cta", "framing", "audio", "delivery", "other")


def root() -> Path:
    d = os.environ.get("MONTAJ_CLIENT_MEMORY_DIR")
    return Path(d) if d else ROOT


def path(client: str) -> Path:
    client = canonical(client) or client
    return root() / f"{slug(client)}.json"


def blank(client: str) -> dict[str, Any]:
    client = canonical(client) or client
    return {"client": client, "updated": None, "sources": [], "access": {}, "experience": {"videos_edited": [], "videos_not_edited": [], "archive_unverified": []},
            "approved_style": {k: [] for k in STYLE_KEYS}, "corrections": [], "recurring_errors": [], "skills_files": [],
            "registry_dna": None, "conflicts": [], "open_items": [], "notes": []}


def load(client: str) -> dict[str, Any]:
    p = path(client)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else blank(client)


def _key(x: Any) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True) if not isinstance(x, str) else x.strip().lower()


def merge(client: str, patch: dict[str, Any]) -> dict[str, Any]:
    """Əlavə edir (dublikatı atlayır), heç nəyi silmir. Dəyişən sahələr: sources, access, experience.*, approved_style.*, corrections,
    recurring_errors, skills_files, conflicts, open_items, notes. `registry_dna` yalnız boşdursa yazılır."""
    m = load(client)
    for k in ("sources", "corrections", "recurring_errors", "skills_files", "conflicts", "open_items", "notes"):
        have = {_key(x) for x in m[k]}
        for x in patch.get(k) or []:
            if _key(x) not in have:
                m[k].append(x)
                have.add(_key(x))
    m["experience"].setdefault("archive_unverified", [])
    for sec in ("videos_edited", "videos_not_edited", "archive_unverified"):
        have = {_key(x) for x in m["experience"][sec]}
        for x in (patch.get("experience") or {}).get(sec) or []:
            if _key(x) not in have:
                m["experience"][sec].append(x)
                have.add(_key(x))
    for k, items in (patch.get("approved_style") or {}).items():
        if k not in m["approved_style"]:
            raise ValueError(f"naməlum üslub açarı: {k}")
        have = {_key(x) for x in m["approved_style"][k]}
        for x in items:
            if _key(x) not in have:
                m["approved_style"][k].append(x)
                have.add(_key(x))
    m["access"].update({k: v for k, v in (patch.get("access") or {}).items() if k not in m["access"]})
    if patch.get("registry_dna") and not m["registry_dna"]:
        m["registry_dna"] = patch["registry_dna"]
    for c in m["corrections"]:
        if isinstance(c, dict) and c.get("confidence") not in CONF:
            raise ValueError(f"etibar səviyyəsi {CONF} içindən olmalıdır: {c}")
    m["updated"] = time.strftime("%Y-%m-%d")
    p = path(client)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return m


def summary(client: str) -> dict[str, Any]:
    m = load(client)
    return {"client": client, "edited": len(m["experience"]["videos_edited"]), "not_edited": len(m["experience"]["videos_not_edited"]),
            "archive_unverified": len(m["experience"].get("archive_unverified", [])),
            "corrections": len(m["corrections"]), "confirmed": sum(1 for c in m["corrections"] if isinstance(c, dict) and c.get("confidence") == "user_confirmed"),
            "open_conflicts": sum(1 for c in m["conflicts"] if isinstance(c, dict) and c.get("status") == "open"),
            "sources": len(m["sources"]), "updated": m["updated"]}


def open_conflicts() -> list[dict[str, Any]]:
    out = []
    for f in sorted(root().glob("*.json")):
        if f.name.startswith("_"):
            continue
        m = json.loads(f.read_text(encoding="utf-8"))
        out += [{"client": m["client"], **c} for c in m["conflicts"] if isinstance(c, dict) and c.get("status") == "open"]
    return out


KEEP_WORDS = ("istifadəçi", "göstəriş")  # istifadəçinin AÇIQ "toxunma/dayan" göstərişi olan qeydlər


def migrate_not_edited_to_archive() -> int:
    """Birdəfəlik düzəliş (istifadəçi 2026-12-02): sessiyalardan çıxarılmış 'montaj edilməyib' iddiaları təsdiq DEYİL → `archive_unverified`.
    Heç nə silinmir (qeyd köçürülür, prefikslə). İstifadəçinin açıq 'toxunma/dayan' göstərişi olan qeydlər `videos_not_edited`-də qalır."""
    n = 0
    for f in sorted(root().glob("*.json")):
        if f.name.startswith("_"):
            continue
        m = json.loads(f.read_text(encoding="utf-8"))
        exp = m["experience"]
        exp.setdefault("archive_unverified", [])
        keep, moved = [], []
        for x in exp["videos_not_edited"]:
            s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
            (keep if any(w in s for w in KEEP_WORDS) and ("etmə" in s or "dəymməz" in s or "dəyməz" in s or "dayandırıl" in s) else moved).append(x)
        for x in moved:
            tagged = f"[ARCHIVE — UNVERIFIED; sessiya sübutu, montaj edilməməsinin təsdiqi deyil] {x}" if isinstance(x, str) else x
            if tagged not in exp["archive_unverified"]:
                exp["archive_unverified"].append(tagged)
                n += 1
        exp["videos_not_edited"] = keep
        m["updated"] = time.strftime("%Y-%m-%d")
        f.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return n


def resolve_conflict(client: str, topic: str, resolution: str, by: str, rule_ids: list[str], veto: str = "istifadəçi geri qaytara bilər") -> bool:
    """Açıq ziddiyyəti `resolved` edir (qeyd silinmir; hal/həll/kim/tarix əlavə olunur)."""
    m = load(client)
    hit = False
    for c in m["conflicts"]:
        if isinstance(c, dict) and c.get("topic") == topic and c.get("status") == "open":
            c.update({"status": "resolved", "resolution": resolution, "resolved_by": by, "rule_ids": rule_ids, "veto": veto,
                      "resolved_on": time.strftime("%Y-%m-%d")})
            hit = True
    if hit:
        m["updated"] = time.strftime("%Y-%m-%d")
        path(client).write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return hit
