"""Error Prevention System: hər aşkarlanan səhv üçün səbəb, düzəliş, müştəri, tətbiq sahəsi və təkrarın qarşısını alan TEST/YOXLAMA.

`montaj/editing_errors/prevention.json` hər səhvi bir yoxlama funksiyasına (`check`) və bir testə (`test`) bağlayır; `status`:
automated (kodla yoxlanır, testi var) | manual (dinləmə/baxış tələb edir — avtomatik test YOXDUR, açıq yazılır).
`precheck` yeni montajdan əvvəl avtomatik oxunur (`session new --client` çıxışına qoşulub): DNA, effektiv qaydalar, Error Library, yoxlamalar.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from montaj.agency import precedence
from montaj.master import errorlib

REGISTRY = Path(__file__).resolve().parents[1] / "editing_errors" / "prevention.json"


def load() -> list[dict[str, Any]]:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def resolve_check(dotted: str) -> Any:
    mod, _, fn = dotted.rpartition(".")
    return getattr(importlib.import_module(mod), fn)


def applicable(client: str) -> list[dict[str, Any]]:
    return [e for e in load() if "*" in e["clients"] or client in e["clients"]]


# --- əlavə yoxlamalar (branch kodunun üstündə nazik sarğılar) ---
def warm_face(rgb: np.ndarray, face: dict[str, float]) -> dict[str, Any]:
    """Üz sarı/narıncı/qırmızı görünür? (checks.skin_ok üzərində; 'üz sarı və narıncı olmasın' qaydası)."""
    from montaj.checks import skin_ok

    ok, msg, hsv = skin_ok(rgb, face)
    return {"ok": ok, "msg": msg, "hue_deg": round(hsv[0] * 360, 1), "sat": round(hsv[1], 2)}


def av_sync(mp4: Path, tol: float = 0.12) -> dict[str, Any]:
    """Səs və görüntü uzunluğu fərqi (yığımda toplanan kadr yuvarlaqlaşması səhvi — Hell1 v4–v11). Tolerantlıq 0,12 s (≈3 kadr: AAC quyruq payı 0,1 s normaldır, yalançı xəbərdarlıq verməsin)."""
    from montaj.final_qa import probe

    pr = probe(mp4)
    v = next((s for s in pr["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    if not a:
        return {"ok": False, "msg": "səs yoxdur", "diff": None}
    d = abs(float(v.get("duration") or 0) - float(a.get("duration") or 0))
    return {"ok": d <= tol, "msg": "" if d <= tol else f"səs/görüntü fərqi {d:.2f} s", "diff": round(d, 3)}


def summary(client: str) -> str:
    """`session new --client` zamanı çap olunan qısa xülasə (yeni montajdan əvvəl avtomatik oxunur)."""
    eff = precedence.effective(client)
    eff_lines = [f"  {t}: {r['winner']['value'][:90]} [{r['reason']}]" for t, r in eff.items() if r["winner"]["level"] <= 2]
    rules = errorlib.active_rules(client)
    chk = applicable(client)
    return ("— Müştəri qaydaları (avtomatik oxundu) —\n" + "\n".join(eff_lines[:14])
            + f"\n  Error Library (təsdiqli): {len(rules)} qayda; yoxlamalar: {sum(1 for c in chk if c['status'] == 'automated')} avtomatik, "
              f"{sum(1 for c in chk if c['status'] == 'manual')} əl ilə (dinləmə/baxış). Tam: python -m montaj.agency dna brief --client \"{client}\"")
