"""Sürətli montaj mühərriki: ağır iş BİR dəfə, düzəlişlər onun üstündən.

  A  özül    — kəsilmiş hissələr + rəng (LUT) + saçdakı ağ ləkə + Muradın/danışanın maskası. Mənbədən bir keçid, diskdə saxlanır.
               Kadr ölçüsü və zoom özülə YAZILMIR: sonradan yaxın/uzaq/sürüşmə dəyişəndə keyfiyyət itmir (bir dəfə nümunələnir).
  B  qrafika — kadr ölçüsü, zoom, keçid, yazılar (danışanın arxasında), altyazı, son kart. Hissə-hissə (45 kadr) yığılır;
               hər hissənin barmaq izi var — dəyişməyən hissə yenidən yığılmır.
  C  səs     — ayrıca fayl; görüntü təkrar sıxılmadan qoşulur.

Plan — JSON (bax: PLAN_NUMUNE). Orijinal fayla toxunulmur. Danışanın üzü/bədəni dəyişdirilmir.
CLI: python -m montaj.agency.suretli ozul|yig|kadr plan.json …
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

W, H, F, HISSE = 1080, 1920, int(os.environ.get("MONTAJ_FPS", "30")), 45
VER = "4"
ALT_CEKI = 750
GVER = "8"   # qrafika kodunun versiyası: görünüşü dəyişən hər düzəlişdə artır
PLAN_NUMUNE = {
    "menbe": "xam.mp4", "hisseler": [[1.0, 6.2]], "vf": "hflip", "lut": ["a.cube"], "homoqrafiya": None, "sac": True,
    "is": "analysis/is1", "kadr": [1.2, 0.035, 0.115], "merkez": [540, 790], "zoom": [[0, 3, 1.0, 1.05, "s"]], "kecid": [3.0], "son": 6.2, "kart_s": 2.3,
    "ust": [{"nov": "soz", "m": "Başlıq", "a": 0.1, "b": 3, "x": 70, "y": 268, "olcu": 92, "ceki": 800, "reng": [250, 248, 243], "giris": "q"}],
    "alt": [{"a": 0, "b": 1.2, "setir": ["birinci", "ikinci"], "xett": "ikinci"}], "alt_reng": [20, 33, 58], "alt_yer": [520, 1340], "vurgu": [255, 184, 60],
    "kart": [], "srift": "Onest.ttf", "ses": "mix.wav",
}


# ------------------------------------------------------------------ zaman və həndəsə
def cum(segs: list[list[float]]) -> list[float]:
    c = [0.0]
    for a, b in segs:
        c.append(c[-1] + b - a)
    return c


def frame_sources(segs: list[list[float]], fps: float = F) -> list[tuple[int, float]]:
    """Hər çıxış kadrı üçün (hissə, mənbə vaxtı)."""
    c = cum(segs)
    n = int(c[-1] * fps + 1e-6)
    out, k = [], 0
    for i in range(n):
        t = (i + 0.5) / fps
        while k < len(segs) - 1 and t >= c[k + 1]:
            k += 1
        out.append((k, segs[k][0] + t - c[k]))
    return out


def zoom_at(k: list[list[Any]], t: float) -> float:
    for a, b, u, v, m in reversed(k):
        if t >= a - 1e-3:
            q = min(1.0, max(0.0, (t - a) / max(1e-6, b - a)))
            return u + (v - u) * (1 - (1 - q) ** 3 if m == "p" else q * q * q * (q * (6 * q - 15) + 10) if m == "e" else q)
    return 1.0


def _z(g: float, cx: float, cy: float) -> np.ndarray:
    return np.float64([[g, 0, cx * (1 - g)], [0, g, cy * (1 - g)], [0, 0, 1]])


def view(p: dict[str, Any], t: float) -> tuple[np.ndarray, float]:
    g = zoom_at(p.get("zoom", []), t)
    q, x, y = p.get("kadr", [1, 0, 0])
    m = np.float64(p["homoqrafiya"]) if p.get("homoqrafiya") else np.eye(3)
    c = next((x[2:] for x in p.get("merkezler", []) if x[0] <= t < x[1]), p.get("merkez", [540, 790]))
    return _z(g, *c) @ np.float64([[q, 0, -x * W * q], [0, q, -y * H * q], [0, 0, 1]]) @ m, g


# ------------------------------------------------------------------ A: özül
def _segmenter() -> Any:
    from montaj.agency import ekspert

    mp, _, seg = ekspert._detectors()
    return mp, seg


def person_hair(bgr: np.ndarray, y0: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """(maska 960x540 u8, saç 960x540 float) — bir seqmentasiya, kənarı işığa görə dəqiqləşdirilir. Pəncərə: y0-dan 1080 px."""
    mp, seg = _segmenter()
    h = cv2.resize(bgr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    y = y0 // 2
    win = h[y:y + 540]
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.resize(win, (256, 256), interpolation=cv2.INTER_AREA)[..., ::-1].copy())).confidence_masks
    r = [cv2.resize(np.squeeze(r[j].numpy_view()), (540, 540), interpolation=cv2.INTER_LINEAR) for j in (0, 1, 3)]
    m = 1 - r[0]
    g = cv2.cvtColor(win, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    b = lambda x: cv2.blur(x, (9, 9))
    mi, mm = b(g), b(m)
    k = (b(g * m) - mi * mm) / (b(g * g) - mi * mi + 1e-3)
    out = np.zeros((H // 2, W // 2), np.uint8)
    out[y:y + 540] = np.clip((b(k) * g + b(mm - k * mi) - 0.25) * 510, 0, 255).astype(np.uint8)
    hair = r[1].copy()
    rows = np.flatnonzero((r[2] > 0.5).sum(1) > 20)
    o = np.zeros((H // 2, W // 2), np.float32)
    if len(rows) >= 25:
        a, e = rows[0], rows[0] + (rows[-1] - rows[0]) * 0.35
        hair *= np.clip((e - np.arange(540)) / (0.3 * (e - a) + 1), 0, 1).astype(np.float32)[:, None]
        o[y:y + 540] = cv2.GaussianBlur(np.clip((hair - 0.35) / 0.5, 0, 1), (0, 0), 2.5)
    return out, o


def hair_fix(f: np.ndarray, hair: np.ndarray, thr: float = 50.0, k: float = 0.82) -> np.ndarray:
    """Saçdakı ağ ləkə ətraf saçın səviyyəsinə enir; qalan saç olduğu kimi qalır (tündləşdirmə yoxdur)."""
    if hair.max() < 0.2:
        return f
    ys, xs = np.flatnonzero(hair.max(1) > 0.05) * 2, np.flatnonzero(hair.max(0) > 0.05) * 2
    a, b, c, d = max(0, ys[0] - 30), min(H, ys[-1] + 30), max(0, xs[0] - 30), min(W, xs[-1] + 30)
    m = cv2.resize(hair, (W, H), interpolation=cv2.INTER_LINEAR)[a:b, c:d]
    r = f[a:b, c:d].astype(np.float32)
    y = cv2.transform(r, np.float32([[0.114, 0.587, 0.299]]))
    # 1) boz parıltı: hədd üstündəki işıq yumşalır, ton təbii tünd qəhvəyi qalır
    bl = cv2.GaussianBlur(y, (0, 0), 9)
    g = np.minimum((np.minimum(bl, 38) + np.maximum(bl - 38, 0) * 0.4 + 1) / (bl + 1), 1)[..., None]
    q = (m * 0.9)[..., None]
    r = r * (1 - q) + (y[..., None] * g * np.float32([0.80, 0.97, 1.13]) * 0.65 + r * g * 0.35) * q
    y = cv2.transform(r, np.float32([[0.114, 0.587, 0.299]]))
    # 2) qalan ağ ləkə
    n = cv2.GaussianBlur(m, (0, 0), 7) + 1e-3
    base = cv2.GaussianBlur(y * m, (0, 0), 7) / n
    e = np.maximum(base - thr, 0)
    g = (base - e * k) / (base + 1e-3)
    dt = y * g - base * g
    yn = base * g + dt * np.where(dt > 0, 0.8, 1)
    w = cv2.GaussianBlur(np.clip(e / 14, 0, 1) * m, (0, 0), 3)[..., None]
    q = yn[..., None] * np.float32([0.90, 0.97, 1.16]) * 0.75 + r * (yn / (y + 1))[..., None] * 0.25
    f[a:b, c:d] = np.clip(r * (1 - w) + q * w + 0.5, 0, 255).astype(np.uint8)
    return f


def _vf(p: dict[str, Any]) -> str:
    v = [f"fps={F}"] + ([p["vf"]] if p.get("vf") else []) + ["scale=in_range=pc:in_color_matrix=bt709:out_range=pc:flags=accurate_rnd+full_chroma_int" if p.get("tam_diapazon")
                                                             else "scale=in_color_matrix=bt709:out_range=pc:flags=accurate_rnd+full_chroma_int", "format=gbrp16le"]
    v += [f"lut3d=file={x}:interp=tetrahedral" for x in p.get("lut", [])]
    return ",".join([*v, "format=bgr24"])


def _enc(out: Path, w: int, h: int, pix: str, crf: int, preset: str, g: int, extra: tuple[str, ...] = ()) -> subprocess.Popen:
    fmt = "gray" if pix == "gray" else "yuv420p"
    vf = "format=gray" if pix == "gray" else "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p"
    col = () if pix == "gray" else ("-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv")
    return subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{w}x{h}", "-r", str(F), "-i", "-", "-vf", vf, "-pix_fmt", fmt,
                             "-c:v", "libx264", "-threads", "1", "-preset", preset, "-crf", str(crf), "-g", str(g), *extra, *col, str(out)], stdin=subprocess.PIPE)


def _chunks(n: int) -> list[tuple[int, int, int]]:
    return [(u, a, min(n, a + HISSE)) for u, a in enumerate(range(0, n, HISSE))]


def _read(cmd: list[str], size: int):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        while len(b := p.stdout.read(size)) == size:
            yield b
    finally:
        p.stdout.close()
        p.terminate()
        p.wait()


def base_key(p: dict[str, Any]) -> str:
    st = os.stat(p["menbe"])
    d = [VER, p["menbe"], st.st_size, p["hisseler"], p.get("vf"), p.get("sac", True), p.get("maska_y", 0), [hashlib.md5(Path(x).read_bytes()).hexdigest() for x in p.get("lut", [])]]
    return hashlib.md5(json.dumps(d).encode()).hexdigest()[:16]


def _base_chunk(p: dict[str, Any], u: int, a: int, b: int) -> None:
    d = Path(p["is"])
    src = frame_sources(p["hisseler"])[a:b]
    e, em = _enc(d / f"b{u:03d}.{os.getpid()}.tmp.mkv", W, H, "bgr24", 11, "superfast", 15), _enc(d / f"m{u:03d}.{os.getpid()}.tmp.mkv", W // 2, H // 2, "gray", 14, "veryfast", 15)
    i = 0
    while i < len(src):
        j = i
        while j < len(src) and src[j][0] == src[i][0]:
            j += 1
        ns = [int(t * F + 0.01) for _, t in src[i:j]]
        pre = min(4, ns[0])
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-ss", f"{max(0.0, (ns[0] - pre) / F - 0.01):.4f}", "-i", p["menbe"], "-vf", _vf(p), "-frames:v", str(ns[-1] - ns[0] + pre + 1), "-f", "rawvideo", "-"]
        got, w = ns[0] - pre, 0
        for raw in _read(cmd, W * H * 3):
            while w < len(ns) and ns[w] == got:
                f = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
                m, hair = person_hair(f, p.get("maska_y", 0))
                if p.get("sac", True):
                    f = hair_fix(f, hair)
                e.stdin.write(f.tobytes())
                em.stdin.write(m.tobytes())
                w += 1
            got += 1
        assert w == len(ns), f"mənbə kadrı çatmadı: {w}/{len(ns)}"
        i = j
    for x in (e, em):
        x.stdin.close()
        assert x.wait() == 0
    for k in "bm":
        (d / f"{k}{u:03d}.{os.getpid()}.tmp.mkv").replace(d / f"{k}{u:03d}.mkv")


# ------------------------------------------------------------------ B: qrafika
@lru_cache(None)
def _font(path: str, size: int, wght: int):
    from PIL import ImageFont

    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([wght])
    except OSError:
        pass
    return f


@lru_cache(None)
def sprite(path: str, text: str, size: int, wght: int, color: tuple[int, int, int], arc: float = 0, shadow: float = 0.42, kontur: int = 0) -> tuple[np.ndarray, int, float]:
    """Düz yazı (2x), premultiplied BGRA float32; anker — sol kənar, orta hündürlük. `arc` — qövsün hündürlüyü (px)."""
    from PIL import Image, ImageDraw

    f = _font(path, size * 2, wght)
    ln, p = f.getlength(text), 60
    h = int(size * 3.2) + int(abs(arc) * 2.4) + 2 * p
    img, y = Image.new("L", (int(ln) + 2 * p + 40, h), 0), h // 2 + int(size * 0.72)
    if not arc:
        dr = ImageDraw.Draw(img)
        if kontur:   # içi boş kontur yazı
            dr.text((p, y), text, font=f, fill=255, anchor="ls", stroke_width=kontur)
        dr.text((p, y), text, font=f, fill=0 if kontur else 255, anchor="ls")
    else:
        a = arc * 2
        r, sg, xc = (ln * ln / 4 + a * a) / (2 * abs(a)), 1 if a > 0 else -1, p + ln / 2
        acc = np.zeros((h, img.size[0]), np.uint8)
        for j, ch in enumerate(text):
            cw = f.getlength(ch)
            x0 = f.getlength(text[:j + 1]) - cw
            u = (x0 + cw / 2 - ln / 2) / r
            g, b = Image.new("L", (int(cw) + 80, int(size * 3.2)), 0), int(size * 2.2)
            ImageDraw.Draw(g).text((40, b), ch, font=f, fill=255, anchor="ls")
            g = g.rotate(-np.degrees(u) * sg, resample=Image.BICUBIC, center=(40 + cw / 2, b))
            bx = Image.new("L", img.size, 0)
            bx.paste(g, (round(xc + r * np.sin(u) - 40 - cw / 2), round(y + sg * (r - r * np.cos(u)) - a / 2 - b)))
            acc = np.maximum(acc, np.asarray(bx))
        img = Image.fromarray(acc)
    m = np.asarray(img, np.float32) / 255
    sh = cv2.GaussianBlur(m, (0, 0), 22) * shadow
    al = m + sh * (1 - m)
    o = np.dstack([m[..., None] * np.float32(color[::-1]) + (sh * (1 - m))[..., None] * np.float32([26, 9, 6]), al * 255])
    return cv2.GaussianBlur(o, (0, 0), 0.55), p, ln


def _over(D: np.ndarray, n: np.ndarray, x0: int, y0: int, al: float) -> None:
    r = D[y0:y0 + n.shape[0], x0:x0 + n.shape[1]]
    n = n * al
    r *= 1 - n[..., 3:] / 255
    r += n


def draw_sprite(D: np.ndarray, sp: tuple[np.ndarray, int, float], x: float, y: float, al: float = 1, sc: float = 1, rot: float = 0, ax: float = 0) -> None:
    if al <= 0.004:
        return
    o, p, ln = sp
    k, a = sc * 0.5, np.radians(rot)
    ca, sa, cx, cy = np.cos(a) * k, np.sin(a) * k, p + ln * ax, o.shape[0] / 2
    m = np.float64([[ca, -sa, x - ca * cx + sa * cy], [sa, ca, y - sa * cx - ca * cy]])
    c = np.float64([[0, 0, 1], [o.shape[1], 0, 1], [0, o.shape[0], 1], [o.shape[1], o.shape[0], 1]]) @ m.T
    x0, y0 = np.maximum(0, np.floor(c.min(0))).astype(int)
    x1, y1 = np.minimum([D.shape[1], D.shape[0]], np.ceil(c.max(0))).astype(int)
    if x1 <= x0 or y1 <= y0:
        return
    m[:, 2] -= (x0, y0)
    _over(D, cv2.warpAffine(o, m, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR), x0, y0, al)


def draw_line(D: np.ndarray, pts: list[tuple[float, float]], c: Any, w: float, al: float = 1) -> None:
    if len(pts) < 2 or al <= 0:
        return
    q = np.float64(pts)
    x0, y0 = np.maximum(0, q.min(0) - w - 4).astype(int)
    x1, y1 = np.minimum([D.shape[1], D.shape[0]], q.max(0) + w + 4).astype(int)
    if x1 <= x0 or y1 <= y0:
        return
    m = np.zeros(((y1 - y0) * 3, (x1 - x0) * 3), np.uint8)
    cv2.polylines(m, [np.int32((q - (x0, y0)) * 48)], False, 255, int(w * 3), cv2.LINE_AA, 4)
    a = cv2.resize(m, (int(x1 - x0), int(y1 - y0)), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
    _over(D, a * np.float32([*c[::-1], 255]), x0, y0, al)


def ease(q: float) -> float:
    return 1 - (1 - min(1.0, max(0.0, q))) ** 3


def _leave(t: float, b: float) -> float:
    return 1 - ease((t - b) / 0.2)


def draw_item(D: np.ndarray, e: dict[str, Any], t: float, font: str, ox: float = 0, oy: float = 0) -> None:
    """Bir qrafika elementi: soz | xett | daire | eyri | kesisme."""
    a, b = e["a"], e["b"]
    if t < a or t >= b + 0.2:
        return
    k, c, w = _leave(t, b), tuple(e.get("reng", (250, 248, 243))), e.get("en", 8)
    if e["nov"] == "soz":
        sp = sprite(font, e["m"], e["olcu"], e.get("ceki", 800), c, e.get("qovs", 0))
        x, y, rot, ax = e["x"] + ox, e["y"] + oy - 26 * (1 - k), e.get("bucaq", 0), e.get("anker", 0)
        al, dr, g = min(1, (t - a) / 0.14) * k * (e.get("sonra_sef", 1) if t >= e.get("sonra", 1e9) else e.get("sef", 1)), 1 + 0.012 * (t - a), e.get("giris", "q")
        if e.get("doyunme"):
            dr += 0.10 * np.exp(-((t - e["doyunme"]) / 0.11) ** 2)
        n_ = int(e.get("qat", 0))   # arxada gecikən kontur qatları (motion design)
        for j in range(n_, 0, -1):
            q = ease((t - a - 0.10 - 0.07 * j) / 0.45)
            if q > 0:
                gh = sprite(font, e["m"], e["olcu"], e.get("ceki", 800), c, e.get("qovs", 0), 0.0, 5)
                draw_sprite(D, gh, x + j * e.get("qat_dx", 0) * q, y + j * e.get("qat_dy", -0.62 * e["olcu"]) * q, 0.8 * al * q / j ** 0.7, dr, rot, ax)
        if g == "h":     # hərf-hərf qalxma
            f = _font(font, e["olcu"] * 2, e.get("ceki", 800))
            ln, th = f.getlength(e["m"]) / 2, np.radians(rot)
            for j, ch in enumerate(e["m"]):
                q = (t - a - j * e.get("addim", 0.028)) / 0.42
                if ch == " " or q <= 0:
                    continue
                v = 1 + 2.4 * (min(1, q) - 1) ** 3 + 1.4 * (min(1, q) - 1) ** 2   # yüngül yaylanma
                cw = f.getlength(ch) / 2
                u, dy = f.getlength(e["m"][:j + 1]) / 2 - cw / 2 - ln * ax, e["olcu"] * 0.75 * (1 - v)
                draw_sprite(D, sprite(font, ch, e["olcu"], e.get("ceki", 800), c, 0, 0.16), x + u * np.cos(th) - dy * np.sin(th), y + u * np.sin(th) + dy * np.cos(th),
                            min(1, q * 3.5) * al, dr, rot + 14 * (1 - v), 0.5)
        elif g == "m":   # maskadan açılma: söz öz xəttinin altından çıxır
            q, cut = ease((t - a) / 0.5), int(y + e["olcu"] * 0.66)
            tmp = np.zeros_like(D)
            draw_sprite(tmp, sp, x, y + e["olcu"] * 1.25 * (1 - q), k * e.get("sef", 1), dr, rot, ax)
            if q < 0.995:
                tmp[max(0, cut):] = 0
            _over(D, tmp, 0, 0, 1.0)
        elif g == "p":
            draw_sprite(D, sp, x, y, al, (1 + 0.38 * (1 - ease((t - a) / 0.24))) * dr, rot - 3 * (1 - ease((t - a) / 0.3)), ax)
        elif g == "s":
            draw_sprite(D, sp, x - 130 * (1 - ease((t - a) / 0.36)), y, al, dr, rot, ax)
        else:
            draw_sprite(D, sp, x, y + 58 * (1 - ease((t - a) / 0.36)), al, dr, rot, ax)
    elif e["nov"] == "xett":
        q, (x0, y0, x1, y1), ben = ease((t - a) / e.get("sure", 0.32)), e["yer"], e.get("eyilme", 10)
        draw_line(D, [(x0 + (x1 - x0) * u + ox, y0 + (y1 - y0) * u + ben * np.sin(np.pi * u) + oy) for u in np.linspace(0, q, 24)], c, w, k * e.get("sef", 1))
    elif e["nov"] == "daire":
        q, (x, y, r) = ease((t - a) / 0.5), e["yer"]
        x += e.get("surus", 0) * ease((t - e.get("surus_a", a)) / 0.9)
        if q > 0:
            draw_line(D, [(x + ox + r * np.cos(v), y + oy + r * np.sin(v)) for v in np.linspace(-np.pi / 2, -np.pi / 2 + 2 * np.pi * q, max(3, int(90 * q)))], c, w, k)
    elif e["nov"] == "eyri":
        x0, x1, ya, yb = e["yer"]
        q = min(1, max(0, (t - a) / (e.get("dolur", a + 0.7) - a)))
        q = max(0.02, q * q * (3 - 2 * q))
        pt = [(x0 + (x1 - x0) * u + ox, ya + (yb - ya) / (1 + np.exp(-11 * (u - 0.5))) + oy) for u in np.linspace(0, q, max(2, int(70 * q)))]
        draw_line(D, pt, c, w, k)
        x, y = pt[-1]
        draw_line(D, [(x - 0.01, y), (x + 0.01, y)], c, 2 * (17 + 3 * np.sin(t * 5)), k)
    elif e["nov"] == "kesisme":
        (xa, y, r, xb), f = e["yer"], min(1, (t - a) / 0.3) * k
        y0, y1, x0, x1 = int(y - r - 4 + oy), int(y + r + 4 + oy), int(xb - r - 4 + ox), int(xa + r + 4 + ox)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        m = np.clip(r - 3 - np.hypot(xx - xa - ox, yy - y - oy), 0, 1) * np.clip(r - 3 - np.hypot(xx - xb - ox, yy - y - oy), 0, 1)
        _over(D, m[..., None] * np.float32([*c[::-1], 255]), x0, y0, 0.85 * f)


def _canvas(items: list[dict[str, Any]], t: float, font: str, h: int) -> np.ndarray | None:
    on = [e for e in items if e["a"] <= t < e["b"] + 0.2]
    if not on:
        return None
    D = np.zeros((h, W, 4), np.float32)
    for e in on:
        moving = e["nov"] == "soz" and (t - e["a"] < 0.26 or t > e["b"])
        if not moving:
            draw_item(D, e, t, font)
            continue
        acc = np.zeros_like(D)   # hərəkət bulanıqlığı: 180° zatvor, 5 alt-kadr
        for d in (-0.4, -0.2, 0.0, 0.2, 0.4):
            one = np.zeros_like(D)
            draw_item(one, e, max(e["a"], t + d / F * 0.625), font)
            acc += one
        _over(D, acc / 5, 0, 0, 1.0)
    return D


def _blend(f: np.ndarray, o: np.ndarray, x0: int, y0: int, mask: np.ndarray | None = None) -> None:
    """f: u8 kadr; o: premultiplied BGRA float. Yalnız dolu zolaqda hesablanır."""
    a = o[..., 3]
    rows, cols = np.flatnonzero(a.max(1) > 0.5), np.flatnonzero(a.max(0) > 0.5)
    if not len(rows):
        return
    r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    o = o[r0:r1, c0:c1]
    if mask is not None:
        o = o * (1 - mask[y0 + r0:y0 + r1, x0 + c0:x0 + c1, None].astype(np.float32) / 255)
    r = f[y0 + r0:y0 + r1, x0 + c0:x0 + c1]
    r[:] = np.clip(r * (1 - o[..., 3:] / 255) + o[..., :3] + 0.5, 0, 255).astype(np.uint8)


def _layers(p: dict[str, Any], i: int, g: float) -> list[tuple[np.ndarray, int, int, bool]]:
    """`qatlar`: [{"qovluq","ad" (kadr nömrəsi üçün {}), "a","b","ilk","yer":[x,y],"arxada","olcu","sur":[dx,dy]}] → premultiplied BGRA."""
    out = []
    for e in p.get("qatlar", []):
        t = (i + 0.5) / F
        if not e["a"] <= t < e["b"]:
            continue
        f = e["fayllar"].get(str(i - round(e["a"] * F) + e.get("ilk", 0)))
        o = cv2.imread(os.path.join(e["qovluq"], f), -1) if f else None
        if o is None or o.ndim != 3 or o.shape[2] != 4:
            continue
        o = o.astype(np.float32)
        o[..., :3] *= o[..., 3:] / 255
        x, y = e.get("yer", [0, 0])
        q, (dx, dy) = e.get("olcu", 1.0) * (1 + (g - 1) * 0.35 if e.get("arxada") else 1), e.get("sur", [0, 0])
        if e.get("arxada") or q != 1:
            D = np.zeros((H, W, 4), np.float32)
            m = _z(1 + (g - 1) * 0.35 if e.get("arxada") else 1, 540, 480) @ np.float64([[e.get("olcu", 1.0), 0, dx + x * e.get("olcu", 1.0)], [0, e.get("olcu", 1.0), dy + y * e.get("olcu", 1.0)], [0, 0, 1]])
            o, x, y = cv2.warpAffine(o, m[:2], (W, H), dst=D, flags=cv2.INTER_LINEAR), 0, 0
        else:
            x, y = x + dx, y + dy
        c0, r0 = max(0, -x), max(0, -y)
        o = o[r0:max(r0, H - y), c0:max(c0, W - x)]
        out.append((o, x + c0, y + r0, bool(e.get("arxada"))))
    return out


@lru_cache(64)
def _caption(font: str, lines: tuple[str, ...], size: int, color: tuple[int, int, int], under: str, accent: tuple[int, int, int], arc: float) -> tuple[np.ndarray, list[Any]]:
    D, bars, lh = np.zeros((420, 1000, 4), np.float32), [], int(size * 1.24)
    y0 = 210 - lh * (len(lines) - 1) / 2
    for j, ln in enumerate(lines):
        s = size
        while _font(font, s * 2, ALT_CEKI).getlength(ln) / 2 > 590 and s > 30:
            s -= 2
        sp = sprite(font, ln, s, ALT_CEKI, color, arc, 0.0)
        draw_sprite(D, sp, 480, y0 + j * lh, 1, 1, 0, 0.5)
        if under and under in ln and not arc:
            f = _font(font, s * 2, ALT_CEKI)
            x = 480 - sp[2] / 4 + f.getlength(ln[:ln.index(under)]) / 2
            bars.append((x, x + f.getlength(under) / 2, y0 + j * lh + s * 0.60))
    return D, bars


def _transition(f: np.ndarray, k: Any, t: float) -> np.ndarray:
    """Kəsim nöqtəsində keçid. Rəqəm və ya nov=zoom: hamar zoom; sol/sag/yuxari/asagi: güzgülü sürüşmə; firlanma. Hamısı istiqamətli bulanıqlıqla."""
    tw, nov = (k["t"], k.get("nov", "zoom")) if isinstance(k, dict) else (k, "zoom")
    d = (t - tw) / 0.14 if nov == "zoom" else (t - tw) / 0.2
    if abs(d) >= 1:
        return f
    s, ac, w2, h2 = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA), None, W // 2, H // 2
    e = (1 - abs(d)) ** (1.4 if nov == "zoom" else 2.2)
    sg = -1 if d < 0 else 1   # kəsimdən əvvəl çıxır, sonra əks tərəfdən gəlir
    if nov in ("sol", "sag", "yuxari", "asagi"):
        x, y = {"sol": (1, 0), "sag": (-1, 0), "yuxari": (0, 1), "asagi": (0, -1)}[nov]
        m = np.float64([[1, 0, x * sg * e * w2 * 0.8], [0, 1, y * sg * e * h2 * 0.5]])
        r = cv2.warpAffine(s, m, (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        k = 1 + 2 * int(110 * e)
        r = cv2.blur(cv2.blur(r, (k, 1) if x else (1, k)), (k // 2 | 1, 1) if x else (1, k // 2 | 1))
        w = min(1.0, e * 5)
        return cv2.addWeighted(f, 1 - w, cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC), w, 0)
    for j in range(9):
        u = 0.35 + 0.65 * j / 8
        if nov == "zoom":
            m = _z(1 + 0.34 * e * u, 255, 390)
        else:   # firlanma
            c, n = np.cos(sg * 0.28 * e * u) * (1 + 0.25 * e), np.sin(sg * 0.28 * e * u) * (1 + 0.25 * e)
            m = np.float64([[c, -n, w2 / 2 - c * w2 / 2 + n * h2 / 2], [n, c, h2 / 2 - n * w2 / 2 - c * h2 / 2], [0, 0, 1]])
        q = cv2.warpAffine(s, m[:2], (w2, h2), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.uint16)
        ac = q if ac is None else ac + q
    w = min(1.0, e * 2.4)
    return cv2.addWeighted(f, 1 - w, cv2.resize((ac / 9).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC), w, 0)


def warp_sharp(f: np.ndarray, m: np.ndarray) -> np.ndarray:
    """Kubik keyfiyyətə yaxın, ~2 dəfə tez: görünən hissə 2x kubik böyüdülür, sonra xətti nümunələnir."""
    c = np.float64([[0, 0, 1], [W, 0, 1], [0, H, 1], [W, H, 1]]) @ np.linalg.inv(m).T
    c = c[:, :2] / c[:, 2:]
    x0, y0 = np.maximum(0, np.floor(c.min(0)) - 3).astype(int)
    x1, y1 = np.minimum([W, H], np.ceil(c.max(0)) + 3).astype(int)
    big = cv2.resize(f[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return cv2.warpPerspective(big, m @ np.float64([[0.5, 0, x0 - 0.25], [0, 0.5, y0 - 0.25], [0, 0, 1]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def compose(p: dict[str, Any], i: int, base: np.ndarray, mask: np.ndarray, bl: int) -> np.ndarray:
    t, font = (i + 0.5) / F, p["srift"]
    M, g = view(p, t)
    dg = abs(zoom_at(p.get("zoom", []), t + 0.25 / F) - zoom_at(p.get("zoom", []), t - 0.25 / F))
    if 0.0035 < dg < 0.03:   # sürətli zoomda hərəkət bulanıqlığı (kəsimdəki ani dəyişmə istisna)
        ac = sum(cv2.warpPerspective(base, view(p, t + d / F)[0], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.uint16) for d in (-0.25, -0.08, 0.08, 0.25))
        f = ((ac + 2) >> 2).astype(np.uint8)
    else:
        f = warp_sharp(base, M)
    if p.get("kesk", 0.16):
        f = cv2.addWeighted(f, 1 + p.get("kesk", 0.16), cv2.GaussianBlur(f, (7, 7), 1.6), -p.get("kesk", 0.16), 0)
    if i <= bl:
        lay = _layers(p, i, g)
        if any(z[3] for z in lay):
            full = cv2.warpPerspective(mask, M @ np.diag([2.0, 2.0, 1.0]), (W, H), flags=cv2.INTER_LINEAR)
            for o, x, y, back in lay:
                if back:
                    _blend(f, o, x, y, full)
        D = _canvas(p.get("ust", []), t, font, 960)
        if D is not None:
            q = 1 + (g - 1) * 0.35
            if q > 1.001:
                D = cv2.warpAffine(D, _z(q, 540, 480)[:2], (W, 960), flags=cv2.INTER_LINEAR)
            _blend(f, D, 0, 0, cv2.warpPerspective(mask, M @ np.diag([2.0, 2.0, 1.0]), (W, 960), flags=cv2.INTER_LINEAR))
        for k in p.get("kecid", []):
            f = _transition(f, k, t)
        for o, x, y, back in lay:
            if not back:
                _blend(f, o, x, y)
        for e in p.get("alt", []):
            if e["a"] <= t < e["b"]:
                D, bars = _caption(font, tuple(e["setir"]), e.get("olcu", p.get("alt_olcu", 50)), tuple(p.get("alt_reng", (20, 33, 58))), e.get("xett", ""), tuple(p.get("vurgu", (255, 184, 60))), e.get("qovs", 0))
                al = min(1.0, (t - e["a"]) / 0.1, (e["b"] - t) / 0.08 + 0.2)
                D = D * al
                for x0, x1, y in bars:
                    q = ease((t - e.get("xett_a", e["a"])) / 0.3)
                    if q > 0:
                        draw_line(D, [(x0, y), (x0 + (x1 - x0) * q, y)], p.get("vurgu", (255, 184, 60)), 6, al)
                cx, cy = e.get("yer", p.get("alt_yer", [520, 1340]))
                _blend(f, D, cx - 480, cy - 210 + int(14 * (1 - ease((t - e["a"]) / 0.16))))
                break
    else:
        u = min(1.0, (i - bl) / 9)
        u = u * u * (3 - 2 * u)
        s = cv2.resize(cv2.GaussianBlur(cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA), (0, 0), 0.3 + 6 * u), (W, H), interpolation=cv2.INTER_CUBIC)
        x = cv2.addWeighted(f, 1 - u, s, u, 0).astype(np.float32) * (1 - 0.72 * u) + np.float32([44, 26, 18]) * 0.72 * u
        x += np.random.default_rng(i).random((H, W, 1), np.float32) - 0.5
        f = np.clip(x + 0.5, 0, 255).astype(np.uint8)
        for o, x, y, _ in _layers(p, i, 1.0):
            _blend(f, o, x, y)
        D = _canvas(p.get("kart", []), (i - bl) / F, font, H)
        if D is not None:
            _blend(f, D, 0, 0)
    return f


def _rate(p: dict[str, Any]) -> int:
    """Hissənin ən yüksək axını (kbit/s): hazır fayl ~97 MB-ı keçməsin (telefonla göndərmə həddi)."""
    return min(14000, int(97e6 * 8 / (_sizes(p)[2] / F) / 1000 - 260) * 88 // 10000 * 100)


def base_count(p: dict[str, Any]) -> int:
    """Diskdəki özülün kadr sayı."""
    return int(p["ozul_kadr"]) if p.get("ozul_kadr") else len(frame_sources(p["hisseler"]))


def order(p: dict[str, Any]) -> list[int] | None:
    """`sira`: [[a, b], …] — özülün vaxtı ilə (s) göstərilən hissələr bu ardıcıllıqla (məs. hook cümləsi əvvələ). Yoxdursa None."""
    if not p.get("sira"):
        return None
    n = base_count(p)
    return [i for a, b in p["sira"] for i in range(round(a * F), min(n, round(b * F)))]


def _sizes(p: dict[str, Any]) -> tuple[int, int, int]:
    q = order(p)
    n = base_count(p) if q is None else len(q)
    bl = int(p.get("son", n / F) * F)
    return n, bl, bl + round(p.get("kart_s", 0) * F)


def _ordered(p: dict[str, Any], idx: list[int], real: list[int]):
    """Sıra dəyişəndə: ardıcıl parçalar ayrıca oxunur."""
    s = {**p, "sira": None, "hisseler": [[0, base_count(p) / F + 1e-6]]}
    i = 0
    while i < len(idx):
        j = i + 1
        while j < len(idx) and real[j] == real[j - 1] + 1:
            j += 1
        for k, (_, x, m) in enumerate(_base_frames(s, real[i:j])):
            yield idx[i + k], x, m
        i = j


def tail(i: int, n: int) -> int:
    """Özül bitəndən sonra (son kart) sonuncu kadrdan başlayıb geri-irəli: sıçrayış yoxdur."""
    return i if i < n else max(0, n - 41 + abs((i - n) % 80 - 40))


def _base_frames(p: dict[str, Any], idx: list[int]):
    """Özül kadrları + maska; özüldən uzun hissədə (son kart) sonuncu kadrlar geri-irəli gedir (donmuş kadr yoxdur)."""
    n, d = _sizes(p)[0], Path(p["is"])
    real = [tail(i, n) for i in idx]
    q0 = order(p)
    if q0 is not None:
        real = [q0[r] for r in real]
        yield from _ordered(p, idx, real)
        return
    need = {}
    for u in sorted({r // HISSE for r in real}):
        rs = [r - u * HISSE for r in real if r // HISSE == u]
        a, b = min(rs), max(rs)
        sel = lambda fmt, u=u, k="b", a=a, b=b: ["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-ss", f"{max(0.0, a / F - 0.005):.4f}", "-i", str(d / f"{k}{u:03d}.mkv"), "-frames:v", str(b - a + 1),
                                                "-vf", f"scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format={fmt}" if fmt != "gray" else "format=gray", "-f", "rawvideo", "-"]
        for q, (x, m) in enumerate(zip(_read(sel("bgr24"), W * H * 3), _read(sel("gray", k="m"), W * H // 4), strict=False)):
            need[u * HISSE + a + q] = (np.frombuffer(x, np.uint8).reshape(H, W, 3), np.frombuffer(m, np.uint8).reshape(H // 2, W // 2))
            while idx and real[0] in need and real[0] == u * HISSE + a + q:
                yield idx[0], *need[real[0]]
                idx, real = idx[1:], real[1:]
            if real and real[0] < n and all(r > u * HISSE + a + q for r in real):
                need.clear()
    for i, r in zip(idx, real):
        yield i, *need[r]


def chunk_key(p: dict[str, Any], a: int, b: int, bk: str) -> str:
    """Hissənin barmaq izi: yalnız bu aralıqda görünən hər şey."""
    t0, t1, bl = a / F, b / F, _sizes(p)[1]
    inr = lambda L, ex=0.25: [e for e in L if e["a"] <= t1 and e["b"] + ex >= t0]
    d: list[Any] = [VER, bk, a, b, [round(zoom_at(p.get("zoom", []), (i + 0.5) / F), 5) for i in range(a, b)], p.get("kadr"), p.get("merkez"), p.get("homoqrafiya"), p.get("kesk", 0.16), p["srift"],
                    p.get("crf", 16) if _rate(p) == 14000 else [p.get("crf", 16), _rate(p)], inr(p.get("ust", [])) if a <= bl else 0, inr(p.get("alt", [])) if a <= bl else 0, [x for x in p.get("kecid", []) if t0 - 0.3 < (x["t"] if isinstance(x, dict) else x) < t1 + 0.3],
                    [p.get(k) for k in ("alt_olcu", "alt_reng", "alt_yer", "vurgu")], (p.get("kart"), bl) if b > bl else 0]
    d.append(GVER)
    if p.get("ozul_kadr"):
        q = order(p)
        n = _sizes(p)[0]
        d.append([None if q is None else [q[i] for i in range(a, min(b, n))], [[{k: v for k, v in e.items() if k != "fayllar"}, [e["fayllar"].get(str(i - round(e["a"] * F) + e.get("ilk", 0))) for i in range(a, b)]] for e in inr(p.get("qatlar", []))], p.get("merkezler")])
    return hashlib.md5(json.dumps(d, sort_keys=True).encode()).hexdigest()[:16]


def _gfx_chunk(p: dict[str, Any], a: int, b: int, out: Path) -> None:
    bl, tmp = _sizes(p)[1], out.with_suffix(f".{os.getpid()}.tmp.mkv")
    e = _enc(tmp, W, H, "bgr24", p.get("crf", 16), "veryfast", 60, ("-maxrate", f"{_rate(p)}k", "-bufsize", f"{_rate(p) if _rate(p) == 14000 else _rate(p) // 3}k", "-profile:v", "high", "-level", "4.2", "-aq-mode", "3", "-bf", "0", "-flags", "+cgop"))
    n = 0
    for i, x, m in _base_frames(p, list(range(a, b))):
        e.stdin.write(compose(p, i, x, m, bl).tobytes())
        n += 1
    e.stdin.close()
    assert e.wait() == 0 and n == b - a, (n, a, b)
    tmp.replace(out)


# ------------------------------------------------------------------ iş bölgüsü (fork yoxdur: mediapipe ilə kilidlənmə riski)
def _workers(plan: Path, kind: str, jobs: list[Any], n: int = 4) -> None:
    if not jobs:
        return
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONPATH": str(Path(__file__).resolve().parents[2]) + os.pathsep + os.environ.get("PYTHONPATH", "")}
    ps = [subprocess.Popen([sys.executable, "-m", "montaj.agency.suretli", "_isci", str(plan), kind, json.dumps(jobs[k::n])], env=env, stderr=subprocess.PIPE, text=True) for k in range(min(n, len(jobs)))]
    errs = [(q.communicate()[1], q.returncode) for q in ps]
    bad = [e[-900:] for e, c in errs if c]
    if bad:
        raise RuntimeError(f"{kind}: {bad[0]}")


def build_base(plan: Path) -> dict[str, Any]:
    p, t0 = json.loads(plan.read_text()), time.time()
    if p.get("ozul_kadr"):   # özül xaricdə yığılıb: yalnız tamlığı yoxlanılır
        d, n = Path(p["is"]), len(_chunks(base_count(p)))
        lost = [u for u in range(n) if not all((d / f"{k}{u:03d}.mkv").exists() for k in "bm")]
        if lost:
            raise RuntimeError(f"hazır özüldə hissə çatmır: {lost[:5]}")
        return {"key": f"hazir-{p.get('ozul_versiya', 1)}", "yeni": 0, "cemi": n, "san": 0}
    d, key = Path(p["is"]), base_key(p)
    d.mkdir(parents=True, exist_ok=True)
    kf, ch = d / "ozul.json", _chunks(_sizes(p)[0])
    old = json.loads(kf.read_text())["key"] if kf.exists() else None
    todo = [c for c in ch if old != key or not (d / f"b{c[0]:03d}.mkv").exists() or not (d / f"m{c[0]:03d}.mkv").exists()]
    if old != key:
        kf.write_text(json.dumps({"key": key}))
        for c in ch:
            (d / f"b{c[0]:03d}.mkv").unlink(missing_ok=True)
    _workers(plan, "ozul", todo)
    return {"key": key, "yeni": len(todo), "cemi": len(ch), "san": round(time.time() - t0, 1)}


def render(plan: Path, out: Path) -> dict[str, Any]:
    p, t0 = json.loads(plan.read_text()), time.time()
    b = build_base(plan)
    d, nf, t1 = Path(p["is"]), _sizes(p)[2], time.time()
    ch = [(a, e, f"g_{chunk_key(p, a, e, b['key'])}.mkv") for _, a, e in _chunks(nf)]
    todo = [c for c in ch if not (d / c[2]).exists()]
    _workers(plan, "qrafika", todo)
    t2 = time.time()
    (d / "siyahi.txt").write_text("".join(f"file '{c[2]}'\n" for c in ch))
    h264, tmp = d / "hamisi.h264", out.with_suffix(".tmp.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-i", str(d / "siyahi.txt"), "-c", "copy", "-bsf:v", "h264_mp4toannexb", "-f", "h264", str(h264)], check=True)
    mux(h264, Path(p["ses"]) if p.get("ses") else None, nf, tmp)
    h264.unlink()
    tmp.replace(out)
    keep = {c[2] for c in ch}
    for f in d.glob("g_*.mkv"):   # köhnəlmiş hissələr (özümüzün yaratdığı keş)
        if f.name not in keep:
            f.unlink()
    return {"ozul_s": b["san"], "qrafika_s": round(t2 - t1, 1), "yenilenen_hisse": f"{len(todo)}/{len(ch)}", "kadr": nf, "cemi_s": round(time.time() - t0, 1)}


def mux(h264: Path, audio: Path | None, nf: int, out: Path) -> None:
    """Hər kadra dəqiq 1/30 s vaxt damğası (ikiqat sıxılma yoxdur)."""
    v = out.with_suffix(".v.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-fflags", "+genpts", "-r", str(F), "-i", str(h264), "-c", "copy", "-video_track_timescale", str(F * 512), str(v)], check=True)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(v)] + (["-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"] if audio else []) + ["-c:v", "copy", "-t", f"{nf / F:.4f}", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    v.unlink()


def still(plan: Path, idx: list[int], out: str) -> list[str]:
    p = json.loads(plan.read_text())
    res = []
    for i in idx:
        for j, x, m in _base_frames(p, [i]):
            cv2.imwrite(f"{out}_{j}.png", compose(p, j, x, m, _sizes(p)[1]))
            res.append(f"{out}_{j}.png")
    return res


def main(argv: list[str] | None = None) -> int:
    a = argv if argv is not None else sys.argv[1:]
    plan = Path(a[1])
    if a[0] == "_isci":
        cv2.setNumThreads(1)
        p = json.loads(plan.read_text())
        for j in json.loads(a[3]):
            _base_chunk(p, *j) if a[2] == "ozul" else _gfx_chunk(p, j[0], j[1], Path(p["is"]) / j[2])
        sys.stderr.flush()
        os._exit(0)
    r = build_base(plan) if a[0] == "ozul" else render(plan, Path(a[2])) if a[0] == "yig" else still(plan, [int(x) for x in a[3].split(",")], a[2])
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
