"""Söz sonu qorunması (fixp.py-dən sonra): kəsim səs hələ sönməmişkən (> -40 dB) olubsa, səs sönənə qədər uzat —
yeni səs başlamadan (+3 dB artım = növbəti söz/doldurucu), ≤0.22 s, növbəti hissəyə 0.03 s qalmış dayan.
İstifadə: ext.py <rNN>. Müştəri şikayəti "sözlər çox tez kəsilir" bununla həll olundu (2026-12)."""
import json, sys, numpy as np
r = sys.argv[1]; p = f"{r}/cfg.json"; c = json.load(open(p)); t, db = np.load(f"{r}/db.npy"); d = db - np.percentile(db, 95)
P = c["pieces"]; tot = 0; n = 0
for i, q in enumerate(P):
    k = np.searchsorted(t, q[1]); lim = (P[i + 1][0] - 0.03) if i + 1 < len(P) else q[1] + 0.25
    lim = min(lim, q[1] + 0.22); mn = d[min(k, len(d) - 1)]; j = k
    while j + 1 < len(t) and t[j + 1] <= lim and d[j + 1] > -40 and d[j + 1] <= mn + 3: j += 1; mn = min(mn, d[j])
    nb = round(float(t[j]), 2)
    if nb > q[1] + 0.005: tot += nb - q[1]; n += 1; q[1] = nb
c["pieces"] = P
json.dump(c, open(p, "w"), ensure_ascii=False, indent=1)
print(r, "uzadıldı", n, "+%.2f s" % tot, "uzunluq", round(sum(b - a for a, b, *_ in P), 1))
