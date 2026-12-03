"""AGENCY 2027 vahid məlumat mənbəyinin Drive-a dərci: 4 Google Sheet (Master Client Registry, Service Package Rules, Add-on Services, Change History).

Kanonik mənbə `service_registry.json`-dır (repo); Drive sənədləri onun oxunaqlı/agent-oxunaqlı təsviridir (5 ChatGPT agent bunları OXUYUR, yazmır).
Qaydalar: əvvəl mövcud sənəd adla axtarılır (dublikat yaradılmır); yoxdursa YARADILIR; varsa məzmun yenilənir (yalnız dəyişibsə);
«Change History» yalnız artır — mövcud sətirlərin hamısı yeni versiyada eyni qalmalıdır, əks halda yeniləmə rədd olunur; dərcdən sonra Drive-dan geri oxunub müqayisə olunur.
Heç nə silinmir, paylaşılmır.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any, Protocol

import requests

from montaj.agency import drive_flow as df
from montaj.agency import gdrive_transfer as gt
from montaj.agency import services as S
from montaj.agency import workspace

AGENCY_FOLDER = "1P_90c2rXLnUSFp0boNQMZwUYDbvawREV"
SHEET_MIME = "application/vnd.google-apps.spreadsheet"
PREFIX = "AGENCY 2027 — "
DOCS = ("Master Client Registry", "Service Package Rules", "Add-on Services", "Change History")
FOLDER_MAP = Path(__file__).resolve().parent / "folder_map.json"


def _join(x: Any) -> str:
    return "; ".join(x) if isinstance(x, list) else ("" if x is None else str(x))


def master_rows(d: dict[str, Any], month: str) -> list[list[str]]:
    mapped: dict[str, list[str]] = {}
    for f in json.loads(FOLDER_MAP.read_text(encoding="utf-8")).get("folders", []):
        mapped.setdefault(f["client"], []).append(f["folder_id"])
    head = ["client_id", "müştəri", "seqment", "paket", "status", "qiymət_AZN", "qiymət_mənbəyi", "əlavə_xidmətlər", "öhdəliklər", "iş_sahəsi", "təhvil_qovluq_ID",
            "exchange_qovluq_ID", "təsdiqli_mənbə_qovluq_ID", "qeyd", "ay"]
    rows = [head]
    for name, c in d["clients"].items():
        t = S.terms_for(name, month, d)
        fl = workspace.load(name, df.FOLDERS, {}) if name in workspace.registry() else {}
        rows.append([c.get("client_id") or "", name, t["segment"] or "", t["package"] or "", t["status"], _join(t["price_azn"]), t.get("price_source") or "", _join(t["addons"]),
                     _join(t["commitments"]), workspace.registry().get(name, {}).get("slug", ""), fl.get("delivery", "") or "", fl.get("exchange", "") or "",
                     _join(mapped.get(name, [])), c.get("note", ""), month])
    return rows


def package_rows(d: dict[str, Any]) -> list[list[str]]:
    rows = [["paket_kodu", "ad", "qiymət_AZN", "daxil_etdiyi_paketlər", "xidmətlər", "aylıq_kvota", "qaydalar_təyin_olunmayıb"]]
    for code, p in d["packages"].items():
        rows.append([code, p["name"], _join(p["price_azn"]), _join(p.get("includes_packages", [])), _join(p["services"]),
                     json.dumps(p.get("monthly_quota", {}), ensure_ascii=False), "bəli" if p.get("rules_pending") else ""])
    return rows


def addon_rows(d: dict[str, Any]) -> list[list[str]]:
    rows = [["addon_id", "xidmət", "standart_paketə_daxildir", "qiymət_AZN", "qeyd"]]
    for k, a in d["addons"].items():
        rows.append([k, a["name"], "xeyr" if not a["standard_included"] else "bəli", _join(a["price_azn"]), "yalnız istifadəçi təsdiqi ilə aktivləşir; qiymət təyin olunmayıb"])
    return rows


def history_rows(d: dict[str, Any]) -> list[list[str]]:
    rows = [["seq", "vaxt", "kim", "müştəri", "növ", "effektiv_ay", "məlumat", "əvvəl", "qeyd"]]
    for e in d["history"]:
        rows.append([str(e["seq"]), e["ts"], e["actor"], e["client"], e["kind"], e["effective_month"], json.dumps(e["data"], ensure_ascii=False, sort_keys=True),
                     json.dumps(e.get("before"), ensure_ascii=False, sort_keys=True), e.get("note", "")])
    return rows


def build(d: dict[str, Any], month: str) -> dict[str, list[list[str]]]:
    return {DOCS[0]: master_rows(d, month), DOCS[1]: package_rows(d), DOCS[2]: addon_rows(d), DOCS[3]: history_rows(d)}


def to_csv(rows: list[list[str]]) -> str:
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def _norm(rows: list[list[str]]) -> list[list[str]]:
    out = [[c.strip() for c in r] for r in rows]
    while out and not any(out[-1]):
        out.pop()
    return [r + [""] * (max(map(len, out)) - len(r)) if out else r for r in out]


def parse_csv(text: str) -> list[list[str]]:
    return _norm(list(csv.reader(io.StringIO(text))))


class Sheets(Protocol):
    def find(self, name: str, parent: str) -> list[dict[str, Any]]: ...
    def create(self, name: str, parent: str, csv_text: str) -> dict[str, Any]: ...
    def update(self, file_id: str, csv_text: str) -> None: ...
    def export_csv(self, file_id: str) -> str: ...


class RealSheets:
    def find(self, name: str, parent: str) -> list[dict[str, Any]]:
        q = f"'{parent}' in parents and trashed = false and name = '{name.replace(chr(39), chr(92) + chr(39))}'"
        r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files", headers=gt._headers(), timeout=30,
                                           params={"q": q, "pageSize": 20, "supportsAllDrives": "true", "includeItemsFromAllDrives": "true", "fields": "files(id,name,mimeType,ownedByMe,webViewLink)"}))
        if r.status_code != 200:
            raise df.FlowError(f"Drive axtarışı alınmadı ({r.status_code})")
        return r.json()["files"]

    def create(self, name: str, parent: str, csv_text: str) -> dict[str, Any]:
        meta = {"name": name, "parents": [parent], "mimeType": SHEET_MIME}
        r = gt._retry(lambda: requests.post(f"{gt.API}/upload/drive/v3/files", headers=gt._headers(), timeout=60,
                                            params={"uploadType": "multipart", "fields": "id,name,webViewLink", "supportsAllDrives": "true"},
                                            files={"metadata": ("m", json.dumps(meta), "application/json; charset=UTF-8"), "file": ("f", csv_text.encode("utf-8"), "text/csv")}))
        if r.status_code != 200:
            raise df.FlowError(f"sənəd yaradılmadı ({r.status_code}): {name}")
        return r.json()

    def update(self, file_id: str, csv_text: str) -> None:
        r = gt._retry(lambda: requests.patch(f"{gt.API}/upload/drive/v3/files/{file_id}", headers={**gt._headers(), "Content-Type": "text/csv"}, timeout=60,
                                             params={"uploadType": "media", "supportsAllDrives": "true"}, data=csv_text.encode("utf-8")))
        if r.status_code != 200:
            raise df.FlowError(f"sənəd yenilənmədi ({r.status_code}) — yalnız tətbiqin yaratdığı sənədlər yenilənə bilər")

    def export_csv(self, file_id: str) -> str:
        r = gt._retry(lambda: requests.get(f"{gt.API}/drive/v3/files/{file_id}/export", headers=gt._headers(), params={"mimeType": "text/csv"}, timeout=60))
        if r.status_code != 200:
            raise df.FlowError(f"sənəd oxunmadı ({r.status_code})")
        return r.content.decode("utf-8")


def check_readonly(sheets: Sheets, parent: str = AGENCY_FOLDER) -> list[dict[str, Any]]:
    """Dəyişiklik etməyən yoxlama: hansı sənədlər artıq var (dublikat yaradılmasın)."""
    return [{"name": PREFIX + n, "existing": [{"id": f["id"], "owned": f.get("ownedByMe")} for f in sheets.find(PREFIX + n, parent)]} for n in DOCS]


def publish(sheets: Sheets, d: dict[str, Any], month: str, parent: str = AGENCY_FOLDER, *, dry: bool = False) -> list[dict[str, Any]]:
    out = []
    for doc, rows in build(d, month).items():
        name = PREFIX + doc
        want = _norm(rows)
        found = sheets.find(name, parent)
        if len(found) > 1:
            out.append({"name": name, "action": "BLOCKED", "why": f"Drive-da {len(found)} eyni adlı sənəd var — dublikatı özünüz həll edin (avtomatik silinmir)"})
            continue
        if not found:
            if dry:
                out.append({"name": name, "action": "WOULD_CREATE"})
                continue
            f = sheets.create(name, parent, to_csv(rows))
            action, fid = "CREATED", f["id"]
        else:
            fid = found[0]["id"]
            have = parse_csv(sheets.export_csv(fid))
            if have == want:
                out.append({"name": name, "id": fid, "action": "UNCHANGED", "verified": True})
                continue
            if doc == "Change History" and want[: len(have)] != have:           # yalnız artır: köhnə sətirlər dəyişməz qalmalıdır
                out.append({"name": name, "id": fid, "action": "BLOCKED", "why": "Change History-nin mövcud sətirləri dəyişib — yalnız əlavə olunmalıdır"})
                continue
            if dry:
                out.append({"name": name, "id": fid, "action": "WOULD_UPDATE"})
                continue
            sheets.update(fid, to_csv(rows))
            action = "UPDATED"
        out.append({"name": name, "id": fid, "action": action, "verified": parse_csv(sheets.export_csv(fid)) == want})
    return out
