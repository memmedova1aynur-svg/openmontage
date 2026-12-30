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
COL = dict(navy="#0E1F33", wine="#5B1C2C", wine2="#7A1F35", cream="#F6F0E8", sand="#EADFD2", gold="#DDBE9F")
FONT = dict(serif="noto-serif-display", sans="mulish", hand="square-peg")
Y0, H = 240, 1440  # gridin göstərdiyi 3:4 hissə

def faces(font):
    out = ""
    for fam, pkg, ws in (("SE", font["serif"], (500, 600)), ("SA", font["sans"], (500, 600)), ("HA", font["hand"], (400,))):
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

class B:
    def __init__(s, cfg, base, scenes): s.c = {**COL, **cfg.get("colors", {})}; s.cfg = cfg; s.base = base; s.sc = scenes
    def col(s, k): return s.c.get(k, k)
    def path(s, p): return p if os.path.isabs(p) else os.path.join(s.base, p)
    def esc(s, x): return html.escape(x).replace("\n", "<br>")
    def text(s, x, top, size, color, fam="SE", wt=600, lh=1.1, al="left", ex="", left=92, cls="t"):
        return f"<div class='{cls}' style=\"left:{left}px;width:{1080-2*left}px;top:{Y0+top}px;font:{wt} {size}px/{lh} {fam};color:{s.col(color)};text-align:{al};{ex}\">{s.esc(x)}</div>"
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
            b += s.svg(shape, p.get("shape_color", "wine" if bgc == "cream" else "wine2"))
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
        if t == "number":
            b = f"<div class=bg style='background:{s.col(p.get('base','wine'))}'></div>" + s.svg("M1080 1130C960 1300 800 1500 520 1920H1080Z", "wine2") + s.svg("M1080 1440C950 1540 820 1680 740 1920H1080Z", p.get("base2", "#8C2A41"))
            b += "<svg class=bg viewBox='0 0 1080 1920' fill=none><path d='M0 1590C420 1570 800 1470 1080 1260' stroke='%s' stroke-width=3 /></svg>" % s.col("gold")
            return b + s.text(p["title"], 200, s.fit(p["title"], 190, 900), "cream", lh=1.04, ex="white-space:nowrap") + s.text(p["sub"], 660, 64, "gold", "SA", 600) + (s.text(p["foot"], 790, 46, "cream", "SA", 500, 1.35) if p.get("foot") else ""), "", face
        raise SystemExit(f"naməlum növ: {t}")

def lum(c):
    c = np.asarray(c, float)/255; c = np.where(c <= .03928, c/12.92, ((c+.055)/1.055)**2.4); return c @ [.2126, .7152, .0722]
def check(info, out):
    bad = []
    for q in info:
        im = cv2.imread(f"{out}/.{q['id']}_bg.png")[:, :, ::-1]; R = []
        for t in q["texts"]:
            say = lambda m: bad.append(f"{q['id']}: {m}: «{t['text'].splitlines()[0]}»")
            if t["size"] < 38: say("yazı kiçikdir")
            c = [float(v) for v in re.findall(r"[\d.]+", t["color"])][:3]
            for x0, y0, x1, y1 in t["lines"]:
                g = t["size"]*(.22 if t["hand"] else .16); k = [x0, y0+g, x1, y1-g]; R.append((k, t["text"]))
                if x0 < 48 or x1 > 1032: say(f"yazı kənara çıxır ({x0:.0f}–{x1:.0f})")
                if k[1] < Y0+50 or k[3] > Y0+H-40: say("yazı gridin kəsdiyi hissəyə düşür")
                a = im[max(0, int(k[1])):int(k[3]), max(0, int(x0)):int(x1)].reshape(-1, 3)
                if len(a) and t["bg"] == "rgba(0, 0, 0, 0)":
                    L = lum(a); T = float(lum(c)); w = np.percentile(L, 95 if T > .5 else 5); r = (max(T, w)+.05)/(min(T, w)+.05)
                    if r < 3: say(f"kontrast zəifdir ({r:.1f})")
        hit = lambda a, b: min(a[2], b[2])-max(a[0], b[0]) > 6 and min(a[3], b[3])-max(a[1], b[1]) > 6
        for i in range(len(R)):
            if q["face"] and hit(R[i][0], q["face"]): bad.append(f"{q['id']}: yazı üzün üstünə düşür: «{R[i][1].splitlines()[0]}»")
            for j in range(i):
                if R[i][1] != R[j][1] and hit(R[i][0], R[j][0]): bad.append(f"{q['id']}: yazılar üst-üstədir: «{R[j][1].splitlines()[0]}» / «{R[i][1].splitlines()[0]}»")
    return list(dict.fromkeys(bad))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("config"); ap.add_argument("--out", required=True)
    for f in ("quick", "final", "force"): ap.add_argument("--"+f, action="store_true")
    a = ap.parse_args(); cfg = json.load(open(a.config)); out = os.path.abspath(a.out); q = "quick" if a.quick else "final" if a.final else "normal"
    sc = f"{out}/scenes_{q}"; os.makedirs(sc, exist_ok=True); py = f"{CACHE}/venv/bin/python"
    if not os.path.exists(py): sys.exit("əvvəl scripts/setup.sh işlət")
    need = {p["scene"] for p in cfg["posts"] if p.get("scene")} | {"otaq"}
    todo = sorted(n for n in need if a.force or not os.path.exists(f"{sc}/{n}.jpg"))
    pal = []
    if cfg.get("palette3d"): json.dump(cfg["palette3d"], open(f"{sc}/.pal.json", "w")); pal = ["--palette", f"{sc}/.pal.json"]
    def render(n):
        r = subprocess.run([py, f"{HERE}/studio.py", n, "--out", sc, *pal] + ([f"--{q}"] if q != "normal" else []), capture_output=True, text=True)
        ok = r.returncode == 0 and os.path.exists(f"{sc}/{n}.jpg"); print("səhnə", n, "✓" if ok else "XƏTA\n"+(r.stdout+r.stderr)[-900:], flush=True); return ok
    with ThreadPoolExecutor(4 if a.quick else 1) as e:
        if not all(list(e.map(render, todo))): sys.exit(2)
    b = B(cfg, os.path.dirname(os.path.abspath(a.config)), sc); body = ""
    for i, p in enumerate(cfg["posts"], 1):
        h, _, face = b.post(p); body += f"<div class=post id=c{i:02d} {'data-face='+json.dumps(face, separators=(',',':')) if face else ''}>{h}</div>"
    css = faces({**FONT, **cfg.get("fonts", {})}) + "*{box-sizing:border-box;margin:0}body{width:1080px}.post{position:relative;width:1080px;height:1920px;overflow:hidden}.bg{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}.t{position:absolute}.nt .t{visibility:hidden}"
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
