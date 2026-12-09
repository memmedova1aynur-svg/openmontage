"""Blok siyahısından reel konfiqurasiyası yaradır (üslub: STYLE preseti).
mk(d, wfile, mid, pid, out, B, **kw): B = [((start, end), "altyazı mətni"), ...] — söz vaxtları ilə (wfile = whisper söz json).
Hər blok söz sərhədinə yapışdırılır (0.12/0.10 s ehtiyat, qonşu sözə keçmədən)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
STYLE = json.load(open(f"{HERE}/style.json"))["reel_cfg"]

def mk(d, wfile, mid, pid, out, B, **kw):
    W = json.load(open(wfile))
    def span(s0, s1):
        i = min(range(len(W)), key=lambda k: abs(W[k]["s"] - s0)); j = min(range(len(W)), key=lambda k: abs(W[k]["s"] - s1))
        a = W[i]["s"] - 0.12; b = W[j]["e"] + 0.10
        if i > 0: a = max(a, (W[i-1]["e"] + W[i]["s"]) / 2)
        if j + 1 < len(W): b = min(b, (W[j]["e"] + W[j+1]["s"]) / 2)
        return [round(a, 2), round(b, 2)]
    os.makedirs(d, exist_ok=True)
    c = dict(STYLE, pid=pid, title=pid, out=out, mid=mid, w2="w2.json", **kw)
    c["keep"] = [span(*s) for s, _ in B]; c["text"] = [t for _, t in B]
    json.dump(c, open(f"{d}/cfg.json", "w"), ensure_ascii=False, indent=1)
    json.dump(W, open(f"{d}/w2.json", "w"), ensure_ascii=False)
    print(d, round(sum(b - a for a, b in c["keep"]), 1), c["keep"])
