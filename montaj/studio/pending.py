"""Gözləyən (istifadəçi qərarı tələb edən) siyahı — layihəni dayandırmır. Dəyərləri BU MODUL təyin etmir.
Avtomatik: DNA çatışmazlıqları profile.production_gate-dən oxunur."""

from __future__ import annotations

from typing import Any

from montaj.studio import profile

FIXED = [
    {"id": "P1", "client": "Kənan Zərbiyev", "item": "Brand DNA + Editing DNA", "owner": "istifadəçi"},
    {"id": "P2", "client": "Rəşad Rəşidov", "item": "Brand DNA + Editing DNA", "owner": "istifadəçi"},
    {"id": "P3", "client": "Ülkər Rəşidova", "item": "Brand DNA + Editing DNA", "owner": "istifadəçi"},
    {"id": "P4", "client": "Nilufər Mehdiyeva", "item": "qiymət + Reels kvotası", "owner": "istifadəçi"},
    {"id": "P5", "client": "Səidə Əliyeva", "item": "hflip qərarı", "owner": "istifadəçi"},
    {"id": "P6", "client": "Ülkər Rəşidova", "item": "köhnə «paused» statusu (aylıq status qərarı)", "owner": "istifadəçi"},
]


def all_pending(clients: list[str] | None = None) -> list[dict[str, Any]]:
    out = [dict(p, auto=False, blocks_project=False) for p in FIXED]
    for c in clients or []:
        g = profile.production_gate(c)
        if not g["ok"] and not any(p["client"] == c and "DNA" in p["item"] for p in FIXED):
            out.append({"id": f"A-{profile.slug(c)}", "client": c, "item": "çatışan profil bölmələri: " + ", ".join(g["missing"]), "owner": "istifadəçi", "auto": True, "blocks_project": False})
    return out
