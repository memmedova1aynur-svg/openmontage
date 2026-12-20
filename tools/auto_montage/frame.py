"""Avtomatik kadraj, əyilmə, kart və alt yazı ölçüsü.
Sabitlər müştərinin təsdiqlənmiş videosundan ölçülüb (gözlər kadrın 38%-ində, belə qədər plan)."""
import numpy as np, cv2
import pose as P
EYE_Y = 0.38          # gözlər çıxış kadrının hündürlüyünün 38%-ində
H_PER_SW = 3.95       # kəsim hündürlüyü = çiyin eni x 3.95 (belə qədər)
CARD_DY = 0.65        # kart mərkəzi: çiyin xəttindən 0.62 çiyin eni aşağı (dekolte)
CARD_W = 0.90         # kart eni = çiyin eni x 0.90
CARD_HW = 0.455       # kart hündürlüyü / eni
V_MARGIN = 0.10      # kart dekoltenin alt hissəsini 0.10 çiyin eni qədər örtür
MOUTH_GAP = 0.45     # kartın üst kənarı ağızdan ən azı 0.45 çiyin eni aşağı
CAP_FS_CARD = 0.10    # kartlı: şrift = kart eni x 0.10 (440 -> 44)
CAP_FS = 58           # kartsız: sabit şrift ölçüsü
CAP_DY = 0.78         # kartsız: alt yazı mərkəzi çiyin xəttindən 0.78 çiyin eni aşağı (sinə)
F_PX = 1450.0   # telefon kamerasının təxmini fokusu (px)
def persp(deg):
    """virtual kamera aşağı enir: yuxarıdan çəkilmiş görüntünü düzəldir (aşağı hissə böyüyür)"""
    if not deg: return np.eye(3)
    K = np.array([[F_PX, 0, 540], [0, F_PX, 960], [0, 0, 1.]]); t = np.radians(deg)
    Rx = np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]])
    Hm = K @ Rx @ np.linalg.inv(K); c = Hm @ [540, 960, 1]; c = c[:2] / c[2]
    return np.array([[1, 0, 540 - c[0]], [0, 1, 960 - c[1]], [0, 0, 1]]) @ Hm
def post_x(fr):
    """kadrın sağındakı ağ rəf dirəyinin x-i (yoxdursa 1080): uzun, şaquli, eyni x-də davam edən parlaq xətt"""
    G = fr.astype(float).mean(2); hits = {}
    for y0 in range(700, 1700, 50):
        g = G[y0:y0 + 50].mean(0)
        for x in range(620, 1000):
            if g[x] - (g[x - 10] + g[x + 10]) / 2 > 12: hits.setdefault(x // 6, set()).add(y0)
    good = [(len(v), k) for k, v in hits.items() if len(v) >= 9]       # 20 zolaqdan ən azı 9-unda (qol haşiyəsi qısadır)
    return min(k for n, k in good) * 6 if good else 1080
def ap(M, p):
    v = M @ [p[0], p[1], 1.0]; return v[:2] / v[2]
def rot(ang):
    return np.vstack([cv2.getRotationMatrix2D((540, 960), ang, 1.0), [0, 0, 1]])
def analyse(src, segs, flip=True):
    """segs: [(a,b),...] -> hər seqment üçün göz/çiyin nöqtələri + bütün video üçün əyilmə"""
    out, tilts = [], []
    for a, b in segs:
        pts = []; vbs = []; st = []; pxs = []
        for t in np.linspace(a + 0.2, max(a + 0.25, b - 0.2), max(3, int((b - a) / 0.7))):
            fr = P.frame(src, t, flip); L = P.landmarks(fr)
            if L is None or L['vis_sh'] < 0.5: continue
            tv, nl = P.tilt(fr, L['mask']); pts.append(L)
            if nl: tilts.append(tv); st.append(tv)
            vb = P.vbottom(fr, L); pxs.append(post_x(fr))
            if vb is not None: vbs.append(np.array([(L['lsh'][0] + L['rsh'][0]) / 2, vb]))
        if not pts: out.append(None); continue
        seg_tilt = float(np.median(st)) if st else None
        med = lambda k: np.median([p[k] for p in pts], 0)
        out.append({'eye': (med('leye') + med('reye')) / 2, 'lsh': med('lsh'), 'rsh': med('rsh'), 'vb': vbs,
                    'mouth': max([(p['lmouth'] + p['rmouth']) / 2 for p in pts], key=lambda m: m[1]), 'tilt': seg_tilt, 'post': min(pxs) if pxs else 1080})
    ang = float(np.median(tilts)) if tilts else 0.0
    if abs(ang) < 0.4: ang = 0.0
    return out, round(ang, 2)
def inside(R, x0, y0, W, H, pad=2):
    Ri = np.linalg.inv(R)
    for cx, cy in ((x0, y0), (x0 + W, y0), (x0, y0 + H), (x0 + W, y0 + H)):
        v = Ri @ [cx, cy, 1]; sx, sy = v[:2] / v[2]
        if not (pad <= sx <= 1080 - pad and pad <= sy <= 1920 - pad): return False
    return True
def fit(R, x0, y0, W, H):
    """kəsim çərçivəsini fırladılmış kadrın dolu hissəsinə sığdır (boş künc / uzadılmış piksel zolağı olmasın)"""
    if inside(R, x0, y0, W, H): return x0, y0
    cx, cy = 540 - W / 2, 960 - H / 2
    lo, hi = 0.0, 1.0                       # 0 = istənən yer, 1 = mərkəz
    for _ in range(20):
        m = (lo + hi) / 2
        if inside(R, x0 + (cx - x0) * m, y0 + (cy - y0) * m, W, H): hi = m
        else: lo = m
    return x0 + (cx - x0) * hi, y0 + (cy - y0) * hi
def params(src, segs, card=False, flip=True, persp_deg=0, H_fix=None, eye_y=None, avoid_post=False, angle=None, cxf=0.5):
    lm, ang = analyse(src, segs, flip)
    if angle is not None:   # real şaquli (rəf dirəyi) ilə ölçülmüş bucaq
        ang = float(angle); lm = [dict(l, tilt=None) if l else l for l in lm]
    angs = []
    for l in lm:   # hər hissənin öz bucağı (kamera tərpənə bilər); 0.4°-dən kiçik fərq = video bucağı
        a_ = l['tilt'] if l and l.get('tilt') is not None else ang
        angs.append(round(a_ if abs(a_ - ang) > 0.4 else ang, 2))
    angs = [0.0 if abs(a_) < 0.3 else a_ for a_ in angs]
    good = [l for l in lm if l is not None]
    sw = np.median([np.linalg.norm(l['lsh'] - l['rsh']) for l in good])
    PM = persp(persp_deg); EY = eye_y or EYE_Y
    H = float(H_fix) if H_fix else float(np.clip(H_PER_SW * sw, 1100, 1900))
    while any(not inside(PM @ rot(a_), 540 - H * 9 / 32, 960 - H / 2, H * 9 / 16, H) for a_ in angs) and H > 900: H *= 0.98   # fırlanmada boş künc qalmasın
    if avoid_post:   # Nərgiz mərkəzdə qalsın: dirəyə sığmırsa bütün video üçün kəsimi bir az kiçilt
        for si, l in enumerate(lm):
            l = l or good[0]; R = PM @ rot(angs[si])
            if l.get('post', 1080) >= 1080: continue
            eye, ls, rs = ap(R, l['eye']), ap(R, l['lsh']), ap(R, l['rsh']); cx = (eye[0] + (ls[0] + rs[0]) / 2) / 2
            px = min(ap(R, (l['post'], y))[0] for y in range(300, 1900, 100))
            H = min(H, 2 * (px - 16 - cx) * 16 / 9)
        print('kəsim hündürlüyü (mərkəz + rəfsiz):', round(H))
    Wd = H * 9 / 16; S = 1920 / H
    crops, shm_o, sw_o, vb_o, mo_o = [], [], [], [], []
    for si, l in enumerate(lm):
        l = l or good[0]; R = PM @ rot(angs[si])
        r = lambda p: ap(R, p)
        eye, ls, rs = r(l['eye']), r(l['lsh']), r(l['rsh']); cx = (eye[0] + (ls[0] + rs[0]) / 2) / 2
        xmax = 1080 - 8 - Wd
        if avoid_post and l.get('post', 1080) < 1080:   # rəf dirəyi kadra girməsin
            xmax = min(xmax, min(ap(R, (l['post'], y))[0] for y in range(300, 1900, 100)) - 16 - Wd)
        x0 = float(np.clip(cx - cxf * Wd, 8, max(8, xmax))); y0 = float(np.clip(eye[1] - EY * H, 8, 1920 - 8 - H))
        x0, y0 = fit(R, x0, y0, Wd, H)
        if avoid_post and x0 > xmax + 1: print('XƏBƏRDARLIQ: seg', si, 'rəf dirəyi kənardan tam çıxmadı', round(x0 - xmax))
        crops.append({'x0': x0, 'y0': y0, 'M3': R.tolist()})
        o = lambda p: (p - [x0, y0]) * S
        shm_o.append(o((ls + rs) / 2)); sw_o.append(np.linalg.norm(o(ls) - o(rs)))
        vb_o += [o(r(v))[1] for v in l.get('vb', [])]; mo_o.append(o(r(l['mouth']))[1])
    shm = np.median(shm_o, 0); swo = float(np.median(sw_o))
    ev = {'hardcuts': True}
    if card:
        w = int(round(CARD_W * swo / 10) * 10); h = int(round(CARD_HW * w / 10) * 10); y = int(shm[1] + CARD_DY * swo)
        if vb_o:   # dekoltenin ən yuxarı alt nöqtəsi kartın üst kənarından ən azı V_MARGIN yuxarı olmalıdır ki, açıq qalmasın
            need_top = float(np.percentile(vb_o, 3)) - V_MARGIN * swo
            y = int(min(y, need_top + h / 2))
        floor_top = max(mo_o) + MOUTH_GAP * swo   # ağza/çənəyə yaxınlaşmasın
        y = int(max(y, floor_top + h / 2)); y = min(y, 1920 - h // 2 - 60)
        fs = int(round(CAP_FS_CARD * w))
        ev.update({'capy': y, 'capw': w - 50, 'capfs': fs, 'capx': int(shm[0]),
                   'chest': {'s': -5, 'e': 999, 'y': y, 'x': int(shm[0]), 'w': w, 'h': h, 'soft': True, 'alpha': 253, 'rgb': [8, 8, 10]}})
    else:
        y = int(np.clip(shm[1] + CAP_DY * swo, 1300, 1620))
        ev.update({'capy': y, 'capw': 880, 'capfs': CAP_FS, 'capx': 540})
    return {'angle': ang, 'angles': angs, 'H': H, 'crops': crops, 'ev': ev, 'sw_out': round(swo), 'shm_out': shm.round().tolist()}
