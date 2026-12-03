"""Editing Error Library: istifadəçinin hər düzəlişi 5 sahə ilə qeydə alınır; yalnız təsdiqlənmiş qaydalar tətbiq olunur.

Saxlama (repoda, yalnız qayda mətni — media, transkript və şəxsi məlumat YOX):
  montaj/editing_errors/general.json            — bütün müştərilərə aid qaydalar
  montaj/editing_errors/clients/<müştəri>.json  — konkret müştəriyə aid qaydalar

Təsdiq siyasəti (nəyin avtomatik tətbiq olunduğu):
  * `scope=client`, `source=user`  → dərhal `approved` (istifadəçi bu müştəri üçün özü dedi).
  * `scope=general`                → `pending`; yalnız istifadəçi "ümumi olsun" deyəndən sonra `approve`.
  * `source=qc` (özünün tapdığı)   → `pending`; fərziyyə daimi qayda olmur.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

from montaj.errors import UserError

TYPES = ("cut", "subtitle", "sync", "music", "color", "logic", "visual", "brand", "framing", "export", "other")
SCOPES = ("general", "client")
STATUSES = ("pending", "approved", "retired")


def root() -> Path:
    d = os.environ.get("MONTAJ_ERRORLIB_DIR")
    return Path(d) if d else Path(__file__).resolve().parent.parent / "editing_errors"


def _canon(client: str | None) -> str | None:
    """Alias → düzgün ad (geç import: agency.names bu modula baxır)."""
    try:
        from montaj.agency.names import canonical

        return canonical(client)
    except ImportError:
        return client


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name.replace("ı", "i").replace("İ", "i").replace("ə", "e").replace("Ə", "e"))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "client"


def _path(scope: str, client: str | None) -> Path:
    client = _canon(client)
    if scope == "general":
        return root() / "general.json"
    if not client:
        raise UserError("Müştəriyə aid qayda üçün müştəri adı lazımdır.", "--client verin.")
    return root() / "clients" / f"{slug(client)}.json"


def _load(p: Path) -> list[dict[str, Any]]:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save(p: Path, items: list[dict[str, Any]]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def add(*, type: str, cause: str, fix: str, rule: str, scope: str, client: str | None = None,
        source: str = "user", note: str = "") -> dict[str, Any]:
    if type not in TYPES:
        raise UserError(f"Naməlum səhv növü: {type}", "Növlər: " + ", ".join(TYPES))
    if scope not in SCOPES:
        raise UserError(f"Naməlum əhatə: {scope}", "general və ya client")
    for k, v in (("cause", cause), ("fix", fix), ("rule", rule)):
        if not v.strip():
            raise UserError(f"`{k}` boş ola bilməz.", "Beş sahənin hamısı doldurulmalıdır.")
    p = _path(scope, client)
    items = _load(p)
    status = "approved" if (scope == "client" and source == "user") else "pending"
    e = {"id": f"{'g' if scope == 'general' else 'c'}{len(items) + 1:03d}", "date": time.strftime("%Y-%m-%d"),
         "type": type, "cause": cause.strip(), "fix": fix.strip(), "rule": rule.strip(), "scope": scope,
         "client": client if scope == "client" else None, "source": source, "status": status, "note": note}
    items.append(e)
    _save(p, items)
    return e


def _set_status(eid: str, status: str, client: str | None) -> dict[str, Any]:
    scope = "general" if eid.startswith("g") else "client"
    p = _path(scope, client)
    items = _load(p)
    for e in items:
        if e["id"] == eid:
            e["status"] = status
            _save(p, items)
            return e
    raise UserError(f"Qayda tapılmadı: {eid}", "errors list ilə id-ni yoxlayın (müştəri qaydası üçün --client).")


def approve(eid: str, client: str | None = None) -> dict[str, Any]:
    return _set_status(eid, "approved", client)


def retire(eid: str, client: str | None = None) -> dict[str, Any]:
    return _set_status(eid, "retired", client)


def list_all(client: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
    client = _canon(client)
    out = _load(_path("general", None))
    if client:
        out += _load(_path("client", client))
    return [e for e in out if not status or e["status"] == status]


def active_rules(client: str | None = None) -> list[dict[str, Any]]:
    """Montajdan əvvəl oxunan siyahı: yalnız təsdiqlənmiş ümumi + bu müştərinin qaydaları."""
    return list_all(client, "approved")
