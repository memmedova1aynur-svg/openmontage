"""Instagram Feed Preview: 15 günlük kontentdən 3×3, 3×4, 3×6 profil önizləmələri.

Real hazır fayl (PNG/JPG) = «real» kafel; fayl yoxdursa = «konsept» (diaqonal ştrixlə və «KONSEPT» yazısı ilə açıq işarələnir).
Mövcud paylaşımlar (verilibsə) yeni dizaynlardan sonra gəlir; verilməyibsə uyğunluq qiymətləndirilmir və bu açıq yazılır.
Kafel nisbəti 3:4 (Instagram profil şəbəkəsi). Uyğunluq balı — rəng məsafəsi əsaslı sadə ölçmədir (estetik mühakimə əvəzi deyil).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from montaj.studio import design

LAYOUTS = {"3x3": (3, 3), "3x4": (3, 4), "3x6": (3, 6)}
CELL_W, CELL_H, GAP, HEAD = 360, 480, 6, 96


def _mean(path: Path) -> tuple[float, float, float]:
    im = Image.open(path).convert("RGB").resize((24, 32))
    r, g, b = (sum(ch.tobytes()) / (24 * 32) for ch in im.split())
    return (r, g, b)


def _dist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) ** 0.5


def tile(path: str | Path | None, label: str = "", kind: str | None = None) -> dict[str, Any]:
    real = bool(path) and Path(path).is_file()                     # type: ignore[arg-type]
    return {"path": str(path) if real else None, "label": label, "kind": kind or ("real" if real else "concept")}


def compatibility(new_tiles: list[dict[str, Any]], existing: list[dict[str, Any]]) -> dict[str, Any]:
    nr = [t for t in new_tiles if t["kind"] == "real" and t["path"]]
    er = [t for t in existing if t["kind"] == "real" and t["path"]]
    nm = [_mean(Path(t["path"])) for t in nr]
    em = [_mean(Path(t["path"])) for t in er]
    out: dict[str, Any] = {"new_real": len(nr), "new_concept": len(new_tiles) - len(nr), "existing_real": len(er)}
    if len(nm) >= 2:
        d = sum(_dist(nm[i], nm[i + 1]) for i in range(len(nm) - 1)) / (len(nm) - 1)
        out["internal_harmony"] = round(max(0.0, 100 - d / 441 * 220), 1)
    else:
        out["internal_harmony"] = None
    if nm and em:
        mn = tuple(sum(c[i] for c in nm) / len(nm) for i in range(3))
        me = tuple(sum(c[i] for c in em) / len(em) for i in range(3))
        out["fit_with_existing"] = round(max(0.0, 100 - _dist(mn, me) / 441 * 220), 1)           # type: ignore[arg-type]
        out["fit_note"] = "orta rəng məsafəsi"
    else:
        out["fit_with_existing"] = None
        out["fit_note"] = "mövcud paylaşımlar təqdim olunmayıb və ya real dizayn yoxdur — uyğunluq QİYMƏTLƏNDİRİLMƏDİ"
    return out


def _hatch(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], color: tuple[int, int, int]) -> None:
    x0, y0, x1, y1 = box
    for k in range(-(y1 - y0), x1 - x0, 28):
        draw.line([(x0 + k, y1), (x0 + k + (y1 - y0), y0)], fill=color, width=3)


def render(tiles: list[dict[str, Any]], layout: str, out: Path, *, existing: list[dict[str, Any]] | None = None, title: str = "Feed önizləmə") -> dict[str, Any]:
    """`tiles` — yeni (≤15 günlük) kafellər, ən yenisi birinci. `existing` — mövcud paylaşımlar (ixtiyari)."""
    if layout not in LAYOUTS:
        raise ValueError(f"layout: {', '.join(LAYOUTS)}")
    cols, rows = LAYOUTS[layout]
    n = cols * rows
    existing = existing or []
    seq = (tiles + existing)[:n]
    W = cols * CELL_W + (cols + 1) * GAP
    H = HEAD + rows * CELL_H + (rows + 1) * GAP
    img = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(str(design.font_path("Inter", True)), 30)
    fr = ImageFont.truetype(str(design.font_path("Inter", False)), 24)
    shown_new = min(len(tiles), n)
    n_real = sum(1 for t in seq[:shown_new] if t["kind"] == "real")
    n_concept = shown_new - n_real
    status = "REAL" if n_concept == 0 and shown_new else ("KONSEPT" if n_real == 0 else "QARIŞIQ")
    d.text((GAP + 10, 14), f"{title} · {layout} · {status}", font=fb, fill=(20, 20, 20))
    d.text((GAP + 10, 56), f"yeni real: {n_real} · yeni konsept: {n_concept} · mövcud paylaşım: {max(0, len(seq) - shown_new)}", font=fr, fill=(90, 90, 90))
    for i in range(n):
        r, c = divmod(i, cols)
        x0, y0 = GAP + c * (CELL_W + GAP), HEAD + GAP + r * (CELL_H + GAP)
        box = (x0, y0, x0 + CELL_W, y0 + CELL_H)
        if i >= len(seq):
            d.rectangle(box, fill=(235, 235, 235))
            _hatch(d, box, (215, 215, 215))
            d.text((x0 + 14, y0 + 14), "BOŞ (paylaşım yoxdur)", font=fr, fill=(120, 120, 120))
            continue
        t = seq[i]
        if t["kind"] == "real" and t["path"]:
            im = Image.open(t["path"]).convert("RGB")
            k = max(CELL_W / im.width, CELL_H / im.height)
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))))
            img.paste(im.crop(((im.width - CELL_W) // 2, (im.height - CELL_H) // 2, (im.width + CELL_W) // 2, (im.height + CELL_H) // 2)), (x0, y0))
            if i >= shown_new:
                d.rectangle([x0, y0, x0 + 150, y0 + 30], fill=(40, 40, 40))
                d.text((x0 + 8, y0 + 2), "mövcud", font=fr, fill=(255, 255, 255))
        else:
            d.rectangle(box, fill=(238, 232, 220))
            _hatch(d, box, (214, 200, 170))
            d.rectangle([x0, y0, x0 + 190, y0 + 34], fill=(150, 90, 20))
            d.text((x0 + 8, y0 + 3), "KONSEPT", font=fr, fill=(255, 255, 255))
            if t.get("label"):
                d.text((x0 + 14, y0 + 60), design._wrap(d, t["label"], fr, CELL_W - 28)[0], font=fr, fill=(70, 50, 20))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    comp = compatibility(tiles[:shown_new], existing)
    return {"path": str(out), "layout": layout, "size": [W, H], "cells": n, "status": status, "new_real": n_real, "new_concept": n_concept,
            "existing_shown": max(0, len(seq) - shown_new), "compatibility": comp}


def render_all(tiles: list[dict[str, Any]], outdir: Path, *, existing: list[dict[str, Any]] | None = None, prefix: str = "feed") -> dict[str, dict[str, Any]]:
    res = {}
    for lay in LAYOUTS:
        tag = "" if all(t["kind"] == "real" for t in tiles[: LAYOUTS[lay][0] * LAYOUTS[lay][1]] if True) and tiles else "_KONSEPT"
        res[lay] = render(tiles, lay, outdir / f"{prefix}_{lay}{tag}.png", existing=existing)
    return res
