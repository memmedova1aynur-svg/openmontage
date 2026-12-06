"""Dizayn istehsalatı: faktiki PNG faylları (karusel, poster, Reels cover, Highlight cover).

Pillow + yerli şriftlər (Inter / DejaVu — ə Ə ğ Ğ ı İ ö Ö ü Ü ş Ş ç Ç glifləri yoxlanır; çatışan glif = xəta, sessiz əvəzetmə yoxdur).
Rəng/şrift müştərinin Creative Master Profile-ından gəlir; profildə təsdiqli vizual DNA yoxdursa neytral palitra və `provisional=True`.
Hər render yoxlanır (`verify`): ölçü, boş deyil, mətn/fon kontrastı (WCAG), kənar boşluq.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from montaj.studio import profile

AZ = "əƏğĞıİöÖüÜşŞçÇ"
FONT_DIRS = (Path("/usr/share/fonts/opentype/inter"), Path("/usr/share/fonts/truetype/dejavu"))
MARGIN = 90
SIZES = {"carousel": (1080, 1350), "poster": (1080, 1350), "reels_cover": (1080, 1920), "highlight_cover": (1080, 1920)}


class DesignError(Exception):
    pass


def font_path(family: str = "Inter", bold: bool = True) -> Path:
    cands = ([f"Inter-{'Bold' if bold else 'Regular'}.otf"] if family == "Inter" else []) + [f"DejaVuSans{'-Bold' if bold else ''}.ttf"]
    for d in FONT_DIRS:
        for c in cands:
            if (d / c).is_file():
                return d / c
    raise DesignError("yerli şrift tapılmadı (Inter/DejaVu)")


_CMAP: dict[str, set[int]] = {}


def missing_glyphs(text: str, fpath: Path) -> list[str]:
    cm = _CMAP.setdefault(str(fpath), set(TTFont(str(fpath)).getBestCmap()))
    return sorted({ch for ch in text if not ch.isspace() and ord(ch) not in cm})


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _lum(rgb: tuple[int, int, int]) -> float:
    def f(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = _lum(_hex(a)), _lum(_hex(b))
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = f"{cur} {w}".strip()
            if draw.textlength(t, font=font) <= max_w:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def _fit(draw: ImageDraw.ImageDraw, text: str, fpath: Path, box_w: int, box_h: int, start: int, minimum: int = 28) -> tuple[ImageFont.FreeTypeFont, list[str], int]:
    miss = missing_glyphs(text, fpath)
    if miss:
        raise DesignError(f"şriftdə glif yoxdur: {''.join(miss)} ({fpath.name})")
    size = start
    while size >= minimum:
        f = ImageFont.truetype(str(fpath), size)
        lines = _wrap(draw, text, f, box_w)
        lh = int(size * 1.18)
        if len(lines) * lh <= box_h and all(draw.textlength(ln, font=f) <= box_w for ln in lines):
            return f, lines, lh
        size -= 4
    raise DesignError(f"mətn qutuya sığmır: «{text[:40]}…»")


def _text_block(img: Image.Image, text: str, *, y: int, box_h: int, fpath: Path, color: str, start: int, align: str = "left", min_size: int = 28) -> dict[str, Any]:
    d = ImageDraw.Draw(img)
    w = img.width - 2 * MARGIN
    f, lines, lh = _fit(d, text, fpath, w, box_h, start, min_size)
    yy = y
    for ln in lines:
        tw = d.textlength(ln, font=f)
        x = MARGIN if align == "left" else int((img.width - tw) / 2)
        d.text((x, yy), ln, font=f, fill=_hex(color))
        yy += lh
    return {"text": text, "lines": len(lines), "size": f.size, "y0": y, "y1": yy, "color": color}


def _base(kind: str, tokens: dict[str, Any]) -> Image.Image:
    return Image.new("RGB", SIZES[kind], _hex(tokens["palette"]["bg"]))


def _meta(kind: str, path: Path, tokens: dict[str, Any], blocks: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {"kind": kind, "path": str(path), "size": list(SIZES[kind]), "provisional": tokens["provisional"], "blocks": blocks,
            "contrast": contrast(tokens["palette"]["fg"], tokens["palette"]["bg"]), **extra}


def render_carousel(client: str, slides: list[dict[str, str]], outdir: Path) -> list[dict[str, Any]]:
    """slides: [{'title':..., 'body':...}]. İlk slayd örtük (hook), sonuncu çağırış. Slayd nömrəsi 'n/N'."""
    t = profile.visual_tokens(client)
    outdir.mkdir(parents=True, exist_ok=True)
    fb, fr = font_path(t["font"], True), font_path(t["font"], False)
    res = []
    for i, s in enumerate(slides, 1):
        img = _base("carousel", t)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, img.width, 18], fill=_hex(t["palette"]["accent"]))
        blocks = [_text_block(img, s["title"], y=220, box_h=520, fpath=fb, color=t["palette"]["fg"], start=96, min_size=44)]
        if s.get("body"):
            blocks.append(_text_block(img, s["body"], y=780, box_h=360, fpath=fr, color=t["palette"]["fg"], start=48, min_size=30))
        blocks.append(_text_block(img, f"{i}/{len(slides)}", y=img.height - 150, box_h=70, fpath=fr, color=t["palette"]["accent"] if contrast(t["palette"]["accent"], t["palette"]["bg"]) >= 3 else t["palette"]["fg"], start=40, align="left"))
        p = outdir / f"carousel_{i:02d}.png"
        img.save(p)
        res.append(_meta("carousel", p, t, blocks, index=i))
    return res


def render_poster(client: str, title: str, subtitle: str, outdir: Path) -> dict[str, Any]:
    t = profile.visual_tokens(client)
    outdir.mkdir(parents=True, exist_ok=True)
    img = _base("poster", t)
    d = ImageDraw.Draw(img)
    d.rectangle([MARGIN, 150, MARGIN + 220, 166], fill=_hex(t["palette"]["accent"]))
    fb, fr = font_path(t["font"], True), font_path(t["font"], False)
    blocks = [_text_block(img, title, y=260, box_h=700, fpath=fb, color=t["palette"]["fg"], start=120, min_size=52),
              _text_block(img, subtitle, y=1010, box_h=240, fpath=fr, color=t["palette"]["fg"], start=48, min_size=28)]
    p = outdir / "poster.png"
    img.save(p)
    return _meta("poster", p, t, blocks)


def render_reels_cover(client: str, title: str, outdir: Path, frame: Path | None = None) -> dict[str, Any]:
    """1080×1920; mətn Instagram profilində 3:4 mərkəz kəsiyində (y 240…1680) qalır."""
    t = profile.visual_tokens(client)
    outdir.mkdir(parents=True, exist_ok=True)
    img = _base("reels_cover", t)
    if frame and Path(frame).is_file():
        fr = Image.open(frame).convert("RGB")
        k = max(img.width / fr.width, img.height / fr.height)
        fr = fr.resize((int(fr.width * k), int(fr.height * k)))
        img.paste(fr.crop(((fr.width - img.width) // 2, (fr.height - img.height) // 2, (fr.width + img.width) // 2, (fr.height + img.height) // 2)))
        ov = Image.new("RGB", img.size, _hex(t["palette"]["bg"]))
        img = Image.blend(img, ov, 0.78)                       # mətn oxunaqlığı üçün fon qatı (kontrast bg-yə görə hesablanır)
    fb = font_path(t["font"], True)
    blocks = [_text_block(img, title, y=640, box_h=640, fpath=fb, color=t["palette"]["fg"], start=132, min_size=56)]
    p = outdir / "reels_cover.png"
    img.save(p)
    return _meta("reels_cover", p, t, blocks, safe_zone_3x4=[240, 1680], uses_video_frame=bool(frame))


def render_highlight_cover(client: str, label: str, outdir: Path) -> dict[str, Any]:
    """1080×1920; işarə dairəvi kəsik (mərkəz 600 px) daxilindədir."""
    t = profile.visual_tokens(client)
    outdir.mkdir(parents=True, exist_ok=True)
    img = _base("highlight_cover", t)
    d = ImageDraw.Draw(img)
    cx, cy, r = img.width // 2, img.height // 2, 300
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=_hex(t["palette"]["accent"]), width=14)
    fb = font_path(t["font"], True)
    miss = missing_glyphs(label, fb)
    if miss:
        raise DesignError(f"şriftdə glif yoxdur: {''.join(miss)}")
    f = ImageFont.truetype(str(fb), 250 if len(label) <= 2 else 120)
    tw = d.textlength(label, font=f)
    d.text((cx - tw / 2, cy - f.size * 0.62), label, font=f, fill=_hex(t["palette"]["fg"]))
    p = outdir / f"highlight_{re.sub(r'[^A-Za-z0-9]+', '_', label)}.png"
    img.save(p)
    return _meta("highlight_cover", p, t, [{"text": label, "circle_r": r}], circle_safe_px=2 * r)


def verify(meta: dict[str, Any]) -> dict[str, Any]:
    """Faktiki render yoxlaması: fayl var, ölçü doğru, boş deyil, kontrast ≥4.5 (böyük mətn üçün ≥3), mətn kənar boşluğuna girmir."""
    problems: list[str] = []
    p = Path(meta["path"])
    if not p.is_file() or p.stat().st_size < 2000:
        return {"ok": False, "problems": ["fayl yoxdur və ya çox kiçikdir"], "path": str(p)}
    img = Image.open(p).convert("RGB")
    if list(img.size) != meta["size"]:
        problems.append(f"ölçü {img.size} ≠ {meta['size']}")
    small = img.resize((64, 64))
    distinct = len(small.getcolors(4096) or [])
    if distinct < 4:
        problems.append("şəkil demək olar ki, boşdur")
    if meta["contrast"] < 4.5:
        problems.append(f"mətn/fon kontrastı {meta['contrast']} < 4.5")
    for b in meta["blocks"]:
        if "y1" in b and (b["y1"] > img.height - 40):
            problems.append("mətn aşağı kənara çatır")
    return {"ok": not problems, "problems": problems, "path": str(p), "distinct_colors_64px": distinct, "contrast": meta["contrast"]}
