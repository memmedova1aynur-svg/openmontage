"""Art direktor kitabxanası: hər cover ayrıca kompozisiya kimi əl ilə qurulur (düz rəng blokları, nəhəng söz, serif kursiv vurğu).

covers.py yaz:
    import sys; sys.path.insert(0, ".../grid-studio/scripts"); from art import *
    F.update(portret=("kesim/foto_c.webp", üz_x, üz_y))      # cutout.py çıxışı, üzün mərkəzi
    add(NA, T("Təlim sizə",72,96,108,CR), I("heç nə",60,185,380,GO), man("portret",735,985,1.75))
    render("out")
Koordinatlar 3:4 pəncərəyə görədir (0..1440), fon 1080x1920-ni doldurur."""
import sys, os, subprocess, glob, base64, cv2, numpy as np
sys.dont_write_bytecode = True
G = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, G)
import grid
F = {}; PROPS = ["."]; P = []
CR, CR2, NA, NA2, WI, WI2, GO, RO = "#F1E8DC", "#E3D3C0", "#0F2540", "#1E4470", "#6B1A30", "#8F2B45", "#EDBE84", "#E9C9C6"
SH = "drop-shadow(22px 26px 26px #0005)"
def man(k, x, y, z, fl="", clip="", css="", whole=False):
    """Kəsilmiş insan: üzü (x,y)-ə, z miqyası. whole=True: kadrın sağ kənarı kəsik deyil."""
    f, fx, fy = F[k]; W = cv2.imread(f, -1).shape[1]
    if not whole: x = max(x, 1084-(W-fx)*z)
    i = f"<img src='file://{os.path.abspath(f)}' style='position:absolute;width:{W*z:.0f}px;left:{x-fx*z:.0f}px;top:{240+y-fy*z:.0f}px;filter:contrast(1.04) saturate(.92) {fl or SH};{css}'>"
    return f"<div class=bg style='{clip}'>{i}</div>" if clip else i
def prop(n, x, y, w, r=0, sh="drop-shadow(18px 30px 22px #0006)"):
    """Fonsuz 3D əşya (studio.py --prop); PROPS qovluqlarında n.prop.png axtarır."""
    p = next(os.path.abspath(f"{d}/{n}.prop.png") for d in PROPS if os.path.exists(f"{d}/{n}.prop.png"))
    return f"<img src='file://{p}' style='position:absolute;left:{x}px;top:{240+y}px;width:{w}px;transform:rotate({r}deg);filter:{sh}'>"
def fade(c, y0, y1): return f"<div class=bg style='background:linear-gradient(to bottom,transparent {240+y0}px,{c} {240+y1}px)'></div>"
def T(s,x,y,sz,c,f='PO',w=700,ls=-.045,lh=.98,r=0,W=None,al='left',st=''):
    return f"<div class=t style=\"left:{x}px;top:{240+y}px;{'width:%dpx;'%W if W else ''}text-align:{al};font:{w} {sz}px/{lh} {f};letter-spacing:{ls}em;color:{c};white-space:nowrap;transform:rotate({r}deg);transform-origin:0 0;{st}\">{s.replace(chr(10),'<br>')}</div>"
def I(s,x,y,sz,c,**k):return T(s,x,y,sz,c,f='PFI',w=600,ls=k.pop('ls',-.03),**k)
def R(x,y,w,h,c,st=''):return f"<div style='position:absolute;left:{x}px;top:{240+y}px;width:{w}px;height:{h}px;background:{c};{st}'></div>"
def S(d,c,w=9,vb='0 -240 1080 1920',st=''):return f"<svg class=bg viewBox='{vb}' style='{st}'><path d='{d}' fill=none stroke='{c}' stroke-width={w} stroke-linecap=round stroke-linejoin=round /></svg>"
def bub(s,x,y,sz,bg,c,r=0,tail='l',st=''):
    t=f"<i style='position:absolute;bottom:-26px;{'left' if tail=='l' else 'right'}:46px;width:0;height:0;border-top:30px solid {bg};border-{'right' if tail=='l' else 'left'}:34px solid transparent'></i>" if tail else ''
    return f"<div style='position:absolute;left:{x}px;top:{240+y}px;transform:rotate({r}deg);background:{bg};border-radius:30px;padding:24px 36px;font:600 {sz}px/1.15 PO;letter-spacing:-.035em;color:{c};white-space:nowrap;box-shadow:12px 18px 30px #0003;{st}'>{s}{t}</div>"
X="<svg viewBox='0 0 60 60' style='width:1em;height:1em;vertical-align:-.14em;margin-left:.3em'><circle cx=30 cy=30 r=30 fill='{}'/><path d='{}' stroke='#fff' stroke-width=7 stroke-linecap=round stroke-linejoin=round fill=none /></svg>"
NO=X.format('#C2283E','M20 20L40 40M40 20L20 40');OK=X.format('#2C8A62','M17 31L27 41L44 21')
def add(bg, *l): P.append((bg, "".join(l)))
def _italic():
    o = ""; base = os.path.expanduser("~/.cache/grid-studio/fonts/playfair-display/")
    for sub, u in (("extra", "U+0259,U+018F"), ("latin-ext", "U+0100-0130,U+0132-02BA,U+1E00-1EFF"), ("latin", "U+0000-00FF,U+0131,U+2000-206F")):
        g = [x for x in glob.glob(base+"**/*", recursive=True) if x.endswith(f"-{sub}-600-italic.woff2")]
        if g: o += f"@font-face{{font-family:PFI;font-weight:600;src:url(data:font/woff2;base64,{base64.b64encode(open(g[0],'rb').read()).decode()});unicode-range:{u}}}"
    return o
GR = "<svg class=bg style='mix-blend-mode:multiply;opacity:.16'><filter id=gr><feTurbulence type=fractalNoise baseFrequency=.75 numOctaves=3 /><feColorMatrix type=saturate values=0 /></filter><rect width=1080 height=1920 filter='url(#gr)'/></svg>"
def render(out):
    os.makedirs(out, exist_ok=True); h = f"{out}/art.html"
    open(h, "w").write("<meta charset=utf-8><style>"+grid.CSS({"fonts": {}})+_italic()+"</style>"+"".join(f"<div class=post id=c{i:02d} style='background:{b}'>{x}{GR}</div>" for i, (b, x) in enumerate(P, 1)))
    subprocess.run(["node", G+"/shoot.js", h, out], check=True)
    A = [cv2.resize(cv2.imread(f"{out}/c{i:02d}.png")[240:1680], (720, 960), interpolation=cv2.INTER_AREA) for i in range(1, len(P)+1)]
    n = -(-len(A)//3); g = np.full((n*966-6, 2172, 3), 255, np.uint8)
    for i, a in enumerate(A): y, x = i//3*966, i % 3*726; g[y:y+960, x:x+720] = a
    cv2.imwrite(f"{out}/grid.jpg", g, [1, 93]); print(f"{len(P)} cover: {out}/grid.jpg")
