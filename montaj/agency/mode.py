"""İki iş rejimi (istifadəçi daimi qaydası 2026-12-02).

DEVELOPMENT MODE — sistemin qurulması, kod dəyişiklikləri, geniş testlər, yeni funksiyalar.
PRODUCTION MODE  — gündəlik real müştəri videolarının SÜRƏTLİ montajı: hər yeni video üçün bütün test dəsti (188+ test) YENİDƏN işə salınmır.
Tam test dəsti yalnız sistem DƏYİŞDİKDƏ (kod barmaq izi `test_stamp.json`-dakından fərqlənəndə) və ya texniki ehtiyac olanda icra olunur.
Production rejimində konkret videoya aid MƏCBURİ yoxlamalar (qc_suite + prevention.json) HƏR ZAMAN aparılır.
Barmaq izi YALNIZ icra koduna baxır (montaj/**/*.py, agency/rules/*.json, prevention.json) — müştəri yaddaşı/profil/hesabat dəyişikliyi tam test tələb etmir.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from montaj.agency import prevention

ROOT = Path(__file__).resolve().parents[2]
STAMP = Path(__file__).resolve().parent / "test_stamp.json"


def code_fingerprint() -> str:
    files = sorted((ROOT / "montaj").rglob("*.py")) + sorted((ROOT / "montaj" / "agency" / "rules").glob("*.json")) + [ROOT / "montaj" / "editing_errors" / "prevention.json"]
    h = hashlib.sha256()
    for f in files:
        if "__pycache__" in f.parts or not f.is_file():
            continue
        h.update(str(f.relative_to(ROOT)).encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:20]


def current_mode() -> str:
    return "development" if os.environ.get("MONTAJ_MODE", "production").lower().startswith("dev") else "production"


def needs_full_tests() -> bool:
    try:
        return json.loads(STAMP.read_text(encoding="utf-8"))["fingerprint"] != code_fingerprint()
    except (OSError, ValueError, KeyError):
        return True


def stamp(passed: int, failed: int = 0, js_passed: int = 0) -> dict[str, Any]:
    if failed:
        raise ValueError("uğursuz test varsa stamp yazılmır")
    d = {"fingerprint": code_fingerprint(), "python_tests_passed": passed, "js_tests_passed": js_passed, "date": time.strftime("%Y-%m-%d %H:%M")}
    STAMP.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    return d


def production_plan(client: str) -> dict[str, Any]:
    """Production rejimində bu video üçün: tam test lazımdırmı + konkret videoya aid məcburi yoxlamalar."""
    chk = prevention.applicable(client)
    return {"mode": current_mode(), "run_full_test_suite": needs_full_tests() if current_mode() == "production" else True,
            "per_video_checks": [e["id"] + " " + e["error"][:50] for e in chk if e["status"] == "automated"],
            "manual_checks": [e["id"] for e in chk if e["status"] == "manual"],
            "qc_suite": "montaj.agency.qc_suite.run (paralel; üz rəngi, A/V sinxron, qara/donmuş kadr, əyrilik, təkrar cümlə/son söz/pauza, səs səviyyəsi)"}
