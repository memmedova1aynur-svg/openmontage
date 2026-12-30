"""Xam videodan ilk yığıma: transkripsiya → pauza/təkrar kəsimi → kadr/işıq məsləhəti → altyazı → zoom → səs → suretli planı.

Avtomatik olan: kəsim, altyazı vaxtı, kadr ölçüsü, yüngül zoom, səs səviyyəsi. Yaradıcı qat (başlıqlar, motion design, musiqi hissələri) planın
«ust»/«kecid»/«musiqi» sahələrinə montajçı tərəfindən yazılır. Mətn yoxlanmadan təhvil verilmir (`_subheli` siyahısı).
"""

from __future__ import annotations

import itertools
import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np

SR = 48000


def cut_segments(words: list[dict[str, Any]], drops: list[tuple[float, float]], gap: float = 0.38, pre: float = 0.09, post: float = 0.16) -> list[list[float]]:
    """Söz vaxtlarından saxlanan hissələr: təkrarlar atılır, uzun pauza kəsilir, sözün əvvəlinə/sonuna pay qalır."""
    kept = [w for w in words if not any(a - 0.01 <= w["s"] and w["e"] <= b + 0.01 for a, b in drops)]
    out: list[list[float]] = []
    last: dict[str, Any] | None = None
    for w in kept:
        dropped = last is not None and any(last["e"] <= a + 0.02 and b <= w["s"] + 0.02 for a, b in drops)
        if last is None or w["s"] - last["e"] > gap or dropped:
            lo = max(0.0, w["s"] - pre)
            if out:   # iki hissə üst-üstə düşməsin
                mid = (last["e"] + w["s"]) / 2
                out[-1][1] = min(last["e"] + post, max(last["e"], mid)) if not dropped else last["e"] + min(post, 0.1)
                lo = max(lo, out[-1][1]) if not dropped else lo
            out.append([lo, w["e"]])
        out[-1][1] = w["e"]
        last = w
    if out:
        out[-1][1] += post + 0.12
    return [[round(a, 3), round(b, 3)] for a, b in out]


def drop_silence(segs: list[list[float]], audio: np.ndarray, sr: int, offset: float = 0, gap: float = 0.45, keep: float = 0.12) -> list[list[float]]:
    """Whisper söz sonunu uzadır: hissənin içindəki real sükut səs gücünə görə kəsilir (hər tərəfdə `keep` pay qalır)."""
    h = int(sr * 0.02)
    n = len(audio) // h
    db = 20 * np.log10(np.sqrt((audio[:n * h].reshape(n, h).astype(np.float64) ** 2).mean(1)) + 1e-7)
    quiet = np.convolve(db, np.ones(3) / 3, "same") < np.percentile(db, 85) - 26
    out = []
    for a, b in segs:
        i, e, cur, run = int((a - offset) / 0.02), int((b - offset) / 0.02), a, None
        for j in range(max(0, i), min(n, e) + 1):
            q = j < min(n, e) and quiet[j]
            if q and run is None:
                run = j
            elif not q and run is not None:
                s0, s1 = run * 0.02 + offset, j * 0.02 + offset
                if s1 - s0 >= gap and s0 - cur > 0.25 and b - s1 > 0.25:
                    out.append([round(cur, 3), round(s0 + keep, 3)])
                    cur = s1 - keep
                run = None
        out.append([round(cur, 3), b])
    return out


def to_output(segs: list[list[float]], t: float, snap: bool = False) -> float | None:
    """Mənbə vaxtı → çıxış vaxtı. snap: kəsilmiş qısa sükuta düşən vaxt (≤1.5 s) kəsim nöqtəsinə çəkilir."""
    c = 0.0
    for i, (a, b) in enumerate(segs):
        if snap and i and segs[i - 1][1] < t < a and a - segs[i - 1][1] <= 1.5:
            return round(c, 3)
        if a - 0.02 <= t <= b + 0.02:
            return round(c + min(max(t, a), b) - a, 3)
        c += b - a
    return None


def captions(words: list[dict[str, Any]], segs: list[list[float]], max_words: int = 3, max_chars: int = 24) -> list[dict[str, Any]]:
    ws = []
    for w in words:
        a, b = to_output(segs, w["s"], True), to_output(segs, w["e"], True)
        if a is not None and b is not None and b > a:
            ws.append((w["w"].strip(), a, b))
    out: list[list[tuple[str, float, float]]] = []
    for w in ws:
        cur = out[-1] if out else None
        full = cur and (len(cur) >= max_words or len(" ".join(x[0] for x in cur)) + len(w[0]) + 1 > max_chars or cur[-1][0][-1:] in ".?!…," or w[1] - cur[-1][2] > 0.5)
        if cur is None or full:
            out.append([w])
        else:
            cur.append(w)
    res = []
    for i, g in enumerate(out):
        t = [x[0] for x in g]
        lines = [" ".join(t)] if len(" ".join(t)) <= 14 else [" ".join(t[:(len(t) + 1) // 2]), " ".join(t[(len(t) + 1) // 2:])]
        nxt = out[i + 1][0][1] if i + 1 < len(out) else g[-1][2] + 0.25
        res.append({"a": round(g[0][1], 2), "b": round(nxt if nxt - g[-1][2] < 0.35 else g[-1][2] + 0.2, 2), "setir": [x for x in lines if x]})
    return res


def zooms(segs: list[list[float]], every: float = 3.2, amount: float = 0.07) -> tuple[list[list[Any]], list[float]]:
    """Yüngül, növbələşən zoom; kəsim nöqtələri zoom səviyyəsinin dəyişdiyi yerdir (kəsim gözə görünmür)."""
    cuts, c = [], 0.0
    for a, b in segs:
        c += b - a
        cuts.append(round(c, 3))
    end, pts = cuts[-1], [0.0]
    for x in cuts[:-1]:
        if x - pts[-1] >= 1.2:
            pts.append(x)
    full = []
    for a, b in zip(pts, [*pts[1:], end]):
        n = max(1, round((b - a) / every))
        full += [a + (b - a) * i / n for i in range(n)]
    full.append(end)
    k = [[round(a, 3), round(b, 3), 1.0 + (amount if i % 2 else 0), 1.0 + (0.02 if i % 2 else amount * 0.6), "s"] if i % 2 == 0 else
         [round(a, 3), round(min(b, a + 0.6), 3), 1.0 + amount * 0.6, 1.0 + amount, "e"] for i, (a, b) in enumerate(itertools.pairwise(full))]
    return k, cuts[:-1]


def framing(face_h: float, face_x: float, top: float, profile: dict[str, Any] | None) -> list[float]:
    """[böyütmə, x payı, y payı]: üz profil ölçüsünə, baş profil hündürlüyünə; mənbədən kənara çıxmır, ən çox 1.4x."""
    lim = (profile or {}).get("hedler", {})
    q = float(np.clip(lim.get("uz_boy", {}).get("orta", 295) / max(1.0, face_h), 1.0, 1.4))
    room = 1 - 1 / q
    x = face_x / 1080 - 0.5 / q
    y = top / 1920 - lim.get("bas_boslugu", {}).get("orta", 640) / 1920 / q
    return [round(q, 4), round(float(np.clip(x, 0, room)), 4), round(float(np.clip(y, 0, room)), 4)]


def prepare(raw: Path, work: Path, font: str, client: str | None = None, start: float = 0, end: float | None = None, hotwords: str | None = None) -> dict[str, Any]:
    """Xam video → suretli planı (JSON) + səs. Orijinala toxunulmur."""
    from concurrent.futures import ThreadPoolExecutor

    from montaj import quality, transcribe
    from montaj.agency import ekspert

    prof = ekspert.load_profile(client)
    with ThreadPoolExecutor(2) as ex:
        end = end or ekspert._probe(raw)["dur"]
        fm = ex.submit(ekspert.measure, raw, 10, start, end)
        tr = transcribe.transcribe(raw, start, end, hotwords=hotwords)
        m = fm.result()
    ws = tr["words"]
    drops = [(r["drop"]["s"], r["drop"]["e"]) for r in quality.find_retakes(ws)]
    segs = cut_segments(ws, drops)
    lo = max(0.0, start)
    segs = drop_silence(segs, _pcm(str(raw), "highpass=f=80", lo, end - lo).mean(1), SR, lo)
    if not segs:
        raise RuntimeError("danışıq tapılmadı")
    s = ekspert.summary(m)
    k, cuts = zooms(segs)
    fr = [f for f in m["kadrlar"] if "bas_ust" in f]
    med = lambda n: float(np.median([f[n] for f in fr]))
    plan = {"menbe": str(raw.resolve()), "hisseler": segs, "vf": None, "lut": [], "homoqrafiya": None, "sac": s.get("sac_parilti", (0,))[0] > 16, "is": str(work.resolve()),
            "kadr": framing(med("uz_h"), med("uz_x"), med("bas_ust"), prof) if fr else [1, 0, 0], "merkez": [540, 790], "zoom": k, "kecid": [], "son": round(sum(b - a for a, b in segs), 3), "kart_s": 0,
            "ust": [], "alt": captions(ws, segs), "alt_yer": [540, 1340], "alt_olcu": 60, "alt_reng": [20, 33, 58] if med("geyim_L") > 62 else [255, 255, 255], "kart": [], "srift": font,
            "ses": str((work / "ses.wav").resolve()), "musiqi": None, "effekt": [], "_kesimler": cuts,
            "_subheli": [w["w"] for w in transcribe.uncertain(ws)], "_atilan_tekrar": [r["drop"]["text"] for r in quality.find_retakes(ws)], "_meslehet": ekspert.raw_advice(m, prof)}
    work.mkdir(parents=True, exist_ok=True)
    sound(plan)
    (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    return plan


# ------------------------------------------------------------------ səs
def _pcm(src: str, vf: str = "anull", start: float = 0, dur: float | None = None) -> np.ndarray:
    cut = ["-ss", f"{start:.4f}", "-t", f"{dur:.4f}"] if dur else []
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *cut, "-i", src, "-vn", "-af", vf, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def _envelope(x: np.ndarray, win: float) -> np.ndarray:
    w = int(SR * win)
    c = np.cumsum(np.concatenate([[0.0], (x.astype(np.float64) ** 2).mean(1)]))
    i = np.arange(len(x))
    a, b = np.maximum(0, i - w // 2), np.minimum(len(x), i + w // 2)
    return np.sqrt((c[b] - c[a]) / (b - a))


def mix(voice: np.ndarray, music: np.ndarray | None, fx: list[tuple[float, np.ndarray, float]], music_db: float = -13, duck_db: float = 5) -> np.ndarray:
    """Musiqi danışıqda duck_db enir, danışıqdan ən az |music_db| aşağıdır; effektlər danışıq vaxtı səsi keçmir."""
    n = len(voice)
    env = _envelope(voice, 0.25)
    ref = float(np.percentile(env, 85)) + 1e-9
    act = np.clip((env / ref - 0.08) / 0.2, 0, 1)
    out = voice.astype(np.float64).copy()
    if music is not None:
        m = np.zeros((n, 2))
        m[:min(n, len(music))] = music[:n]
        lvl = np.sqrt((m ** 2).mean()) + 1e-9
        out += m / lvl * ref * 10 ** ((music_db + duck_db * (1 - act)) / 20)[:, None]
    for t, x, db in fx:
        i = max(0, int(t * SR))
        x = x[:max(0, n - i)]
        if len(x):
            g = ref / (np.sqrt((x ** 2).mean(1)).max() + 1e-9) * 10 ** (db / 20)
            out[i:i + len(x)] += x * g * (1 - 0.45 * act[i:i + len(x)])[:, None]
    return out


def sound(plan: dict[str, Any], voice_af: str = "highpass=f=80,afade=t=in:d=0.01") -> Path:
    """Hissələrin səsi (8 ms yumşaq kəsim) + musiqi + effektlər → −16 LUFS. plan['musiqi']: {"fayl"} və ya {"hisse","b","t0","seed","tr","var"}."""
    src = plan.get("ses_menbe") or plan["menbe"]
    parts, w = [], int(0.008 * SR)
    t0, t1 = min(s for s, _ in plan["hisseler"]), max(e for _, e in plan["hisseler"])
    a = _pcm(src, voice_af, t0, t1 - t0)
    for s, e in ((x - t0, y - t0) for x, y in plan["hisseler"]):
        x = a[int(s * SR):int(e * SR)].copy()
        r = np.linspace(0, 1, w)[:, None]
        x[:w] *= r
        x[-w:] *= r[::-1]
        parts.append(x)
    v = np.concatenate(parts)
    v = np.concatenate([v[:int(plan["son"] * SR)], np.zeros((int(plan.get("kart_s", 0) * SR), 2), np.float32)])
    mu, q = None, plan.get("musiqi")
    if q and q.get("fayl"):
        mu = _pcm(q["fayl"])
    elif q:
        from montaj.agency import musiqi

        mu = musiqi.make(len(v) / SR, plan["son"], q.get("b", 0.5), q.get("t0", 0.0), [tuple(z) for z in q["hisse"]], q.get("seed", 3), q.get("tr", 0), q.get("var", 0))
    fx = [(t, _pcm(f), db) for t, f, db in plan.get("effekt", [])]
    x = mix(v, mu, fx, (q or {}).get("db", -13), (q or {}).get("enme", 5))
    out = Path(plan["ses"])
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = (x / max(1.0, np.abs(x).max())).astype(np.float32).tobytes()
    base = ["ffmpeg", "-nostdin", "-hide_banner", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-"]
    j = subprocess.run([*base, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], input=raw, capture_output=True, check=True).stderr.decode()
    k = json.loads(j[j.rindex("{"):j.rindex("}") + 1])
    af = f"loudnorm=I=-16:TP=-1.6:LRA=11:linear=true:measured_I={k['input_i']}:measured_TP={k['input_tp']}:measured_LRA={k['input_lra']}:measured_thresh={k['input_thresh']},alimiter=limit=0.83:level=false,aresample={SR}"
    subprocess.run([*base, "-v", "error", "-af", af, "-c:a", "pcm_s16le", str(out)], input=raw, check=True, capture_output=True)
    return out
