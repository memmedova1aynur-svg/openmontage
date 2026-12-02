"""Hər yeni montajın qeydi: mənbə fayl ID, müştəri, montaj tarixi, status, hazır video linki (arxiv siyasəti)."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from montaj.agency.reports import STATUSES
from montaj.config import data_dir
from montaj.errors import UserError

_ID = re.compile(r"^[A-Za-z0-9_-]{25,}$")


def path() -> Path:
    return data_dir() / "montage_records.json"


def load() -> list[dict[str, Any]]:
    try:
        return json.loads(path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def record(*, source_file_id: str, client: str, montage_date: str, status: str, output_link: str = "", task_id: str = "") -> dict[str, Any]:
    if not _ID.match(source_file_id):
        raise UserError("Mənbə fayl ID-si etibarsızdır.", "Drive fayl kodunu (≥25 simvol) yazın; qovluq/ad kifayət deyil.")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", montage_date):
        raise UserError("Montaj tarixi YYYY-MM-DD olmalıdır.")
    if status not in STATUSES:
        raise UserError(f"Status etibarsızdır: {status}", ", ".join(STATUSES))
    if status == "COMPLETED" and not output_link.startswith("http"):
        raise UserError("COMPLETED üçün hazır videonun Drive linki lazımdır.", "Link alınmayıbsa status COMPLETED yazılmır.")
    if not client.strip():
        raise UserError("Müştəri boşdur.")
    rec = {"source_file_id": source_file_id, "client": client, "montage_date": montage_date, "status": status, "output_link": output_link,
           "task_id": task_id, "recorded": time.strftime("%Y-%m-%d %H:%M")}
    items = load()
    items = [x for x in items if not (x["source_file_id"] == source_file_id and x["montage_date"] == montage_date and x["status"] == status)]
    items.append(rec)
    path().write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return rec


def report_row(rec: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "montage", "client": rec["client"], "task_id": rec["task_id"] or f"CP-{rec['montage_date'].replace('-', '')}-{rec['source_file_id'][:6]}",
            "source": f"fayl [file:{rec['source_file_id']}]", "source_file_id": rec["source_file_id"], "montage_date": rec["montage_date"],
            "result": "Montaj qeydi", "file_link": rec["output_link"], "status": rec["status"], "next_step": "—" if rec["status"] == "COMPLETED" else "icra/təsdiq gözlənilir"}
