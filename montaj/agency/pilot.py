"""Pilot montaja TEXNİKİ HAZIRLIQ yoxlaması (real montaj DEYİL — ayrıca istifadəçi icazəsi tələb olunur).

Yoxlayır: arxiv/yeni təsnifat (archive.classify), müştəri təsdiqi, icazə (direct_ids), alətlər (ffmpeg/node/whisper), disk, fayla giriş yolu
(Drive API token / konnektor limiti), müştəri qaydaları (precedence + Error Library + prevention). Orijinala toxunmur, heç nə endirmir/işləmir.
"""

from __future__ import annotations

import os
import shutil
from typing import Any

from montaj.agency import archive, gdrive_transfer, precedence, prevention, tasks

CONNECTOR_DOWNLOAD_LIMIT = 10 * 1024 * 1024


def readiness(file_meta: dict[str, Any], folders: dict[str, dict[str, Any]], client: str, *, direct_ids: list[str] | None = None,
              reports: list[tuple[str, str]] | None = None, now: Any = None) -> dict[str, Any]:
    names = list(tasks.dna.PROFILE_OF)
    res = tasks.resolve_folder(file_meta["parentId"], folders, names)
    states = tasks.id_states(reports or [])
    cl = archive.classify(file_meta, authorized=file_meta["id"] in (direct_ids or []), state=tasks.file_state(file_meta["id"], states),
                          client_confirmed=res["how"] == "confirmed_map" and res["client"] == client, now=now)
    size = int(file_meta.get("fileSize") or 0)
    tools = {"ffmpeg": bool(shutil.which("ffmpeg")), "node": bool(shutil.which("node")), "ffprobe": bool(shutil.which("ffprobe"))}
    try:
        from montaj import transcribe

        tools["whisper"] = bool(transcribe.available()["installed"])
    except Exception:  # noqa: BLE001
        tools["whisper"] = False
    free = shutil.disk_usage("/tmp").free
    token = bool(os.environ.get("GDRIVE_ACCESS_TOKEN") or os.environ.get("GDRIVE_PROXY_INJECTED") == "1")
    access = {"drive_api_token": token, "connector_download_ok": size <= CONNECTOR_DOWNLOAD_LIMIT, "public_link_used": False,
              "streaming_resumable_client": hasattr(gdrive_transfer, "download")}
    ready_access = token or access["connector_download_ok"]
    eff = precedence.effective(client)
    blockers = []
    if not cl["executable"]:
        blockers.append(f"icazə yoxdur: sinif {cl['cls']} — real montaj üçün istifadəçinin konkret fayl ID-si ilə ayrıca göstərişi lazımdır")
    if not ready_access:
        blockers.append(f"fayla giriş yolu yoxdur: konnektor {size / 1e6:.1f} MB faylı endirmir (limit 10 MB), Drive API tokeni yoxdur")
    if free < 3 * size:
        blockers.append("disk yeri çatmır")
    if not all(tools.values()):
        blockers.append("alət çatışmır: " + ", ".join(k for k, v in tools.items() if not v))
    return {"file_id": file_meta["id"], "client": client, "size": size, "classification": cl, "folder_resolution": res["how"], "tools": tools,
            "disk_free_gb": round(free / 1e9, 1), "access": access, "effective_rules": {t: r["winner"]["value"] for t, r in eff.items() if r["winner"]["level"] <= 2},
            "prevention_checks": [e["id"] for e in prevention.applicable(client) if e["status"] == "automated"],
            "technically_ready": not [b for b in blockers if not b.startswith("icazə")], "blockers": blockers,
            "originals": "toxunulmaz (yalnız oxuma kopyası; Drive-da dəyişiklik yoxdur)", "next": "istifadəçinin ayrıca icazəsi + fayla giriş"}
