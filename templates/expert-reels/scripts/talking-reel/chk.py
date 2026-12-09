import os
DATA = os.path.expanduser(os.environ.get('MONTAJ_DATA_DIR', '~/montaj-data'))
SRC = os.environ.get('REEL_SRC_PROJECT', 'aynur-hekimova')
import json, sys, numpy as np
d, pid = sys.argv[1], sys.argv[2]
m = json.load(open(f"{DATA}/projects/{pid}/montaj.json")); w = json.load(open(f"{d}/w2.json"))
t, db = np.load(f"{d}/db.npy"); ref = np.percentile(db, 95)
lv = lambda x: db[max(0, np.searchsorted(t, x) - 3):np.searchsorted(t, x) + 4].max() - ref
v = sorted([c for c in m["clips"] if c["track"] == "v1"], key=lambda c: c.get("order", 0))
for c in v:
    a, b = c["srcIn"], c["srcOut"]
    if max(lv(a), lv(b)) > -18:
        wa = [x["w"] for x in w if x["s"] - 0.15 < a < x["e"] + 0.05]; wb = [x["w"] for x in w if x["s"] - 0.05 < b < x["e"] + 0.15]
        print(f"!! {a:7.2f}-{b:7.2f} in {lv(a):5.1f} {wa} out {lv(b):5.1f} {wb}")
print(len(v), "hissə")
