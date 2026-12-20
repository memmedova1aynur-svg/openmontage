"""Sıralama (top-N) reels qrafikası: ekranın yuxarısında boş 1..N cədvəli,
ad deyiləndə ortada çəhrayı kart çıxır, nömrə deyiləndə kart həmin yerə uçur.

Spec JSON:
{"items": [{"say": "Didaktik oyunlar", "num": "üç", "slot": 3, "label": "Didaktik oyunlar"}, ...],
 "n": 10}
`say` və `num` — mətn faylındakı sözlərlə eyni (durğu işarəsiz) yazılır.
"""
import re
from pathlib import Path

from PIL import ImageFont

PINK, DEEP, PANEL = "&H7D57C9&", "&H5E3D9E&", "&HFFFFFF&"  # ASS BGR: #C9577D, #9E3D5E, ağ


def _n(w):
    return re.sub(r"[^\wəğıöüşçİ-]", "", w.lower().replace("i̇", "i"))


def _find(words, toks, start):
    toks = [_n(t) for t in toks]
    for i in range(start, len(words) - len(toks) + 1):
        if [_n(w["w"]) for w in words[i:i + len(toks)]] == toks:
            return i
    return None


def _box(w, h, r):
    return (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")


def build(spec, words, map_t, ts, font_path, W=1080, H=1920, head_top=0.36, card_y=0.675):
    """Qaytarır: (ASS hadisələri, gizlədiləcək vaxt aralıqları [(s,e)])."""
    n = spec.get("n", 10)
    big = ImageFont.truetype(str(font_path), 62)
    small_sz = 42
    small = ImageFont.truetype(str(font_path), small_sz)
    # cədvəl: 2 sütun x 5 sətir, kartın altında (bədən hissəsində) — kart heç vaxt üzün üstündən keçmir
    top = int(card_y * H + 80)
    bottom = H - 80
    rows = (n + 1) // 2
    rh = (bottom - top - 40) / rows
    px0, px1 = 30, W - 30
    colw = (px1 - px0 - 40) / 2

    def slot_xy(k):  # k: 1..n → (badge mərkəzi x, sətir mərkəzi y)
        c, r = (k - 1) // rows, (k - 1) % rows
        return px0 + 20 + c * (colw + 20) + 34, top + 20 + rh * (r + 0.5)

    ev, hide, events = [], [], []
    i = 0
    for it in spec["items"]:
        a = _find(words, it["say"].split(), i)
        if a is None:
            raise SystemExit(f"sıralama: '{it['say']}' mətndə tapılmadı")
        b = _find(words, [it["num"]], a + len(it["say"].split()))
        if b is None:
            raise SystemExit(f"sıralama: '{it['say']}' üçün '{it['num']}' tapılmadı")
        t_in, t_num, t_end = map_t(words[a]["s"]), map_t(words[b]["s"]), map_t(words[b]["e"])
        events.append((it, t_in, t_num, t_end))
        hide.append((t_in - 0.05, t_end + 0.05))
        i = b + 1
    t_list = events[0][1] - 0.35
    end = 9999.0

    # panel + boş yerlər
    pw, ph = px1 - px0, bottom - top
    ev.append(f"Dialogue: 3,{ts(t_list)},{ts(end)},Rank,,0,0,0,,{{\\an7\\pos({px0},{top})\\1c{PANEL}\\1a&H1E&"
              f"\\bord0\\shad0\\fad(300,0)\\p1}}{_box(pw, ph, 34)}")
    filled = {it["slot"]: t_num + 0.45 for it, _, t_num, _ in events}
    for k in range(1, n + 1):
        bx, by = slot_xy(k)
        tf = filled.get(k, end)
        ev.append(f"Dialogue: 4,{ts(t_list)},{ts(end)},Rank,,0,0,0,,{{\\an5\\pos({bx},{by})\\1c{PINK}"
                  f"\\bord0\\shad0\\fad(300,0)\\p1}}{_box(60, 60, 30)}")
        ev.append(f"Dialogue: 5,{ts(t_list)},{ts(end)},Rank,,0,0,0,,{{\\an5\\pos({bx},{by + 1})\\fs34\\1c&HFFFFFF&"
                  f"\\bord0\\shad0\\fad(300,0)}}{k}")
        lx = bx + 48
        if tf > t_list + 0.1:  # hələ boş: nazik xətt
            ev.append(f"Dialogue: 4,{ts(t_list)},{ts(tf)},Rank,,0,0,0,,{{\\an4\\pos({lx},{by + 18})\\1c{DEEP}"
                      f"\\1a&HB0&\\bord0\\shad0\\fad(300,0)\\p1}}m 0 0 l {int(colw - 110)} 0 l {int(colw - 110)} 3 l 0 3")

    for it, t_in, t_num, t_end in events:
        label = it.get("label", it["say"])
        bx, by = slot_xy(it["slot"])
        lx = bx + 48
        sw = small.getlength(label)
        scale = small_sz / 62
        tw = big.getlength(label)
        bw, bh = int(tw + 76), 104
        cx, cy = W // 2, int(card_y * H)
        tx, ty = int(lx + sw / 2), int(by)
        t0 = int((t_num - t_in) * 1000)
        t1 = t0 + 450
        dur_end = t_num + 0.47
        anim = (f"\\fscx40\\fscy40\\t(0,160,\\fscx108\\fscy108)\\t(160,260,\\fscx100\\fscy100)"
                f"\\move({cx},{cy},{tx},{ty},{t0},{t1})\\t({t0},{t1},0.8,\\fscx{int(scale * 100)}\\fscy{int(scale * 100)})")
        ev.append(f"Dialogue: 6,{ts(t_in)},{ts(dur_end)},Rank,,0,0,0,,{{\\an5{anim}\\1c{PINK}\\bord0\\shad2"
                  f"\\4c&H000000&\\4a&HC0&\\p1}}{_box(bw, bh, 52)}")
        ev.append(f"Dialogue: 7,{ts(t_in)},{ts(dur_end)},Rank,,0,0,0,,{{\\an5{anim}\\fs62\\1c&HFFFFFF&\\bord0\\shad0}}{label}")
        # yerində qalan yazı: kiçik "pop"
        ev.append(f"Dialogue: 6,{ts(t_num + 0.43)},{ts(end)},Rank,,0,0,0,,{{\\an4\\pos({lx},{by})\\fs{small_sz}"
                  f"\\1c{DEEP}\\bord0\\shad0\\fscx118\\fscy118\\t(0,180,\\fscx100\\fscy100)}}{label}")
    return ev, hide


def load(path):
    import json
    return json.loads(Path(path).read_text(encoding="utf-8"))
