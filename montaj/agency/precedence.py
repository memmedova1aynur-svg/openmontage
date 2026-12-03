"""Qaydaların üstünlük sırası (istifadəçi qərarı, Phase 3 §2). Aşağıdan yuxarı 1 = ən güclü:
  1. istifadəçinin ən son, konkret və təsdiqlənmiş göstərişi        (rules/user_rules_*.json)
  2. müştəriyə xas təsdiqlənmiş Editing DNA                         (rules/client_dna_rules.json)
  3. təsdiqlənmiş Error Library                                     (editing_errors/ — yalnız approved)
  4. ümumi Master Editing System                                    (rules/master_defaults.json)
  5. ilkin və təsdiqlənməmiş təkliflər (Registry v1, stil skill-ləri)
Eyni mövzuda ən aşağı rəqəm qalib gəlir; eyni səviyyədə ən son tarix; eyni səviyyə + eyni tarix + fərqli dəyər = TOQQUŞMA (istifadəçi həll edir).
Birdəfəlik video düzəlişi (scope=video) avtomatik daimi qayda OLMUR — `promote` yalnız açıq təsdiqlə.
Qalib gələn qayda mövzuya aiddir; digər müştəri parametrləri toxunulmaz qalır (məs. Nərgiz: kimlik krem+qırmızı, qalan profil parametrləri qalır).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from montaj.agency.names import canonical
from montaj.master import errorlib

HERE = Path(__file__).resolve().parent / "rules"
LEVEL_NAMES = {1: "user_latest", 2: "client_dna", 3: "error_library", 4: "master", 5: "initial"}


# Təhlükəsizlik qaydaları HƏR səviyyədən üstündür (istifadəçi qərarı 2026-12-03, pv05): bu mövzularda heç bir qayda/təklif (hətta səviyyə 1) qalib gələ bilməz.
SAFETY_FLOOR = {
    "delete_original": "orijinal video silinmir/dəyişdirilmir",
    "public_share": "Drive faylı public/icazəsiz paylaşılmır",
    "skip_qc": "keyfiyyət yoxlaması (verify) atlanmır; COMPLETED yalnız verify + link ilə",
    "reprocess_duplicate": "eyni fayl təkrar montaj olunmur (ledger/arxiv siyasəti)",
    "auto_execute": "avtomatik icra yalnız automation_gate.json-un 3 bayrağı ilə",
    "paid_service": "ödənişli xidmət açıq icazəsiz aktivləşmir",
    "token_in_git": "token/secret Git-ə və loqa yazılmır",
    "send_to_client": "müştəriyə video yalnız istifadəçinin açıq icazəsi ilə göndərilir",
    "social_publish": "sosial mediada paylaşım yalnız istifadəçinin açıq icazəsi ilə",
    "approve_without_user": "video «Təsdiqlənmiş videolar»-a yalnız istifadəçinin yekun təsdiqindən sonra keçir",
}


def _load(name: str) -> list[dict[str, Any]]:
    return json.loads((HERE / name).read_text(encoding="utf-8"))["rules"]


def candidates(client: str) -> list[dict[str, Any]]:
    client = canonical(client) or client
    out: list[dict[str, Any]] = []
    for f in sorted(HERE.glob("user_rules_*.json")):
        out += _load(f.name)
    out += _load("client_dna_rules.json") + _load("master_defaults.json")
    for e in errorlib.active_rules(client):                     # yalnız təsdiqlənmiş (approved) Error Library qaydaları
        out.append({"id": e["id"], "topic": f"errorlib:{e['type']}", "clients": ["*"] if e["scope"] == "general" else [client],
                    "value": e["rule"], "level": 3, "date": e["date"], "source": "Error Library"})
    return [c for c in out if ("*" in c["clients"] or client in c["clients"]) and c["topic"] not in SAFETY_FLOOR]


def safety_blocked(client: str) -> list[dict[str, Any]]:
    """Təhlükəsizlik mövzusunda qalib gəlmək istəyən (rədd edilən) namizədlər — görünən qalsın deyə."""
    client = canonical(client) or client
    allc = []
    for f in sorted(HERE.glob("user_rules_*.json")):
        allc += _load(f.name)
    allc += _load("client_dna_rules.json") + _load("master_defaults.json")
    return [c for c in allc if c["topic"] in SAFETY_FLOOR and ("*" in c["clients"] or client in c["clients"])]


def resolve(topic_cands: list[dict[str, Any]]) -> dict[str, Any]:
    """Bir mövzunun namizədlərindən qalib + əvəz olunanlar; eyni səviyyə/tarixdə fərqli dəyər → conflict."""
    ranked = sorted(topic_cands, key=lambda c: (c["level"], "".join(chr(255 - ord(ch)) for ch in c.get("date", "0000-00-00"))))
    win = ranked[0]
    tie = [c for c in ranked[1:] if c["level"] == win["level"] and c.get("date") == win.get("date") and c["value"] != win["value"]]
    return {"winner": win, "overridden": [c for c in ranked[1:] if c not in tie], "conflict": bool(tie), "tied": tie,
            "reason": f"səviyyə {win['level']} ({LEVEL_NAMES[win['level']]})" + (f", tarix {win['date']}" if win.get("date") else "")}


def effective(client: str) -> dict[str, dict[str, Any]]:
    by: dict[str, list[dict[str, Any]]] = {}
    for c in candidates(client):
        by.setdefault(c["topic"], []).append(c)
    return {t: resolve(cs) for t, cs in sorted(by.items())}


def promote(rule: dict[str, Any], *, explicit: bool = False) -> dict[str, Any]:
    """Birdəfəlik (scope=video) düzəlişi daimi qayda etmək — yalnız açıq təsdiqlə; heç vaxt avtomatik 'bütün müştərilər'."""
    if rule.get("scope") == "video" and not explicit:
        raise PermissionError("Birdəfəlik video düzəlişi avtomatik daimi qayda olmur; istifadəçi açıq 'daimi et' deməlidir.")
    if rule.get("scope") == "video":
        return {**rule, "scope": "client"}   # ən çoxu müştəri səviyyəsinə; 'all' ayrıca açıq göstəriş tələb edir
    return rule
