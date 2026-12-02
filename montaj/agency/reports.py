"""Daily Reports sənədi (Control Center): `YYYY-MM-DD — Departament`; sahələr: tarix, departament, müştəri, tapşırıq ID,
giriş mənbəyi, nəticə, fayl linki, status, növbəti addım. Yazandan sonra OXUYUB təsdiqlənir (`verify_readback`)."""

from __future__ import annotations

import html
from typing import Any

# Control Center v1.0-ın 6 statusu + FAILED (istifadəçi 2026-12-02: uğursuz icra; yenidən icra oluna bilər)
STATUSES = ("PENDING", "IN PROGRESS", "COMPLETED", "WAITING APPROVAL", "REVISION", "BLOCKED", "FAILED", "ARCHIVE — UNVERIFIED")
DEPT = "Creative Production"
COLS = ("client", "task_id", "source", "source_file_id", "montage_date", "result", "file_link", "status", "next_step")
HEAD = ("Müştəri", "Tapşırıq ID", "Giriş mənbəyi", "Mənbə fayl ID", "Montaj tarixi", "Nəticə", "Fayl linki", "Status", "Növbəti addım")


def title(date: str, dept: str = DEPT, version: int = 1) -> str:
    return f"{date} — {dept}" + (f" v{version}" if version > 1 else "")


def next_version(date: str, existing_titles: list[str], dept: str = DEPT) -> int:
    """Daily Reports-da eyni gün+departament üçün mövcud sənədlərə görə növbəti versiya (1 = ilk).
    Konnektor mövcud sənədi yeniləyə bilmədiyi üçün dəyişiklik ayrıca versiyalı sənəd kimi yazılır; əvvəlkilər QORUNUR."""
    base = title(date, dept)
    n = 0
    for t in existing_titles:
        if t == base:
            n = max(n, 1)
        elif t.startswith(base + " v") and t[len(base) + 2:].isdigit():
            n = max(n, int(t[len(base) + 2:]))
    return n + 1


def validate(rows: list[dict[str, Any]]) -> list[str]:
    bad = []
    for i, r in enumerate(rows, 1):
        if r.get("status") not in STATUSES:
            bad.append(f"sətir {i}: status {r.get('status')!r} etibarsızdır")
        for k in ("client", "task_id", "source", "result", "next_step"):
            if not str(r.get(k) or "").strip():
                bad.append(f"sətir {i}: {k} boşdur")
        if r.get("kind") == "montage":
            for k in ("source_file_id", "montage_date"):
                if not str(r.get(k) or "").strip():
                    bad.append(f"sətir {i}: montaj sətri üçün {k} lazımdır")
        if r.get("status") == "COMPLETED" and not r.get("file_link"):
            bad.append(f"sətir {i}: COMPLETED üçün fayl linki lazımdır (link yoxdursa status COMPLETED ola bilməz)")
    return bad


def build_html(date: str, rows: list[dict[str, Any]], notes: list[str] | None = None, dept: str = DEPT, version: int = 1,
               previous_link: str = "") -> str:
    e = html.escape
    th = "".join(f"<th>{e(h)}</th>" for h in HEAD)
    trs = "".join("<tr>" + "".join(f"<td>{e(str(r.get(c) or '—'))}</td>" for c in COLS) + "</tr>" for r in rows)
    nl = "".join(f"<li>{e(n)}</li>" for n in (notes or []))
    prev = f" · Əvvəlki versiya (qorunub): {e(previous_link)}" if previous_link else ""
    return (f"<html><body><h1>{e(title(date, dept, version))}</h1><p>Tarix: {e(date)} · Departament: {e(dept)} · Protokol: Control Center v1.0 · Versiya: {version}{prev}</p>"
            f"<table border='1'><tr>{th}</tr>{trs}</table><h2>Qeydlər, yazma/icazə xətaları, həll olunmayanlar</h2><ul>{nl or '<li>yoxdur</li>'}</ul>"
            "</body></html>")


def verify_readback(rows: list[dict[str, Any]], text: str) -> list[str]:
    """Drive-dan geri oxunmuş mətndə hər tapşırıq ID-si, statusu və faylı linki var? Çatışmayanların siyahısı."""
    miss = []
    text = text.replace("\\", "")  # Drive oxuma formatı "_" simvolunu "\_" kimi qaçırır
    for r in rows:
        for k in ("task_id", "status", "file_link"):
            v = str(r.get(k) or "")
            if v and v not in text:
                miss.append(f"{r['task_id']}: {k}={v[:40]} geri oxunan mətndə yoxdur")
    return miss
