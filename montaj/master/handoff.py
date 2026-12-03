"""Təhvil sistemi: 01–10 qovluqlar, manifest, işlənmiş fayl reyestri (ledger), Drive yükləmə planı, yekun hesabat.

Qaydalar (kodda icra olunur):
  * orijinal fayllar HEÇ VAXT silinmir/dəyişmir — `place` yalnız kopyalayır, mənbəyə toxunmur;
  * 01 — Raw Footage fiziki surət almır, yalnız mənbə qeydləri (`sources.json`) saxlayır;
  * müştəri izolyasiyası: eyni fayl (barmaq izi) başqa müştəri adı ilə işlənməyə çalışılsa — rədd;
  * eyni fayl təkrar emal olunmur (`ledger check` "processed" qaytarır).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any

from montaj.config import data_dir
from montaj.errors import UserError
from montaj.master.errorlib import slug

FOLDERS = {"01": "Raw Footage", "02": "Edited Reels", "03": "Quality Checked", "04": "Funny Moments",
           "05": "Personal Brand Content", "06": "Agency Content", "07": "Cinematic B-roll", "08": "Before & After",
           "09": "Content Metadata", "10": "Editing Error Library"}


def fname(key: str) -> str:
    return f"{key} — {FOLDERS[key]}"


def out_root() -> Path:
    return Path(os.environ.get("MONTAJ_OUT_DIR", data_dir() / "out")) / "master"


def batch_dir(client: str, batch: str) -> Path:
    return out_root() / slug(client) / slug(batch)


def init(client: str, batch: str) -> Path:
    b = batch_dir(client, batch)
    for k in FOLDERS:
        (b / fname(k)).mkdir(parents=True, exist_ok=True)
    m = b / "manifest.json"
    if not m.is_file():
        m.write_text(json.dumps({"client": client, "batch": batch, "created": time.strftime("%Y-%m-%d %H:%M"),
                                 "items": [], "sources": [], "issues": [], "pending_approval": [], "technical": []},
                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return b


def load_manifest(client: str, batch: str) -> dict[str, Any]:
    p = batch_dir(client, batch) / "manifest.json"
    if not p.is_file():
        raise UserError("Paket qurulmayıb.", f"Əvvəl: python -m montaj.master handoff init --client '{client}' --batch '{batch}'")
    return json.loads(p.read_text(encoding="utf-8"))


def save_manifest(client: str, batch: str, m: dict[str, Any]) -> None:
    (batch_dir(client, batch) / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def fingerprint(path: Path) -> str:
    """Ölçü + ilk və son 1 MiB-ın SHA1-i (böyük videolar üçün sürətli, təkrarı tutur)."""
    size = path.stat().st_size
    h = hashlib.sha1(str(size).encode())
    with path.open("rb") as f:
        h.update(f.read(1 << 20))
        if size > 2 << 20:
            f.seek(-(1 << 20), 2)
            h.update(f.read(1 << 20))
    return f"{size}-{h.hexdigest()[:20]}"


# --- ledger -----------------------------------------------------------------

def ledger_path() -> Path:
    return data_dir() / "master_ledger.json"


def _ledger() -> dict[str, Any]:
    try:
        return json.loads(ledger_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ledger_check(key: str, client: str) -> dict[str, Any]:
    """key = Drive fayl kodu və ya barmaq izi. status: new | processed | other_client."""
    r = _ledger().get(key)
    if not r:
        return {"status": "new"}
    return {"status": "processed" if slug(r["client"]) == slug(client) else "other_client", **r}


def ledger_mark(key: str, client: str, project: str = "", note: str = "") -> None:
    c = ledger_check(key, client)
    if c["status"] == "other_client":
        raise UserError(f"Bu fayl başqa müştəriyə aiddir ({c['client']}).", "Müştəri materialları qarışdırılmır — mənbəni yoxlayın.")
    led = _ledger()
    led[key] = {"client": client, "project": project, "date": time.strftime("%Y-%m-%d"), "note": note}
    ledger_path().write_text(json.dumps(led, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


# --- yerləşdirmə ------------------------------------------------------------

def add_source(client: str, batch: str, ref: str, name: str, drive_id: str = "") -> None:
    """01 — Raw Footage: fiziki surət yox, mənbə qeydi (+ledger yoxlaması)."""
    key = drive_id or ref
    c = ledger_check(key, client)
    if c["status"] == "other_client":
        raise UserError(f"Mənbə başqa müştəriyə aiddir ({c['client']}).", "Qovluğu və müştəri adını yoxlayın.")
    m = load_manifest(client, batch)
    if any(s["key"] == key for s in m["sources"]):
        return
    m["sources"].append({"key": key, "name": name, "ledger": c["status"]})
    save_manifest(client, batch, m)
    (batch_dir(client, batch) / fname("01") / "sources.json").write_text(
        json.dumps(m["sources"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def place(client: str, batch: str, folder: str, src: Path, title: str = "", qc: dict[str, Any] | None = None,
          approved: bool | None = None, drive_link: str = "") -> Path:
    """Faylı nömrəli qovluğa KOPYALAYIR (mənbə qalır). 02/03/04–08 üçün; 01 üçün `add_source` işlədin."""
    if folder not in FOLDERS or folder in ("01",):
        raise UserError(f"Yanlış qovluq: {folder}", "02–10 arasından seçin; 01 üçün add_source.")
    if not src.is_file():
        raise UserError(f"Fayl yoxdur: {src}", "Yolu yoxlayın.")
    m = load_manifest(client, batch)
    fp = fingerprint(src)
    other = ledger_check("fp:" + fp, client)
    if other["status"] == "other_client":
        raise UserError(f"Bu fayl başqa müştəriyə aiddir ({other['client']}).", "Müştəri materialları qarışdırılmır.")
    dst = batch_dir(client, batch) / fname(folder) / src.name
    shutil.copy2(src, dst)  # mənbəyə toxunulmur
    ledger_mark("fp:" + fp, client, note=f"{folder}/{src.name}")
    m["items"].append({"folder": folder, "file": src.name, "title": title or src.stem, "qc": qc or {},
                       "approved": approved, "drive_link": drive_link, "fp": fp})
    if approved is False or (approved is None and folder in ("04", "05", "06", "07", "08")):
        m["pending_approval"].append(src.name)
    save_manifest(client, batch, m)
    return dst


def drive_plan(client: str, batch: str) -> Path:
    """Drive-a yükləmə PLANI (yükləmə özü bu paketdə avtomatik deyil — hesabata bax)."""
    m = load_manifest(client, batch)
    b = batch_dir(client, batch)
    plan = {"drive_path": [client, batch], "folders": [fname(k) for k in FOLDERS],
            "uploads": [{"local": str(b / fname(i["folder"]) / i["file"]), "folder": fname(i["folder"])} for i in m["items"]],
            "note": "Orijinallar silinmir/dəyişmir. Müştəri qovluğundan kənara yükləmə yoxdur."}
    p = b / "drive_upload_plan.json"
    p.write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


def report(client: str, batch: str) -> str:
    """Yekun hesabat (Master spesifikasiya §10) — yalnız manifestdə qeyd olunanlardan."""
    m = load_manifest(client, batch)
    items = m["items"]
    n = lambda *ks: [i for i in items if i["folder"] in ks]
    extra = n("05", "06", "07", "08")
    fun = n("04")
    found = sum(len(i["qc"].get("found", [])) for i in items)
    fixed = sum(len(i["qc"].get("fixed", [])) for i in items)
    unver = [f"{i['file']}: {u}" for i in items for u in i["qc"].get("unverified", [])]
    links = [f"- {i['file']}: {i['drive_link'] or '(Drive-a yüklənməyib)'}" for i in items]
    meta = [i for i in items if i["folder"] == "09"]
    L = [f"# Yekun hesabat — {m['client']} / {m['batch']}", "",
         f"- Hazırlanan əsas videolar: **{len(n('03')) or len(n('02'))}** (qaralama/montaj: {len(n('02'))}, keyfiyyət yoxlamasından keçən: {len(n('03'))})",
         f"- Əlavə kontent: **{len(extra)}**",
         f"- BTS və gülməli videolar: **{len(fun)}**",
         f"- Aşkarlanmış / düzəldilmiş səhvlər: **{found} / {fixed}**",
         f"- Təsdiq gözləyən: {', '.join(m['pending_approval']) or 'yoxdur'}",
         f"- Content Planner faylları (09): {len(meta)}", "", "## Drive linkləri", *links, "",
         "## Yoxlanmayan məqamlar", *([f"- {u}" for u in unver] or ["- yoxdur"]), "",
         "## Texniki problemlər və həll edilməmiş məsələlər", *([f"- {t}" for t in m["technical"] + m["issues"]] or ["- yoxdur"])]
    txt = "\n".join(L) + "\n"
    (batch_dir(client, batch) / "yekun_hesabat.md").write_text(txt, encoding="utf-8")
    return txt


def export_errorlib(client: str, batch: str) -> Path:
    """10 — Editing Error Library: bu müştəri üçün qüvvədə olan (təsdiqlənmiş) və gözləyən qaydaların surəti."""
    from montaj.master import errorlib

    b = batch_dir(client, batch) / fname("10")
    b.mkdir(parents=True, exist_ok=True)
    p = b / "editing_error_library.json"
    p.write_text(json.dumps({"client": client, "active": errorlib.active_rules(client),
                             "pending": errorlib.list_all(client, "pending")}, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")
    return p
