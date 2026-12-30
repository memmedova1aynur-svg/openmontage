#!/usr/bin/env python3
"""Poly Haven (CC0) kitabxanası: axtar və yüklə. Pulsuz, açar tələb etmir.
  python3 assets.py search clock plant
  python3 assets.py get alarm_clock_01 potted_plant_04
"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
CACHE = os.environ.get("GRID_STUDIO_CACHE", os.path.expanduser("~/.cache/grid-studio"))
LIB = os.path.join(CACHE, "assets")
def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "grid-studio/1.0"}), timeout=90)
def _save(url, path, size=None):
    if os.path.exists(path) and (size is None or os.path.getsize(path) == size): return
    root = os.path.realpath(LIB)
    if not os.path.realpath(path).startswith(root + os.sep): raise ValueError(f"yol kitabxanadan kənardır: {path}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = _open(url).read()
    if size is not None and len(data) != size: raise IOError(f"yarımçıq fayl: {url}")
    with open(path + ".part", "wb") as f: f.write(data)
    os.replace(path + ".part", path)
def get(asset, res="1k"):
    d = os.path.join(LIB, asset); blend = os.path.join(d, asset + ".blend")
    if os.path.exists(blend + ".ok"): return blend
    f = json.load(_open(f"https://api.polyhaven.com/files/{asset}"))["blend"][res]["blend"]
    jobs = [(f["url"], blend, f["size"])] + [(v["url"], os.path.join(d, k), v["size"]) for k, v in f.get("include", {}).items()]
    with ThreadPoolExecutor(6) as e: list(e.map(lambda j: _save(*j), jobs))
    open(blend + ".ok", "w").close()
    return blend
def search(words):
    idx = json.load(_open("https://api.polyhaven.com/assets?t=models"))
    return sorted(k for k, v in idx.items() if any(w.lower() in (k + " " + " ".join(v.get("tags", []))).lower() for w in words))
if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == "search": print("\n".join(search(sys.argv[2:])))
    else:
        bad = 0
        for a in sys.argv[2:]:
            try: print(get(a))
            except Exception as e: bad = 1; print("XƏTA", a, e, file=sys.stderr)
        sys.exit(bad)
