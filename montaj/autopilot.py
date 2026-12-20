"""Autopilot: xam videodan hazır Reels-ə qədər TAM avtomatik montaj + məcburi keyfiyyət qapıları.

İstifadəçinin təkrar-təkrar düzəltdiyi səhvlər burada KOD ilə qadağandır:
  1. Söz sonu tez kəsilir  -> söz sonu enerjiyə görə uzadılır (Whisper sonları tez bitirir), kəsim yalnız
     sakitlik nöqtəsində (enerji minimumu) edilir, söz sonundan sonra ən azı TAIL saniyə saxlanır.
  2. Sözlər arasında "ee/əə/ıı" səsləri -> transkriptdə olmasa belə: sözlər arası boşluqda səsli (voiced) hissə
     tapılırsa, çıxarılır.
  3. Kadraj -> üz aşkarlanır, baş üstü hədəf nöqtəyə qoyulur, üz mərkəzə gəlir (ayaqüstü / oturan hazır ayarlar).
  4. Altyazı -> ölçü (kadr hündürlüyünün 4,1%-i), mövqe (y=0,72), ≤2 sətir, kənar boşluğu — sabitdir.
     Altyazı üzə/çənəyə toxunursa avtomatik aşağı salınır; toxuna bilməsə xəta verir.
  5. QA -> çıxışı yenidən transkripsiya edir, kəsimləri, doldurucu səsləri, səs gücünü, altyazı/üz toqquşmasını yoxlayır.

Çağırış:  python -m montaj.autopilot SRC.mp4 OUT.mp4 --posture standing|seated [--music FILE] [--fix fix.json]
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np

SR = 16000
HOP = 0.01                # enerji kadrı (s)
TAIL = 0.20               # söz sonundan sonra minimum saxlanan (s)
TAIL_MAX = 0.35           # enerji ilə uzatma yuxarı həddi
LEAD = 0.08               # söz başından əvvəl saxlanan
LEAD_MAX = 0.18
KEEP_GAP = 0.35           # bundan qısa boşluq olduğu kimi qalır (təbii ritm)
PAUSE_MAX = 0.32          # bundan uzun pauza kəsilir (qalan ~0.2-0.3 s)
FILLER_MIN = 0.16         # boşluqdakı səsli hissə bu qədər uzundursa — doldurucu
VOICED_DB = 10.0          # floor-dan bu qədər yüksək = səsli
EDGE_DB = 6.0             # söz sonu uzatma həddi
DYN_MIN = 2.2             # dinamik rejim: kəsimlər arası minimum (s)
DYN_ZOOM = 1.16           # dinamik rejim: növbəti kəsimdə yaxınlaşdırma
XFADE = 0.012             # kəsimdə fade (s)

CAP_SIZE = 0.041          # kadr hündürlüyünün payı
CAP_Y = 0.72              # altyazı mərkəzi
CAP_MAX_W = 0.80          # kadr enin payı
CAP_LINES = 2
CAP_MIN_Y, CAP_MAX_Y = 0.68, 0.80

POSTURE = {               # S: kəsimin kadra nisbəti (zoom = 1/S); head: baş üstünün çıxışdakı hədəf yeri
    "standing": {"S": 0.73, "head": 0.20},
    "seated": {"S": 0.645, "head": 0.16},
    "close": {"S": 1/1.16, "head": 0.0},     # oturaq: sabit yaxın kadr (reklam 2-nin bəyənilən kadrı)
    "original": {"S": 1.0, "head": 0.0},     # yaxınlaşdırma yox: çəkildiyi kimi (yalnız güzgü)
}
FONT_DIR = Path(__file__).resolve().parent.parent / ".claude/skills/ig-carousel/fonts"
FILLERS = {"ee", "eee", "eeee", "ə", "əə", "əəə", "ıı", "ııı", "hmm", "hm", "mm", "mmm", "ah", "eh", "ım"}


def sh(cmd: list[str], **kw: Any) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def probe(src: Path) -> dict[str, Any]:
    o = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
            "-of", "json", str(src)]).stdout
    j = json.loads(o)
    return {"w": j["streams"][0]["width"], "h": j["streams"][0]["height"], "dur": float(j["format"]["duration"])}


def load_audio(src: Path) -> np.ndarray:
    o = sh(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]).stdout
    return np.frombuffer(o, dtype=np.float32)


def energy_db(a: np.ndarray) -> np.ndarray:
    n = int(SR * HOP)
    m = len(a) // n
    fr = a[: m * n].reshape(m, n)
    rms = np.sqrt((fr ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-9)


def transcribe(src: Path, cache: Path) -> list[dict[str, Any]]:
    if cache.is_file():
        return json.loads(cache.read_text())["words"]
    from faster_whisper import WhisperModel

    audio = load_audio(src)
    model = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, language="az", beam_size=10, word_timestamps=True, condition_on_previous_text=False,
                               initial_prompt="Əəə, eee, ııı, hmm. Azərbaycan dilində inklüziv təhsil haqqında danışıq.",
                               vad_filter=False)
    words = []
    for s in segs:
        for w in s.words or []:
            words.append({"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)})
    cache.write_text(json.dumps({"words": words}, ensure_ascii=False))
    return words


def norm(w: str) -> str:
    return "".join(c for c in w.lower() if c.isalpha())


def voiced_mask(db: np.ndarray, floor: float) -> np.ndarray:
    """Enerji maskası: qısa partlayışlar (<30 ms) atılır, qısa dəliklər (<80 ms) bağlanır."""
    v = db > floor + EDGE_DB
    def runs(m, val):
        out, k, n = [], 0, len(m)
        while k < n:
            if m[k] == val:
                j = k
                while j < n and m[j] == val:
                    j += 1
                out.append((k, j))
                k = j
            else:
                k += 1
        return out
    for k0, k1 in runs(v, False):
        if k1 - k0 < 8 and k0 > 0 and k1 < len(v):
            v[k0:k1] = True
    for k0, k1 in runs(v, True):
        if k1 - k0 < 3:
            v[k0:k1] = False
    return v


def refine_words(words: list[dict[str, Any]], db: np.ndarray, floor: float) -> list[dict[str, Any]]:
    """Whisper söz aralıqları sakitliyi də əhatə edir (məs. “Bəli,” 0.5 s səssizdir). Hər sözü onun REAL səsli
    hissəsinə sıx: ilk/son səsli kadr. Beləliklə söz sonu dəqiq olur və boşluqlar həqiqətən boşluq olur."""
    v = voiced_mask(db, floor)
    nf = len(v)
    out: list[dict[str, Any]] = []
    for i, w in enumerate(words):
        s, e = w["s"], w["e"]
        i0 = max(int((s - 0.10) / HOP), 0)
        i1 = min(int((e + 0.15) / HOP), nf)
        idx = np.flatnonzero(v[i0:i1])
        if len(idx) < 3:
            continue
        s2 = (i0 + int(idx[0])) * HOP
        e2 = (i0 + int(idx[-1]) + 1) * HOP
        if out and s2 < out[-1]["e"]:
            s2 = out[-1]["e"]
        if e2 <= s2:
            continue
        out.append({**w, "s": s2, "e": e2, "s0": s, "e0": e})
    return out


def voiced_runs(db: np.ndarray, floor: float, a: float, b: float) -> list[tuple[float, float]]:
    i0, i1 = int(a / HOP), int(b / HOP)
    runs, st = [], None
    for k in range(i0, min(i1, len(db))):
        v = db[k] > floor + VOICED_DB
        if v and st is None:
            st = k
        if not v and st is not None:
            runs.append((st * HOP, k * HOP))
            st = None
    if st is not None:
        runs.append((st * HOP, i1 * HOP))
    return runs


def min_energy_point(db: np.ndarray, a: float, b: float) -> float:
    i0 = int(a / HOP)
    i1 = max(i0 + 1, int(b / HOP))
    seg = db[i0:i1]
    return (i0 + int(np.argmin(seg))) * HOP if len(seg) else a


def plan_cuts(words: list[dict[str, Any]], db: np.ndarray, dur: float) -> tuple[list[tuple[float, float]], dict[str, Any]]:
    floor = float(np.percentile(db, 10))
    real, fill_words = [], []
    for w in words:
        (fill_words if norm(w["w"]) in FILLERS else real).append(w)
    real = refine_words(real, db, floor)
    removes: list[tuple[float, float]] = [(w["s"], w["e"]) for w in fill_words]
    report: dict[str, Any] = {"floor_db": round(floor, 1), "fillers_whisper": len(fill_words), "fillers_energy": 0, "pauses_trimmed": 0}
    if not real:
        report["real_words"] = []
        return [(0.0, dur)], report
    keep: list[tuple[float, float]] = []
    cur = [max(0.0, real[0]["s"] - LEAD), real[0]["e"] + TAIL]
    for i in range(1, len(real)):
        a, b = real[i - 1], real[i]
        fill = [r for r in voiced_runs(db, floor, a["e"] + 0.05, b["s"] - 0.05) if r[1] - r[0] >= FILLER_MIN]
        if fill:
            report["fillers_energy"] += len(fill)
            removes += fill
        gap = b["s"] - a["e"]
        if not fill and gap <= PAUSE_MAX:
            cur[1] = b["e"] + TAIL
            continue
        out_pt = min_energy_point(db, a["e"] + 0.08, a["e"] + TAIL)
        in_pt = min_energy_point(db, max(b["s"] - LEAD_MAX, out_pt + 0.02), b["s"] - 0.04)
        if in_pt <= out_pt:
            out_pt = in_pt = (a["e"] + b["s"]) / 2
        if fill:
            out_pt = min(out_pt, fill[0][0] - 0.01)
        report["pauses_trimmed"] += 1
        keep.append((cur[0], max(out_pt, a["e"] + 0.08)))
        cur = [in_pt, b["e"] + TAIL]
    keep.append((cur[0], min(dur, cur[1] + 0.05)))
    final = []
    for a0, b0 in keep:
        parts = [(a0, b0)]
        for r0, r1 in sorted(removes):
            nxt = []
            for p0, p1 in parts:
                if r1 <= p0 or r0 >= p1:
                    nxt.append((p0, p1))
                else:
                    if r0 > p0:
                        nxt.append((p0, r0))
                    if r1 < p1:
                        nxt.append((r1, p1))
            parts = nxt
        final += [(p0, p1) for p0, p1 in parts if p1 - p0 > 0.12]
    report["real_words"] = real
    report["removed_runs"] = sorted(set((round(a1, 2), round(b1, 2)) for a1, b1 in removes))
    return [(round(a1, 3), round(min(b1, dur), 3)) for a1, b1 in final], report


def frame_plan(src: Path, info: dict[str, Any], posture: str, hflip: bool) -> dict[str, Any]:
    from montaj.reframe import detect_faces

    P = POSTURE[posture]
    samples = detect_faces(src, 0, info["dur"], step=1.0)
    fs = [max(s["faces"], key=lambda f: f["w"] * f["h"]) for s in samples if s["faces"]]
    if len(fs) < 3:
        raise SystemExit("KADRAJ XƏTASI: üz aşkarlanmadı — avtomatik kadraj mümkün deyil.")
    cx = float(np.median([f["x"] + f["w"] / 2 for f in fs]))
    ft = float(np.median([f["y"] for f in fs]))
    fh = float(np.median([f["h"] for f in fs]))
    if hflip:
        cx = 1 - cx
    S = P["S"]
    head_top = ft - 0.35 * fh
    if posture == "close":
        head_top = 1.0          # kəsim həmişə aşağıdan hizalı: tavan/boşluq kəsilir (bəyənilən kadr)
    y0 = float(min(max(head_top - P["head"] * S, 0.0), 1 - S))
    x0 = float(min(max(cx - S / 2, 0.0), 1 - S))
    return {"cx": cx, "head_top": head_top, "head_t": P["head"], "S": S, "x0": x0, "y0": y0, "head_out": (head_top - y0) / S, "chin_out": (ft + fh * 1.15 - y0) / S,
            "face_cx_out": (cx - x0) / S, "face_h_out": fh / S, "face_h_src": fh}


def _font(size: int):
    from PIL import ImageFont

    return ImageFont.truetype(str(FONT_DIR / "Montserrat-700.ttf"), size)


def build_chunks(words: list[dict[str, Any]], size_px: int, max_w: int) -> list[dict[str, Any]]:
    f = _font(size_px)

    def lines_of(ws: list[dict[str, Any]]) -> list[str]:
        ls, line = [], ""
        for w in ws:
            t = (line + " " + w["w"]).strip()
            if f.getlength(t) <= max_w:
                line = t
            else:
                ls.append(line)
                line = w["w"]
        ls.append(line)
        return ls

    chunks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for w in words:
        trial = cur + [w]
        if cur and (len(lines_of(trial)) > CAP_LINES or (w["s"] - cur[-1]["e"]) > 0.45 or re.search(r"[.?!]$", cur[-1]["w"])):
            chunks.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        chunks.append(cur)
    for i in range(1, len(chunks)):      # tək sözlük 0,2 s-lik “yanıb-sönən” altyazı olmasın
        if len(chunks[i]) == 1 and len(chunks[i - 1]) >= 3 and chunks[i][0]["s"] - chunks[i - 1][-1]["e"] < 0.45:
            chunks[i].insert(0, chunks[i - 1].pop())
    def lines_w(ws: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
        ls: list[list[dict[str, Any]]] = [[]]
        for w in ws:
            t = " ".join(x["w"] for x in ls[-1] + [w])
            if ls[-1] and f.getlength(t) > max_w:
                ls.append([w])
            else:
                ls[-1].append(w)
        return ls

    return [{"lines": lines_of(ws), "lw": lines_w(ws), "s": ws[0]["s"], "e": ws[-1]["e"]} for ws in chunks]


def ass_time(t: float) -> str:
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def write_ass(path: Path, chunks: list[dict[str, Any]], size_px: int, y_frac: float, W: int, H: int) -> None:
    hdr = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\n\n[V4+ Styles]\n"
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,"
           "ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
           f"Style: Cap,Montserrat,{size_px},&H00FFFFFF,&H00FFFFFF,&H00000000,&H66000000,-1,0,0,0,100,100,0,0,1,6,2,5,40,40,40,1\n\n"
           "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = []
    for c in chunks:
        txt = r"\N".join(c["lines"])
        ev.append(f"Dialogue: 0,{ass_time(c['s'])},{ass_time(c['e'])},Cap,,0,0,0,,{{\\pos({W // 2},{int(H * y_frac)})}}{txt}")
    path.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")


def write_ass_dynamic(path: Path, chunks: list[dict[str, Any]], size_px: int, y_frac: float, W: int, H: int) -> None:
    """Reklam üçün: danışılan söz qızılı rəngə keçir və yüngül “pop” edir (qutusuz, qara kənarlı)."""
    hdr = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\n\n[V4+ Styles]\n"
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,"
           "ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
           f"Style: Cap,Montserrat,{size_px},&H00FFFFFF,&H00FFFFFF,&H00000000,&H66000000,-1,0,0,0,100,100,0,0,1,6,2,5,40,40,40,1\n\n"
           "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = []
    for c in chunks:
        allw = [w for ln in c["lw"] for w in ln]
        for k, aw in enumerate(allw):
            t0 = aw["s"] if k else c["s"]
            t1 = allw[k + 1]["s"] if k + 1 < len(allw) else c["e"]
            if t1 - t0 < 0.05:
                continue
            lines = []
            for ln in c["lw"]:
                parts = []
                for w in ln:
                    if w is aw:
                        parts.append(r"{\1c&H30B1E3&\fscx112\fscy112}" + w["w"] + r"{\1c&HFFFFFF&\fscx100\fscy100}")
                    else:
                        parts.append(w["w"])
                lines.append(" ".join(parts))
            ev.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},Cap,,0,0,0,,{{\\pos({W // 2},{int(H * y_frac)})}}" + r"\N".join(lines))
    path.write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")


def clean_voice(src: Path, dst: Path) -> dict[str, Any]:
    """DeepFilterNet3: xışıltı/uğultu azaldılır, səs dəyişmir (maks. 20 dB azaltma, danışıq səviyyəsi orijinala bərabərləşdirilir)."""
    from montaj import voiceclean as vc

    x = vc._read(src)
    y = vc.enhance(x, vc.DEFAULT_ATTEN_DB)
    gain = float(np.clip(vc._speech_rms(x, y) / max(vc._speech_rms(y, y), 1e-7), 0.7, 1.6))
    y = np.clip(y * gain, -0.99, 0.99).astype(np.float32)
    sh(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(vc.SR), "-ac", "1", "-i", "-", "-af", "pan=stereo|c0=c0|c1=c0", "-c:a", "pcm_s16le", str(dst)], input=y.tobytes())
    removed = float(np.sqrt(((x - y / gain) ** 2).mean()))
    return {"gain_db": round(20 * np.log10(gain), 1), "removed_rms": round(removed, 5)}


def overlays_ranges(overlays: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"t0": o["states"][0]["t"] + 0.1, "t1": o["t1"]} for o in overlays]


def drop_retakes(words: list[dict[str, Any]], n: int = 7) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Eyni cümlə/blok iki dəfə çəkilibsə (≥n söz eyni ardıcıllıq), ƏVVƏLKİ nüsxə atılır, sonuncu (yaxşılaşdırılmış) qalır."""
    ns = [norm(w["w"]) for w in words]
    keep = [True] * len(words)
    dropped = []
    i = 0
    while i < len(words) - n:
        j_found = None
        for j in range(i + n, len(words) - n + 1):
            if ns[i:i + n] == ns[j:j + n] and all(ns[i:i + n]):
                j_found = j
                break
        if j_found is not None:
            i0, j0 = i, j_found
            while i0 > 0 and keep[i0 - 1] and i0 - 1 > (dropped[-1]["_j"] if dropped else -1) and difflib.SequenceMatcher(None, ns[i0 - 1], ns[j0 - 1]).ratio() >= 0.75 and i0 < j0:
                i0 -= 1
                j0 -= 1
            for k in range(i0, j0):
                keep[k] = False
            dropped.append({"from": words[i0]["s"], "to": words[j0]["s"], "words": " ".join(w["w"] for w in words[i0:i0 + n]) + " ...", "_j": j0})
            i = j_found
        else:
            i += 1
    return [w for w, k in zip(words, keep) if k], dropped


def run(src: Path, out: Path, posture: str, music: Path | None, fix: dict[str, str], hflip: bool = True, clean: bool = False, sharp: float = 0.0, soft_sharp: bool = False, crf: int = 17, dynamic: bool = False, dyn_close_first: bool = False, extend: dict[str, float] | None = None, tags: list[dict[str, Any]] | None = None, overlays: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    work = out.parent / (out.stem + "_work")
    work.mkdir(parents=True, exist_ok=True)
    info = probe(src)
    db = energy_db(load_audio(src))
    words = transcribe(src, work / "words.json")
    for key, val in [(k, v) for k, v in fix.items() if " " in k]:     # çoxsözlü düzəliş: "hazır ki" -> "hazırkı"
        parts = key.split()
        i = 0
        while i <= len(words) - len(parts):
            if all(words[i + j]["w"].rstrip(".,?!:;") == parts[j] for j in range(len(parts))):
                last = words[i + len(parts) - 1]
                tail = last["w"][len(last["w"].rstrip(".,?!:;")):]
                words[i:i + len(parts)] = [{**words[i], "w": val + tail, "e": last["e"]}]
            i += 1
    for w in words:
        core = w["w"].rstrip(".,?!:;")
        tail = w["w"][len(core):]
        if core in fix:
            w["w"] = fix[core] + tail
    words, retakes = drop_retakes(words)
    keep, rep = plan_cuts(words, db, info["dur"])
    rep["retakes_dropped"] = [{k: v for k, v in r.items() if k != "_j"} for r in retakes]
    try:
        from montaj import asr2
        mc = work / "mms.json"
        mm = json.loads(mc.read_text()) if mc.is_file() else asr2.transcribe(load_audio(src))
        mc.write_text(json.dumps(mm, ensure_ascii=False))
        rep["review_words"] = asr2.compare(words, mm)   # Whisper ≠ MMS: yoxlanmalı sözlər
    except Exception as e:  # noqa: BLE001
        rep["review_words"] = [{"error": str(e)}]
    real = rep.pop("real_words")
    try:
        from montaj import audiotag
        rep["removed_tags"] = audiotag.classify_runs(load_audio(src), rep["removed_runs"])
    except Exception as e:  # noqa: BLE001
        rep["removed_tags"] = [{"error": str(e)}]
    fr = frame_plan(src, info, posture, hflip)

    for ew, by in (extend or {}).items():          # nöqtəvi düzəliş: sözün son hecası kəsilibsə, həmin kəsimin sonunu uzat
        tgt = [w for w in words if norm(ew) in norm(w["w"])]
        if not tgt:
            raise SystemExit(f"EXTEND XƏTASI: “{ew}” sözü tapılmadı")
        se = tgt[0]["e"]
        i_ = min(range(len(keep)), key=lambda k: abs(keep[k][1] - se))
        nxt_a = keep[i_ + 1][0] if i_ + 1 < len(keep) else info["dur"]
        keep[i_] = (keep[i_][0], round(min(keep[i_][1] + by, nxt_a - 0.02, info["dur"]), 3))
        rep.setdefault("extended", []).append({"word": ew, "seg_end": keep[i_][1], "by": by})
    segs, t = [], 0.0
    for a, b in keep:
        segs.append({"a": a, "b": b, "o": t})
        t += b - a
    total = t

    def to_out(ts: float) -> float | None:
        for sg in segs:
            if sg["a"] - 1e-3 <= ts <= sg["b"] + 1e-3:
                return sg["o"] + (ts - sg["a"])
        return None

    cwords = []
    for w in real:
        o_s = to_out(w["s"]) if to_out(w["s"]) is not None else to_out(w["s0"])
        o_e = to_out(w["e"]) if to_out(w["e"]) is not None else to_out(w["e0"])
        if o_s is None or o_e is None:
            continue
        cwords.append({"w": w["w"], "s": o_s, "e": max(o_e, o_s + 0.05), "p": w.get("p", 1)})
    H, W = 1920, 1080
    size_px = int(round(CAP_SIZE * H))
    chunks = build_chunks(cwords, size_px, int(W * CAP_MAX_W))
    y = CAP_Y
    line_h = size_px * 1.25
    while (y - (CAP_LINES * line_h / 2) / H) <= fr["chin_out"] + 0.03 and y < CAP_MAX_Y:
        y += 0.01
    if y - (CAP_LINES * line_h / 2) / H <= fr["chin_out"]:
        raise SystemExit(f"ALTYAZI XƏTASI: altyazı çənə ilə toqquşur (y={y:.2f}, çənə={fr['chin_out']:.2f}).")
    ass = work / "cap.ass"
    (write_ass_dynamic if dynamic else write_ass)(ass, chunks, size_px, y, W, H)

    S, x0, y0 = fr["S"], fr["x0"], fr["y0"]
    cw, ch = int(round(info["w"] * S / 2) * 2), int(round(info["h"] * S / 2) * 2)
    cx, cy = int(round(info["w"] * x0)), int(round(info["h"] * y0))
    vparts, aparts = [], []
    dyn_vparts: list[str] = []
    if dynamic:
        # video yarım-kəsimləri: uzun hissələr cümlə sonlarında bölünür, hər kəsimdə yaxınlaşdırma dəyişir (jump-cut ritmi)
        subs: list[tuple[float, float]] = []
        ends = sorted(w["e"] for w in real if re.search(r"[.?!,]$", w["w"]))
        for sg in segs:
            a_, b_ = sg["a"], sg["b"]
            cuts = [a_]
            for e_ in ends:
                if a_ + 0.5 < e_ < b_ - 0.5 and e_ - cuts[-1] >= DYN_MIN and b_ - e_ >= 1.2:
                    t_c = min_energy_point(db, e_ + 0.04, e_ + 0.22)
                    if b_ - t_c >= 1.0:
                        cuts.append(t_c)
            cuts.append(b_)
            subs += [(cuts[k], cuts[k + 1]) for k in range(len(cuts) - 1)]
        for k, (a_, b_) in enumerate(subs):
            z = (DYN_ZOOM if k % 2 == 0 else 1.0) if dyn_close_first else (1.0 if k % 2 == 0 else DYN_ZOOM)
            Sz = fr["S"] / z
            xz = min(max(fr["cx"] - Sz / 2, 0.0), 1 - Sz)
            yz = min(max(fr["head_top"] - fr["head_t"] * Sz, 0.0), 1 - Sz)
            cwz, chz = int(round(info["w"] * Sz / 2) * 2), int(round(info["h"] * Sz / 2) * 2)
            fl = "hflip," if hflip else ""
            dyn_vparts.append(f"[0:v]trim={a_:.3f}:{b_:.3f},setpts=PTS-STARTPTS,{fl}crop={cwz}:{chz}:{int(round(info['w'] * xz))}:{int(round(info['h'] * yz))},"
                              f"scale={W}:{H}:flags=lanczos,setsar=1[dv{k}]")
        rep["dynamic_cuts"] = len(subs)
    for i, sg in enumerate(segs):
        d = sg["b"] - sg["a"]
        vparts.append(f"[0:v]trim={sg['a']:.3f}:{sg['b']:.3f},setpts=PTS-STARTPTS[v{i}]")
        aparts.append(f"[0:a]atrim={sg['a']:.3f}:{sg['b']:.3f},asetpts=PTS-STARTPTS,afade=t=in:d={XFADE},"
                      f"afade=t=out:st={max(d - XFADE, 0):.3f}:d={XFADE}[a{i}]")
    n = len(segs)
    cat = "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]"
    if dynamic:
        vparts = dyn_vparts
        nk = len(dyn_vparts)
        cat = ("".join(f"[dv{k}]" for k in range(nk)) + f"concat=n={nk}:v=1:a=0[vc2];"
               + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[ac]")
    flip = "hflip," if hflip else ""
    sp = f",unsharp=3:3:{1.0 * sharp:.2f}:3:3:0,unsharp=7:7:{0.5 * sharp:.2f}:7:7:0" if sharp > 0 else ""
    if soft_sharp:   # qoruyucu: yüngül səs-küy azaltma + çox zəif adaptiv kəskinlik
        sp = ",hqdn3d=1.5:1.2:3:3,cas=0.35"
    ov_inputs: list[str] = []
    if overlays:
        cards, wins = [], []
        for o in overlays:
            for k, st in enumerate(o["states"]):
                nxt = o["states"][k + 1]["t"] if k + 1 < len(o["states"]) else o["t1"]
                cards.append({"file": f"{o['id']}_{k}.png", "kind": o["kind"], "tag": o.get("tag", ""), "title": o.get("title", ""),
                              "items": o.get("items", []), "show": st["show"], "value": o.get("value", ""), "label": o.get("label", ""), "sub": o.get("sub", "")})
                wins.append({"file": f"{o['id']}_{k}.png", "t0": st["t"], "t1": nxt, "first": k == 0, "last": k + 1 == len(o["states"])})
        (work / "cards.json").write_text(json.dumps({"cards": cards}, ensure_ascii=False))
        sh(["node", str(Path(__file__).with_name("cards_render.js")), str(work / "cards.json"), str(work / "cards")])
        base = 2 if clean else 1
        chain = "[vs0]split[vb][vsrc];[vsrc]crop=600:600:240:340,scale=300:300,format=yuva420p," \
                "geq=lum='p(X,Y)':cb='p(X,Y)':cr='p(X,Y)':a='if(lte(hypot(X-150,Y-150),150),255,0)'[sp]"
        cur = "vb"
        for i, wd in enumerate(wins):
            ov_inputs += ["-loop", "1", "-framerate", "30", "-t", f"{total:.3f}", "-i", str(work / "cards" / wd["file"])]
            fi = f",fade=t=in:st={wd['t0']:.2f}:d=0.2:alpha=1" if wd["first"] else ""
            fo = f",fade=t=out:st={wd['t1'] - 0.2:.2f}:d=0.2:alpha=1" if wd["last"] else ""
            chain += f";[{base + i}:v]format=rgba{fi}{fo}[c{i}];[{cur}][c{i}]overlay=enable='between(t,{wd['t0']:.2f},{wd['t1']:.2f})':eof_action=pass[o{i}]"
            cur = f"o{i}"
        en = "+".join(f"between(t,{o['t0']:.2f},{o['t1']:.2f})" for o in overlays_ranges(overlays))
        chain += f";[{cur}][sp]overlay=60+0:1492:enable='{en}'[vs1]"
        vf = f"[vc]{flip}crop={cw}:{ch}:{cx}:{cy},scale={W}:{H}:flags=lanczos{sp},fps=30[vs0];{chain};[vs1]ass={ass}:fontsdir={FONT_DIR}[vout]"
    elif dynamic:
        chain, cur = f"[vc2]{sp.lstrip(',') or 'null'},fps=30[vs0]", "vs0"
        if tags:
            (work / "tags.json").write_text(json.dumps({"cards": [{"file": f"tag{i}.png", "kind": "pill", "text": t["text"], "pos": t.get("pos", "top")} for i, t in enumerate(tags)]}, ensure_ascii=False))
            sh(["node", str(Path(__file__).with_name("cards_render.js")), str(work / "tags.json"), str(work / "tags")])
            base = 2 if clean else 1
            for i, t in enumerate(tags):
                ov_inputs += ["-loop", "1", "-framerate", "30", "-t", f"{total:.3f}", "-i", str(work / "tags" / f"tag{i}.png")]
                chain += (f";[{base + i}:v]format=rgba,fade=t=in:st={t['t0']:.2f}:d=0.2:alpha=1,fade=t=out:st={t['t1'] - 0.2:.2f}:d=0.2:alpha=1[tg{i}]"
                          f";[{cur}][tg{i}]overlay=enable='between(t,{t['t0']:.2f},{t['t1']:.2f})':eof_action=pass[ot{i}]")
                cur = f"ot{i}"
        vf = f"{chain};[{cur}]ass={ass}:fontsdir={FONT_DIR}[vout]"
    else:
        vf = f"[vc]{flip}crop={cw}:{ch}:{cx}:{cy},scale={W}:{H}:flags=lanczos{sp},fps=30,ass={ass}:fontsdir={FONT_DIR}[vout]"
    if music:
        af = ("[ac]highpass=f=70,aformat=sample_rates=48000:channel_layouts=stereo,asplit[vo][vs];"
              f"amovie={music},aloop=loop=-1:size=2000000000,atrim=0:{total + 1:.2f},"
              "aformat=sample_rates=48000:channel_layouts=stereo,volume=-24dB[mu];"
              "[mu][vs]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[mud];"
              "[vo][mud]amix=inputs=2:duration=first:normalize=0[mix]")
    else:
        af = "[ac]highpass=f=70,aformat=sample_rates=48000:channel_layouts=stereo[mix]"
    cl = None
    if clean:
        cw_ = work / "clean.wav"
        if not cw_.is_file():
            rep["clean"] = clean_voice(src, cw_)
        cl = cw_
        aparts = [x.replace("[0:a]", "[1:a]") for x in aparts]
    fc = ";".join(vparts + aparts + [cat, vf, af])
    tmp = work / "pass1.mp4"
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(src)] + (["-i", str(cl)] if cl else []) + ov_inputs + ["-filter_complex", fc, "-map", "[vout]", "-map", "[mix]",
        "-c:v", "libx264", "-crf", str(crf), "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-t", f"{total:.3f}", str(tmp)])
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(tmp), "-af", "loudnorm=I=-14:TP=-2.0:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    j = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-2.0:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-af", ln, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", str(out)])
    return {"plan": rep, "frame": fr, "segments": segs, "caption_y": y, "caption_px": size_px, "chunks": chunks,
            "low_conf": [w["w"] for w in real if w.get("p", 1) < 0.6], "duration": total, "cwords": cwords}


def qa(src: Path, out: Path, meta: dict[str, Any]) -> list[str]:
    problems: list[str] = []
    db_src = energy_db(load_audio(src))
    floor = meta["plan"]["floor_db"]
    segs = meta["segments"]
    for i, sg in enumerate(segs):
        for t, kind in ((sg["b"], "son"), (sg["a"], "baş")):
            if (i == len(segs) - 1 and kind == "son") or (i == 0 and kind == "baş"):
                continue
            k = int(t / HOP)
            win = db_src[max(k - 2, 0): k + 2]
            if len(win) and win.max() > floor + 12:
                problems.append(f"kəsim ({kind}) {t:.2f}s: enerji {win.max() - floor:.0f} dB üstündə — söz kəsilə bilər")
    words = transcribe(out, out.parent / (out.stem + "_work") / "words_out.json")
    db_out = energy_db(load_audio(out))
    fl = float(np.percentile(db_out, 10))
    words = refine_words(words, db_out, fl)
    nf = 0
    for i in range(len(words) - 1):
        for r0, r1 in voiced_runs(db_out, fl, words[i]["e"] + 0.05, words[i + 1]["s"] - 0.05):
            if r1 - r0 >= FILLER_MIN:
                nf += 1
                problems.append(f"{r0:.2f}s: sözlər arasında səsli hissə ({r1 - r0:.2f}s) — doldurucu ola bilər")
    for w in words:
        if norm(w["w"]) in FILLERS:
            problems.append(f"{w['s']:.2f}s: çıxışda doldurucu söz “{w['w']}”")
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    li = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    lufs = float(li[-1]) if li else None
    peak = float(tp[-1]) if tp else None
    if lufs is None or abs(lufs + 14) > 0.8:
        problems.append(f"səs gücü {lufs} LUFS (hədəf −14)")
    if peak is not None and peak > -1.2:
        problems.append(f"pik {peak} dBFS (≤ −1.5 olmalı)")
    fr = meta["frame"]
    if fr["S"] < 1.0 and not 0.10 <= fr["head_out"] <= 0.30:
        problems.append(f"baş üstü {fr['head_out']:.2f} (0.10–0.30 olmalı)")
    if abs(fr["face_cx_out"] - 0.5) > 0.06:
        problems.append(f"üz mərkəzdən {fr['face_cx_out'] - 0.5:+.2f} sapıb")
    meta["qa"] = {"lufs": lufs, "peak": peak, "fillers_left": nf, "out_words": len(words), "problems": problems}
    return problems


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--posture", choices=list(POSTURE), required=True)
    ap.add_argument("--music")
    ap.add_argument("--fix", help="json: {'yanlış':'düzgün'}")
    ap.add_argument("--no-flip", action="store_true")
    ap.add_argument("--overlays", help="json: ekran qrafikaları (çıxış vaxtı ilə)")
    ap.add_argument("--sharp", type=float, default=0.0, help="kəskinlik gücü (1.0 = normal, 1.4 = güclü)")
    ap.add_argument("--soft-sharp", action="store_true")
    ap.add_argument("--crf", type=int, default=17)
    ap.add_argument("--dyn-close-first", action="store_true", help="dinamik: ilk kəsim yaxın kadrla başlasın")
    ap.add_argument("--dynamic", action="store_true", help="reklam: jump-cut yaxınlaşdırma + qızılı söz vurğusu")
    ap.add_argument("--tags", help="json: [{text,t0,t1,pos}] qısa yazı etiketləri")
    ap.add_argument("--extend", action="append", help="söz=saniyə: həmin sözün kəsim sonunu uzat (məs. mənimsəyəcəksiniz=0.18)")
    ap.add_argument("--clean", action="store_true", help="arxa fon xışıltı/uğultu təmizləmə (DeepFilterNet3)")
    a = ap.parse_args()
    fix = json.loads(Path(a.fix).read_text()) if a.fix else {}
    meta = run(Path(a.src), Path(a.out), a.posture, Path(a.music) if a.music else None, fix, hflip=not a.no_flip, clean=a.clean, sharp=a.sharp, soft_sharp=a.soft_sharp, crf=a.crf, dynamic=a.dynamic, dyn_close_first=a.dyn_close_first, extend={k: float(v) for k, v in (x.split('=') for x in a.extend)} if a.extend else None, tags=json.loads(Path(a.tags).read_text()) if a.tags else None, overlays=json.loads(Path(a.overlays).read_text()) if a.overlays else None)
    probs = qa(Path(a.src), Path(a.out), meta)
    Path(a.out).with_suffix(".report.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps({"duration": round(meta["duration"], 1), "plan": meta["plan"], "frame": {k: round(v, 3) for k, v in meta["frame"].items()},
                      "caption_y": meta["caption_y"], "low_conf_words": meta["low_conf"], "review_words": meta["plan"].get("review_words"), "qa": meta["qa"]}, ensure_ascii=False, indent=1))
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
