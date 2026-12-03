"""Müştəri üzrə avtomatik icraya hazırlıq: identifikasiya + texniki bağlantı təsdiqlənməyibsə avtomatik icra BLOKLANIR (səbəblərlə).

Yoxlananlar (hamısı kodla, ad oxşarlığı yox): xidmət reyestrində aktiv status + Montaj xidməti paketdə, client_id, Drive qovluq xəritəsi
(təhvil + _exchange), sessiya identifikasiyası (identity_status), sessiya bağlantısı (link_status VERIFIED), texniki sessiya deyil.
Bu modul heç nəyi dəyişmir və heç vaxt «VERIFIED» yazmır.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from montaj.agency import clientmem, services, technical, workspace
from montaj.agency import drive_flow as df

CLIENTS = Path(__file__).resolve().parents[1] / "client_workspaces" / "clients.json"


def _ws(client: str) -> dict[str, Any]:
    return workspace.registry().get(client, {})


def check(client: str, month: str | None = None) -> dict[str, Any]:
    d = services.load()
    month = month or services.current_month()
    blockers: list[str] = []
    c = d["clients"].get(client)
    if not c:
        return {"client": client, "ready": False, "blockers": ["xidmət reyestrində yoxdur"]}
    t = services.terms_for(client, month, d)
    if t["status"] != "ACTIVE":
        blockers.append(f"status {t['status']} (aktiv müştəri deyil)")
    if not t["package"]:
        blockers.append("təsdiqlənmiş paket yoxdur (fərdi/daxili qaydalar sonradan müəyyənləşir)")
    elif not services.is_service_allowed(client, "Montaj", month, d)[0]:
        blockers.append("Montaj xidməti paketə daxil deyil")
    w = _ws(client)
    if not (c.get("client_id") and w.get("client_id")):
        blockers.append("client_id yoxdur")
    fl = workspace.load(client, df.FOLDERS, {}) if w else {}
    if not fl.get("delivery"):
        blockers.append("təhvil (Edited Reels) qovluğu qeydə alınmayıb")
    if not fl.get("exchange"):
        blockers.append("_exchange qovluğu qeydə alınmayıb")
    sid = w.get("session_id")
    if not sid:
        blockers.append("müştəri sessiyası yoxdur")
    elif technical.is_technical(sid):
        blockers.append("sessiya texniki sınaq sessiyasıdır")
    else:
        if w.get("identity_status", "CONFIRMED") != "CONFIRMED":
            blockers.append(f"sessiya identifikasiyası təsdiqlənməyib ({w['identity_status']})")
        if not str(w.get("link_status", "")).startswith("VERIFIED"):
            blockers.append("sessiya texniki bağlantısı təsdiqlənməyib (link_status VERIFIED deyil)")
    return {"client": client, "client_id": c.get("client_id"), "ready": not blockers, "blockers": blockers}


def creative(client: str) -> dict[str, Any]:
    """YARADICI hazırlıq (texniki hazırlıqdan AYRI): Brand/Editing DNA. Çatışması sessiya/texniki hazırlığı bloklamır,
    lakin DNA tələb edən istehsalat tapşırıqları (package_tasks, Management routing) bloklanır."""
    try:
        dna_ = clientmem.load(client).get("registry_dna") or {}
    except Exception:  # noqa: BLE001 — yaddaş faylı yoxdursa DNA yoxdur sayılır
        dna_ = {}
    missing = [k for k, lbl in (("brand", "Brand DNA"), ("editing", "Editing DNA")) if not (dna_.get(k) or "").strip()]
    return {"client": client, "complete": not missing, "missing": missing, "missing_labels": [{"brand": "Brand DNA", "editing": "Editing DNA"}[k] for k in missing]}


def all_clients(month: str | None = None) -> list[dict[str, Any]]:
    return [check(n, month) for n in services.load()["clients"]]
