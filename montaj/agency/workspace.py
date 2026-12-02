"""Müştəri iş mühiti: client_id, daimi profil, yaddaş, MÖVCUD Claude Code söhbəti və müştərinin fərdi tapşırıq növbəsi/tarixçəsi.

Müştərilər bir-birinə qarışmır: hər müştərinin növbəsi `montaj/client_workspaces/<slug>/queue.json`-dadır (gitdə saxlanır — konteyner silinəndə itmir).
Söhbətlər birləşdirilmir; `clients.json` yalnız hansı müştərinin hansı mövcud söhbətə uyğun olduğunu göstərir.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from montaj.agency.names import canonical
from montaj.master.errorlib import slug

ROOT = Path(__file__).resolve().parents[1] / "client_workspaces"


def root() -> Path:
    d = os.environ.get("MONTAJ_WORKSPACES_DIR")
    return Path(d) if d else ROOT


def registry() -> dict[str, dict[str, Any]]:
    return json.loads((ROOT / "clients.json").read_text(encoding="utf-8"))["clients"]


def info(client: str) -> dict[str, Any] | None:
    c = canonical(client) or client
    return registry().get(c)


def _dir(client: str) -> Path:
    i = info(client)
    return root() / (i["slug"] if i else slug(client))


def load(client: str, name: str, default: Any) -> Any:
    try:
        return json.loads((_dir(client) / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save(client: str, name: str, data: Any) -> None:
    d = _dir(client)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / (name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, d / name)


def all_tasks() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for c in registry():
        out += load(c, "queue.json", [])
    return out


def readiness() -> list[dict[str, str | None]]:
    """Müştəri ↔ sessiya reyestri: hansı sessiya bağlantıya hazırdır (VERIFIED), hansı əlavə təsdiq/rejim dəyişikliyi tələb edir."""
    return [{"client": c, "session_id": v.get("session_id"), "mode": v.get("session_permission_mode"), "connection": v.get("session_connection"),
             "link_status": v.get("link_status", "UNVERIFIED — sessiya tapılmayıb" if not v.get("session_id") else "UNVERIFIED")}
            for c, v in registry().items()]


def instagram() -> dict[str, Any]:
    return json.loads((ROOT / "instagram_registry.json").read_text(encoding="utf-8"))


def scope_of(client: str) -> str | None:
    """Müştərinin Instagram reyestrindəki xidmət statusu (confirmed/unconfirmed/shoot_montage_only); reyestrdə yoxdursa None."""
    c = canonical(client) or client
    for p in instagram()["profiles"]:
        if p["workspace_client"] == c or p["name"] == c:
            return p["service_scope"]
    return None


def compare() -> dict[str, list[str]]:
    """Müştəri–sessiya reyestri ↔ Instagram reyestri."""
    ig = instagram()["profiles"]
    reg = registry()
    linked = {p["workspace_client"] for p in ig if p["workspace_client"]}
    return {
        "instagram_without_workspace": [p["name"] for p in ig if not p["workspace_client"] or p["workspace_client"] not in reg],
        "workspace_not_in_instagram": [c for c in reg if c not in linked],
        "name_differs": [f"{p['name']} ↔ {p['workspace_client']}" for p in ig if p["workspace_client"] and p["workspace_client"] != p["name"]],
        "no_session": [c for c, v in reg.items() if not v.get("session_id")],
        "unconfirmed_service": [p["name"] for p in ig if p["service_scope"] == "unconfirmed"],
    }
