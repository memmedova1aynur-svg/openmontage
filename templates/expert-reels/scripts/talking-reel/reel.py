#!/usr/bin/env python3
"""Təsdiqlənmiş "dayə" reelinin prosesi, ümumi: reel.py <config.json> [prep|build|render|all]
config: {pid, mid, title, keep:[[a,b],...], text:[...], s?, face_rel?, rotate, adjust{}, card?}
 prep   — layihə (extract) + səs səviyyəsi (RMS) + üz mövqeyi
 build  — kartlar (fasilə ≥0.25 s → 0.12 s), choose, kadraj/rəng/altyazı
 render — render --no-preflight → verify → hazır fayl
"""
import json, os, re, subprocess, sys, difflib, wave
import numpy as np

REPO = os.environ.get("OPENMONTAGE_REPO", os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
DATA = os.path.expanduser("~/montaj-data")
ENV = dict(os.environ, MONTAJ_DATA_DIR=DATA, MONTAJ_OUT_DIR=f"{DATA}/out")
HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.environ.get("REEL_PLAN", f"{HERE}/plan.json")   # təsdiqlənmiş plan (musiqi, altyazı üslubu, düzəlişlər)
OUTDIR = os.environ.get("REEL_OUT", os.path.abspath("send_reels"))
SRC = os.environ.get("REEL_SRC_PROJECT", "aynur-hekimova")   # xam çəkilişlərin montaj layihəsi
MUSIC = os.environ.get("REEL_MUSIC", f"{DATA}/assets/music/mixkit-1167.mp3")
MIN_GAP, PAD = 0.25, 0.06
CAP_SIZE = 0.032
sys.path.insert(0, REPO)


def sh(args, timeout=3600):
    r = subprocess.run([sys.executable, "-m", "montaj.session"] + args, cwd=REPO, env=ENV, capture_output=True, text=True, timeout=timeout)
    return r.returncode, "\n".join(l for l in (r.stdout + r.stderr).splitlines() if not re.match(r"^(INFO|W0|I0|WARNING|E0)", l))


def load(cfgf):
    c = json.load(open(cfgf))
    c["_dir"] = os.path.dirname(os.path.abspath(cfgf))
    return c


def src_path(mid):
    return f"{DATA}/projects/{SRC}/media/originals/{mid}.mp4"


def prep(c):
    a0 = min(k[0] for k in c["keep"]) - 1.0
    b0 = max(k[1] for k in c["keep"]) + 1.0
    if not os.path.isdir(f"{DATA}/projects/{c['pid']}"):
        rc, o = sh(["extract", SRC, f"{c['mid']}:{max(0, a0):.2f}-{b0:.2f}", "--title", c["title"]])
        m = re.search(r"layihə: (\S+)", o)
        assert m, o
        if m.group(1) != c["pid"]:
            c["pid"] = m.group(1)
            cfg = {k: v for k, v in c.items() if not k.startswith("_")}
            json.dump(cfg, open(c["_cfg"], "w"), ensure_ascii=False, indent=1)
    # səs səviyyəsi
    wav = f"{c['_dir']}/seg.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{max(0, a0):.2f}", "-to", f"{b0:.2f}", "-i", src_path(c["mid"]),
                    "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    rms = np.sqrt(np.convolve(a ** 2, np.ones(400) / 400, "same")[::160] + 1e-12)
    db = 20 * np.log10(rms); t = np.arange(len(db)) * 0.01 + max(0, a0)
    np.save(f"{c['_dir']}/db.npy", np.vstack([t, db]))
    # üz mövqeyi hər blok üçün
    from pathlib import Path
    from montaj import reframe
    faces = []
    for a, b in c["keep"]:
        s = reframe.detect_faces(Path(src_path(c["mid"])), a, b, step=max(0.7, (b - a) / 10))
        fs = np.array([(f["x"] + f["w"] / 2, f["y"] + f["h"] / 2, f["w"]) for x in s for f in x["faces"][:1]])
        faces.append([float(np.median(fs[:, i])) for i in range(3)] if len(fs) else None)
    json.dump(faces, open(f"{c['_dir']}/faces.json", "w"))
    print("prep:", c["pid"], "üzlər:", faces)


def quiet_runs(c, thr=-24):
    t, db = np.load(f"{c['_dir']}/db.npy")
    ref = np.percentile(db, 90); q = db < ref + thr
    runs, st = [], None
    for i, v in enumerate(q):
        if v and st is None: st = i
        if not v and st is not None:
            if (i - st) * 0.01 >= MIN_GAP: runs.append((float(t[st]), float(t[i])))
            st = None
    return runs, (t, db, ref)


def snap_edges(c, runs, lv):
    """Blok başlanğıcı/sonu: səs səviyyəsi yüksəkdirsə ən yaxın sükuta çək (söz kəsilməsin)."""
    t, db, ref = lv
    def level(x):
        i = np.searchsorted(t, x); return db[max(0, i - 3):i + 4].max() - ref
    out = []
    for a, b in c["keep"]:
        if level(a) > -22:
            prev = [r for r in runs if r[1] <= a + 0.05]
            if prev and a - prev[-1][1] < 0.6: a = prev[-1][1] - PAD
        if level(b) > -22:
            nxt = [r for r in runs if r[0] >= b - 0.05]
            if nxt and nxt[0][0] - b < 0.6: b = nxt[0][0] + PAD
        # yaxında sükut yoxdursa: ±0.15 s daxilində ən sakit nöqtə (sözlər arası)
        def quietest(x):
            i0, i1 = np.searchsorted(t, x - 0.15), np.searchsorted(t, x + 0.15)
            return float(t[i0 + int(np.argmin(db[i0:i1]))]) if i1 > i0 else x
        if level(a) > -22: a = quietest(a)
        if level(b) > -22: b = quietest(b)
        out.append((round(a, 2), round(b, 2)))
    return out


def build(c):
    global MIN_GAP, PAD
    if c.get("dynamic"):  # dinamik montaj: qısa fasilələr, nəfəs və söz arası tərəddüdlər də kəsilir
        MIN_GAP, PAD = 0.18, 0.05
    runs, lv = quiet_runs(c, -20 if c.get("dynamic") else -24)
    keep = snap_edges(c, runs, lv)
    pieces, blk_of = [], []
    # əlavə kəsim mənbələri: dəqiq söz vaxtları (söz arası nəfəs/fasilə ≥0.22 s) və əl ilə verilən kəsimlər (tərəddüd)
    gaps = []
    if c.get("w2"):
        w2 = json.load(open(os.path.join(c["_dir"], c["w2"])))
        gaps = [(x["e"], y["s"]) for x, y in zip(w2, w2[1:]) if y["s"] - x["e"] >= (0.15 if c.get("dynamic") else 0.22)]
    extra = [tuple(x) for x in c.get("extra_cuts", [])]
    MIN_PIECE = c.get("min_piece", 0.5 if c.get("dynamic") else 0.7)
    for bi, (a, b) in enumerate(keep):
        tt, dbb, rf = lv
        def loud(x0, x1):  # kəsilən aralığın içində danışıq səsi varmı (nəfəs/sükut deyilsə kəsmə)
            i0, i1 = np.searchsorted(tt, x0), np.searchsorted(tt, x1)
            return i1 <= i0 or dbb[i0:i1].max() - rf > -14
        cand = [(q0 + PAD, q1 - PAD) for q0, q1 in runs if a < q0 and q1 < b]
        cand += [(g0 + PAD, g1 - PAD) for g0, g1 in gaps if a < g0 and g1 < b and not loud(g0 + PAD - 0.02, g1 - PAD + 0.02)]
        if c.get("dynamic"):  # söz arası səsli, amma heç bir sözə aid olmayan hissə ("ə", "a", "o" tərəddüdü) — kəsilir
            cand += [(g0 + 0.04, g1 - 0.04) for g0, g1 in gaps if a < g0 and g1 < b and g1 - g0 >= 0.25 and loud(g0 + 0.04, g1 - 0.04)]
        cand += [(x0, x1) for x0, x1 in extra if a < x0 and x1 < b]
        if c.get("w2"):  # kəsim heç vaxt sözün içinə düşməsin: söz aralığına girən kəsimi sözün kənarına çək
            fixed = []
            def edge_quiet(x0, x1):
                i0, i1 = np.searchsorted(tt, x0), np.searchsorted(tt, x1)
                return i1 > i0 and dbb[i0:i1].max() - rf < -20
            for c0, c1 in cand:
                if edge_quiet(c0 - 0.03, c0 + 0.02) and edge_quiet(c1 - 0.02, c1 + 0.03):  # hər iki kənar sakitdir — söz kəsilmir
                    fixed.append((c0, c1)); continue
                for x in w2:
                    if x["s"] < c0 < x["e"]: c0 = x["e"] + 0.03
                    if x["s"] - 0.06 < c1 < x["e"]: c1 = x["s"] - 0.06
                    if c0 <= x["s"] and x["e"] <= c1: c0 = c1  # bütöv sözü udursa — kəsmə
                if c1 - c0 >= 0.08: fixed.append((c0, c1))
            cand = fixed
        cand.sort(); merged = []
        for c0, c1 in cand:
            if merged and c0 <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], c1))
            else: merged.append((c0, c1))
        # son qoruma: kəsimin hər iki kənarı həqiqi sakit nöqtədə olmalıdır (söz sonu/başı kəsilməsin)
        def lvl_at(x):
            i = np.searchsorted(tt, x); return dbb[max(0, i - 2):i + 3].max() - rf
        safe = []
        for c0, c1 in merged:
            if (c0, c1) in extra: safe.append((c0, c1)); continue
            x0 = c0
            while x0 < c1 and lvl_at(x0) > -20 and x0 - c0 < 0.25: x0 += 0.01
            x1 = c1
            while x1 > x0 and lvl_at(x1) > -20 and c1 - x1 < 0.25: x1 -= 0.01
            if lvl_at(x0) <= -20 and lvl_at(x1) <= -20 and x1 - x0 >= 0.08: safe.append((round(x0, 2), round(x1, 2)))
        merged = safe
        cur = a
        for c0, c1 in merged:
            if c0 - cur < MIN_PIECE or b - c1 < MIN_PIECE:  # çox qısa parça qalmasın (kəsim sıçrayışlı görünməsin)
                continue
            pieces.append((cur, c0)); blk_of.append(bi); cur = c1
        pieces.append((cur, b)); blk_of.append(bi)
    fix = c.get("edge_fix", [])  # əl ilə yoxlanmış kənar düzəlişləri: [köhnə, yeni]
    def fx(v):
        return next((n for o, n in fix if abs(o - round(v, 2)) <= 0.02), v)
    pieces = [(fx(x), fx(y)) for x, y in pieces]
    keepi = [(round(x, 2), round(y, 2), bi) for (x, y), bi in zip(pieces, blk_of) if y - x > 0.2]
    if c.get("pieces"):  # təsdiqlənmiş kəsimlər olduğu kimi saxlanılır: [a, b, blok]
        keepi = [(float(x[0]), float(x[1]), int(x[2])) for x in c["pieces"]]
    words = json.load(open(f"{DATA}/projects/{SRC}/analysis/{c['mid']}.json"))["words"]
    f = f"{DATA}/projects/{c['pid']}/storyboard_draft.json"
    d = json.load(open(f)); tpl = dict(d["cards"][0])
    d["cards"] = [{**tpl, "id": f"c{i + 1}", "srcIn": a, "srcOut": b, "include": True,
                   "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in words if a - 0.05 <= w["s"] < b - 0.05], "text": ""}
                  for i, (a, b, _) in enumerate(keepi)]
    json.dump(d, open(f, "w"), ensure_ascii=False)
    plan = json.load(open(PLAN)); plan["title"] = c["title"]
    for mu in plan.get("music", []): mu["file"] = os.path.expanduser(mu["file"].replace("${MUSIC}", MUSIC))
    plan["captions"] = {"enabled": True, "style": {**plan["captions"]["style"], "size": CAP_SIZE}}
    pf = f"{c['_dir']}/plan.json"; json.dump(plan, open(pf, "w"), ensure_ascii=False, indent=1)
    rc, o = sh(["choose", c["pid"], pf]); assert rc == 0, o
    post(c, keep, keepi, words)


def post(c, keep, keepi, words):
    pf = f"{DATA}/projects/{c['pid']}/montaj.json"; m = json.load(open(pf))
    faces = json.load(open(f"{c['_dir']}/faces.json"))
    fr = c.get("face_rel", [0.5, 0.42])
    vids = sorted([x for x in m["clips"] if x["track"] == "v1"], key=lambda x: x.get("order", 0))
    assert len(vids) == len(keepi), (len(vids), len(keepi))
    fw = np.median([f[2] for f in faces if f]) if any(faces) else 0.3
    s_win = c.get("s") or float(min(0.9, max(0.55, fw / 0.40)))
    for v, (a, b, bi) in zip(vids, keepi):
        fx, fy, _ = faces[bi] or (0.5, 0.5, 0.3)
        cx = min(max(fx + s_win * (0.5 - fr[0]), s_win / 2), 1 - s_win / 2)
        cy = min(max(fy + s_win * (0.5 - fr[1]), s_win / 2), 1 - s_win / 2)
        if c.get("frame_mode") == "seat":  # oturduğu yerə qədər, tam ortada: rotate-zoom nəzərə alınır, cx = üz ilə kadr ortasının ortası
            import math as _m
            rr = _m.radians(abs(float(c.get("rotate", 0)))); zz = _m.cos(rr) + (16 / 9) * _m.sin(rr)
            fxz, fyz = 0.5 + (fx - 0.5) * zz, 0.5 + (fy - 0.5) * zz
            cx = min(max((fxz + 0.5) / 2 + float(c.get("cx_shift", 0.035)), s_win / 2), 1 - s_win / 2)
            cy = min(max(fyz + s_win * (0.5 - float(c.get("face_y", 0.36))), s_win / 2), 1 - s_win / 2)
        if c.get("bottom_from_face") is not None:  # aşağı kənar üzdən sabit məsafədə (qolların altı) — ayaqlar görünməsin
            cy = min(max(fy + float(c["bottom_from_face"]) - s_win / 2, s_win / 2), 1 - s_win / 2)
        v["frame"] = {"aspect": "source", "baseW": 1, "baseH": 1, "warnings": [], "autoFix": True, "mode": "manual",
                      "s": round(s_win, 4), "rotate": c.get("rotate", 0), "keys": [{"t": v["srcIn"], "cx": round(cx, 4), "cy": round(cy, 4)}]}
        v["adjust"] = dict(c.get("adjust") or {"sharpen": 0.14})
        v["adjust"]["mirror"] = c.get("mirror", True)  # Aynur Həkimova: çəkiliş güzgü effekti ilə — həmişə üfüqi çevrilir
    if c.get("fixed_frame", True):  # tək kamera: bütün hissələrə eyni kadr — kəsimlərdə kadr atılmır
        mcx = float(np.median([v["frame"]["keys"][0]["cx"] for v in vids])); mcy = float(np.median([v["frame"]["keys"][0]["cy"] for v in vids]))
        for v in vids:
            v["frame"]["keys"][0].update(cx=round(mcx, 4), cy=round(mcy, 4))
    # zaman xətti
    spans, t = [], 0.0
    for v in vids:
        spans.append((v["srcIn"], v["srcOut"], t)); t += v["srcOut"] - v["srcIn"]
    total = t

    def to_tl(s):
        for a, b, t0 in spans:
            if a - 1e-3 <= s <= b + 1e-3: return t0 + (s - a)
        nxt = [(a, t0) for a, b, t0 in spans if a > s]
        return min(nxt)[1] if nxt else total

    nz = lambda x: re.sub(r"[^\wəğıöüşç]", "", x.lower())
    timed = []
    for (a, b), text in zip(keep, c["text"]):
        toks = text.split()
        src = [x for x in words if a - 0.6 <= x["s"] < b - 0.05 and x["e"] > a]
        sm = difflib.SequenceMatcher(None, [nz(x) for x in toks], [nz(x["w"]) for x in src], autojunk=False)
        times = [None] * len(toks)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                x = src[blk.b + k]; times[blk.a + k] = (max(x["s"], a), min(x["e"], b))
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "replace" and j2 > j1:
                s0, e0 = max(src[j1]["s"], a), min(src[j2 - 1]["e"], b)
                for k in range(i2 - i1): times[i1 + k] = (s0 + (e0 - s0) * k / (i2 - i1), s0 + (e0 - s0) * (k + 1) / (i2 - i1))
        for i in range(len(toks)):
            if times[i] is None:
                prv = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), a)
                nxt = next((times[j][0] for j in range(i + 1, len(toks)) if times[j]), b)
                times[i] = (prv, max(prv, nxt))
        timed += [(tok, to_tl(s), to_tl(e)) for tok, (s, e) in zip(toks, times)]
    blocks, cur = [], []
    maxc = c.get("cap_chars", 20)
    for w in timed:
        if cur and len(" ".join(x[0] for x in cur + [w])) > maxc:  # sətir ekrandan çıxmasın
            blocks.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.,?!:]$", w[0]) or len(cur) >= 3 or len(" ".join(x[0] for x in cur)) >= maxc:
            blocks.append(cur); cur = []
    if cur: blocks.append(cur)
    style = next(({k: x[k] for k in ("position", "font", "weight", "color", "bg") if k in x} for x in m["clips"] if x["track"] == "c1"), {})
    m["clips"] = [x for x in m["clips"] if x["track"] != "c1"]
    for i, bl in enumerate(blocks):
        st = bl[0][1]
        if c.get("cap_hold"):  # kart heç vaxt yox olmur: yazı növbəti blok başlayana qədər qalır, ilk blok 0-dan, son blok sona qədər
            if i == 0: st = 0.0
            en = blocks[i + 1][0][1] if i + 1 < len(blocks) else total
        else:
            en = blocks[i + 1][0][1] if i + 1 < len(blocks) and blocks[i + 1][0][1] - bl[-1][2] < 0.6 else bl[-1][2] + 0.25
        st = min(st, total - 0.4)
        dur = max(0.4, min(en, total) - st)
        m["clips"].append({"id": f"sub_r_{i:03d}", "track": "c1", "srcIn": 0, "srcOut": round(dur, 3), "start": round(st, 3),
                           "text": " ".join(x[0] for x in bl), **style, "size": c.get("cap_size", CAP_SIZE), "origin": "auto", "autoSub": True, "manual": True,
                           **({"pad": c["cap_pad"]} if c.get("cap_pad") else {}), **({"x": 0.5, "y": c["cap_y"]} if c.get("cap_y") else {}), **({"card": c["cap_card"]} if c.get("cap_card") else {}), **({"bg": c["cap_bg"]} if c.get("cap_bg") else {})})
    if c.get("cap_band"):  # şüşə zolaq: kart yox, ağ yazı zolağın ortasında, kölgəsiz
        m["band"] = c["cap_band"]
        yc = (1 + float(c["cap_band"].get("top", 0.85))) / 2
        for x in m["clips"]:
            if x["track"] == "c1":
                x.pop("card", None); x.update(bg="none", color="#FFFFFF", x=0.5, y=round(yc, 4), position="custom")
    else:
        m.pop("band", None)
    cs = c.get("cap_style")
    if cs:  # sadə ağ altyazı, hər videoda kiçik fərq (base) + istəyə görə hook / etiket / çərçivə
        SAGE = "#DDE5D7"
        BASES = {
            "outline": {"plain": True, "size": 0.036, "y": 0.85},
            "soft": {"plain": True, "size": 0.034, "weight": 700, "stroke": "rgba(0,0,0,0.28)", "y": 0.80},
            "box": {"plain": True, "size": 0.033, "bg": "#000000@0.36", "radius": 0.28, "y": 0.85},
            "active": {"size": 0.036, "activeColor": SAGE, "y": 0.85},
            "left": {"plain": True, "size": 0.035, "align": "left", "underline": True, "activeColor": SAGE, "x": 0.08, "y": 0.83},
        }
        P = dict(BASES[cs.get("base", "outline")])
        if c.get("cap_band"):
            P["y"] = round((1 + float(c["cap_band"].get("top", 0.85))) / 2, 4)
            P.pop("bg", None)
            if cs.get("ink"):
                P.update(color=cs["ink"], stroke="transparent", activeColor=cs["ink"])
        caps = [x for x in m["clips"] if x["track"] == "c1"]
        for x, bl in zip(caps, blocks):
            st = x["start"]
            x.update({"type": "caption", "x": 0.5, **P},
                     words=[{"w": w, "s": round(max(0.0, s - st), 3), "e": round(max(0.0, e - st), 3)} for w, s, e in bl])
        if cs.get("hook"):
            hook = {"id": "hook", "track": "c1", "type": "type", "start": 0, "srcIn": 0, "srcOut": float(cs.get("hook_s", 3)),
                    "text": cs["hook"], "x": 0.5, "y": 0.14, "size": 0.042, "weight": 800, "color": "#FFFFFF",
                    "anim": {"in": "fade", "out": "fade"}}
            if cs.get("serif"):
                hook.update(font="serif", italic=True, size=0.046, weight=600)
            m["clips"].append(hook)
        if cs.get("label"):
            m["clips"].append({"id": "label", "track": "c1", "type": "section", "start": 0, "srcIn": 0, "srcOut": round(total, 3),
                               "text": cs["label"], "x": 0.5, "y": 0.065, "bg": "#FFFFFF", "color": "#103C32"})
        if cs.get("frame"):
            m["clips"].append({"id": "frame", "track": "c1", "type": "frame", "start": 0, "srcIn": 0, "srcOut": round(total, 3), "bleed": True})
    m["background"] = {}
    json.dump(m, open(pf, "w"), ensure_ascii=False, indent=1)
    print(f"build: {len(vids)} hissə, {total:.1f} s, pəncərə {s_win:.2f}, {len(blocks)} altyazı")


def render(c):
    rc, o = sh(["render", "--no-preflight", c["pid"]]); assert rc == 0, o[-800:]
    mp4 = re.findall(r"(/\S+_r\d+\.mp4)$", o, re.M)[-1]
    rc, v = sh(["verify", c["pid"]])
    os.makedirs(OUTDIR, exist_ok=True)
    out = f"{OUTDIR}/{c['out']}.mp4"
    card = c.get("card")
    if card:
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", mp4, "-loop", "1", "-t", str(card["end"] + 1), "-i", card["png"],
                        "-filter_complex", f"[1:v]format=rgba,fade=in:st=0.05:d=0.3:alpha=1,fade=out:st={card['end'] - 0.45}:d=0.4:alpha=1[c];"
                        f"[0:v][c]overlay=(W-w)/2:140:enable='between(t,0,{card['end']})':format=auto,format=yuv420p[v]",
                        "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                        "-c:a", "copy", "-movflags", "+faststart", out], check=True)
    else:
        subprocess.run(["cp", mp4, out], check=True)
    keep = [l for l in v.splitlines() if re.search(r"səs davam|klik|qara kadr|donmuş|sıçrayış|LUFS|kəsim .*içinə", l)]
    print("render:", out); print("\n".join(keep[:12]))


if __name__ == "__main__":
    cfgf = sys.argv[1]; step = sys.argv[2] if len(sys.argv) > 2 else "all"
    c = load(cfgf); c["_cfg"] = cfgf
    if step in ("prep", "all"): prep(c)
    if step in ("build", "all"): build(c)
    if step in ("render", "all"): render(c)
