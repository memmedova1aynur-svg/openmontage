"""Çəkiliş → montaj → baxış → təsdiq həyat dövrü (Drive). AKTİV AVTOMATİK İCRA YOXDUR; heç nə müştəriyə göndərilmir/paylaşılmır.

Ad konvensiyası (istifadəçi qaydası, 2026-12-03):
  xam çəkiliş qovluğu : «<Müştəri> – Çəkiliş DD.MM.YY»   (yalnız xam videolar)
  montaj qovluğu      : «<Müştəri> – Montaj DD.MM.YY»    → «Təsdiq gözləyən», «Düzəliş edilən», «Təsdiqlənmiş videolar», «Kamera arxası»
Müştəri DAİMİ ID-si (`client_id`) reyestrdən gəlir; qovluq adındakı müştəri adı reyestrlə TAM (böyük/kiçik hərf və boşluqdan başqa) uyğun gəlməlidir — oxşarlıq/təxmin yoxdur.
Hər çəkiliş üçün əl ilə qovluq ID-si qeydiyyatı lazım DEYİL: `scan` qovluqları adla tapır, müştərini/tarixi/sahibliyi/yükləmə tamlığını yoxlayır və `identity.sync` ilə avtomatik qeyd edir.
Qeydiyyat ≠ montaj icazəsi: tapşırıq yenə yalnız istifadəçinin birbaşa tapşırığı/Management təsdiqi ilə yaranır (arxiv siyasəti).

Həyat dövrü (versiya tarixçəsi silinmir; fayllar yalnız bizim yaratdığımız qovluqlar arasında köçürülür, silinmir):
  submit_version → «Təsdiq gözləyən» (yalnız verify/QC keçibsə) → istifadəçi baxır
  request_revision → fayl «Düzəliş edilən»-ə köçür (tarixçə kimi qalır), yeni versiya (_v2…) «Təsdiq gözləyən»-ə düşür
  approve → YALNIZ istifadəçinin açıq təsdiqi ilə «Təsdiqlənmiş videolar»-a (tək-tək və ya hamısı birlikdə)
  behind_the_scenes → xam bloopers/kamera arxası KOPYASI «Kamera arxası»-na (orijinal toxunulmaz)
"""

from __future__ import annotations

import datetime as dt
import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Protocol

import requests

from montaj.agency import archive, identity, intake, workspace
from montaj.agency import drive_exchange as dx
from montaj.agency import drive_flow as df
from montaj.agency import feedback as fb
from montaj.agency import gdrive_transfer as gt

MONTAGE_FOLDERS = "montage_folders.json"
APPROVALS = "approvals.json"
SUBFOLDERS = {"pending": "Təsdiq gözləyən", "revising": "Düzəliş edilən", "approved": "Təsdiqlənmiş videolar", "behind": "Kamera arxası"}
DASH = r"[–—-]"
_SHOOT_RE = re.compile(rf"^(?P<name>.+?)\s*{DASH}\s*çəkiliş\s+(?P<d>\d{{2}})\.(?P<m>\d{{2}})\.(?P<y>\d{{2}})\s*$", re.IGNORECASE)
NON_USER = {"auto", "agent", "system", "automation", "dispatcher", "dispetçer", "claude"}
PENDING, REVISING, APPROVED = "PENDING_REVIEW", "REVISING", "APPROVED"


def _norm(s: str) -> str:
    return " ".join(unicodedata.normalize("NFC", s).casefold().split())


def shoot_folder_name(client: str, iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date)
    return f"{client} – Çəkiliş {d:%d.%m.%y}"


def montage_folder_name(client: str, iso_date: str) -> str:
    d = dt.date.fromisoformat(iso_date)
    return f"{client} – Montaj {d:%d.%m.%y}"


def parse_shoot_folder(name: str) -> tuple[str, str] | None:
    """«Ad – Çəkiliş DD.MM.YY» → (ad, ISO tarix) və ya None (konvensiyaya uyğun deyil / yanlış tarix)."""
    m = _SHOOT_RE.match(unicodedata.normalize("NFC", name).strip())
    if not m:
        return None
    try:
        d = dt.date(2000 + int(m["y"]), int(m["m"]), int(m["d"]))
    except ValueError:
        return None
    return m["name"].strip(), d.isoformat()


def match_client(name: str) -> str | None:
    hits = [c for c in workspace.registry() if _norm(c) == _norm(name)]
    return hits[0] if len(hits) == 1 else None


# ---------------------------------------------------------------- Drive əməliyyatları (testlərdə əvəz olunur)
class Ops(Protocol):
    def search_shoot_folders(self) -> list[dict[str, Any]]: ...
    def children(self, folder_id: str) -> list[dict[str, Any]]: ...
    def ensure_folder(self, parent: str, name: str) -> dict[str, Any]: ...
    def parent_of(self, file_id: str) -> str | None: ...
    def file_meta(self, file_id: str) -> dict[str, Any] | None: ...
    def move(self, file_id: str, to: str, frm: str) -> None: ...
    def upload(self, client: str, folder: str, src: Path, name: str, task_id: str | None) -> dict[str, Any]: ...


class RealOps:
    FIELDS = "id,name,mimeType,size,md5Checksum,modifiedTime,createdTime,parents,ownedByMe"

    def _list(self, q: str) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        tok = None
        while True:
            params = {"q": q, "pageSize": 200, "supportsAllDrives": "true", "includeItemsFromAllDrives": "true", "fields": f"nextPageToken,files({self.FIELDS})"}
            if tok:
                params["pageToken"] = tok
            r = gt._retry(lambda p=params: requests.get(f"{gt.API}/drive/v3/files", headers=gt._headers(), params=p, timeout=30))
            if r.status_code != 200:
                raise df.FlowError(f"Drive siyahısı alınmadı ({r.status_code})")
            j = r.json()
            out += j.get("files", [])
            tok = j.get("nextPageToken")
            if not tok:
                return out

    def search_shoot_folders(self) -> list[dict[str, Any]]:
        """YALNIZ təsdiqlənmiş «Yeni çəkilişlər» giriş qovluğu + qeydiyyatlı çəkiliş qovluqları (bütün Drive axtarılmır)."""
        return intake.scan_targets(self, identity.registered_folders())

    def children(self, folder_id: str) -> list[dict[str, Any]]:
        return self._list(f"'{folder_id}' in parents and trashed = false")

    def ensure_folder(self, parent: str, name: str) -> dict[str, Any]:
        return dx.ensure_folder(parent, name)

    def parent_of(self, file_id: str) -> str | None:
        m = dx._file_meta(file_id)
        return (m.get("parents") or [None])[0] if m else None

    def file_meta(self, file_id: str) -> dict[str, Any] | None:
        return dx._file_meta(file_id)

    def move(self, file_id: str, to: str, frm: str) -> None:
        r = gt._retry(lambda: requests.patch(f"{gt.API}/drive/v3/files/{file_id}", headers=gt._headers(), timeout=30,
                                             params={"addParents": to, "removeParents": frm, "supportsAllDrives": "true", "fields": "id,parents"}))
        if r.status_code != 200:
            raise df.FlowError(f"fayl köçürülmədi ({r.status_code})")

    def upload(self, client: str, folder: str, src: Path, name: str, task_id: str | None) -> dict[str, Any]:
        return df.upload_result(client, task_id, src, dest_folder=folder, name=name, check_task=False)


# ---------------------------------------------------------------- çəkiliş qovluqlarının avtomatik aşkarlanması
def _file_ready(f: dict[str, Any], now: dt.datetime) -> tuple[bool, str]:
    if not f.get("md5Checksum"):
        return False, "MD5 yoxdur"
    return archive.upload_complete({"fileSize": f.get("size"), "mimeType": f.get("mimeType"), "modifiedTime": f.get("modifiedTime"), "createdTime": f.get("createdTime")}, now)


def scan(ops: Ops, *, now: dt.datetime | None = None, register: bool = True) -> list[dict[str, Any]]:
    """Adı konvensiyaya uyğun YENİ çəkiliş qovluqlarını tapır, yoxlayır (müştəri, sahiblik, tarix, qovluq xəritəsi, yükləmə tamlığı); hazırlarını qeyd edir.
    Nəticə statusları: READY | UPLOADING | NO_CLIENT_MATCH | NOT_OWNED | BAD_DATE | ARCHIVE_IGNORED | CONFLICT. Heç nə silinmir/dəyişdirilmir/tapşırığa çevrilmir."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out: list[dict[str, Any]] = []
    for fo in ops.search_shoot_folders():
        parsed = parse_shoot_folder(fo["name"])
        if not parsed:
            continue                                                            # konvensiyaya uyğun deyil (köhnə adlar toxunulmaz)
        who, iso = parsed
        rep: dict[str, Any] = {"folder_id": fo["id"], "folder_name": fo["name"], "shoot_date": iso}
        client = match_client(who)
        if not client:
            out.append({**rep, "status": "NO_CLIENT_MATCH", "why": f"«{who}» reyestrdə dəqiq uyğun müştəri deyil"})
            continue
        rep["client"] = client
        rep["client_id"] = workspace.registry()[client]["client_id"]
        if iso < archive.CYCLE_START:
            out.append({**rep, "status": "ARCHIVE_IGNORED", "why": "tarix 01.12.2026-dan əvvəldir"})
            continue
        if dt.date.fromisoformat(iso) > (now + dt.timedelta(days=1)).date():
            out.append({**rep, "status": "BAD_DATE", "why": "tarix gələcəkdədir"})
            continue
        if not fo.get("ownedByMe", False):
            out.append({**rep, "status": "NOT_OWNED", "why": "qovluq hesabın sahibliyində deyil (kənar paylaşım avtomatik qəbul edilmir)"})
            continue
        kids = ops.children(fo["id"])
        videos = [k for k in kids if str(k.get("mimeType", "")).startswith("video/")]
        warns = [f"video olmayan element: {k['name']}" for k in kids if k not in videos]
        states = [(v, *_file_ready(v, now)) for v in videos]
        bad = [f"{v['name']}: {why}" for v, ok, why in states if not ok]
        ready_files = [{"id": v["id"], "name": v["name"]} for v, ok, _ in states if ok]
        rep.update(videos=len(videos), warnings=warns)
        if not videos or bad:
            out.append({**rep, "status": "UPLOADING", "why": "video yoxdur" if not videos else "yükləmə tamam deyil: " + "; ".join(bad[:3])})
            continue
        if register:
            try:
                rep["registration"] = identity.sync(client, iso, fo["id"], ready_files, "auto:naming-convention (istifadəçi qaydası 2026-12-03)")
            except identity.IdentityError as e:
                out.append({**rep, "status": "CONFLICT", "why": str(e)})
                continue
        out.append({**rep, "status": "READY", "why": "tam yüklənib, müştəri uyğundur; tapşırıq üçün istifadəçi/Management təsdiqi gözlənilir"})
    return out


# ---------------------------------------------------------------- montaj qovluğu
def provision_montage(ops: Ops, client: str, iso_date: str) -> dict[str, Any]:
    """«<Müştəri> – Montaj DD.MM.YY» + 4 bölmə (müştərinin təsdiqlənmiş Output qovluğu altında). Təkrar yaratmır."""
    c = df._client(client)
    state = workspace.load(c, MONTAGE_FOLDERS, {})
    if iso_date in state and all(state[iso_date].get(k) for k in SUBFOLDERS):
        return {**state[iso_date], "created": False}
    delivery = df.delivery_folder(c)
    if not delivery:
        raise df.FlowError("müştərinin təsdiqlənmiş Output qovluğu yoxdur (provision)")
    parent = ops.parent_of(delivery)
    if not parent:
        raise df.FlowError("müştəri Output qovluğu tapılmadı")
    top = ops.ensure_folder(parent, montage_folder_name(c, iso_date))
    rec = {"folder": top["id"], "name": montage_folder_name(c, iso_date), "duplicates": top["duplicates"]}
    for key, title in SUBFOLDERS.items():
        rec[key] = ops.ensure_folder(top["id"], title)["id"]
    with df._lock(c):
        state = workspace.load(c, MONTAGE_FOLDERS, {})
        state[iso_date] = rec
        workspace.save(c, MONTAGE_FOLDERS, state)
    return {**rec, "created": True}


# ---------------------------------------------------------------- video versiyaları və təsdiq
def _led(c: str) -> dict[str, Any]:
    return workspace.load(c, APPROVALS, {"videos": {}})


def _save(c: str, led: dict[str, Any]) -> None:
    workspace.save(c, APPROVALS, led)


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


def has_video_for_source(client: str, source_file_id: str) -> bool:
    c = df._client(client)
    return any(v["source_file_id"] == source_file_id for v in _led(c)["videos"].values())


def submit_version(ops: Ops, client: str, task_id: str, src: Path, qc: dict[str, Any]) -> dict[str, Any]:
    """Montaj bitdi və verify/QC keçdi → «Təsdiq gözləyən». Eyni mənbədən səbəbsiz təkrar montaj yoxdur: mövcud video yalnız REVISING vəziyyətində yeni versiya qəbul edir."""
    c = df._client(client)
    if not (qc or {}).get("passed"):
        raise df.FlowError("verify/QC keçməyib — video baxışa təqdim edilmir")
    task = next((t for t in df._queue(c) if t["task_id"] == task_id), None)
    if not task:
        raise df.FlowError("tapşırıq bu müştərinin növbəsində yoxdur")
    shoot = identity.owner_of(task["source_file_id"])
    if not shoot or shoot["client"] != c:
        raise df.FlowError("mənbə fayl bu müştərinin qeydiyyatlı çəkilişinə aid deyil")
    iso = shoot["shoot_date"]
    led = _led(c)
    vid = led["videos"].get(task_id)
    if vid and vid["status"] != REVISING:
        raise df.FlowError(f"bu video artıq mövcuddur ({vid['status']}) — səbəbsiz təkrar montaj yoxdur; düzəliş üçün request_revision")
    if not vid and has_video_for_source(c, task["source_file_id"]):
        raise df.FlowError("bu mənbə fayldan artıq video hazırlanıb — təkrar montaj yoxdur")
    m = provision_montage(ops, c, iso)
    n = (len(vid["versions"]) if vid else 0) + 1
    name = f"{Path(src).stem}_v{n}{Path(src).suffix}"
    up = ops.upload(c, m["pending"], Path(src), name, task_id)
    ver = {"n": n, "file_id": up["id"], "md5": up["md5"], "link": up.get("link", ""), "name": name, "qc_passed": True, "at": _now()}
    with df._lock(c):
        led = _led(c)
        vid = led["videos"].setdefault(task_id, {"video_id": task_id, "task_id": task_id, "source_file_id": task["source_file_id"], "shoot_date": iso,
                                                 "status": PENDING, "versions": [], "feedback": [], "approvals": []})
        vid["versions"].append(ver)
        vid["status"] = PENDING
        _save(c, led)
    return {"video_id": task_id, "version": n, "status": PENDING, "link": ver["link"], "folder": "Təsdiq gözləyən"}


def review_list(client: str) -> list[dict[str, Any]]:
    """Baxış üçün: istifadəçiyə təqdim ediləcək (təsdiq gözləyən) videolar və linkləri."""
    return [{"video_id": v["video_id"], "version": v["versions"][-1]["n"], "link": v["versions"][-1]["link"]}
            for v in _led(df._client(client))["videos"].values() if v["status"] == PENDING]


def request_revision(ops: Ops, client: str, video_id: str, note: str, requested_by: str, category: str = "VIDEO RULE") -> dict[str, Any]:
    """İstifadəçi düzəlişi: cari versiya «Düzəliş edilən»-ə köçür (tarixçə), qeyd olunur; yeni versiya submit_version ilə gəlir."""
    c = df._client(client)
    if category not in fb.CATEGORIES:
        raise df.FlowError("kateqoriya: " + ", ".join(fb.CATEGORIES))
    if not note.strip() or not requested_by.strip():
        raise df.FlowError("düzəliş mətni və kim istədiyi göstərilməlidir")
    led = _led(c)
    v = led["videos"].get(video_id)
    if not v or v["status"] != PENDING:
        raise df.FlowError("düzəliş yalnız «Təsdiq gözləyən» videoya aiddir")
    m = workspace.load(c, MONTAGE_FOLDERS, {})[v["shoot_date"]]
    cur = v["versions"][-1]
    ops.move(cur["file_id"], m["revising"], m["pending"])
    with df._lock(c):
        led = _led(c)
        v = led["videos"][video_id]
        v["status"] = REVISING
        v["feedback"].append({"at": _now(), "by": requested_by, "category": category, "note": note, "on_version": cur["n"]})
        _save(c, led)
    return {"video_id": video_id, "status": REVISING, "category": category}


def approve(ops: Ops, client: str, video_ids: list[str] | str, *, approved_by: str, confirmation: str) -> dict[str, Any]:
    """YALNIZ istifadəçinin yekun təsdiqi ilə: «Təsdiqlənmiş videolar»-a köçürür. `video_ids`="all" → bütün «Təsdiq gözləyən»lər. Müştəriyə göndərmə/paylaşım YOXDUR."""
    c = df._client(client)
    if _norm(approved_by) in NON_USER or not approved_by.strip() or not confirmation.strip():
        raise df.FlowError("təsdiq yalnız istifadəçinin açıq sözləri ilə verilir (approved_by + confirmation)")
    led = _led(c)
    ids = [k for k, v in led["videos"].items() if v["status"] == PENDING] if video_ids == "all" else list(video_ids)
    if not ids:
        raise df.FlowError("təsdiq üçün «Təsdiq gözləyən» video yoxdur")
    plan = []
    folders = workspace.load(c, MONTAGE_FOLDERS, {})
    for vid in ids:                                                              # əvvəl hamısını yoxla, sonra köçür (yarımçıq təsdiq yoxdur)
        v = led["videos"].get(vid)
        if not v or v["status"] != PENDING:
            raise df.FlowError(f"{vid}: «Təsdiq gözləyən» vəziyyətində deyil")
        cur = v["versions"][-1]
        if not cur["qc_passed"]:
            raise df.FlowError(f"{vid}: QC keçməyib")
        meta = ops.file_meta(cur["file_id"])
        m = folders[v["shoot_date"]]
        if not meta or meta.get("trashed") or meta.get("md5Checksum") != cur["md5"] or m["pending"] not in (meta.get("parents") or []):
            raise df.FlowError(f"{vid}: Drive-da fayl/MD5/qovluq uyğun gəlmir — təsdiq dayandırıldı")
        plan.append((vid, cur, m))
    for vid, cur, m in plan:
        ops.move(cur["file_id"], m["approved"], m["pending"])
    with df._lock(c):
        led = _led(c)
        for vid, cur, _ in plan:
            led["videos"][vid]["status"] = APPROVED
            led["videos"][vid]["approvals"].append({"at": _now(), "by": approved_by, "version": cur["n"], "confirmation": confirmation})
        _save(c, led)
    return {"approved": [p[0] for p in plan], "sent_to_client": False, "published": False}


def reopen(ops: Ops, client: str, video_id: str, note: str, requested_by: str, category: str = "VIDEO RULE") -> dict[str, Any]:
    """Təsdiqlənmiş videonu yenidən düzəlişə açır (istifadəçi qərarı): fayl «Təsdiqlənmiş videolar»-dan «Düzəliş edilən»-ə köçür, təsdiq qeydi və versiyalar qalır."""
    c = df._client(client)
    if category not in fb.CATEGORIES:
        raise df.FlowError("kateqoriya: " + ", ".join(fb.CATEGORIES))
    if not note.strip() or _norm(requested_by) in NON_USER or not requested_by.strip():
        raise df.FlowError("yenidən açma yalnız istifadəçinin açıq sözləri ilə (requested_by + note)")
    led = _led(c)
    v = led["videos"].get(video_id)
    if not v or v["status"] != APPROVED:
        raise df.FlowError("yalnız «Təsdiqlənmiş» video yenidən açıla bilər")
    m = workspace.load(c, MONTAGE_FOLDERS, {})[v["shoot_date"]]
    cur = v["versions"][-1]
    meta = ops.file_meta(cur["file_id"])
    if not meta or m["approved"] not in (meta.get("parents") or []):
        raise df.FlowError("fayl «Təsdiqlənmiş videolar»-da tapılmadı — yenidən açma dayandırıldı")
    ops.move(cur["file_id"], m["revising"], m["approved"])
    with df._lock(c):
        led = _led(c)
        v = led["videos"][video_id]
        v["status"] = REVISING
        v["approvals"][-1]["reopened_at"] = _now()
        v["feedback"].append({"at": _now(), "by": requested_by, "category": category, "note": note, "on_version": cur["n"], "reopened_from_approved": True})
        _save(c, led)
    return {"video_id": video_id, "status": REVISING, "reopened": True}


def behind_the_scenes(ops: Ops, client: str, iso_date: str, src: Path, *, source_file_id: str | None = None, note: str = "") -> dict[str, Any]:
    """Maraqlı/gülməli kadrlar ORİJİNAL SƏSLƏ (kopya; xam fayl dəyişmir/silinmir/köçürülmür) → «Kamera arxası». Qeyd ledger-də saxlanır."""
    c = df._client(client)
    m = workspace.load(c, MONTAGE_FOLDERS, {}).get(iso_date) or provision_montage(ops, c, iso_date)
    up = ops.upload(c, m["behind"], Path(src), Path(src).name, None)
    with df._lock(c):
        led = _led(c)
        led.setdefault("behind", []).append({"file_id": up["id"], "md5": up["md5"], "source_file_id": source_file_id, "shoot_date": iso_date, "original_audio": True,
                                             "note": note, "at": _now()})
        _save(c, led)
    return {"id": up["id"], "link": up.get("link", ""), "folder": "Kamera arxası", "original_audio": True}
