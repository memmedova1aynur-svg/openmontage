"""Performance Monitoring + vaxt büdcəsi (istifadəçi daimi tələbi 2026-12-02).

Vaxt standartı (faylın endirilməsindən hazır, keyfiyyət yoxlamasından keçmiş MP4 nəticəsinə qədər): standart Reels 4–5 dəq, mürəkkəb 6–7 dəq, maksimum hədəf 10 dəq.
Mərhələlər: queue_wait (növbə/istifadəçi-icazə gözləməsi — büdcəyə DAXİL DEYİL, ayrıca göstərilir), network_wait (şəbəkə gözləməsi: model yükləmə/proxy; ayrıca),
download, transcription, analysis, edit_render, qc, upload. `evaluate` büdcəni yoxlayır, aşıldıqda səbəbi (ən böyük mərhələ) və tədbiri müəyyənləşdirir.
Yarımçıq/yoxlanılmamış video heç vaxt COMPLETED sayılmır (`final_status`).
"""

from __future__ import annotations

import json
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from montaj.config import data_dir

STAGES = ("queue_wait", "network_wait", "download", "transcription", "analysis", "edit_render", "qc", "upload")
EXCLUDED = {"queue_wait"}                       # gözləmə büdcəyə daxil deyil, ayrıca göstərilir
BUDGET_MIN = {"standard": 5.0, "complex": 7.0, "max": 10.0}
OPTIONAL = ("extra_variants", "thorough_qc", "extra_upload")     # büdcə aşılanda dayandırılan lazımsız əməliyyatlar
CAUSE_FIX = {
    "download": "fayl endirmə yavaşdır: Drive API streaming/resume; təkrar endirmə yox (keş)",
    "transcription": "transkripsiya: model keşi və analiz keşindən istifadə; yalnız large-v3-turbo; eyni faylı təkrar tanımayın",
    "analysis": "analiz: nəticə keşləndi? eyni video təkrar analiz olunmamalıdır",
    "edit_render": "render: yalnız dəyişən hissəni yenidən render edin; variant sayını artırmayın; exportPreset ölçülmüş şəkildə seçin",
    "qc": "keyfiyyət yoxlaması: paralel icra, retake rejimi (small); hero olmayan videoda accurate rejim yoxdur",
    "upload": "yükləmə: resumable parçalar; eyni faylı təkrar yükləməyin",
    "network_wait": "şəbəkə: model/paket endirməsi — modelləri əvvəlcədən keşləyin",
}


class Run:
    def __init__(self, source_id: str, client: str, complexity: str = "standard", clock=time.time):
        self.source_id, self.client, self.complexity, self.clock = source_id, client, complexity, clock
        self.t0 = clock()
        self.stages: dict[str, float] = {}
        self.notes: list[str] = []
        self.skipped: list[str] = []

    @contextmanager
    def stage(self, name: str):
        if name not in STAGES:
            raise ValueError(f"naməlum mərhələ: {name}")
        s = self.clock()
        try:
            yield
        finally:
            self.stages[name] = self.stages.get(name, 0.0) + (self.clock() - s)

    def add(self, name: str, seconds: float) -> None:
        self.stages[name] = self.stages.get(name, 0.0) + seconds

    def elapsed_budget(self) -> float:
        return sum(v for k, v in self.stages.items() if k not in EXCLUDED)

    def should_skip_optional(self) -> bool:
        """Büdcənin 80 %-i (maksimum hədəfin 8 dəq) keçibsə lazımsız əməliyyatlar dayandırılır; görülmüş iş qorunur."""
        return self.elapsed_budget() / 60 >= 0.8 * BUDGET_MIN["max"]

    def skip(self, op: str) -> bool:
        if self.should_skip_optional():
            self.skipped.append(op)
            return True
        return False

    def evaluate(self) -> dict[str, Any]:
        mins = self.elapsed_budget() / 60
        target = BUDGET_MIN[self.complexity]
        status = "ON_TARGET" if mins <= target else ("OVER_TARGET" if mins <= BUDGET_MIN["max"] else "OVER_MAX")
        active = {k: v for k, v in self.stages.items() if k not in EXCLUDED}
        top = max(active, key=active.get) if active else None
        return {"minutes": round(mins, 2), "target_minutes": target, "max_minutes": BUDGET_MIN["max"], "status": status,
                "cause": None if status == "ON_TARGET" else {"stage": top, "seconds": round(active[top], 1), "share": round(active[top] / max(1e-9, sum(active.values())), 2), "fix": CAUSE_FIX.get(top, "")},
                "skipped_optional": self.skipped}

    def final_status(self, qc_passed: bool, unverified: list[str] | None = None) -> str:
        """Yalnız yoxlanılmış (QC keçib, yoxlanmayan məqam qalmayıb) video COMPLETED ola bilər; qalan hallarda WAITING APPROVAL/BLOCKED."""
        if not qc_passed:
            return "BLOCKED" if "qc" in self.stages else "IN PROGRESS"
        return "WAITING APPROVAL" if unverified else "COMPLETED"

    def record(self) -> dict[str, Any]:
        ev = self.evaluate()
        return {"source_file_id": self.source_id, "client": self.client, "complexity": self.complexity, "wall_seconds": round(self.clock() - self.t0, 1),
                "stages_seconds": {k: round(v, 1) for k, v in self.stages.items()}, "queue_wait_seconds": round(self.stages.get("queue_wait", 0.0), 1),
                "network_seconds": round(self.stages.get("download", 0.0) + self.stages.get("upload", 0.0) + self.stages.get("network_wait", 0.0), 1),
                "budget": ev, "notes": self.notes, "date": time.strftime("%Y-%m-%d %H:%M")}

    def save(self) -> Path:
        d = data_dir() / "perf"
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{self.source_id[:24]}_{time.strftime('%Y%m%d-%H%M%S')}.json"
        p.write_text(json.dumps(self.record(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return p


def history() -> list[dict[str, Any]]:
    d = data_dir() / "perf"
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(d.glob("*.json"))] if d.is_dir() else []
