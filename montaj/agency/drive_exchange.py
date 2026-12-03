"""Sessiyalararası tapşırıq/nəticə mübadiləsi — Drive-əsaslı (yerli fayl kilidinə bağlı DEYİL).

Hər müştərinin `Creative Production Output/<müştəri>/_exchange/` qovluğu var. Yalnız YENİ fayl yaradılır (üzərinə yazma/silmə/paylaşma yoxdur):
  task_<id>.json    — tapşırıq (mənbə fayl ID, növ, prioritet; sirr yoxdur)
  claim_<id>__<agent>__<nonce>.json — agent götürdü. Drive atomik "yoxdursa yarat" vermir → qalib = ən erkən createdTime (bərabərdirsə ən kiçik ID);
                                      agent öz iddiasından sonra siyahını yenidən oxuyur və itirdisə dayanır.
  result_<id>.json  — nəticə: Drive fayl ID + MD5. Oxuyan tərəf nəticəni Drive-dan yenidən doğrulayır: fayl mövcuddur, MD5 uyğundur,
                      valideyni məhz BU müştərinin təhvil qovluğudur (başqa müştəriyə yönləndirmə rədd olunur).
Ayrı Claude Code sessiyaları eyni Drive qovluğunu oxuduğu üçün növbə və nəticələr konteynerdən asılı olmadan əlçatandır.
"""

from __future__ import annotations

import json
import secrets
import time
from typing import Any

import requests

from montaj.agency import drive_flow as df
from montaj.agency import gdrive_transfer as gt
from montaj.agency import workspace

OUTPUT_ROOT = "1FN8Fyrv2mkO5GvnHRUYkwYAco_C2OyHj"   # Creative Production Output (MONTAJ_QAYDALARI §7)
EDITED = "Edited Reels"
EXCHANGE = "_exchange"


def _q(parent: str, extra: str = "") -> dict[str, Any]:
    r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files", headers=gt._headers(), timeout=30,
                                       params={"q": f"'{parent}' in parents and trashed = false{extra}", "pageSize": 200, "supportsAllDrives": "true",
                                               "includeItemsFromAllDrives": "true", "orderBy": "createdTime",
                                               "fields": "files(id,name,mimeType,createdTime,md5Checksum,parents,webViewLink)"}))
    if r.status_code != 200:
        raise df.FlowError(f"Drive siyahısı alınmadı ({r.status_code})")
    return r.json()


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("'", "\\'")


def ensure_folder(parent: str, name: str) -> dict[str, Any]:
    """Tapıb qaytarır; YOXDURSA yaradır (təkrar qovluq yaratmır). Bir neçə eyni adlı varsa ilkini götürür və xəbərdarlıq qaytarır."""
    found = [f for f in _q(parent, f" and name = '{_esc(name)}' and mimeType = '{df.FOLDER_MIME}'")["files"]]
    if found:
        return {"id": found[0]["id"], "created": False, "duplicates": len(found) - 1}
    r = gt._retry(lambda: requests.post(f"{gt.API}/drive/v3/files", headers=gt._headers(), timeout=30, params={"fields": "id", "supportsAllDrives": "true"},
                                        json={"name": name, "mimeType": df.FOLDER_MIME, "parents": [parent]}))
    if r.status_code != 200:
        raise df.FlowError(f"qovluq yaradıla bilmədi ({r.status_code}): {name}")
    return {"id": r.json()["id"], "created": True, "duplicates": 0}


def _create_json(parent: str, name: str, obj: dict[str, Any]) -> dict[str, Any]:
    meta = {"name": name, "parents": [parent], "mimeType": "application/json"}
    r = gt._retry(lambda: requests.post(f"{gt.API}/upload/drive/v3/files", headers=gt._headers(), timeout=60,
                                        params={"uploadType": "multipart", "fields": "id,name,createdTime", "supportsAllDrives": "true"},
                                        files={"metadata": ("m", json.dumps(meta), "application/json; charset=UTF-8"),
                                               "file": ("f", json.dumps(obj, ensure_ascii=False), "application/json")}))
    if r.status_code != 200:
        raise df.FlowError(f"mübadilə faylı yaradılmadı ({r.status_code})")
    return r.json()


def _read(fid: str) -> dict[str, Any]:
    r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files/{fid}", headers=gt._headers(), params={"alt": "media", "supportsAllDrives": "true"}, timeout=30))
    if r.status_code != 200:
        raise df.FlowError(f"mübadilə faylı oxunmadı ({r.status_code})")
    return r.json()


def exchange_folder(client: str) -> str:
    c = df._client(client)
    fid = workspace.load(c, df.FOLDERS, {}).get("exchange")
    if not fid:
        raise df.FlowError("bu müştəri üçün _exchange qovluğu qeyd olunmayıb")
    return fid


def publish_task(client: str, task: dict[str, Any]) -> dict[str, Any]:
    """Tapşırığı Drive növbəsinə qoyur. Eyni ID varsa yenidən yazılmır."""
    c = df._client(client)
    ex = exchange_folder(c)
    name = f"task_{task['task_id']}.json"
    if any(f["name"] == name for f in _q(ex, f" and name = '{_esc(name)}'")["files"]):
        return {"published": False, "reason": "bu tapşırıq artıq növbədədir"}
    body = {k: task[k] for k in ("task_id", "client", "source_file_id", "task_type", "priority", "status") if k in task}
    _create_json(ex, name, body)
    return {"published": True, "task_id": task["task_id"]}


def _by_prefix(ex: str, prefix: str) -> list[dict[str, Any]]:
    return _q(ex, f" and name contains '{_esc(prefix)}'")["files"]


def open_tasks(client: str) -> list[dict[str, Any]]:
    """Nəticəsi və qalibi olmayan tapşırıqlar (prioritet, sonra yaranma vaxtı)."""
    ex = exchange_folder(client)
    files = _q(ex)["files"]
    done = {f["name"][len("result_"):-5] for f in files if f["name"].startswith("result_")}
    claimed = {f["name"][len("claim_"):].split("__")[0] for f in files if f["name"].startswith("claim_")}
    out = []
    for f in files:
        if f["name"].startswith("task_") and f["name"][5:-5] not in done | claimed:
            out.append(_read(f["id"]))
    return sorted(out, key=lambda t: (df.PRIO.get(t.get("priority"), 9), t["task_id"]))


def task_states(client: str) -> list[dict[str, Any]]:
    """Hər tapşırıq üçün Drive vəziyyəti: iddialar (agent, vaxt), nəticə varmı, dürtmə (fire) qeydləri. Dispetçerin qərarı yalnız bundan asılıdır."""
    ex = exchange_folder(client)
    files = _q(ex)["files"]
    out = []
    for f in files:
        if not f["name"].startswith("task_"):
            continue
        tid = f["name"][5:-5]
        out.append({"task": _read(f["id"]),
                    "claims": [{"agent": x["name"].split("__")[1], "createdTime": x["createdTime"]} for x in files if x["name"].startswith(f"claim_{tid}__")],
                    "result": any(x["name"] == f"result_{tid}.json" for x in files),
                    "fires": sorted(x["createdTime"] for x in files if x["name"].startswith(f"fire_{tid}__"))})
    return sorted(out, key=lambda st: (df.PRIO.get(st["task"].get("priority"), 9), st["task"]["task_id"]))


def post_fire(client: str, task_id: str) -> dict[str, Any]:
    """Dürtmə qeydi (təkrar trigger/cəhd limiti üçün). Yalnız yeni fayl; sirr yoxdur."""
    ex = exchange_folder(client)
    n = len(_by_prefix(ex, f"fire_{task_id}__")) + 1
    _create_json(ex, f"fire_{task_id}__{n}__{secrets.token_hex(3)}.json", {"task_id": task_id, "n": n, "t": time.time()})
    return {"fire_no": n}


def source_meta(file_id: str) -> dict[str, Any] | None:
    r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files/{file_id}", headers=gt._headers(), timeout=30,
                                       params={"fields": "id,size,mimeType,md5Checksum,parents,modifiedTime,createdTime,trashed", "supportsAllDrives": "true"}))
    return r.json() if r.status_code == 200 else None


def claim_remote(client: str, task_id: str, agent: str) -> bool:
    ex = exchange_folder(client)
    if not any(f["name"] == f"task_{task_id}.json" for f in _by_prefix(ex, f"task_{task_id}")):
        raise df.FlowError("belə tapşırıq Drive növbəsində yoxdur")
    if _by_prefix(ex, f"result_{task_id}"):
        return False
    mine = _create_json(ex, f"claim_{task_id}__{agent}__{secrets.token_hex(3)}.json", {"task_id": task_id, "agent": agent, "t": time.time()})
    claims = sorted(_by_prefix(ex, f"claim_{task_id}__"), key=lambda f: (f["createdTime"], f["id"]))
    return bool(claims) and claims[0]["id"] == mine["id"]


def _file_meta(fid: str) -> dict[str, Any] | None:
    r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files/{fid}", headers=gt._headers(), timeout=30,
                                       params={"fields": "id,name,mimeType,ownedByMe,md5Checksum,parents,trashed,webViewLink", "supportsAllDrives": "true"}))
    return r.json() if r.status_code == 200 else None


def verify_destination(client: str, file_id: str, md5: str) -> dict[str, Any]:
    """Nəticə faylı Drive-da həqiqətən BU müştərinin təhvil qovluğundadır və MD5 uyğundur."""
    c = df._client(client)
    folder = df.delivery_folder(c)
    m = _file_meta(file_id)
    if not folder:
        raise df.FlowError("müştərinin təhvil qovluğu qeyd olunmayıb")
    if not m or m.get("trashed"):
        raise df.FlowError("nəticə faylı Drive-da tapılmadı")
    allowed = {folder} | {v["pending"] for v in workspace.load(c, "montage_folders.json", {}).values() if v.get("pending")}
    if not allowed & set(m.get("parents") or []):
        raise df.FlowError("nəticə faylı bu müştərinin təhvil qovluğunda DEYİL — yanlış müştəriyə yönləndirilib")
    if m.get("md5Checksum") != md5:
        raise df.FlowError("nəticə faylının MD5-i uyğun gəlmir")
    return {"ok": True, "link": m.get("webViewLink", "")}


def post_result(client: str, task_id: str, agent: str, *, file_id: str, md5: str) -> dict[str, Any]:
    """Yalnız iddia qalibi, yalnız Drive-da doğrulanmış fayl üçün; bir tapşırığa bir nəticə."""
    ex = exchange_folder(client)
    ver = verify_destination(client, file_id, md5)
    claims = sorted(_by_prefix(ex, f"claim_{task_id}__"), key=lambda f: (f["createdTime"], f["id"]))
    if not claims or f"__{agent}__" not in claims[0]["name"]:
        raise df.FlowError("bu tapşırığı bu agent götürməyib (iddia qalibi deyil)")
    if _by_prefix(ex, f"result_{task_id}"):
        raise df.FlowError("bu tapşırığın nəticəsi artıq yazılıb")
    _create_json(ex, f"result_{task_id}.json", {"task_id": task_id, "agent": agent, "client": df._client(client), "file_id": file_id, "md5": md5, "link": ver["link"]})
    return {"posted": True, "link": ver["link"]}


def fetch_result(client: str, task_id: str) -> dict[str, Any] | None:
    """Başqa sessiyanın yazdığı nəticəni oxuyur və Drive-da YENİDƏN doğrulayır."""
    ex = exchange_folder(client)
    res = _by_prefix(ex, f"result_{task_id}")
    if not res:
        return None
    r = _read(res[0]["id"])
    if r.get("client") != df._client(client):
        raise df.FlowError("nəticə başqa müştəriyə aiddir")
    ver = verify_destination(client, r["file_id"], r["md5"])
    return {**r, "verified": ver["ok"], "link": ver["link"]}


def provision(client: str, confirmed_by: str, root: str = OUTPUT_ROOT) -> dict[str, Any]:
    """`<root>/<müştəri>/Edited Reels` və `<root>/<müştəri>/_exchange` — yoxdursa yaradır, varsa təkrar yaratmır; sonra register-folder ilə qeyd edir."""
    c = df._client(client)
    cl = ensure_folder(root, c)
    ed = ensure_folder(cl["id"], EDITED)
    ex = ensure_folder(cl["id"], EXCHANGE)
    df.register_delivery_folder(c, ed["id"], confirmed_by, exchange_id=ex["id"])
    return {"client": c, "client_folder": cl, "edited_reels": ed, "exchange": ex}
