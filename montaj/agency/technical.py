"""Texniki sınaq sessiya/triggerlərinin real müştəri işindən təcridi (technical.json). Heç nə silinmir."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PATH = Path(__file__).resolve().parent / "technical.json"


def load() -> dict[str, Any]:
    return json.loads(PATH.read_text(encoding="utf-8"))


def is_technical(object_id: str | None) -> bool:
    d = load()
    return bool(object_id) and (object_id in d["sessions"] or object_id in d["triggers"])


def active_technical_triggers(listed: list[dict[str, Any]]) -> list[str]:
    """list_triggers nəticəsindən (id, enabled) — texniki triggerlərdən hələ aktiv olanlar (boş olmalıdır)."""
    d = load()["triggers"]
    return [t["id"] for t in listed if t.get("id") in d and t.get("enabled")]
