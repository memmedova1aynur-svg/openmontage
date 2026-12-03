"""«Yeni çəkilişlər» vahid giriş qovluğu (AGENCY 2027 daxilində). Yalnız bu qovluq və qeydiyyatlı çəkiliş qovluqları yoxlanılır (bütün Drive deyil).

Qovluq adı: `Müştəri — Çəkiliş DD.MM.YY` (01.12.2026 daxil və sonrası). Əvvəl mövcud uyğun qovluq axtarılır; yoxdursa yaradılır (təkrar yaradılmır).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PATH = Path(__file__).resolve().parent / "intake_folder.json"
NAME = "Yeni çəkilişlər"
AGENCY_FOLDER = "1P_90c2rXLnUSFp0boNQMZwUYDbvawREV"


def load() -> dict[str, Any]:
    return json.loads(PATH.read_text(encoding="utf-8")) if PATH.exists() else {}


def folder_id() -> str | None:
    return load().get("folder_id")


def save(fid: str, created: bool, by: str) -> None:
    PATH.write_text(json.dumps({"folder_id": fid, "name": NAME, "parent": AGENCY_FOLDER, "created_by_system": created, "confirmed_by": by,
                                "url": f"https://drive.google.com/drive/folders/{fid}",
                                "naming": "Müştəri — Çəkiliş DD.MM.YY", "start_date": "2026-12-01"}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def find_existing(ops: Any) -> list[dict[str, Any]]:
    """Mövcud uyğun qovluqlar: AGENCY 2027 daxilində və Drive-da dəqiq adla (yalnız oxuma)."""
    inside = [f for f in ops.children(AGENCY_FOLDER) if f["mimeType"].endswith("folder") and f["name"].strip().lower() in (NAME.lower(), "yeni çəkiliş", "yeni cekilisler")]
    return inside


def ensure(ops: Any, by: str) -> dict[str, Any]:
    """Qeyd olunmuş qovluq varsa onu qaytarır; yoxsa mövcud uyğunu tapır; yoxsa YENİ yaradır."""
    cur = folder_id()
    if cur:
        return {"id": cur, "created": False, "source": "registered"}
    found = find_existing(ops)
    if found:
        save(found[0]["id"], False, by)
        return {"id": found[0]["id"], "created": False, "source": "existing", "duplicates": len(found) - 1}
    f = ops.ensure_folder(AGENCY_FOLDER, NAME)
    save(f["id"], f["created"], by)
    return {"id": f["id"], "created": f["created"], "source": "created"}


def scan_targets(ops: Any, registered_shoot_folders: list[str]) -> list[dict[str, Any]]:
    """Yoxlanacaq qovluqlar: giriş qovluğunun alt-qovluqları + qeydiyyatlı çəkiliş qovluqları (ID ilə). Bütün Drive axtarılmır."""
    out: dict[str, dict[str, Any]] = {}
    fid = folder_id()
    if fid:
        for f in ops.children(fid):
            if f["mimeType"].endswith("folder"):
                out[f["id"]] = f
    for rid in registered_shoot_folders:
        if rid not in out:
            m = ops.file_meta(rid)
            if m:
                out[rid] = {"id": rid, "name": m.get("name", ""), "ownedByMe": m.get("ownedByMe", False), "mimeType": m.get("mimeType", "")}
    return list(out.values())
