"""Montaj tapşırıqlarının aşkarı və təkrarın qarşısı.

Mənbə sırası: (1) Daily Reports-da Management/Strategy hesabatındakı Creative Production tapşırıqları (agent oxuyur);
(2) ehtiyat — müştəri qovluqlarında hələ işlənməmiş video. (2) yalnız NAMİZƏD verir (status PENDING) — özü montaj başlatmır.
Təkrar: tapşırıq ID-si (müştəri + mənbə fayl kodları) əvvəlki hesabatlarda və ya reyestrdə varsa — dublikat.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from montaj.agency import dna
from montaj.master.errorlib import slug

DONE_MARK = "✅"


def task_id(date: str, client: str, source_ids: list[str]) -> str:
    h = hashlib.sha1("|".join(sorted(source_ids)).encode()).hexdigest()[:6]
    return f"CP-{date.replace('-', '')}-{slug(client)[:18]}-{h}"


def seen_ids(reports_text: str) -> set[str]:
    """Əvvəlki hesabat mətnindən Drive fayl kodları (≥20 simvol) — 'artıq hesabatda var'."""
    return set(re.findall(r"[A-Za-z0-9_-]{25,}", reports_text))


def scan(files: list[dict[str, Any]], folders: dict[str, str], names: list[str], done_ids: set[str] | None = None,
         reported_text: str = "") -> list[dict[str, Any]]:
    """files: Drive video faylları (id, title, parentId, createdTime); folders: qovluq id → ad.
    Qaytarır: qovluq üzrə namizədlər (status, müştəri uyğunluğu, yeni/işlənmiş fayl sayı)."""
    done = (done_ids or set()) | seen_ids(reported_text)
    by: dict[str, list[dict[str, Any]]] = {}
    for f in files:
        by.setdefault(f["parentId"], []).append(f)
    out = []
    for pid, fs in by.items():
        title = folders.get(pid, pid)
        new = [f for f in fs if f["id"] not in done]
        cands = dna.find_clients(title, names)
        out.append({"folder_id": pid, "folder": title, "client_candidates": cands,
                    "client": cands[0] if len(cands) == 1 else None,
                    "marked_done_by_user": DONE_MARK in title, "total": len(fs), "new": len(new),
                    "new_ids": [f["id"] for f in new], "newest": max(f["createdTime"] for f in fs),
                    "status": "PENDING" if new and DONE_MARK not in title else ("DUPLICATE" if not new else "MARKED_DONE")})
    return sorted(out, key=lambda r: r["newest"], reverse=True)
