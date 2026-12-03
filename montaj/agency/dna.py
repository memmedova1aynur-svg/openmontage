"""Brand & Editing DNA Registry (Drive sənədi) → müştəri üzrə bölmələr; mövcud montaj profilləri ilə uyğunlaşdırma.

Control Center qaydası: "Təsdiqli seçimlər ilkin təkliflərdən üstündür". Registry v1 "ilkin iş standartıdır";
`templates/expert-reels/experts/<ad>.json` (istifadəçi təsdiqlərini daşıyır) və təsdiqlənmiş Error Library qaydaları ona görə üstündür.
Ziddiyyət görünəndə avtomatik həll edilmir — `brief` onu `conflicts` kimi göstərir.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from montaj.agency.names import canonical
from montaj.config import data_dir
from montaj.master.errorlib import active_rules, slug

EXPERTS = Path(__file__).resolve().parents[2] / "templates" / "expert-reels" / "experts"
# registry adı → montaj profil faylı (None: profil yoxdur)
PROFILE_OF = {
    "Sura Malik": "sura-malik", "Rəhimə Niyazlı": "rahime-niyazli", "Aynur Həkimova": "aynur-hakimova",
    "Nərgiz Məmmədova": "nargiz-mammadova", "Səidə Əliyeva": "saide-aliyeva", "Aytən Cəlilova": "aytan-calilova",
    "Lamiyə İsmayılova": "lamiye", "Xəyyam Həsənov": "xeyyam-hasanov", "Aygün Süleymanova": "aygun-suleymanova",
    "Xalidə Baycan": "xalide-baycan", "Nilufər Mehdiyeva": "nilufer-mehdiyeva", "DataClone": "data-clone-academy",
    "Günel Dəmirova": "gunel-damirova", "Murad Elxan": "murad-mirzayev", "Pikment": "pikment",
    "Aynur Məmmədova — Personal Brand": "aynur-mammadova-personal", "Company Brand": "company-brand",
}


NAME_MAP_FILE = Path(__file__).resolve().parent / "client_name_map.json"


def name_map() -> dict[str, dict[str, Any]]:
    """client_id əsaslı vahid ad xəritəsi (Kənan, Rəşad, Ülkər). {kanonik ad: qeyd}; dublikat yoxdur."""
    if not NAME_MAP_FILE.is_file():
        return {}
    d = json.loads(NAME_MAP_FILE.read_text(encoding="utf-8")).get("clients", {})
    return {v["canonical_name"]: {**v, "client_id": cid} for cid, v in d.items()}


def known_names() -> list[str]:
    """Management/routing ad siyahısı: registry adları + client_id xəritəsindəki adlar (təkrarsız)."""
    return list(dict.fromkeys([*PROFILE_OF, *name_map()]))


def profile_stem(name: str) -> str | None:
    if PROFILE_OF.get(name):
        return PROFILE_OF[name]
    v = name_map().get(name)
    return Path(v["profile_file"]).stem if v else None


def registry_path() -> Path:
    return data_dir() / "agency" / "dna_registry.md"


def parse_registry(text: str) -> dict[str, dict[str, str]]:
    """'# Ad' başlıqlı bölmələr; hər birində 'Brand DNA —' və 'Editing DNA —' abzasları."""
    out: dict[str, dict[str, str]] = {}
    cur: str | None = None
    for line in text.splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m and not m.group(1).startswith("AGENCY 2027"):
            cur = m.group(1)
            out[cur] = {"brand": "", "editing": ""}
            continue
        if cur and (m := re.match(r"^(Brand|Editing) DNA\s*—\s*(.+)$", line.strip())):
            out[cur]["brand" if m.group(1) == "Brand" else "editing"] = m.group(2).strip()
    return {k: v for k, v in out.items() if v["brand"] or v["editing"]}


def load_registry() -> dict[str, dict[str, str]]:
    p = registry_path()
    return parse_registry(p.read_text(encoding="utf-8")) if p.is_file() else {}


def find_clients(query: str, names: list[str]) -> list[str]:
    c = canonical(query)
    if c in names:                      # alias → düzgün ad (dəqiq uyğunluq)
        return [c]
    """Qovluq/ad → registry adları. Ən azı 3 hərfli ön söz uyğunluğu; bir neçə uyğunluq = qeyri-müəyyən (siyahı qaytarır)."""
    q = slug(query).split("-")[0]
    if len(q) < 3:
        return []
    return [n for n in names if slug(n).split("-")[0].startswith(q) or q.startswith(slug(n).split("-")[0])]


def profile(name: str) -> dict[str, Any] | None:
    key = profile_stem(name)
    f = EXPERTS / f"{key}.json" if key else None
    return json.loads(f.read_text(encoding="utf-8")) if f and f.is_file() else None


def brief(name: str) -> dict[str, Any]:
    name = canonical(name) or name
    """Montajdan əvvəl oxunan yığcam DNA: registry + profil + təsdiqlənmiş qaydalar + xəbərdarlıqlar."""
    reg = load_registry()
    sec = reg.get(name)
    prof = profile(name)
    warn: list[str] = []
    if not reg:
        warn.append("DNA registry yerli keşdə yoxdur — Drive-dan oxuyub `dna sync` ilə saxla.")
    elif sec is None:
        warn.append(f"'{name}' registry-də tapılmadı.")
    if prof is None:
        warn.append("Montaj profili yoxdur — rəng/şrift/üslub təsdiqlənməyib: yeni rəng, şrift, rebrend tətbiq etmə.")
    palette = (prof or {}).get("palette")
    fam = palette.get("family") if isinstance(palette, dict) else palette
    conflicts = []
    if sec and prof and fam and re.search(r"\b(krem|qırmızı|mavi|yaşıl|narıncı|bənövşəyi|qara|çəhrayı)\b", sec["editing"], re.IGNORECASE):
        conflicts.append(f"Registry rəng ifadəsi: «{sec['editing']}» ↔ profil rəng ailəsi: «{fam}». Təsdiqli profil üstündür; "
                         "registry rəngini yalnız istifadəçi təsdiqləsə tətbiq et.")
    return {"client": name, "brand_dna": (sec or {}).get("brand"), "editing_dna": (sec or {}).get("editing"),
            "profile_file": profile_stem(name), "profile_palette": fam, "profile_notes": (prof or {}).get("notes"),
            "error_library_rules": [e["rule"] for e in active_rules(name)], "conflicts": conflicts, "warnings": warn,
            "client_memory": _memory_summary(name), "provisional": [x for x in provisional() if x["client"] == "*" or name in x["client"]],
            "standards": standards(name), "profile_status": (prof or {}).get("status"),
            "precedence": "təsdiqli profil/qaydalar > registry v1 (ilkin standart)"}


def _memory_summary(name: str) -> dict[str, Any] | None:
    """Daimi müştəri yaddaşından: xülasə + istifadəçinin təsdiqlədiyi qaydalar + açıq ziddiyyətlər (avtomatik həll olunmur)."""
    from montaj.agency import clientmem

    if not clientmem.path(name).is_file():
        return None
    m = clientmem.load(name)
    return {**clientmem.summary(name),
            "confirmed_rules": [c["rule"] for c in m["corrections"] if isinstance(c, dict) and c.get("confidence") == "user_confirmed"],
            "open_conflicts_list": [{"topic": c.get("topic"), "note": c.get("note")} for c in m["conflicts"] if isinstance(c, dict) and c.get("status") == "open"],
            "open_items": m["open_items"]}


def provisional() -> list[dict[str, Any]]:
    """Agentin SEÇDİYİ, istifadəçi təsdiqləməmiş parametrlər (provisional) — təsdiqlənənədək ayrıca işarələnir."""
    return json.loads((Path(__file__).resolve().parent / "provisional.json").read_text(encoding="utf-8"))


def standards(name: str) -> dict[str, Any] | None:
    """Müştərinin AYRI saxlanan standartları (məs. Nərgiz: registry vizual kimliyi ↔ mövcud montaj profili). Avtomatik birləşdirilmir."""
    f = Path(__file__).resolve().parent / "standards" / f"{(profile_stem(name) or '')}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def coverage() -> dict[str, list[str]]:
    """Registry ↔ profil uyğunluq boşluqları (inteqrasiya hesabatı üçün)."""
    reg = set(load_registry()) or set(PROFILE_OF)
    have = {p.stem for p in EXPERTS.glob("*.json") if not p.stem.startswith("_")}
    mapped = {v for v in PROFILE_OF.values() if v}
    return {"registry_without_profile": sorted(n for n in reg if PROFILE_OF.get(n) is None),
            "profile_without_registry": sorted(have - mapped)}
