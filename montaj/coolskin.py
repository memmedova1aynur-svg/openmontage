"""Neytral/soyuq dəri tonu və təmiz ağ — istifadəçinin təsdiqlədiyi rəng korreksiyası (Aytən Cəlilova, Həll 1 v10, 2026-12-01).

Problem: avtomatik/adi korreksiya üzü sarı-narıncı edir ("sarı işıqda çəkilmiş kimi"). İstifadəçi bunu dəfələrlə rədd edib.
Həll (iki 3D LUT + yüngül balans), hamısı ffmpeg filtri kimi:
  1) yüngül soyutma (orta tonlar; kölgəyə demək olar toxunulmur — qara fon göyərməsin);
  2) white_neutral: açıq, az doymuş tonlar (ağ köynək, divar) neytral ağa çəkilir — dəriyə toxunmur;
  3) skin_neutral: yalnız dəri tonları (5°–45°): sarı-narıncı doyma ~20% azalır, ton bir az qırmızıya (sarıdan uzaq), parlaqlıq saxlanır;
  4) orta tonlarda daha bir az soyuq balans.
Ölçü hədəfi (üz): hue ≈ 18–20°, doyma ≈ 0.36–0.40 (əvvəl 21–22°, 0.45–0.48 idi).

  python -m montaj.coolskin <qovluq>      # LUT-ları yaradır və filtr sətrini çap edir
  from montaj.coolskin import filter_chain; vf = base_grade + "," + filter_chain(dir)
"""

from __future__ import annotations

import colorsys
import sys
from pathlib import Path

import numpy as np

N = 33


def _ss(e0: float, e1: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def write_luts(out: Path) -> tuple[Path, Path]:
    out.mkdir(parents=True, exist_ok=True)
    g = np.linspace(0, 1, N)
    white, skin = ['TITLE "white_neutral"', f"LUT_3D_SIZE {N}"], ['TITLE "skin_neutral"', f"LUT_3D_SIZE {N}"]
    for b in g:
        for gg in g:
            for r in g:
                c = np.array([r, gg, b])
                mx, mn = c.max(), c.min()
                sat = (mx - mn) / (mx + 1e-6)
                lum = 0.2126 * r + 0.7152 * gg + 0.0722 * b
                w = _ss(0.38, 0.16, sat) * _ss(0.48, 0.76, lum)
                o = c + w * 0.9 * (np.array([lum * 0.995, lum, lum * 1.012]) - c)
                white.append(" ".join(f"{v:.6f}" for v in np.clip(o, 0, 1)))
                h, s, v = colorsys.rgb_to_hsv(r, gg, b)
                hd = h * 360
                wh = _ss(0, 8, hd) * _ss(48, 30, hd) if hd < 60 else 0.0
                ws = wh * _ss(0.15, 0.30, s) * _ss(0.12, 0.30, v)
                r2, g2, b2 = colorsys.hsv_to_rgb(((hd - 2.5 * ws) / 360) % 1, s * (1 - 0.20 * ws), v)
                y0 = lum
                y1 = 0.2126 * r2 + 0.7152 * g2 + 0.0722 * b2
                k = y0 / (y1 + 1e-6) if y1 > 0 else 1.0
                skin.append(" ".join(f"{x:.6f}" for x in np.clip(np.array([r2, g2, b2]) * k, 0, 1)))
    pw, ps = out / "white_neutral.cube", out / "skin_neutral.cube"
    pw.write_text("\n".join(white) + "\n")
    ps.write_text("\n".join(skin) + "\n")
    return pw, ps


def filter_chain(out: Path) -> str:
    """Təsdiqlənmiş versiya (Həll 1 v15): qlobal ton çevirmə + ağ neytrallaşdırma. skin_neutral LUT dodaqları
    qeyri-təbii edir (v14 rədd edildi) — işlədilmir."""
    pw, ps = out / "white_neutral.cube", out / "skin_neutral.cube"
    if not (pw.is_file() and ps.is_file()):
        pw, ps = write_luts(out)
    return f"hue=h=-5:s=0.88,lut3d={pw}"


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    write_luts(d)
    print(filter_chain(d))
