"""Content Planner Agent üçün strukturlaşdırılmış kontent təsnifatı (hər hazır video üçün bir JSON).

Faktiki sahələr (müştəri, müddət, mənbə) layihədən avtomatik doldurulur. Yaradıcı sahələr (mövzu, auditoriya, hook,
CTA, caption…) agent tərəfindən YALNIZ danışıq/profil əsasında yazılır; məlum olmayan `null` qalır və `validate` onu göstərir.
Qiymət, tarix, əlaqə kimi faktlar danışıqdan və ya istifadəçidən gəlməlidir — uydurulmur.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

FIELDS = ["topic", "target_audience", "category", "purpose", "hook", "cta", "cover_title", "caption",
          "sales_potential", "post_order", "instagram_page"]
FACT_FIELDS = ["client", "video", "duration_s", "source_media", "qc_status", "drive_link"]
SALES = ("low", "medium", "high", "n/a")
PLACEHOLDERS = (None, "", "TODO")


def blank(client: str, video: str) -> dict[str, Any]:
    d: dict[str, Any] = {k: None for k in FACT_FIELDS + FIELDS}
    d.update(client=client, video=video, qc_status="not_checked", sales_reason=None, hook_draft=None, unverified=[])
    return d


def first_sentence(words: list[dict[str, Any]], max_words: int = 14) -> str:
    out: list[str] = []
    for w in words:
        out.append(w["w"])
        if re.search(r"[.?!…]$", w["w"]) or len(out) >= max_words:
            break
    return " ".join(out)


def prefill(client: str, video: str, words: list[dict[str, Any]] | None = None, duration: float | None = None,
            source_media: str | None = None) -> dict[str, Any]:
    d = blank(client, video)
    d["duration_s"] = round(duration, 1) if duration else None
    d["source_media"] = source_media
    if words:
        d["hook_draft"] = first_sentence(words)  # QARALAMA: agent real hook ilə əvəz edir
    return d


def validate(d: dict[str, Any]) -> list[str]:
    """Çatışmayan/yanlış sahələrin siyahısı (boşdursa — Content Planner-ə hazırdır)."""
    bad = [f"{k} boşdur" for k in FIELDS if d.get(k) in PLACEHOLDERS]
    if d.get("sales_potential") not in SALES + (None, ""):
        bad.append(f"sales_potential {SALES} içindən olmalıdır")
    if d.get("sales_potential") in ("medium", "high") and not d.get("sales_reason"):
        bad.append("sales_potential üçün səbəb (sales_reason) yoxdur")
    if d.get("qc_status") != "passed":
        bad.append(f"qc_status={d.get('qc_status')} — keyfiyyət yoxlamasından keçməyib")
    return bad


def save(d: dict[str, Any], folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / (re.sub(r"[^\w\-]+", "_", d["video"]) + ".json")
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


def export_planner(folder: Path) -> tuple[Path, Path, list[str]]:
    """Qovluqdakı bütün video metadata → `content_planner.json` + `.csv`; hazır olmayanlar siyahıda."""
    items = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))
             if p.name != "content_planner.json"]
    items.sort(key=lambda x: (str(x.get("post_order") or "~"), x["video"]))
    notready = [f"{x['video']}: {', '.join(validate(x))}" for x in items if validate(x)]
    jp, cp = folder / "content_planner.json", folder / "content_planner.csv"
    jp.write_text(json.dumps({"items": items, "not_ready": notready}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cols = FACT_FIELDS + FIELDS + ["sales_reason"]
    with cp.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(items)
    return jp, cp, notready
