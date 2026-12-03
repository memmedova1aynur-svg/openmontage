"""Müştəri adlarının standartlaşdırılması: `canonical(ad)` hər yazılışı düzgün ada çevirir (alias yalnız tanımaq üçündür)."""

from __future__ import annotations

import json
from pathlib import Path

from montaj.master.errorlib import slug

_F = Path(__file__).resolve().parent / "aliases.json"


def _table() -> dict[str, str]:
    d = json.loads(_F.read_text(encoding="utf-8"))["canonical"]
    out: dict[str, str] = {}
    for canon, aliases in d.items():
        out[slug(canon)] = canon
        for a in aliases:
            out[slug(a)] = canon
    return out


def canonical(name: str | None) -> str | None:
    if not name:
        return name
    return _table().get(slug(name), name)


def is_alias(name: str) -> bool:
    c = canonical(name)
    return c != name
