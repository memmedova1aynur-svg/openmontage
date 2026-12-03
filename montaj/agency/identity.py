"""Çəkiliş (shoot) identifikasiyası — müştəri ID + çəkiliş tarixi + Drive qovluq ID + fayl ID-ləri. Ad oxşarlığı HEÇ VAXT istifadə olunmur.

Hər çəkiliş `montaj/client_workspaces/<müştəri>/shoots.json`-da append-only qeyd olunur (yalnız istifadəçi/Management-in açıq qeydiyyatı ilə):
  shoot_id = SH-<client_id>-<YYYYMMDD>-<sha1(folder|sorted file ids)[:8]>
Qaydalar (kodla):
  1. müştəri reyestrdə olmalıdır; qovluq başqa müştəriyə (folder_map və ya başqa çəkiliş) aid ola bilməz;
  2. hər fayl ID-si bütün müştərilər üzrə YALNIZ BİR çəkilişə aid ola bilər (eyni fayl iki müştəriyə düşə bilməz);
  3. avtomatik yol YALNIZ shoot_date ≥ archive.CYCLE_START (2026-12-01) olan çəkilişlərə; köhnə (noyabr və s.) çəkilişlər `ARCHIVE` kimi qeyd oluna bilər, amma `auto_eligible=False` qalır;
     fayl Drive-a 01.12-dən sonra yüklənibsə belə, çəkiliş tarixi köhnədirsə yeni sayılmır (arxiv siyasəti);
  4. tapşırığın mənbə faylı bu müştərinin qeydiyyatlı çəkilişinə aid olmalı və Drive valideyni həmin çəkilişin qovluğu olmalıdır;
  5. mənbə faylı hazır olmalıdır (ölçü>0, video, MD5 var, son dəyişiklikdən ≥15 dəq) — yarımçıq yükləmə rədd olunur.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

from montaj.agency import archive, workspace
from montaj.agency.drive_flow import FlowError

SHOOTS = "shoots.json"
FOLDER_MAP = Path(__file__).resolve().parent / "folder_map.json"


class IdentityError(FlowError):
    pass


def _client(client: str) -> str:
    c = workspace.canonical(client) or client
    if not workspace.info(c):
        raise IdentityError(f"naməlum müştəri: {client}")
    return c


def shoot_id(client_id: str, shoot_date: str, folder_id: str, file_ids: list[str]) -> str:
    h = hashlib.sha1((folder_id + "|" + ",".join(sorted(file_ids))).encode()).hexdigest()[:8]
    return f"SH-{client_id}-{shoot_date.replace('-', '')}-{h}"


def _all() -> dict[str, dict[str, Any]]:
    """client -> shoots dict (bütün müştərilər)."""
    return {c: workspace.load(c, SHOOTS, {}) for c in workspace.registry()}


def _mapped_folder_client(folder_id: str) -> str | None:
    for f in json.loads(FOLDER_MAP.read_text(encoding="utf-8")).get("folders", []):
        if f["folder_id"] == folder_id:
            return f["client"]
    return None


def register(client: str, shoot_date: str, folder_id: str, files: list[dict[str, Any]], registered_by: str) -> dict[str, Any]:
    c = _client(client)
    if not registered_by.strip():
        raise IdentityError("qeydiyyatı kimin təsdiqlədiyi göstərilməlidir")
    try:
        dt.date.fromisoformat(shoot_date)
    except ValueError as e:
        raise IdentityError("shoot_date YYYY-MM-DD olmalıdır") from e
    ids = [f["id"] for f in files]
    if not ids or len(set(ids)) != len(ids):
        raise IdentityError("fayl ID-ləri boş və ya təkrar ola bilməz")
    mapped = _mapped_folder_client(folder_id)
    if mapped and mapped != c:
        raise IdentityError(f"bu qovluq «{mapped}» müştərisinə təsdiqlənib, «{c}»-ə yox")
    allshoots = _all()
    for oc, shoots in allshoots.items():
        for sid, s in shoots.items():
            if oc != c and s["folder_id"] == folder_id:
                raise IdentityError(f"bu qovluq artıq «{oc}» çəkilişinə qeyd olunub ({sid})")
            clash = set(ids) & {x["id"] for x in s["files"]}
            if clash and not (oc == c and s["folder_id"] == folder_id and s["shoot_date"] == shoot_date):
                raise IdentityError(f"fayl ID(lər)i artıq başqa çəkilişə aiddir: {sorted(clash)[:3]} ({oc}/{sid})")
    cid = workspace.registry()[c]["client_id"]
    sid = shoot_id(cid, shoot_date, folder_id, ids)
    mine = allshoots[c]
    if sid in mine:
        return {"registered": False, "shoot_id": sid, "reason": "bu çəkiliş artıq qeyddədir"}
    eligible = shoot_date >= archive.CYCLE_START
    mine[sid] = {"shoot_id": sid, "client": c, "client_id": cid, "shoot_date": shoot_date, "folder_id": folder_id, "registered_by": registered_by,
                 "files": [{"id": f["id"], "name": f.get("name", "")} for f in files],
                 "auto_eligible": eligible, "status": "NEW" if eligible else archive.ARCHIVE}
    workspace.save(c, SHOOTS, mine)
    return {"registered": True, "shoot_id": sid, "auto_eligible": eligible}


def registered_folders() -> list[str]:
    """Qeydiyyatlı çəkiliş qovluqlarının Drive ID-ləri (bütün müştərilər üzrə)."""
    return sorted({s["folder_id"] for shoots in _all().values() for s in shoots.values()})


def owner_of(file_id: str) -> dict[str, Any] | None:
    for shoots in _all().values():
        for s in shoots.values():
            if any(f["id"] == file_id for f in s["files"]):
                return s
    return None


def source_ready(meta: dict[str, Any], shoot: dict[str, Any], now: dt.datetime | None = None) -> tuple[bool, str]:
    """Drive metadatası: valideyn = çəkiliş qovluğu, MD5 var, yükləmə tamamdır (ölçü/video/15 dəq)."""
    if shoot["folder_id"] not in (meta.get("parents") or []):
        return False, "fayl çəkilişin qeydiyyatlı qovluğunda deyil (yanlış mənbə)"
    if not meta.get("md5Checksum"):
        return False, "MD5 yoxdur (yükləmə tamam deyil)"
    ok, why = archive.upload_complete({"fileSize": meta.get("size") or meta.get("fileSize"), "mimeType": meta.get("mimeType"),
                                       "modifiedTime": meta.get("modifiedTime"), "createdTime": meta.get("createdTime")}, now)
    return ok, why


def check_task(client: str, task: dict[str, Any], meta: dict[str, Any] | None = None, now: dt.datetime | None = None) -> tuple[bool, str]:
    """Tapşırıq bu müştərinin icazəli, yeni, hazır çəkilişinə aiddirmi? (ad oxşarlığı yoxdur — yalnız ID-lər)."""
    c = _client(client)
    if task.get("client") not in (None, c):
        return False, "tapşırığın müştərisi uyğun gəlmir"
    sid = task.get("source_file_id")
    s = owner_of(sid) if sid else None
    if not s:
        return False, "mənbə fayl heç bir qeydiyyatlı çəkilişə aid deyil"
    if s["client"] != c:
        return False, f"mənbə fayl «{s['client']}» müştərisinə aiddir — yanlış müştəri"
    if not s["auto_eligible"]:
        return False, "çəkiliş tarixi 01.12.2026-dan əvvəldir (ARCHIVE) — avtomatik yola düşmür"
    if meta is None:
        return False, "Drive metadatası yoxlanmayıb"
    return source_ready(meta, s, now)


def sync(client: str, shoot_date: str, folder_id: str, files: list[dict[str, Any]], registered_by: str) -> dict[str, Any]:
    """Eyni (müştəri, qovluq, tarix) çəkilişinə yeni fayllar əlavə edir (append-only); çəkiliş yoxdursa qeydiyyatdan keçirir. shoot_id sabit qalır."""
    c = _client(client)
    mine = _all()[c]
    cur = next((s for s in mine.values() if s["folder_id"] == folder_id and s["shoot_date"] == shoot_date), None)
    if not cur:
        return register(c, shoot_date, folder_id, files, registered_by)
    known = {f["id"] for f in cur["files"]}
    new = [f for f in files if f["id"] not in known]
    for oc, shoots in _all().items():
        for x in shoots.values():
            if x is not cur and {f["id"] for f in new} & {f["id"] for f in x["files"]}:
                raise IdentityError(f"fayl ID(lər)i başqa çəkilişə aiddir ({oc}/{x['shoot_id']})")
    if new:
        cur["files"] += [{"id": f["id"], "name": f.get("name", "")} for f in new]
        workspace.save(c, SHOOTS, mine)
    return {"registered": False, "shoot_id": cur["shoot_id"], "added_files": len(new)}
