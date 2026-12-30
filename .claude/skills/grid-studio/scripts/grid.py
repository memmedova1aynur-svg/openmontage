#!/usr/bin/env python3
"""Grid Studio: config.json → tam ölçülü coverlər (1080x1920) + grid önizləməsi + keyfiyyət yoxlaması.
  python3 grid.py config.json --out DIR [--quick|--final] [--force]
Çatışmayan səhnələr avtomatik render olunur; hazır olanlar təkrar render edilmir (--force istisna).
Çıxış kodu 1 = yoxlamadan keçməyən cover var.
"""
import argparse, html, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("GRID_STUDIO_CACHE", os.path.expanduser("~/.cache/grid-studio"))
COL = dict(navy="#0E1F33", wine="#5B1C2C", wine2="#7A1F35", cream="#F6F0E8", sand="#EADFD2", gold="#DDBE9F", navy2="#17304D")
FONT = dict(serif="noto-serif-display", sans="mulish", hand="square-peg", bold="poppins")
Y0, H = 240, 1440  # gridin göstərdiyi 3:4 hissə

def faces(font):
    out = ""
    for fam, pkg, ws in (("SE", font["serif"], (500, 600)), ("SA", font["sans"], (500, 600)), ("HA", font["hand"], (400,)), ("PO", font["bold"], (500, 600, 700))):
        for w in ws:
            for st in ("normal", "italic"):
                for sub, ur in (("latin-ext", "U+0100-02FF,U+1E00-1EFF"), ("latin", "U+0000-00FF,U+0131,U+2000-206F")):
                    f = f"{CACHE}/fonts/{pkg}/files/{pkg}-{sub}-{w}-{st}.woff2"
                    if os.path.exists(f): out += f"@font-face{{font-family:{fam};font-weight:{w};font-style:{st};src:url('file://{f}');unicode-range:{ur}}}"
    return out

_W = {}
def width(text, pkg, wt, style):
    """Mətnin 1px ölçüdə eni (şriftin öz məlumatından)."""
    from fontTools.ttLib import TTFont
    k = (pkg, wt, style)
    if k not in _W:
        m = {}
        for sub in ("latin-ext", "latin"):
            f = TTFont(f"{CACHE}/fonts/{pkg}/files/{pkg}-{sub}-{wt}-{style}.woff2"); u = f["head"].unitsPerEm; h = f["hmtx"]
            m.update({c: h[g][0]/u for c, g in f.getBestCmap().items()})
        _W[k] = m
    miss = [c for c in text if ord(c) not in _W[k]]
    if miss: raise SystemExit(f"{pkg} şriftində bu hərflər yoxdur: {''.join(miss)}")
    return sum(_W[k][ord(c)] for c in text)

def self_mark(line, hl, col):
    """Başlıqda bir söz vurğulanır (italik + ikinci rəng)."""
    if not hl or html.escape(hl) not in line: return line
    w = html.escape(hl); return line.replace(w, f"<i style='color:{col};font-weight:500'>{w}</i>", 1)

class B:
    def __init__(s, cfg, base, scenes): s.c = {**COL, **cfg.get("colors", {})}; s.cfg = cfg; s.base = base; s.sc = scenes
    def col(s, k): return s.c.get(k, k)
    def path(s, p): return p if os.path.isabs(p) else os.path.join(s.base, p)
    def esc(s, x): return html.escape(x).replace("\n", "<br>")
    def text(s, x, top, size, color, fam="SE", wt=600, lh=1.1, al="left", ex="", left=92, cls="t", hl=None):
        return f"<div class='{cls}' style=\"left:{left}px;width:{1080-2*left}px;top:{Y0+top}px;font:{wt} {size}px/{lh} {fam};color:{s.col(color)};text-align:{al};{ex}\">{self_mark(s.esc(x), hl, s.col('gold'))}</div>"
    def fit(s, x, size, wide, wt=600, style="normal"):
        pkg = {**FONT, **s.cfg.get("fonts", {})}["serif"]
        return int(min(size, wide/max(width(l, pkg, wt, style) for l in x.split("\n"))))
    def scene(s, n, fl=""): return f"<img class=bg src='file://{s.sc}/{n}.jpg' style='filter:{fl or 'saturate(1.06) brightness(1.05)'}'>"
    def svg(s, d, col): return f"<svg class=bg viewBox='0 0 1080 1920'><path d='{d}' fill='{s.col(col)}'/></svg>"
    def grad(s, col, a, b, up=False):
        # a..b: 3:4 hissədə px; up=True olduqda rəng aşağıdadır
        c = s.col(col); d = "to bottom" if not up else "to bottom"
        return (f"<div class=bg style='background:linear-gradient({d},{c} {Y0+a}px,{c}00 {Y0+b}px)'></div>" if not up else
                f"<div class=bg style='background:linear-gradient({d},{c}00 {Y0+a}px,{c} {Y0+b}px)'></div>")
    def person(s, ph, cx, cy, scale, fade=None, w=1080):
        # ph: {"cut": şəffaf fon, "face": [x,y] (1080 enində)}
        x, y = ph["face"]; t = Y0 + cy - y*scale
        m = f"-webkit-mask-image:linear-gradient(#000 {Y0+fade[0]-t:.0f}px,transparent {Y0+fade[1]-t:.0f}px);" if fade else ""
        return f"<img src='file://{s.path(ph['cut'])}' style='position:absolute;width:{w*scale:.0f}px;left:{cx-x*scale:.0f}px;top:{t:.0f}px;filter:saturate(.84) brightness(1.04);{m}'>"
    def titles(s, p, ink, acc, top=130):
        lines = p["title"].count("\n") + 1; size = s.fit(p["title"], p.get("size", 130 if lines < 3 else 124), 900); o = ""
        o += s.text(p["title"], top, size, ink, ex="letter-spacing:-.012em;white-space:nowrap")
        y = top + lines*size*1.1 + 26
        if p.get("sub"): o += s.text(p["sub"], y, 46, acc, "SA", 500, 1.35, left=95); y += 46*1.35*(p["sub"].count("\n")+1) + 20
        if p.get("pill"): o += f"<div class=t style=\"left:92px;top:{Y0+y+6:.0f}px;font:600 40px/1.25 SA;color:{s.col('cream')};background:{s.col('wine')};padding:22px 34px;border-radius:24px\">{s.esc(p['pill'])}</div>"
        if p.get("note"): o += s.text(p["note"], y+4, 146, "gold" if ink == "cream" else "wine2", "HA", 400, 1, left=p.get("note_x", 100), cls="t hand", ex="transform:rotate(-4deg);transform-origin:0 50%;-webkit-text-stroke:1.2px currentColor;white-space:nowrap")
        return o
    def card(s, c, W, k):
        """Uçan element: danışıq buludu / kart / nişan / fonsuz əşya."""
        rot = c.get("rot", 0); pos = f"left:{c['x']}px;top:{Y0+c['y']}px;"
        if c.get("prop"): return f"<img src='file://{c.get('src') or s.sc+'/'+c['prop']+'.prop.png'}' style='position:absolute;{pos}width:{c['w']}px;transform:rotate({rot}deg);filter:drop-shadow(0 26px 26px #0007) drop-shadow(0 0 22px {W['glow']}66)'>"
        if c.get("photo"): return f"<div style=\"position:absolute;{pos}width:{c['w']}px;height:{c['h']}px;transform:rotate({rot}deg);border-radius:30px;border:9px solid #fff;background:url('file://{s.path(c['photo'])}') {c.get('at','50% 50%')}/{c.get('zoom','cover')};box-shadow:0 0 34px {W['glow']}aa,0 24px 30px #0006\"></div>"
        if c.get("arrow"): return f"<svg viewBox='0 0 200 200' style='position:absolute;{pos}width:{c['w']}px;transform:rotate({rot}deg);overflow:visible'><path d='M20 20C120 10 170 70 160 160M112 122L160 166L190 108' fill=none stroke='{W['acc']}' stroke-width=17 stroke-linecap=round stroke-linejoin=round /></svg>"
        ic = {"x": "<svg viewBox='0 0 60 60' width=62 height=62 style='flex:none'><circle cx=30 cy=30 r=30 fill='#C8283C'/><path d='M20 20L40 40M40 20L20 40' stroke='#fff' stroke-width=6.5 stroke-linecap=round /></svg>",
              "ok": "<svg viewBox='0 0 60 60' width=62 height=62 style='flex:none'><circle cx=30 cy=30 r=30 fill='#2E8B63'/><path d='M17 31L27 41L44 21' stroke='#fff' stroke-width=6.5 stroke-linecap=round stroke-linejoin=round fill=none /></svg>"}.get(c.get("icon"), "")
        tail = c.get("tail"); tl = f"<svg viewBox='0 0 60 50' width=60 height=50 style='position:absolute;bottom:-38px;{'left' if tail=='l' else 'right'}:44px;{'' if tail=='l' else 'transform:scaleX(-1)'}'><path d='M4 0H54C40 12 22 40 8 46C14 30 12 14 4 0Z' fill='{W['card2']}'/></svg>" if tail else ""
        return (f"<div style=\"position:absolute;{pos}transform:rotate({rot}deg);display:flex;align-items:center;gap:22px;padding:{c.get('pad','24px 34px')};border-radius:34px;background:linear-gradient(170deg,#fff,{W['card2']});"
                f"box-shadow:0 0 34px {W['glow']}bb,0 7px 0 {W['edge']},0 26px 34px #0006;font:600 {c.get('size',46)}px/1.12 PO;letter-spacing:-.035em;color:{W['ct']};white-space:nowrap\"><span>{s.esc(c['text'])}</span>{ic}{tl}</div>")
    WORLD = dict(wine=dict(a="#8F2440", b="#5B1428", c="#2C0812", ink="#FFFFFF", acc="#F3C48C", card2="#F6DDE0", glow="#FF7E98", edge="#A8465C", ct="#4A0F20"),
                 navy=dict(a="#2B5583", b="#14304F", c="#081627", ink="#FFFFFF", acc="#F3C48C", card2="#DCE8F5", glow="#79B4F5", edge="#4B77A6", ct="#0E1F33"),
                 cream=dict(a="#FBF5EC", b="#EBDDCB", c="#CFB9A2", ink="#0E1F33", acc="#8A1F3A", card2="#FFF6EC", glow="#FFFFFF", edge="#D3B79C", ct="#4A0F20"))
    def collage(s, p):
        """Reklam üslubu: böyük insan + emosiya, bir rəngli bulanıq fon, qalın başlıq, dairə, uçan kartlar."""
        W = {**s.WORLD[p.get("world", "wine")], **p.get("world_colors", {})}; ph = s.cfg["photos"][p["photo"]] if p.get("photo") else None; cx, cy, z = p.get("place", [540, 850, 1]); x, y = ph["face"] if ph else (0, 0); dk = p.get("world") != "cream"
        if ph and not ph.get("whole"): cx = max(cx, 1084-(1080-x)*z)  # kadrın kəsik kənarı görünməsin
        b = f"<div class=bg style='background:radial-gradient(900px 1000px at {cx}px {Y0+cy}px,{W['a']},{W['b']} 62%,{W['c']})'></div>"
        if p.get("back"): b += f"<div class=bg style=\"overflow:hidden;mix-blend-mode:{'multiply' if not dk else 'soft-light'};opacity:{p.get('back_opacity', .17 if not dk else .8)}\"><img class=bg src='file://{s.path(p['back']) if '.' in p['back'] else s.sc+'/'+p['back']+'.jpg'}' style='filter:grayscale(1) contrast(1.5) blur({p.get('blur',13)}px);transform:scale(1.15)'></div>"
        b += f"<div class=bg style='background:linear-gradient(to bottom,{W['b']}ee {Y0+60}px,{W['b']}00 {Y0+680}px),linear-gradient(to bottom,transparent {Y0+980}px,{W['c']}{'cc' if dk else '66'} {Y0+H}px)'></div>"
        ST = ""; L = p["title"].split("\n"); pkg = {**FONT, **s.cfg.get("fonts", {})}["bold"]; big = p.get("size", 150); top = p.get("top", 118); T = ""; yy = top; al = p.get("align", "center"); wide = p.get("wide", 930)
        acc = p.get("accent_lines", [len(L)-1])
        for i, l in enumerate(L):
            fs = int(min(p['sizes'][i] if p.get('sizes') else big, wide/(width(l, pkg, 700, "normal")-.042*len(l)+(.2 if p.get('ring') and p['ring'] in l and p['ring'] != l else 0)))); r = p.get("ring"); h = html.escape(l)
            if r and html.escape(r) in h:
                R = f"<svg viewBox='0 0 200 100' preserveAspectRatio=none style='position:absolute;left:-11%;top:-10%;width:122%;height:128%;overflow:visible'><path d='M14 66C-6 34 44 3 108 4C168 5 203 28 198 54C192 86 122 99 74 96C26 92 -2 72 3 45C9 18 70 -1 132 7' fill=none stroke='{W['acc'] if i not in acc else W['ink']}' stroke-width=5 stroke-linecap=round vector-effect=non-scaling-stroke /></svg>"
                if p.get("mark") == "line": R = f"<svg viewBox='0 0 200 24' preserveAspectRatio=none style='position:absolute;left:-1%;top:101%;width:102%;height:.17em;overflow:visible'><path d='M3 15C55 4 130 3 197 9C140 10 95 13 58 21' fill=none stroke='{W['acc'] if i not in acc else W['ink']}' stroke-width=8 stroke-linecap=round stroke-linejoin=round vector-effect=non-scaling-stroke /></svg>"
                h = h.replace(html.escape(r), f"<span style='position:relative;display:inline-block;margin:{'0' if r==l else '0 .1em 0 .13em' if not l.startswith(r) else '0 .13em 0 0'}'>{html.escape(r)}{R}</span>", 1)
            T += f"<div class=t style=\"left:{(1080-wide)//2}px;width:{wide}px;top:{Y0+yy}px;text-align:{al};font:700 {fs}px/1 PO;letter-spacing:-.042em;white-space:nowrap;color:{W['acc'] if i in acc else W['ink']}\">{h}</div>"; yy += int(fs*1.02) + (p['gaps'][i] if p.get('gaps') else 0)
        if p.get("sticker"):
            q = p["sticker"]; ST = f"<div class=t style=\"left:{q['x']}px;width:{q.get('w',620)}px;top:{Y0+q['y']}px;transform:rotate({q.get('rot',0)}deg);transform-origin:0 0;font:600 {q.get('size',46)}px/1.42 PO;letter-spacing:-.035em;color:{W['c'] if dk else '#fff'}\"><span style='background:{W['acc']};padding:7px 18px;box-decoration-break:clone;-webkit-box-decoration-break:clone'>{s.esc(q['text'])}</span></div>"
        man = f"<img src='file://{s.path(ph['cut'])}' style='position:absolute;width:{1080*z:.0f}px;left:{cx-x*z:.0f}px;top:{Y0+cy-y*z:.0f}px;filter:saturate(.9) contrast(1.05) brightness({p.get('light',1.0)}) drop-shadow(0 0 3px {W['glow']}) drop-shadow(0 0 {p.get('glow', 26)}px {W['glow']}{'99' if dk else 'ff'}) drop-shadow(0 18px 34px #0006)'>" if ph else ""
        k = p.get("cards", []); fr = p.get("front"); g0, g1 = (700, 1010) if fr else (1120, H+40)
        if p.get("fade"): g0, g1 = p["fade"]  # tam örtən keçid: ayaq, stol və s. gizlətmək üçün
        fade = f"<div class=bg style='background:linear-gradient(to bottom,{W['b' if fr else 'c']}00 {Y0+g0}px,{W['b' if fr else 'c']}{'ff' if dk or fr or p.get('fade') else '77'} {Y0+g1}px)'></div>"
        grain = "<svg class=bg style='mix-blend-mode:overlay;opacity:.26'><filter id=gr><feTurbulence type=fractalNoise baseFrequency=.8 numOctaves=2 /><feColorMatrix type=saturate values=0 /></filter><rect width=1080 height=1920 filter='url(#gr)'/></svg>"
        b += grain + "".join(s.card(c, W, 0) for c in k if c.get("behind")) + ("" if fr else T) + man + fade + (T if fr else "") + "".join(s.card(c, W, 1) for c in k if not c.get("behind")) + p.get("raw", "") + ST
        return b, "", [cx-75*z, Y0+cy-85*z, cx+75*z, Y0+cy+105*z] if ph else None
    def post(s, p):
        t = p["type"]; dark = p.get("tone") == "dark"; ink = "cream" if dark else p.get("ink", "navy"); acc = "gold" if dark else p.get("accent", "wine"); face = None
        if t == "scene":
            fl = f"brightness({p['dim']}) saturate(.85)" if p.get("dim") else ""
            v = s.grad(p.get("veil", "navy" if dark else "cream"), *p["fade"]) if p.get("fade") else ""
            ch = p.get("chalk")
            if ch: v += f"<div style=\"position:absolute;left:{ch['x']}px;top:{Y0+ch['y']}px;width:{ch['w']}px;text-align:center;font:400 {ch['size']}px/1.05 HA;color:#EFEAE0;opacity:.9;transform:rotate({ch.get('rot',0)}deg)\">{s.esc(ch['text'])}</div>"
            return s.scene(p["scene"], fl) + v + s.titles(p, ink, acc, p.get("top", 130)), "", face
        if t in ("portrait", "quote"):
            ph = s.cfg["photos"][p["photo"]]; bgc = p.get("base", "cream"); cx, cy, z = p.get("place", [600, 470, 1.42])
            b = f"<div class=bg style='background:{s.col(bgc)}'></div>" + (s.scene("otaq", "blur(3px)") if bgc == "cream" else "")
            shape = {"left": f"M0 0H760C400 180 190 480 130 {Y0+640} 100 {Y0+880} 60 {Y0+980} 0 {Y0+1020}Z", "right": f"M1080 0H400C740 200 910 500 950 {Y0+620} 965 {Y0+850} 1010 {Y0+970} 1080 {Y0+1010}Z",
                     "blob": f"M1080 {Y0+330}C900 {Y0+420} 830 {Y0+640} 860 {Y0+900} 880 {Y0+1080} 980 {Y0+1200} 1080 {Y0+1230}Z", "none": ""}[p.get("shape", "left")]
            b += s.svg(shape, p.get("shape_color", "wine" if bgc == "cream" else "wine2" if bgc == "wine" else "wine"))
            b += s.person(ph, cx, cy, z, (960, 1160)) + s.grad(bgc, 960, 1130, up=True)
            face = [cx-105*z, Y0+cy-125*z, cx+105*z, Y0+cy+115*z]; dk = bgc != "cream"
            if t == "portrait":
                b += s.text(p["name"], 1080, 172, "cream" if dk else "navy", "HA", 400, 1, "center", "transform:rotate(-4deg);-webkit-text-stroke:1.2px currentColor;white-space:nowrap", 60, "t hand") + s.text(p["role"], 1318, 42, "gold" if dk else "navy", "SA", 500, 1.3, "center")
            else: b += s.text(p["title"], 1090, s.fit(p["title"], p.get("size", 110), 900, 500, "italic"), "cream" if dk else "navy", wt=500, ex="font-style:italic;white-space:nowrap;letter-spacing:-.01em")
            return b, "", face
        if t == "photo":
            ph = s.cfg["photos"][p["photo"]]; cx, cy, z = p["place"]; x, y = ph["face"]
            im = f"position:absolute;width:{1080*z:.0f}px;left:{cx-x*z:.0f}px;top:{Y0+cy-y*z:.0f}px;"
            b = f"<img src='file://{s.path(ph['image'])}' style='{im}filter:saturate(.5) brightness(1.07) contrast(.93)'>" + (s.person(ph, cx, cy, z) if ph.get("cut") else "")
            return b + s.grad("cream", 730, 1030, up=True) + s.text(p["title"], 1085, s.fit(p["title"], p.get("size", 104), 940), "navy", left=70, ex="white-space:nowrap"), "", face
        if t == "poster":
            base = p.get("base", "cream"); dk = base != "cream"; ink, acc = ("cream", "gold") if dk else ("navy", "wine2"); L = p["layout"]; size = p["fs"]; lines = p["title"].split("\n"); n = len(lines)
            b = f"<div class=bg style='background:{s.col(base)}'></div>"; al = "center" if L == "center" else "left"
            if p.get("scene"): b += s.scene(p["scene"])
            if p.get("photo"):
                ph = s.cfg["photos"][p["photo"]]; cx, cy, z = p["place"]; x, y = ph["face"]; z = max(z, 1.0)
                cx = min(x*z, max(cx, 1080-1080*z+x*z)); cy = min(cy, y*z-Y0)  # foto kadrı tam örtsün
                b += f"<img src='file://{s.path(ph['image'])}' style='position:absolute;width:{1080*z:.0f}px;left:{cx-x*z:.0f}px;top:{Y0+cy-y*z:.0f}px;filter:{ph.get('grade','saturate(.62) brightness(1.03) contrast(.95)')}'>"
                face = [cx-90*z, Y0+cy-110*z, cx+90*z, Y0+cy+110*z] if ph.get("onface", 1) else None
            h = size*1.06; sub = p.get("sub"); extra = (sub.count("\n")+1)*62+34 if sub else 0; extra += 150 if p.get("note") else 0
            if L == "card":
                b += {"curve": s.svg("M1080 1130C960 1300 800 1500 520 1920H1080Z", "wine2" if base == "wine" else "wine") + s.svg("M1080 1440C950 1540 820 1680 740 1920H1080Z", "#8C2A41" if base == "wine" else "wine2"),
                      "low": s.svg(f"M0 {Y0+1130}C300 {Y0+1080} 700 {Y0+1290} 1080 {Y0+1180}V1920H0Z", "sand" if not dk else "wine2" if base == "wine" else "navy2"), "none": ""}[p.get("shape", "curve")]
                y = (H-n*h-extra)/2-60
            elif L in ("bottom", "photo"):
                y = H-100-n*h-extra; b += s.grad(base, max(300, y-250), y+10, up=True)
            else: y = 120
            hl = p.get("hl"); st = f"letter-spacing:-.014em;white-space:nowrap;text-align:{al}"
            body = "".join(f"<span style='display:block'>{self_mark(html.escape(l), hl, s.col(acc))}</span>" for l in lines)
            b += f"<div class=t style=\"left:90px;width:900px;top:{Y0+y:.0f}px;font:600 {size}px/1.06 SE;color:{s.col(ink)};{st}\">{body}</div>"
            y += n*h+30
            if sub: b += s.text(sub, y, 46, acc, "SA", 600, 1.35, al, left=93); y += (sub.count("\n")+1)*62+4
            if p.get("note"): b += s.text(p["note"], y, 150, acc, "HA", 400, 1, al, left=p.get("note_x", 100), cls="t hand", ex="transform:rotate(-4deg);transform-origin:0 50%;-webkit-text-stroke:1.2px currentColor;white-space:nowrap")
            return b, "", face
        if t == "collage": return s.collage(p)
        if t == "number":
            b = f"<div class=bg style='background:{s.col(p.get('base','wine'))}'></div>" + s.svg("M1080 1130C960 1300 800 1500 520 1920H1080Z", "wine2") + s.svg("M1080 1440C950 1540 820 1680 740 1920H1080Z", p.get("base2", "#8C2A41"))
            b += "<svg class=bg viewBox='0 0 1080 1920' fill=none><path d='M0 1590C420 1570 800 1470 1080 1260' stroke='%s' stroke-width=3 /></svg>" % s.col("gold")
            return b + s.text(p["title"], 200, s.fit(p["title"], 190, 900), "cream", lh=1.04, ex="white-space:nowrap", hl=p.get("hl")) + s.text(p["sub"], 660, 64, "gold", "SA", 600) + (s.text(p["foot"], 790, 46, "cream", "SA", 500, 1.35) if p.get("foot") else ""), "", face
        raise SystemExit(f"naməlum növ: {t}")

def CSS(cfg): return faces({**FONT, **cfg.get("fonts", {})}) + "*{box-sizing:border-box;margin:0}body{width:1080px}.post{position:relative;width:1080px;height:1920px;overflow:hidden}.bg{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}.t{position:absolute}.nt .t{visibility:hidden}"

def lum(c):
    c = np.asarray(c, float)/255; c = np.where(c <= .03928, c/12.92, ((c+.055)/1.055)**2.4); return c @ [.2126, .7152, .0722]
def check(info, out, bg=None, sc=1):
    bad = []
    for q in info:
        im = (bg if bg is not None else cv2.imread(f"{out}/.{q['id']}_bg.png"))[:, :, ::-1]; R = []
        for t in q["texts"]:
            say = lambda m: bad.append(f"{q['id']}: {m}: «{t['text'].splitlines()[0]}»")
            if t["size"] < 38: say("yazı kiçikdir")
            c = [float(v) for v in re.findall(r"[\d.]+", t["color"])][:3]
            for x0, y0, x1, y1 in t["lines"]:
                g = t["size"]*(.22 if t["hand"] else .32 if t["lh"] < t["size"]*1.03 else .16); k = [x0, y0+g, x1, y1-g]; R.append((k, t["text"]))
                if x0 < 48 or x1 > 1032: say(f"yazı kənara çıxır ({x0:.0f}–{x1:.0f})")
                if k[1] < Y0+50 or k[3] > Y0+H-40: say("yazı gridin kəsdiyi hissəyə düşür")
                a = im[max(0, int(k[1]*sc)):int(k[3]*sc), max(0, int(x0*sc)):int(x1*sc)].reshape(-1, 3)
                if len(a) and t["bg"] == "rgba(0, 0, 0, 0)":
                    L = lum(a); T = float(lum(c)); w = np.percentile(L, 95 if T > .5 else 5); r = (max(T, w)+.05)/(min(T, w)+.05)
                    if r < 3: say(f"kontrast zəifdir ({r:.1f})")
        hit = lambda a, b: min(a[2], b[2])-max(a[0], b[0]) > 6 and min(a[3], b[3])-max(a[1], b[1]) > 6
        for i in range(len(R)):
            if q["face"] and hit(R[i][0], q["face"]): bad.append(f"{q['id']}: yazı üzün üstünə düşür: «{R[i][1].splitlines()[0]}»")
            for j in range(i):
                if R[i][1] != R[j][1] and hit(R[i][0], R[j][0]): bad.append(f"{q['id']}: yazılar üst-üstədir: «{R[j][1].splitlines()[0]}» / «{R[i][1].splitlines()[0]}»")
    return list(dict.fromkeys(bad))

def needs(posts):
    """Config-ə lazım olan bütün renderlər: səhnələr, fonlar (back), fonsuz əşyalar (prop)."""
    n = {"otaq"}
    for p in posts:
        for o in [p]+p.get("options", []):
            if o.get("scene"): n.add(o["scene"])
            if o.get("back") and "." not in o["back"]: n.add(o["back"])
            n |= {"prop:"+c["prop"] for c in o.get("cards", []) if c.get("prop") and not c.get("src")}
    return n
def render_scenes(need, sc, q, cfg, force=False):
    """Səhnə adı: "qum" və ya "qum@navy@close" (səhnə@ton@kadr). Hazır olanlar təkrar render edilmir."""
    py = f"{CACHE}/venv/bin/python"; pal = []
    if not os.path.exists(py): sys.exit("əvvəl scripts/setup.sh işlət")
    os.makedirs(f"{sc}", exist_ok=True); fn = lambda n: f"{sc}/{n[5:]}.prop.png" if n.startswith("prop:") else f"{sc}/{n}.jpg"
    todo = sorted(n for n in need if force or not os.path.exists(fn(n)))
    if cfg.get("palette3d"): json.dump(cfg["palette3d"], open(f"{sc}/.pal.json", "w")); pal = ["--palette", f"{sc}/.pal.json"]
    def render(n):
        if n.startswith("prop:"):
            r = subprocess.run([py, f"{HERE}/studio.py", n[5:], "--prop", "--name", n[5:]+".prop", "--view", "wide" if n[5:] in ("dalagir", "lovhe", "sinif", "kreslo") else "close", "--out", sc, *pal] + (["--final"] if q == "final" else []), capture_output=True, text=True)
            a = cv2.imread(fn(n), -1); ok = a is not None
            if ok: ys, xs = np.where(a[:, :, 3] > 8); cv2.imwrite(fn(n), a[ys.min():ys.max()+1, xs.min():xs.max()+1])
            print("əşya", n[5:], "✓" if ok else "XƏTA\n"+(r.stdout+r.stderr)[-900:], flush=True); return ok
        x = n.split("@"); v = ["--tone", x[1], "--view", x[2]] if len(x) == 3 else []
        r = subprocess.run([py, f"{HERE}/studio.py", x[0], "--name", n, "--out", sc, *v, *pal] + ([f"--{q}"] if q != "normal" else []), capture_output=True, text=True)
        ok = r.returncode == 0 and os.path.exists(f"{sc}/{n}.jpg"); print("səhnə", n, "✓" if ok else "XƏTA\n"+(r.stdout+r.stderr)[-900:], flush=True); return ok
    with ThreadPoolExecutor(4 if q == "quick" else 1) as e:
        if not all(list(e.map(render, todo))): sys.exit(2)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--out", required=True)
    for f in ("quick", "final", "force"): ap.add_argument("--"+f, action="store_true")
    a = ap.parse_args(); cfg = json.load(open(a.config)); out = os.path.abspath(a.out); q = "quick" if a.quick else "final" if a.final else "normal"
    sc = f"{out}/scenes_{q}"; os.makedirs(sc, exist_ok=True)
    need = needs(cfg["posts"])
    render_scenes(need, sc, q, cfg, a.force)
    b = B(cfg, os.path.dirname(os.path.abspath(a.config)), sc); body = ""
    for i, p in enumerate(cfg["posts"], 1):
        h, _, face = b.post(p); body += f"<div class=post id=c{i:02d} {'data-face='+json.dumps(face, separators=(',',':')) if face else ''}>{h}</div>"
    css = CSS(cfg)
    open(f"{out}/.posts.html", "w").write(f"<meta charset=utf8><style>{css}</style>{body}")
    subprocess.run(["node", f"{HERE}/shoot.js", f"{out}/.posts.html", out], check=True)
    info = json.load(open(f"{out}/.info.json")); cells = [cv2.resize(cv2.imread(f"{out}/{q_['id']}.png")[Y0:Y0+H], (720, 960), interpolation=cv2.INTER_AREA) for q_ in info]
    cells += [np.full((960, 720, 3), 255, np.uint8)]*(-len(cells) % 3); g = 6
    G = np.full(((len(cells)//3)*(960+g)-g, 3*720+2*g, 3), 255, np.uint8)
    for i, c in enumerate(cells): y, x = i//3*(960+g), i % 3*(720+g); G[y:y+960, x:x+720] = c
    cv2.imwrite(f"{out}/grid.jpg", G, [1, 93]); bad = check(info, out)
    for q_ in info: os.remove(f"{out}/.{q_['id']}_bg.png")
    print(f"{len(info)} cover, grid: {out}/grid.jpg"); print("YOXLAMA: " + ("hamısı keçdi ✓" if not bad else "\n  ".join([f"{len(bad)} problem"]+bad))); sys.exit(1 if bad else 0)
if __name__ == "__main__": main()
