"""Kəsim düzəlişi: qısa (<0.30 s), sakit (max ≤ -20 dB) boşluqları birləşdir (söz ortasında mikro-kəsim olmasın);
qalan kəsimlərdə kənarı yumşaq səsə (-42..-20 dB: s, ş, z, h, nəfəs sonu) 0.07 s-ə qədər genişlət.
İstifadə: fixp.py <rNN>   (rNN/cfg.json + rNN/db.npy). Bir dəfə işlət — təkrar işlətmə."""
import json, sys, numpy as np
r = sys.argv[1]; c = json.load(open(f"{r}/cfg.json"))
t, db = np.load(f"{r}/db.npy"); ref = np.percentile(db, 95); d = db - ref
lv = lambda x: d[min(len(d) - 1, np.searchsorted(t, x))]
mx = lambda a, b: d[np.searchsorted(t, a):max(np.searchsorted(t, a) + 1, np.searchsorted(t, b))].max()
P = [list(p) for p in c["pieces"]]
out = [P[0]]; merged = 0
for p in P[1:]:
    q = out[-1]
    if q[2] == p[2] and 0 < p[0] - q[1] < 0.30 and mx(q[1], p[0]) <= -20:
        q[1] = p[1]; merged += 1
    else:
        out.append(p)
ext = 0
for i, p in enumerate(out):
    lo = out[i - 1][1] + 0.03 if i else p[0] - 0.07
    a = p[0]
    while a - 0.01 > max(lo, p[0] - 0.07) and -42 < lv(a - 0.01) <= -20: a -= 0.01
    hi = out[i + 1][0] - 0.03 if i + 1 < len(out) else p[1] + 0.07
    b = p[1]
    while b + 0.01 < min(hi, p[1] + 0.07) and -42 < lv(b + 0.01) <= -20: b += 0.01
    if a < p[0] - 0.005 or b > p[1] + 0.005: ext += 1
    p[0], p[1] = round(a, 2), round(b, 2)
c["pieces"] = out
json.dump(c, open(f"{r}/cfg.json", "w"), ensure_ascii=False, indent=1)
print(r, "birləşdi", merged, "genişləndi", ext, "hissə", len(out), "uzunluq", round(sum(p[1] - p[0] for p in out), 1))
