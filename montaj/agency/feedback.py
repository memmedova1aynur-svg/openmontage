"""Düzəliş (feedback) sistemi — üç kateqoriya:

  GLOBAL RULE — bütün müştərilər üçün; yalnız istifadəçi «ümumi olsun» deyəndə `approved` (əvvəl `pending`).
  CLIENT RULE — yalnız konkret müştəri üçün daimi qayda (istifadəçi demişsə dərhal `approved`).
  VIDEO RULE  — yalnız konkret video (mənbə fayl ID) üçün; heç vaxt avtomatik daimi/ümumi olmur.
Kateqoriya göstərilməyibsə defolt VIDEO RULE (birdəfəlik düzəliş daimiləşmir — Phase 3 qaydası).
İlk montajda düzgün nəticə üçün: `rules_for(client, file_id)` montajdan əvvəl oxunur; üstünlük VIDEO > CLIENT > GLOBAL (precedence.py ilə uyğun).
"""

from __future__ import annotations

import time
from typing import Any

from montaj.agency import workspace
from montaj.errors import UserError
from montaj.master import errorlib

CATEGORIES = ("GLOBAL RULE", "CLIENT RULE", "VIDEO RULE")


def record(*, category: str | None, client: str, type: str, cause: str, fix: str, rule: str,
           source_file_id: str = "", source: str = "user") -> dict[str, Any]:
    cat = category or "VIDEO RULE"
    if cat not in CATEGORIES:
        raise UserError(f"Kateqoriya etibarsızdır: {cat}", ", ".join(CATEGORIES))
    if cat == "GLOBAL RULE":
        return {"category": cat, **errorlib.add(type=type, cause=cause, fix=fix, rule=rule, scope="general", source=source)}
    if cat == "CLIENT RULE":
        return {"category": cat, **errorlib.add(type=type, cause=cause, fix=fix, rule=rule, scope="client", client=client, source=source)}
    if not source_file_id:
        raise UserError("VIDEO RULE üçün mənbə fayl ID lazımdır.")
    if type not in errorlib.TYPES:
        raise UserError(f"Naməlum səhv növü: {type}", ", ".join(errorlib.TYPES))
    items = workspace.load(client, "video_rules.json", [])
    e = {"id": f"v{len(items) + 1:03d}", "category": cat, "date": time.strftime("%Y-%m-%d"), "source_file_id": source_file_id,
         "type": type, "cause": cause, "fix": fix, "rule": rule, "source": source, "status": "approved", "promoted_to": None}
    items.append(e)
    workspace.save(client, "video_rules.json", items)
    return e


def promote(client: str, rule_id: str, to: str) -> dict[str, Any]:
    """VIDEO RULE → CLIENT/GLOBAL YALNIZ istifadəçinin açıq qərarı ilə (to='client'|'global'); GLOBAL yenə `pending` düşür."""
    items = workspace.load(client, "video_rules.json", [])
    for e in items:
        if e["id"] == rule_id:
            new = record(category="CLIENT RULE" if to == "client" else "GLOBAL RULE", client=client, type=e["type"], cause=e["cause"],
                         fix=e["fix"], rule=e["rule"], source="user")
            e["promoted_to"] = f"{to}:{new['id']}"
            workspace.save(client, "video_rules.json", items)
            return new
    raise UserError(f"VIDEO RULE tapılmadı: {rule_id}")


def rules_for(client: str, source_file_id: str = "") -> list[dict[str, Any]]:
    """Montajdan əvvəl: təsdiqlənmiş qaydalar, üstünlük sırası ilə (VIDEO → CLIENT → GLOBAL)."""
    out = [{"category": "VIDEO RULE", **r} for r in workspace.load(client, "video_rules.json", [])
           if r["status"] == "approved" and r["source_file_id"] == source_file_id and source_file_id]
    cl = [r for r in errorlib.active_rules(client) if r["scope"] == "client"]
    gl = [r for r in errorlib.active_rules(client) if r["scope"] == "general"]
    return out + [{"category": "CLIENT RULE", **r} for r in cl] + [{"category": "GLOBAL RULE", **r} for r in gl]
