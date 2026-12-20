"""Sıralama (top-N) reels qrafikası: boş 1..N cədvəli, ad deyiləndə çəhrayı kart çıxır,
nömrə deyiləndə kart cədvəldə həmin yerə uçur.

Spec JSON:
{"n": 10,
 "layout": {"mode": "grid" | "column" | "split", ...},
 "items": [{"say": "Didaktik oyunlar", "num": "üç", "slot": 3, "label": "Didaktik oyunlar"}, ...]}
`say` və `num` — mətn faylındakı sözlərlə eyni (durğu işarəsiz) yazılır.
`num` yoxdursa nömrə səslə deyilmir: kart addan `after` saniyə sonra yerinə uçur (səs effekti: ding).
Əlavə: "list_from" (siyahı nə vaxt görünür, s), "header" {"x","y","fs","lines":[{"text","color"}]} —
siyahının üstündə çəhrayı qutuda başlıq, "subs_pos" {"x","y","chars"} — altyazının yeri və sətir eni.

layout:
  grid   — 2 sütun x 5 sətir, kartın altında bir ağ paneldə (bədən hissəsi)
  column — bir sütunda 10 sətir: {"side": "right"|"left", "x0", "x1", "y0", "y1"}
  split  — aşağıda 1–5 solda, 6–10 sağda, hər yer ayrıca ağ zolaqda: {"y0", "y1", "w"}
  ümumi: "card_x", "card_y" (0..1), "card_fs" (kart şrifti, px), "fs" (cədvəl şrifti, px)
Kart heç vaxt üzün üstündən keçməməlidir: kartın yeri və cədvəl bədən/fon hissəsində seçilir.
"""
import re
from pathlib import Path

from PIL import ImageFont

PINK, DEEP, PANEL = "&H7D57C9&", "&H5E3D9E&", "&HFFFFFF&"  # ASS BGR: #C9577D, #9E3D5E, ağ
END = 9999.0


def _n(w):
    return re.sub(r"[^\wəğıöüşçİ-]", "", w.lower().replace("i̇", "i"))


def _find(words, toks, start):
    toks = [_n(t) for t in toks]
    for i in range(start, len(words) - len(toks) + 1):
        if [_n(w["w"]) for w in words[i:i + len(toks)]] == toks:
            return i
    return None


def _box(w, h, r):
    w, h, r = int(w), int(h), int(min(r, h / 2, w / 2))
    return (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")


def _wrap(label, font, maxw):
    if font.getlength(label) <= maxw or " " not in label:
        return [label]
    ws = label.split()
    k = min(range(1, len(ws)), key=lambda k: max(font.getlength(" ".join(ws[:k])), font.getlength(" ".join(ws[k:]))))
    return [" ".join(ws[:k]), " ".join(ws[k:])]


def slots(lay, n, W, H, card_y):
    """Hər yer üçün düzbucaq: k → (x0, y0, x1, y1). Panel: (x0, y0, x1, y1) və ya None."""
    mode = lay.get("mode", "grid")
    out = {}
    if mode == "grid":
        top, bottom = int(card_y * H + 70), H - 80
        rows = (n + 1) // 2
        rh = (bottom - top - 40) / rows
        colw = (W - 60 - 40) / 2
        for k in range(1, n + 1):
            c, r = (k - 1) // rows, (k - 1) % rows
            x0 = 30 + 20 + c * (colw + 20)
            y0 = top + 20 + rh * r
            out[k] = (x0, y0, x0 + colw, y0 + rh)
        return out, (30, top, W - 30, bottom), False
    if mode == "column":
        side = lay.get("side", "right")
        w = lay.get("w", 400)
        x0 = lay.get("x0", W - 30 - w if side == "right" else 30)
        x1 = x0 + w
        y0, y1 = lay.get("y0", 0.2) * H, lay.get("y1", 0.9) * H
        rh = (y1 - y0) / n
        for k in range(1, n + 1):
            out[k] = (x0, y0 + rh * (k - 1), x1, y0 + rh * k)
        return out, None, True
    if mode == "split":
        rows = (n + 1) // 2
        w = lay.get("w", 360)
        y0, y1 = lay.get("y0", card_y + 0.06) * H, lay.get("y1", 0.96) * H
        rh = (y1 - y0) / rows
        for k in range(1, n + 1):
            c, r = (k - 1) // rows, (k - 1) % rows
            x0 = 24 if c == 0 else W - 24 - w
            out[k] = (x0, y0 + rh * r, x0 + w, y0 + rh * (r + 1))
        return out, None, True
    raise SystemExit(f"sıralama: naməlum layout {mode}")


def static_events(spec, events, ts, font_path, W, H, card_y, t_list):
    """events: [(item, t_in, t_num)] — kart animasiyası + cədvəl hadisələri."""
    n = spec.get("n", 10)
    lay = spec.get("layout", {})
    fs = lay.get("fs", 40 if lay.get("mode", "grid") == "grid" else 36)
    cfs = lay.get("card_fs", 48)
    font = ImageFont.truetype(str(font_path), fs)
    cfont = ImageFont.truetype(str(font_path), cfs)
    box, panel, pills = slots(lay, n, W, H, card_y)
    cx, cy = int(lay.get("card_x", 0.5) * W), int(lay.get("card_y", card_y) * H)
    ev = []
    if panel:
        x0, y0, x1, y1 = panel
        ev.append(f"Dialogue: 3,{ts(t_list)},{ts(END)},Rank,,0,0,0,,{{\\an7\\pos({x0},{y0})\\1c{PANEL}\\1a&H1E&"
                  f"\\bord0\\shad0\\fad(300,0)\\p1}}{_box(x1 - x0, y1 - y0, 34)}")
    badge = int(min(56, (box[1][3] - box[1][1]) * 0.62))
    filled = {it["slot"]: t_num + 0.45 for it, _, t_num in events}
    geo = {}
    for k in range(1, n + 1):
        x0, y0, x1, y1 = box[k]
        ym = (y0 + y1) / 2
        if pills:
            ph = (y1 - y0) - 12
            ev.append(f"Dialogue: 3,{ts(t_list)},{ts(END)},Rank,,0,0,0,,{{\\an7\\pos({int(x0)},{int(ym - ph / 2)})"
                      f"\\1c{PANEL}\\1a&H22&\\bord0\\shad0\\fad(300,0)\\p1}}{_box(x1 - x0, ph, ph / 2)}")
        bx = int(x0 + 10 + badge / 2 + (4 if pills else 0))
        ev.append(f"Dialogue: 4,{ts(t_list)},{ts(END)},Rank,,0,0,0,,{{\\an5\\pos({bx},{int(ym)})\\1c{PINK}"
                  f"\\bord0\\shad0\\fad(300,0)\\p1}}{_box(badge, badge, badge / 2)}")
        ev.append(f"Dialogue: 5,{ts(t_list)},{ts(END)},Rank,,0,0,0,,{{\\an5\\pos({bx},{int(ym) + 1})"
                  f"\\fs{int(badge * 0.55)}\\1c&HFFFFFF&\\bord0\\shad0\\fad(300,0)}}{k}")
        lx = bx + badge / 2 + 14
        maxw = x1 - lx - 16
        geo[k] = (lx, ym, maxw)
        tf = filled.get(k, END)
        if tf > t_list + 0.1:  # hələ boş: nazik xətt
            ev.append(f"Dialogue: 4,{ts(t_list)},{ts(tf)},Rank,,0,0,0,,{{\\an4\\pos({int(lx)},{int(ym + fs * 0.45)})"
                      f"\\1c{DEEP}\\1a&HB0&\\bord0\\shad0\\fad(300,0)\\p1}}m 0 0 l {int(maxw)} 0 l {int(maxw)} 3 l 0 3")

    for it, t_in, t_num in events:
        label = it.get("label", it["say"])
        lx, ym, maxw = geo[it["slot"]]
        lw = font.getlength(label)
        if lw > maxw and lw * 0.82 <= maxw:  # bir az kiçik şriftlə bir sətrə sığırsa, bölmə
            lines, lfs = [label], int(fs * maxw / lw)
        else:
            lines = _wrap(label, font, maxw)
            lfs = fs if len(lines) == 1 else int(fs * 0.86)
        sw = max(ImageFont.truetype(str(font_path), lfs).getlength(l) for l in lines)
        tw = cfont.getlength(label)
        bw, bh = int(tw + 60), int(cfs * 1.62)
        tx, ty = int(lx + sw / 2), int(ym)
        scale = fs / cfs
        t0 = int((t_num - t_in) * 1000)
        t1 = t0 + 450
        anim = (f"\\fscx40\\fscy40\\t(0,160,\\fscx108\\fscy108)\\t(160,260,\\fscx100\\fscy100)"
                f"\\move({cx},{cy},{tx},{ty},{t0},{t1})\\t({t0},{t1},0.8,\\fscx{int(scale * 100)}\\fscy{int(scale * 100)})")
        ev.append(f"Dialogue: 6,{ts(t_in)},{ts(t_num + 0.47)},Rank,,0,0,0,,{{\\an5{anim}\\1c{PINK}\\bord0\\shad2"
                  f"\\4c&H000000&\\4a&HC0&\\p1}}{_box(bw, bh, bh / 2)}")
        ev.append(f"Dialogue: 7,{ts(t_in)},{ts(t_num + 0.47)},Rank,,0,0,0,,{{\\an5{anim}\\fs{cfs}\\1c&HFFFFFF&"
                  f"\\bord0\\shad0}}{label}")
        ev.append(f"Dialogue: 6,{ts(t_num + 0.43)},{ts(END)},Rank,,0,0,0,,{{\\an4\\pos({int(lx)},{int(ym)})\\fs{lfs}"
                  f"\\1c{DEEP}\\bord0\\shad0\\q2\\fscx118\\fscy118\\t(0,180,\\fscx100\\fscy100)}}" + "\\N".join(lines))
    return ev


def build(spec, words, map_t, ts, font_path, W=1080, H=1920, head_top=0.36, card_y=0.675):
    """Qaytarır: (ASS hadisələri, gizlədiləcək vaxt aralıqları [(s,e)])."""
    events, hide = [], []
    i = 0
    for it in spec["items"]:
        a = _find(words, it["say"].split(), i)
        if a is None:
            raise SystemExit(f"sıralama: '{it['say']}' mətndə tapılmadı")
        last = a + len(it["say"].split()) - 1
        if it.get("num"):
            b = _find(words, [it["num"]], last + 1)
            if b is None:
                raise SystemExit(f"sıralama: '{it['say']}' üçün '{it['num']}' tapılmadı")
            t_in, t_num, t_end = map_t(words[a]["s"]), map_t(words[b]["s"]), map_t(words[b]["e"])
        else:  # nömrə səslə deyilmir: addan "after" saniyə sonra ekranda açılır
            b = last
            t_in = map_t(words[a]["s"])
            t_num = map_t(words[last]["e"]) + it.get("after", 1.0)
            t_end = t_num
        events.append((it, t_in, t_num))
        hide.append((t_in - 0.05, t_end + 0.05))
        i = b + 1
    t_list = spec.get("list_from", events[0][1] - 0.35)
    ev = static_events(spec, events, ts, font_path, W, H, card_y, t_list)
    hd = spec.get("header")
    if hd:  # siyahının üstündə sabit başlıq: çəhrayı qutuda ağ yazı; (x, y) — qutunun sol-yuxarı küncü
        size = hd.get("fs", 34)
        f = ImageFont.truetype(str(font_path), size)
        lh = size * 1.2
        bw = int(max(f.getlength(l["text"]) for l in hd["lines"]) + 52)
        bh = int(len(hd["lines"]) * lh + 30)
        x0, y0 = int(hd["x"] * W), int(hd["y"] * H)
        ev.append(f"Dialogue: 4,{ts(t_list)},{ts(END)},Rank,,0,0,0,,{{\\an7\\pos({x0},{y0})\\1c{PINK}\\1a&H08&"
                  f"\\bord0\\shad0\\fad(300,0)\\p1}}{_box(bw, bh, 30)}")
        for j, ln in enumerate(hd["lines"]):
            ev.append(f"Dialogue: 5,{ts(t_list)},{ts(END)},Rank,,0,0,0,,{{\\an4\\pos({x0 + 26},{int(y0 + 15 + lh * (j + 0.5))})"
                      f"\\fs{size}\\1c&HFFFFFF&\\bord0\\shad0\\fad(300,0)}}{ln['text']}")
    tt = spec.get("title")
    if tt:  # giriş başlığı: "from" sözlərindən birinci karta qədər, verilən hündürlükdə
        a = _find(words, tt["from"].split(), 0)
        if a is None:
            raise SystemExit(f"sıralama: başlıq üçün '{tt['from']}' tapılmadı")
        ev += title_box(tt["text"], map_t(words[a]["s"]), events[0][1] - 0.1, tt.get("y", 0.8), ts, font_path, W, H)
    TIMES[:] = [(it["slot"], t_in, t_num + 0.45, 0 if it.get("num") else 1) for it, t_in, t_num in events]
    return ev, hide


TIMES = []  # son build: (yer, kart çıxır, yerinə çatır) — səs effektləri üçün


def title_box(text, t0, t1, yc, ts, font_path, W, H, size=64):
    font = ImageFont.truetype(str(font_path), size)
    lines = text.split("|")
    lh = size * 1.22
    bw = int(max(font.getlength(l) for l in lines) + 76)
    bh = int(len(lines) * lh + 56)
    x0, y0 = (W - bw) // 2, int(yc * H - bh / 2)
    fad = "\\fad(220,220)"
    out = [f"Dialogue: 8,{ts(t0)},{ts(t1)},Rank,,0,0,0,,{{\\an7\\pos({x0},{y0})\\1c{PINK}\\1a&H08&\\bord0\\shad0"
           f"{fad}\\p1}}{_box(bw, bh, 44)}"]
    for i, l in enumerate(lines):
        out.append(f"Dialogue: 9,{ts(t0)},{ts(t1)},Rank,,0,0,0,,{{\\an5\\pos({W // 2},{int(y0 + 28 + lh * (i + 0.5))})"
                   f"\\fs{size}\\1c&HFFFFFF&\\bord0\\shad0{fad}}}{l}")
    return out


def load(path):
    import json
    return json.loads(Path(path).read_text(encoding="utf-8"))
