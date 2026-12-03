"""OpenMontage iş axını ↔ Google Drive OAuth: müştəri-izolyasiyalı endirmə/yükləmə, təkrarın qarşısı, agent tapşırıq mübadiləsi.

Yeni ötürmə kodu YOXDUR: token yenilənməsi `gdrive_auth.TokenManager`, streaming endirmə/resumable yükləmə + ölçü/MD5 yoxlaması
`gdrive_transfer` tərəfindədir. Bu modul yalnız onların üstündə qaydaları tətbiq edir:

* Endirmə yalnız müştərinin növbəsindəki konkret tapşırığın mənbə fayl ID-si üçün (arxiv siyasəti: qovluq/ad icazə deyil).
* Yükləmə yalnız həmin müştəriyə TƏSDİQLƏNMİŞ təhvil qovluğuna; qovluq başqa müştəriyə aiddirsə rədd. Yazma icazəsi yükləmədən əvvəl ayrıca yoxlanır
  (`capabilities.canAddChildren`); `drive.file` yalnız tətbiqin yaratdığı qovluqlara yazdığı üçün mövcud qovluq görünməyə bilər — bu da aydın xəta kimi qaytarılır.
* Təkrar yükləmə yoxdur: (qovluq, MD5) üzrə müştərinin yerli reyestri + Drive-da eyni qovluqda eyni MD5 yoxlaması. Heç vaxt üzərinə yazılmır/silinmir/paylaşılmır.
* Reyestr, gələn fayllar və növbə müştərinin öz iş mühitindədir (`client_workspaces/<slug>/`); başqa müştərinin qovluğuna toxunulmur.
* Agent mübadiləsi: `enqueue → claim → submit_result`, müştəri qovluğu üzrə fayl kilidi ilə (iki agent eyni tapşırığı götürə bilmir).
Token/secret heç yerdə çap olunmur və reyestrə yazılmır.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import time
from pathlib import Path
from typing import Any

import requests

from montaj.agency import gdrive_transfer as gt
from montaj.agency import taskmodel, tasks, workspace
from montaj.agency.names import canonical
from montaj.errors import UserError

LEDGER = "drive_ledger.json"
FOLDERS = "drive_folders.json"
QUEUE = "queue.json"
FOLDER_MIME = "application/vnd.google-apps.folder"
PRIO = {"P1": 0, "P2": 1, "P3": 2}


class FlowError(RuntimeError):
    pass


# ---------------------------------------------------------------- müştəri mühiti
def _client(client: str) -> str:
    c = canonical(client) or client
    if not workspace.info(c):
        raise FlowError(f"müştəri iş mühiti tapılmadı: {client}")
    return c


@contextlib.contextmanager
def _lock(client: str):
    d = workspace._dir(client)
    d.mkdir(parents=True, exist_ok=True)
    with (d / ".lock").open("w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _ledger(client: str) -> dict[str, Any]:
    d = workspace.load(client, LEDGER, {})
    d.setdefault("downloads", {})
    d.setdefault("uploads", {})
    return d


# ---------------------------------------------------------------- yoxlamalar
def auth_status() -> dict[str, Any]:
    """Token yenilənməsi + scope yoxlaması (token qaytarılmır)."""
    from montaj.agency import gdrive_auth

    tm = gdrive_auth.TokenManager()
    try:
        info = tm.refresh()
    except gdrive_auth.AuthError as e:
        raise FlowError(str(e)) from None
    return {"ok": True, "expires_in": info["expires_in"], "scopes": info["scopes"],
            "can_read": any(s.endswith("drive.readonly") for s in info["scopes"]),
            "can_write_app_files": any(s.endswith("drive.file") for s in info["scopes"])}


def check_write(folder_id: str) -> dict[str, Any]:
    """Qovluğa yazma icazəsi (heç nə yazmadan): mövcudluq, qovluq növü, zibil qutusu, canAddChildren."""
    r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files/{folder_id}", headers=gt._headers(), timeout=30,
                                       params={"fields": "id,mimeType,trashed,capabilities(canAddChildren)", "supportsAllDrives": "true"}))
    if r.status_code == 404:
        return {"ok": False, "reason": "qovluq görünmür: ya yoxdur, ya da `drive.file` səlahiyyəti ilə tətbiq ona çıxışı yoxdur (yalnız tətbiqin yaratdığı qovluqlar yazıla bilir)"}
    if r.status_code != 200:
        return {"ok": False, "reason": f"icazə sorğusu {r.status_code}"}
    m = r.json()
    if m.get("mimeType") != FOLDER_MIME:
        return {"ok": False, "reason": "bu qovluq deyil"}
    if m.get("trashed"):
        return {"ok": False, "reason": "qovluq zibil qutusundadır"}
    if not (m.get("capabilities") or {}).get("canAddChildren"):
        return {"ok": False, "reason": "bu qovluğa fayl əlavə etmək icazəsi yoxdur (canAddChildren=false)"}
    # canAddChildren yalnız istifadəçinin Drive icazəsidir; tətbiqin səlahiyyətini yükləmə sessiyası açmaq göstərir (bayt göndərilmir → fayl yaranmır).
    p = gt._retry(lambda: requests.post(f"{gt.API}/upload/drive/v3/files", timeout=30, params={"uploadType": "resumable", "supportsAllDrives": "true", "fields": "id"},
                                        headers={**gt._headers(), "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": "1",
                                                 "Content-Type": "application/json; charset=UTF-8"},
                                        data=json.dumps({"name": "probe.mp4", "parents": [folder_id]})))
    if p.status_code != 200 or "Location" not in p.headers:
        return {"ok": False, "reason": f"yükləmə sessiyası açılmadı ({p.status_code}): tətbiqin bu qovluğa yazmaq səlahiyyəti yoxdur"}
    return {"ok": True, "reason": "canAddChildren=true; yükləmə sessiyası açıldı (heç nə yazılmadı)"}


def _find_remote(folder_id: str, name: str, md5: str) -> dict[str, Any] | None:
    q = f"'{folder_id}' in parents and trashed = false and name = '{name.replace(chr(39), chr(92) + chr(39))}'"
    r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files", headers=gt._headers(), timeout=30,
                                       params={"q": q, "fields": "files(id,name,size,md5Checksum,webViewLink)", "supportsAllDrives": "true",
                                               "includeItemsFromAllDrives": "true"}))
    if r.status_code != 200:
        raise FlowError(f"təkrar yoxlaması alınmadı ({r.status_code}) — yükləmə dayandırıldı")
    files = r.json().get("files", [])
    same = [f for f in files if f.get("md5Checksum") == md5]
    return same[0] if same else ({"_name_taken": True} if files else None)


# ---------------------------------------------------------------- təhvil qovluğu (izolyasiya)
def register_delivery_folder(client: str, folder_id: str, confirmed_by: str, exchange_id: str | None = None) -> None:
    """Müştərinin təhvil qovluğu. Başqa müştərinin təsdiqli qovluğu/mənbə qovluğu qəbul edilmir."""
    c = _client(client)
    if not confirmed_by.strip():
        raise FlowError("qovluq xəritəsi yalnız təsdiq mənbəyi ilə (istifadəçi/Control Center) yazılır")
    fm = tasks.folder_map().get(folder_id)
    if fm and canonical(fm["client"]) != c:
        raise FlowError(f"bu qovluq başqa müştəriyə aiddir ({fm['client']})")
    for other in workspace.registry():
        if other != c and folder_id in (workspace.load(other, FOLDERS, {}).get("delivery"), workspace.load(other, FOLDERS, {}).get("exchange")):
            raise FlowError(f"bu qovluq artıq başqa müştərinin təhvil qovluğudur ({other})")
    with _lock(c):
        cur = workspace.load(c, FOLDERS, {})
        cur.update({"delivery": folder_id, "confirmed_by": confirmed_by})
        if exchange_id:
            cur["exchange"] = exchange_id
        workspace.save(c, FOLDERS, cur)


def delivery_folder(client: str) -> str | None:
    return workspace.load(_client(client), FOLDERS, {}).get("delivery")


# ---------------------------------------------------------------- növbə (agent mübadiləsi)
def _queue(c: str) -> list[dict[str, Any]]:
    return workspace.load(c, QUEUE, [])


def enqueue(client: str, task: dict[str, Any]) -> dict[str, Any]:
    """Tapşırığı müştərinin növbəsinə qoyur; eyni task_id və ya aktiv/bitmiş eyni (mənbə, növ) təkrarlanmır."""
    c = _client(client)
    if canonical(task["client"]) != c:
        raise FlowError("tapşırıq başqa müştəriyə aiddir")
    with _lock(c):
        q = _queue(c)
        for t in q:
            if t["task_id"] == task["task_id"] or (t["source_file_id"] == task["source_file_id"] and t["task_type"] == task["task_type"]
                                                   and t["status"] in (*tasks.DONE, *tasks.ACTIVE)):
                return {"enqueued": False, "duplicate_of": t["task_id"], "status": t["status"]}
        q.append(task)
        workspace.save(c, QUEUE, q)
    return {"enqueued": True, "task_id": task["task_id"], "status": task["status"]}


def claim(client: str, agent: str) -> dict[str, Any] | None:
    """Ən yüksək prioritetli PENDING tapşırığı atomik olaraq IN PROGRESS edir. Bloklanmış tapşırıq verilmir."""
    c = _client(client)
    with _lock(c):
        q = _queue(c)
        pending = sorted((t for t in q if t["status"] == "PENDING"), key=lambda t: (PRIO.get(t["priority"], 9), t["history"][0]["t"]))
        if not pending:
            return None
        t = pending[0]
        taskmodel.set_status(t, "IN PROGRESS", agent)
        t["claimed_by"] = agent
        workspace.save(c, QUEUE, q)
        return dict(t)


def submit_result(client: str, task_id: str, agent: str, *, link: str, md5: str, status: str = "WAITING APPROVAL",
                  qc: dict[str, Any] | None = None, duration_s: float | None = None) -> dict[str, Any]:
    """Nəticəni qeyd edir. Link/MD5 müştərinin yükləmə reyestrindəki DOĞRULANMIŞ yükləməyə uyğun olmalıdır; COMPLETED üçün qaydalar taskmodel-dədir."""
    c = _client(client)
    with _lock(c):
        led = _ledger(c)
        if not any(u["md5"] == md5 and u["link"] == link and u.get("task_id") == task_id for u in led["uploads"].values()):
            raise FlowError("nəticə linki/MD5 bu müştərinin doğrulanmış yükləmə reyestrində yoxdur")
        q = _queue(c)
        t = next((x for x in q if x["task_id"] == task_id), None)
        if not t:
            raise FlowError("tapşırıq bu müştərinin növbəsində yoxdur")
        if t["status"] != "IN PROGRESS" or t.get("claimed_by") != agent:
            raise FlowError("tapşırığı yalnız onu götürmüş agent bağlaya bilər (IN PROGRESS)")
        try:
            taskmodel.set_status(t, status, agent, result_link=link, qc=qc, duration_s=duration_s)
        except UserError as e:
            raise FlowError(e.message) from None
        t["result_md5"] = md5
        workspace.save(c, QUEUE, q)
        return dict(t)


# ---------------------------------------------------------------- endirmə
def download_for_task(client: str, task_id: str, *, force: bool = False) -> dict[str, Any]:
    """Şəxsi Drive faylını müştərinin `inbox/` qovluğuna endirir (MD5/ölçü yoxlanır). Eyni fayl yenidən endirilmir."""
    c = _client(client)
    t = next((x for x in _queue(c) if x["task_id"] == task_id), None)
    if not t:
        raise FlowError("tapşırıq bu müştərinin növbəsində yoxdur — mənbə fayl icazəsiz endirilmir")
    if t["status"] == "BLOCKED":
        raise FlowError(f"tapşırıq BLOCKED: {t.get('blocked_reason')}")
    fid = t["source_file_id"]
    led = _ledger(c)
    prev = led["downloads"].get(fid)
    if prev and not force and Path(prev["path"]).is_file() and Path(prev["path"]).stat().st_size == prev["size"] and gt.md5_of(Path(prev["path"])) == prev["md5"]:
        return {**prev, "reused": True}
    meta = gt.metadata(fid)
    dest = workspace._dir(c) / "inbox" / f"{fid}_{Path(meta.get('name') or 'source').name}"
    try:
        res = gt.download(fid, dest)
    except gt.TransferError as e:
        raise FlowError(str(e)) from None
    with _lock(c):
        led = _ledger(c)
        led["downloads"][fid] = {"path": res["path"], "size": res["size"], "md5": res["md5"], "task_id": task_id}
        workspace.save(c, LEDGER, led)
    return {**led["downloads"][fid], "reused": False}


# ---------------------------------------------------------------- yükləmə
def upload_result(client: str, task_id: str | None, src: Path, *, mime: str = "video/mp4", dest_folder: str | None = None, name: str | None = None,
                  check_task: bool = True) -> dict[str, Any]:
    """Hazır montajı müştərinin təhvil qovluğuna yükləyir: yazma yoxlaması → təkrar yoxlaması → yükləmə → ölçü+MD5 → reyestr."""
    c = _client(client)
    src = Path(src)
    if not src.is_file() or src.stat().st_size <= 0:
        raise FlowError("yüklənəcək fayl yoxdur/boşdur")
    if check_task and not any(x["task_id"] == task_id for x in _queue(c)):
        raise FlowError("tapşırıq bu müştərinin növbəsində yoxdur")
    folder = dest_folder or delivery_folder(c)
    if not folder:
        raise FlowError("bu müştəri üçün təsdiqlənmiş təhvil qovluğu yoxdur (register_delivery_folder)")
    md5 = gt.md5_of(src)
    key = f"{folder}|{md5}"
    led = _ledger(c)
    if key in led["uploads"]:
        return {**led["uploads"][key], "duplicate": "ledger"}
    want = name or src.name
    remote = _find_remote(folder, want, md5)
    if remote and remote.get("md5Checksum") == md5:
        entry = {"id": remote["id"], "md5": md5, "size": src.stat().st_size, "link": remote.get("webViewLink", ""), "task_id": task_id, "at": time.strftime("%Y-%m-%d %H:%M")}
        with _lock(c):
            led = _ledger(c)
            led["uploads"][key] = entry
            workspace.save(c, LEDGER, led)
        return {**entry, "duplicate": "drive"}
    w = check_write(folder)
    if not w["ok"]:
        raise FlowError("yazma icazəsi yoxdur: " + w["reason"])
    name = want if not remote else f"{Path(want).stem}_{md5[:8]}{Path(want).suffix}"   # ad məşğuldursa üzərinə yazma — yeni ad
    try:
        up = gt.upload(src, folder, name=name, mime=mime)
    except gt.TransferError as e:
        raise FlowError(str(e)) from None
    entry = {"id": up["id"], "md5": up["md5"] or md5, "size": up["size"], "link": up["link"], "task_id": task_id, "at": time.strftime("%Y-%m-%d %H:%M")}
    with _lock(c):
        led = _ledger(c)
        led["uploads"][key] = entry
        workspace.save(c, LEDGER, led)
    return {**entry, "duplicate": None}



def write_test(client: str) -> dict[str, Any]:
    """Təhvil qovluğuna real yazma yoxlaması: kiçik, sabit məzmunlu mətn faylı (təkrar çağırışda yenidən yazılmır)."""
    c = _client(client)
    folder = delivery_folder(c)
    if not folder:
        raise FlowError("təhvil qovluğu qeyd olunmayıb")
    tmp = workspace._dir(c) / "inbox" / "openmontage_write_test.txt"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(f"OpenMontage Drive yazma yoxlaması — müştəri: {c}. Bu fayl silinə bilər; montaj deyil.\n", encoding="utf-8")
    md5 = gt.md5_of(tmp)
    key = f"{folder}|{md5}"
    led = _ledger(c)
    if key in led["uploads"]:
        return {**led["uploads"][key], "duplicate": "ledger"}
    remote = _find_remote(folder, tmp.name, md5)
    if remote and remote.get("md5Checksum") == md5:
        return {"id": remote["id"], "md5": md5, "link": remote.get("webViewLink", ""), "duplicate": "drive"}
    w = check_write(folder)
    if not w["ok"]:
        raise FlowError("yazma icazəsi yoxdur: " + w["reason"])
    try:
        up = gt.upload(tmp, folder, name=tmp.name, mime="text/plain")
    except gt.TransferError as e:
        raise FlowError(str(e)) from None
    entry = {"id": up["id"], "md5": up["md5"] or md5, "size": up["size"], "link": up["link"], "task_id": "WRITE-TEST", "at": time.strftime("%Y-%m-%d %H:%M")}
    with _lock(c):
        led = _ledger(c)
        led["uploads"][key] = entry
        workspace.save(c, LEDGER, led)
    return {**entry, "duplicate": None}
