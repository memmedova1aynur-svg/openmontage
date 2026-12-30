#!/usr/bin/env python3
"""Grid Studio dizayneri: hər post üçün çoxlu kompozisiya qurur, ölçür, ən güclü səhifəni seçir.
  python3 designer.py brief.json --out DIR [--iters 60000] [--fixed-order]   → DIR/final.json, top1..3.jpg, hesabat.json
  python3 designer.py measure grid.jpg [--reference ref.png]                 → hazır gridin ölçüləri
Seçilmiş final.json tam keyfiyyətlə: python3 grid.py DIR/final.json --out DIR/son --final
Ölçülər qüsuru və monotonluğu tutur; son sözü baxan göz deyir (SKILL.md, «Art direktor baxışı»).
"""
import argparse, itertools, json, math, os, random, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
import grid as G
Y0, H = G.Y0, G.H
FAM = ("navy", "wine", "light", "other")

# ---------- ölçülər ----------
def families(im):
    """Piksellərin rəng ailələri: göy / şərab / açıq / digər (paylar)."""
    a = cv2.cvtColor(cv2.resize(im, (90, 120), interpolation=cv2.INTER_AREA).astype(np.float32)/255, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    L, A, B = a.T; light = (L > 66) & (np.hypot(A, B) < 26); wine = ~light & (A > 9) & (L < 52) & (B < A*1.1); navy = ~light & ~wine & (L < 48) & (B < 4)
    return np.array([navy.mean(), wine.mean(), light.mean(), (~light & ~wine & ~navy).mean()])
def lab(im): return cv2.cvtColor(cv2.resize(im, (3, 4), interpolation=cv2.INTER_AREA).astype(np.float32)/255, cv2.COLOR_BGR2LAB)
def tone(f): return int(np.argmax([f[0], f[1], f[2]+f[3]]))
def cells(path):
    im = cv2.imread(path); h, w = im.shape[:2]; r = max(1, round(h/(w/3*4/3))) if h/w > 1.2 else round(h/(w/3*1.1)); 
    return [im[int(h*i/r)+4:int(h*(i+1)/r)-4, int(w*j/3)+4:int(w*(j+1)/3)-4] for i in range(r) for j in range(3)]
def neigh(n):
    return [(i, j) for i in range(n) for j in ((i+1) if i % 3 < 2 else -1, i+3) if 0 <= j < n]
def ramp(x, a, b): return float(np.clip((x-a)/(b-a), 0, 1))

def color_scores(F, LB, target):
    n = len(F); share = np.mean(F, 0); T = [tone(f) for f in F]; N = neigh(n)
    d = np.mean([np.abs(LB[i].mean((0, 1))-LB[j].mean((0, 1))).sum() for i, j in N])
    runs = np.mean([T[i] == T[j] and T[i] != 2 for i, j in N])
    dark = np.array([t != 2 for t in T]+[0]*(-n % 3)).reshape(-1, 3); k = dark.sum()
    spread = 1-min(1, (dark.sum(1).std()+dark.sum(0).std()/max(1, len(dark)/3))/1.4) if k else 0
    return dict(rəng_payı=1-min(1, np.abs(share-target).sum()/.7), ritm=ramp(d, 8, 38)*(1-min(1, runs*3)), tünd_balansı=float(spread)), share

def cover_scores(q, bg, sc):
    """Bir coverin öz ölçüləri: oxunaqlıq, sakit fon, telefon ölçüsü, boşluq, tarazlıq."""
    g = cv2.cvtColor(bg, cv2.COLOR_BGR2GRAY).astype(np.float32); e = np.hypot(cv2.Sobel(g, 5, 1, 0), cv2.Sobel(g, 5, 0, 1)); w = e[int(Y0*sc):int((Y0+H)*sc)]
    C, E, ink = [], [], np.zeros_like(w); size = max(t["size"] for t in q["texts"])
    for t in q["texts"]:
        c = np.array([float(v) for v in G.re.findall(r"[\d.]+", t["color"])][:3])
        for x0, y0, x1, y1 in t["lines"]:
            s = slice(max(0, int(y0*sc)), int(y1*sc)), slice(max(0, int(x0*sc)), int(x1*sc)); a = bg[s][:, :, ::-1].reshape(-1, 3)
            if not len(a): continue
            L = G.lum(a); T = float(G.lum(c)); p = np.percentile(L, 95 if T > .4 else 5); C.append((max(T, p)+.05)/(min(T, p)+.05)); E.append((e[s] > 45).mean())
            ink[max(0, int((y0-Y0)*sc)):int((y1-Y0)*sc), s[1]] = 60
    m = np.minimum(w, 90)*(w > 25)+ink; yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]; M = m.sum()+1
    cx, cy = (m*xx).sum()/M/m.shape[1], (m*yy).sum()/M/m.shape[0]; b = cv2.blur((m > 0).astype(np.float32), (25, 25)); empty = (b < .04).mean()
    return dict(oxunaqlıq=ramp(min(C), 2.6, 7), sakit_fon=1-ramp(max(E), .02, .25), telefon=ramp(size, 85, 150), boşluq=1-min(1, abs(empty-.42)/.42), tarazlıq=1-ramp(math.hypot((cx-.5)*.8, cy-.5), .05, .25))
CW = dict(oxunaqlıq=.28, sakit_fon=.24, telefon=.22, boşluq=.12, tarazlıq=.14)
GW = dict(cover=.26, rəng_payı=.18, ritm=.15, tünd_balansı=.08, kompozisiya=.17, üzlər=.09, müxtəliflik=.07)

# ---------- variantların qurulması ----------
def breaks(b, title, wide, top, nmax=4):
    """Başlığın ən yaxşı sətir bölgüləri: iri yazı + bərabər sətirlər."""
    if "\n" in title: return [(title, b.fit(title, top, wide))]
    w = title.split(); out = []
    for n in range(1, min(nmax, len(w))+1):
        best = None
        for cut in itertools.combinations(range(1, len(w)), n-1):
            ls = [" ".join(w[i:j]) for i, j in zip((0,)+cut, cut+(len(w),))]; t = "\n".join(ls); fs = b.fit(t, top, wide); ln = [len(x) for x in ls]
            v = fs*(1-.25*(max(ln)-min(ln))/max(ln))-(12 if len(ls[-1]) < 4 else 0)
            if not best or v > best[0]: best = (v, t, fs)
        out.append(best)
    out = [(t, fs) for v, t, fs in sorted(out, reverse=True) if fs >= 92]; return out[:3] or [(best[1], best[2])]
def key(sc, tn, view): return f"{sc}@{tn}@{view}"
def candidates(b, p):
    if p.get("type") == "collage":
        ws = p.get("worlds", [p.get("world", "wine")]); base = {k: v for k, v in p.items() if k not in ("worlds", "options")}
        return [{**base, **o, "world": w} for w in ws for o in p.get("options", [{}])]
    if p.get("options"): return [{**{k: v for k, v in p.items() if k != "options"}, **o} for o in p["options"]]
    base = {k: p[k] for k in ("sub", "note", "hl") if k in p}; base["type"] = "poster"; out = []
    for tn in p.get("tones", ["light", "navy", "wine"]):
        col = "cream" if tn == "light" else tn
        for t, fs in breaks(b, p["title"], 900, 172):
            lay = {"title": t, "fs": fs, "base": col, **base}; n = t.count("\n")+1; hgt = n*fs*1.06+(100 if p.get("sub") else 0)
            if p.get("scene"):
                for view, L, mx in (("wide", "top", 560), ("close", "top", 430), ("up", "bottom", 520)):
                    if hgt <= mx: out.append({**lay, "layout": L, "view": view, "scene": key(p["scene"], tn, view), "note_x": p.get("note_x", 100)})
            for ph in p.get("photos", []):
                if hgt <= 640: out.append({**lay, "layout": "photo", "photo": ph["photo"], "place": ph["place"]})
        if p.get("card", True):
            for t, fs in breaks(b, p["title"], 900, 235)[:1]:
                for sh in ("curve", "low"): out.append({**base, "title": t, "fs": fs, "base": col, "layout": "card", "shape": sh})
    return out
def kind(c):
    if c["type"] == "collage": return "k-əşya" if not c.get("photo") else "k-alt" if c.get("front") else "k-sağ" if c["place"][0] > 640 else "k-sol" if c["place"][0] < 440 else "k-orta"
    return c["layout"] if c["type"] == "poster" else c["type"]

def render(b, cands, out, scale=.3):
    body, meta = "", []
    for i, c in enumerate(cands):
        h, _, face = b.post(c); body += f"<div class=post id=v{i:03d} {'data-face='+json.dumps(face, separators=(',', ':')) if face else ''}>{h}</div>"
    css = G.CSS(b.cfg); os.makedirs(out, exist_ok=True)
    def part(k):
        d = f"{out}/{k}"; os.makedirs(d, exist_ok=True); ids = body.split("<div class=post id=")[1:]; h = "".join("<div class=post id="+x for x in ids[k::3])
        if not h: return []
        open(f"{d}/p.html", "w").write(f"<meta charset=utf8><style>{css}</style>{h}"); subprocess.run(["node", f"{G.HERE}/shoot.js", f"{d}/p.html", d], check=True, env={**os.environ, "SCALE": str(scale)})
        return [(q, cv2.imread(f"{d}/{q['id']}.png"), cv2.imread(f"{d}/.{q['id']}_bg.png")) for q in json.load(open(f"{d}/.info.json"))]
    with ThreadPoolExecutor(3) as e: R = [x for r in e.map(part, range(3)) for x in r]
    return sorted(R, key=lambda x: x[0]["id"])

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "measure":
        ap = argparse.ArgumentParser(); ap.add_argument("_"); ap.add_argument("grids", nargs="+"); ap.add_argument("--reference"); a = ap.parse_args()
        tg = np.mean([families(c) for c in cells(a.reference)], 0) if a.reference else np.array([.22, .18, .52, .08])
        for g in a.grids:
            F = [families(c) for c in cells(g)]; s, sh = color_scores(F, [lab(c) for c in cells(g)], tg)
            print(f"{os.path.basename(g):28}", {k: round(v, 2) for k, v in s.items()}, "paylar", dict(zip(FAM, sh.round(2))))
        return
    ap = argparse.ArgumentParser(); ap.add_argument("brief"); ap.add_argument("--out", required=True); ap.add_argument("--iters", type=int, default=60000); ap.add_argument("--fixed-order", action="store_true"); a = ap.parse_args()
    cfg = json.load(open(a.brief)); root = os.path.dirname(os.path.abspath(a.brief)); out = os.path.abspath(a.out); sc = f"{out}/scenes_quick"; os.makedirs(sc, exist_ok=True)
    b = G.B(cfg, root, sc); P = cfg["posts"]; cands = [dict(c, post=i) for i, p in enumerate(P) for c in candidates(b, p)]
    G.render_scenes(G.needs(cands), sc, "quick", cfg)
    target = np.mean([families(c) for c in cells(b.path(cfg["reference"]))], 0) if cfg.get("reference") else np.array(cfg.get("target", [.22, .18, .52, .08]))
    scale = .3; R = render(b, cands, f"{out}/variant", scale); V = [[] for _ in P]
    for c, (q, im, bg) in zip(cands, R):
        bad = G.check([q], None, bg, scale); s = cover_scores(q, bg, scale); bad += ["yazı əşyanın üstünə düşür"] if s["sakit_fon"] < .45 else []; tile = im[int(Y0*scale):int((Y0+H)*scale)]; f = families(tile)
        V[c["post"]].append(dict(c=c, im=tile, F=f, L=lab(tile), T=tone(f), s=s, v=sum(CW[k]*x for k, x in s.items())-(.5 if bad else 0), k=kind(c), face=bool(q["face"]), bad=bad))
    for i, v in enumerate(V):
        ok = [x for x in v if not x["bad"]]; print(f"{P[i].get("title", P[i].get("name", "?"))!r}: {len(v)} variant, {len(ok)} təmiz" + ("" if ok else "  ← " + "; ".join(v[0]["bad"]))); V[i] = sorted(ok or v, key=lambda x: -x["v"])
    n = len(P); N = neigh(n)
    def total(order, pick):
        X = [V[i][pick[i]] for i in order]; s, sh = color_scores([x["F"] for x in X], [x["L"] for x in X], target)
        s["cover"] = float(np.mean([x["v"] for x in X])); same = np.mean([X[i]["k"] == X[j]["k"] and X[i]["c"].get("view") == X[j]["c"].get("view") for i, j in N])
        ks = [(x["k"], x["c"].get("view")) for x in X]; p = np.array([ks.count(k) for k in set(ks)])/n; ent = -(p*np.log(p)).sum()/math.log(6)
        s["kompozisiya"] = max(0, min(1, ent)-1.5*same)
        fc = [x["face"] for x in X]; rows = [sum(fc[i:i+3]) for i in range(0, n, 3)]; adj = np.mean([fc[i] and fc[j] for i, j in N]); s["üzlər"] = max(0, 1-4*adj-.5*np.mean([r == 0 for r in rows])-.5*np.mean([r > 1 for r in rows]))
        if cfg.get("style") == "people": s["üzlər"] = 1-min(1, abs(np.mean(fc)-.7)/.5)-.5*max(0, sum(r == 0 for r in rows))/len(rows)
        cards = sum(k[0] in ("card", "number", "k-əşya") for k in ks)/n; s["müxtəliflik"] = 1-min(1, abs(cards-.25)/.25)
        if P[order[0]].get("first") is None and any(p.get("first") for p in P): return -1, s, sh
        return sum(GW[k]*v for k, v in s.items()), s, sh
    rnd = random.Random(5); best = {}
    for start in range(6):
        order = list(range(n)); 
        if not a.fixed_order: rnd.shuffle(order); f = [i for i, p in enumerate(P) if p.get("first")]; [(order.remove(i), order.insert(0, i)) for i in f]
        pick = [rnd.randrange(min(4, len(v))) for v in V]; cur = total(order, pick)[0]; it = a.iters//6
        for k in range(it):
            o, q = order[:], pick[:]
            if not a.fixed_order and rnd.random() < .5: i, j = rnd.sample(range(n), 2); o[i], o[j] = o[j], o[i]
            else: i = rnd.randrange(n); q[i] = rnd.randrange(len(V[i]))
            x = total(o, q)[0]
            if x > cur or rnd.random() < math.exp((x-cur)/(.03*(1-k/it)+1e-4)): order, pick, cur = o, q, x
        best[(tuple(order), tuple(pick))] = cur
    top = sorted(best.items(), key=lambda x: -x[1])[:3]; rep = []
    for r, ((order, pick), v) in enumerate(top, 1):
        X = [V[i][pick[i]] for i in order]; _, s, sh = total(order, pick); g = 4; h, w = X[0]["im"].shape[:2]; I = np.full((math.ceil(n/3)*(h+g)-g, 3*w+2*g, 3), 255, np.uint8)
        for i, x in enumerate(X): I[i//3*(h+g):i//3*(h+g)+h, i % 3*(w+g):i % 3*(w+g)+w] = x["im"]
        cv2.imwrite(f"{out}/top{r}.jpg", I, [1, 92]); rep.append(dict(bal=round(v*100, 1), ölçülər={k: round(x, 2) for k, x in s.items()}, paylar=dict(zip(FAM, map(float, sh.round(2))))))
        print(f"top{r}: {v*100:.1f}", rep[-1]["ölçülər"], rep[-1]["paylar"])
        ph = {k: {**x, **{q: b.path(x[q]) for q in ("cut", "image") if q in x}} for k, x in cfg.get("photos", {}).items()}
        json.dump({**cfg, "photos": ph, "posts": [{k: y for k, y in x["c"].items() if k != "post"} for x in X]}, open(f"{out}/{'final' if r == 1 else f'top{r}'}.json", "w"), ensure_ascii=False, indent=1)
    json.dump(dict(hədəf=dict(zip(FAM, map(float, target.round(3)))), variant=len(cands), yoxlanan_səhifə=a.iters, top=rep), open(f"{out}/hesabat.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(cands)} cover variantı, ~{a.iters} səhifə düzülüşü yoxlandı")
if __name__ == "__main__": main()
