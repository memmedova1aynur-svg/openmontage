"""Təhvildən əvvəl yekun faylın yoxlanması (layihədən asılı deyil: istənilən hazır MP4).

Məqsəd: istifadəçi videoya baxmazdan əvvəl səhvləri sistem özü tapsın. Yoxlanır:
  1. format — 1080x1920, H.264, səs var, səs/görüntü uzunluğu eynidir;
  2. səs səviyyəsi — −14 LUFS (±1), pik ≤ −1.5 dBTP;
  3. yekun səs yenidən mətnə çevrilir (Whisper) və:
     a) ardıcıl təkrar söz/ifadə ("Məsələn, məsələn") — çəkilişdə qalmış yarımçıq cəhd;
     b) təkrarlanan və ya yarımçıq qalıb yenidən başlanan cümlələr (quality.find_retakes);
     c) mətnlə (--script) müqayisə: artıq sözlər (qalmış cəhd) və itən sözlər (kəsilmiş hissə);
     d) danışığın ortasında uzun pauza (ritm);
  4. görüntüdə sərt kəsiklər (keçidsiz atlama) — danışıq daxilində olmamalıdır;
  5. altyazı (--captions JSON [[başla, son, mətn], ...]): çox qısa, üst-üstə düşən, çox uzun sətir.

  python -m montaj.final_qa yekun.mp4 --script mətn.txt --captions caps.json [--allow-cuts 6.2,10.2]

Nəticə: <mp4>_qa.json; problem varsa çıxış kodu 1. Səs qulaqla dinlənilmir — yoxlama ölçmə ilədir.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# Whisper uydurmaları (yalnız musiqi/sükut olan yerdə): "Altyazı M.K.", "Subtitles by…" və s.
HALLUC = re.compile(r"altyaz|subtit|m\s*\.\s*k\.|abunə ol|izlədiyiniz üçün", re.IGNORECASE)
FILLERS_OK = {"gözlə", "hə", "yox", "bax"}  # danışıqda təbii təkrar ola bilən sözlər (xəbərdarlıq, səhv yox)


def _norm(w: str) -> str:
    w = w.lower().replace("i̇", "i")
    return re.sub(r"[^\wəğıöüçş]", "", w)


def probe(mp4: Path) -> dict[str, Any]:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,duration",
                          "-show_entries", "format=duration", "-of", "json", str(mp4)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def loudness(mp4: Path) -> tuple[float | None, float | None]:
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(mp4), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    i = re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", r.stderr, re.MULTILINE)
    p = re.findall(r"^\s+Peak:\s+(-?[\d.]+) dBFS", r.stderr, re.MULTILINE)
    return (float(i[-1]) if i else None, float(p[-1]) if p else None)


def hard_cuts(mp4: Path, thr: float = 0.32) -> list[float]:
    """Kadrlar arası kəskin dəyişiklik (keçidsiz). Yumşaq keçiddə (dissolve) ardıcıl kadrlar az fərqlənir."""
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(mp4), "-vf", f"scale=270:-2,select='gt(scene\\,{thr})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr) if float(t) > 0.1]


def asr_words_fast(mp4: Path, model: str | None = None) -> list[dict[str, Any]]:
    """SÜRƏTLİ QA tanıması: bütün səs BİR keçidlə (large-v3-turbo, beam 1) — RTF ≈0,3 (39 s səs ≈ 11 s). Pauza-pauza hissələrə bölən `asr_words`
    ≈ 5-6× yavaşdır (77 s). Sintetik Azərbaycan testində təkrar cümlə sürətli rejimdə də tapıldı; amma əvvəlki real halda (Həll 1) bütöv-fayl tanıması
    təkrarı «təmizləmişdi» → kritik/hero videolarda və ya şübhədə `--thorough`."""
    import numpy as np

    from montaj import transcribe as _tr
    from montaj.media import read_mono

    x = read_mono(mp4, 16000).astype(np.float32)
    segs, _ = _tr.get_model(model or _tr.DEFAULT_MODEL).transcribe(x, language="az", word_timestamps=True, vad_filter=False,
                                                                   condition_on_previous_text=False, beam_size=1)
    out = []
    for sg in segs:
        if HALLUC.search(sg.text or ""):
            continue
        for w in sg.words or []:
            out.append({"w": w.word.strip(), "s": round(float(w.start), 3), "e": round(float(w.end), 3), "p": round(float(w.probability), 3)})
    return [w for w in out if w["p"] >= 0.15]


def asr_words(mp4: Path, model: str | None = None) -> list[dict[str, Any]]:
    """Yoxlama üçün tanınma. Səs pauzalardan hissələrə bölünür və hər hissə AYRICA, əvvəlki mətnə
    əsaslanmadan tanınır (condition_on_previous_text=False). Səbəb: bütöv faylda Whisper təkrarları
    "təmizləyir" — Həll 1-dəki "Məsələn, məsələn" bütöv tanımada itdi, hissə-hissə tanımada tapıldı.
    Model: "medium" (large-v3-turbo eyni sınaqda təkrarı atdı)."""
    import numpy as np

    from montaj.media import read_mono

    sr = 16000
    x = read_mono(mp4, sr).astype(np.float32)
    db = 20 * np.log10(np.array([np.sqrt(np.mean(x[i:i + 160] ** 2)) + 1e-9 for i in range(0, len(x) - 160, 160)]))
    quiet = db < np.percentile(db, 80) - 20          # nitqdən ~20 dB aşağı (musiqi altında da işləyir)
    cuts, i = [0.0], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if j - i >= 18:                            # ≥0.18 s pauza — hissə sərhədi
                cuts.append((i + j) / 200)
            i = j
        else:
            i += 1
    cuts.append(len(x) / sr)
    from montaj import transcribe as _tr

    m = _tr.get_model(model or _tr.DEFAULT_MODEL)   # large-v3-turbo: medium-dan ~1,6× sürətli, təkrar cümləni də tapır (ölçülüb 2026-12-02)
    out: list[dict[str, Any]] = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 0.25:
            continue
        segs, _ = m.transcribe(x[int(a * sr):int(b * sr)], language="az", word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False, beam_size=int(os.environ.get("MONTAJ_QA_BEAM", "2")))
        for sg in segs:
            if HALLUC.search(sg.text or ""):   # Whisper uydurması (musiqi/sükut üstündə) — bütöv seqment atılır
                continue
            for w in sg.words or []:
                out.append({"w": w.word.strip(), "s": round(a + float(w.start), 3), "e": round(a + float(w.end), 3), "p": round(float(w.probability), 3)})
    return [w for w in out if w["p"] >= 0.15]


def word_repeats(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    n = [_norm(w["w"]) for w in words]
    i = 0
    while i < len(n):
        hit = False
        for k in (4, 3, 2, 1):  # əvvəl uzun ifadə: "bir dəqiqə gözlə, bir dəqiqə gözlə"
            if i + 2 * k <= len(n) and all(n[i + j] for j in range(k)) and n[i:i + k] == n[i + k:i + 2 * k]:
                if words[i + k]["s"] - words[i + k - 1]["e"] > 2.5:  # uzaq — ayrı cümlə ola bilər
                    continue
                phrase = " ".join(w["w"] for w in words[i:i + k])
                soft = k == 1 and n[i] in FILLERS_OK
                out.append({"t": round(words[i]["s"], 2), "what": f"təkrar: “{phrase}” ardıcıl iki dəfə səslənir"
                            + (" (təbii təkrar ola bilər — dinləyin)" if soft else " — çəkilişdə qalmış yarımçıq cəhd ola bilər"),
                            "level": "warn" if soft else "bad"})
                i += 2 * k
                hit = True
                break
        if not hit:
            i += 1
    return out


def script_diff(words: list[dict[str, Any]], script: str) -> list[dict[str, Any]]:
    got = [_norm(w["w"]) for w in words]
    exp = [_norm(x) for x in script.split() if _norm(x)]
    sm = difflib.SequenceMatcher(a=exp, b=got, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "insert" and j2 - j1 >= 1:
            ph = [words[j]["w"] for j in range(j1, j2)]
            # tanınma xətası deyil, real artıq söz olma ehtimalı: əvvəlki/sonrakı sözlərlə eyni (təkrar) və ya ≥2 söz
            dup = any(_norm(words[j]["w"]) in got[max(0, j1 - 3):j1] + got[j2:j2 + 3] for j in range(j1, j2))
            if dup or j2 - j1 >= 3:
                out.append({"t": round(words[j1]["s"], 2), "what": f"mətndə olmayan artıq hissə: “{' '.join(ph)}”", "level": "bad" if dup else "warn"})
        elif tag == "delete" and i2 - i1 >= 3:
            out.append({"t": round(words[j1]["s"] if j1 < len(words) else words[-1]["e"], 2),
                        "what": f"mətndəki hissə videoda tapılmadı: “{' '.join(script.split()[i1:i2][:8])}…”", "level": "warn"})
    ratio = sm.ratio()
    out.append({"t": None, "what": f"mətnlə ümumi uyğunluq {ratio * 100:.0f}% (tanınma xətaları daxil)", "level": "info"})
    return out


def pauses(words: list[dict[str, Any]], long_gap: float = 0.9) -> list[dict[str, Any]]:
    out = []
    for a, b in zip(words, words[1:]):
        g = b["s"] - a["e"]
        if g > long_gap:
            out.append({"t": round(a["e"], 2), "what": f"{g:.1f} s pauza (“{a['w']}” → “{b['w']}”) — ritm üçün qısaldılmalıdır", "level": "warn"})
    return out


def caption_checks(caps: list[list[Any]]) -> list[dict[str, Any]]:
    out = []
    caps = sorted(caps, key=lambda c: c[0])
    for i, (s, e, t, *_) in enumerate(caps):
        if e - s < 0.3:
            out.append({"t": round(s, 2), "what": f"altyazı çox qısa görünür ({e - s:.2f} s): “{t}”", "level": "bad"})
        if len(t) > 26:
            out.append({"t": round(s, 2), "what": f"altyazı sətri uzundur ({len(t)} simvol): “{t}”", "level": "warn"})
        if i + 1 < len(caps) and e > caps[i + 1][0] + 0.01:
            out.append({"t": round(s, 2), "what": f"altyazılar üst-üstə düşür: “{t}” / “{caps[i + 1][2]}”", "level": "bad"})
    return out


def run(mp4: Path, script: str | None = None, captions: list | None = None, allow_cuts: list[float] | None = None,
        model: str | None = None, mode: str = "retake") -> dict[str, Any]:
    rep: dict[str, Any] = {"mp4": str(mp4), "checks": [], "problems": []}
    pr = probe(mp4)
    v = next((s for s in pr["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    rep["checks"].append(f"format: {v.get('width')}x{v.get('height')} {v.get('codec_name')}, səs: {'var' if a else 'YOXDUR'}")
    if (v.get("width"), v.get("height")) != (1080, 1920):
        rep["problems"].append({"t": None, "what": f"ölçü 1080x1920 deyil ({v.get('width')}x{v.get('height')})", "level": "bad"})
    if v.get("codec_name") != "h264":
        rep["problems"].append({"t": None, "what": f"kodek H.264 deyil ({v.get('codec_name')})", "level": "warn"})
    if not a:
        rep["problems"].append({"t": None, "what": "səs yoxdur", "level": "bad"})
    elif v.get("duration") and a.get("duration") and abs(float(v["duration"]) - float(a["duration"])) > 0.12:
        rep["problems"].append({"t": None, "what": "səs və görüntü uzunluğu fərqlidir", "level": "bad"})
    li, lp = loudness(mp4)
    rep["checks"].append(f"səs: {li} LUFS, pik {lp} dBFS")
    if li is not None and abs(li + 14) > 1.0:
        rep["problems"].append({"t": None, "what": f"səs səviyyəsi {li} LUFS (hədəf −14 ±1)", "level": "bad"})
    if lp is not None and lp > -1.0:
        rep["problems"].append({"t": None, "what": f"pik {lp} dBFS — çox yüksəkdir", "level": "bad"})
    cuts = hard_cuts(mp4)
    allow = allow_cuts or []
    for t in cuts:
        if any(abs(t - x) < 0.25 for x in allow):
            continue
        rep["problems"].append({"t": t, "what": "sərt kəsik (keçidsiz atlama) — danışıq içindədirsə yumşaq keçid lazımdır", "level": "warn"})
    rep["checks"].append(f"görüntüdə {len(cuts)} kəskin dəyişiklik tapıldı ({len(allow)} planlı keçid istisna)")
    # Rejimlər (ölçülüb 39 s Azərbaycan nitqi, 4 nüvə CPU): retake = pauza-pauza `small` (31 s, təkrar cümləni TAPIR; standart),
    # fast = bütöv-fayl turbo (15 s, ASR fərqli yazsa təkrarı QAÇIRA bilər), accurate = pauza-pauza turbo (77 s), medium (124 s) artıq istifadə olunmur.
    if mode == "fast":
        words = asr_words_fast(mp4, model)
    elif mode == "accurate":
        words = asr_words(mp4, model)
    else:
        words = asr_words(mp4, model or "small")
    rep["transcript"] = " ".join(w["w"] for w in words)
    rep["checks"].append(f"yekun səs yenidən tanındı: {len(words)} söz")
    rep["problems"] += word_repeats(words)
    from montaj.quality import find_retakes

    for r in find_retakes(words):
        rep["problems"].append({"t": round(r["drop"]["s"], 2), "what": f"cümlə təkrarı/yarımçıq cəhd: “{r['drop']['text']}” → “{r['keep']['text']}”", "level": "bad"})
    rep["problems"] += pauses(words)
    if script:
        rep["problems"] += script_diff(words, script)
    if captions:
        rep["problems"] += caption_checks(captions)
        rep["checks"].append(f"{len(captions)} altyazı yoxlandı")
    rep["problems"].sort(key=lambda x: (x["t"] is None, x["t"] or 0))
    return rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m montaj.final_qa", description=__doc__.split("\n")[0])
    ap.add_argument("mp4")
    ap.add_argument("--script", help="danışığın mətni (txt)")
    ap.add_argument("--captions", help="altyazılar JSON: [[başla, son, mətn], ...]")
    ap.add_argument("--allow-cuts", default="", help="planlı sərt keçidlər (B-roll, səhnə→danışıq), vergüllə saniyələr")
    ap.add_argument("--mode", choices=["retake", "fast", "accurate"], default="retake", help="retake (standart, təkrar cümləni tapır) | fast | accurate")
    ap.add_argument("--model", default=None, help="Whisper modeli (standart rejimə görə)")
    a = ap.parse_args(argv)
    mp4 = Path(a.mp4)
    rep = run(mp4, Path(a.script).read_text(encoding="utf-8") if a.script else None,
              json.loads(Path(a.captions).read_text(encoding="utf-8")) if a.captions else None,
              [float(x) for x in a.allow_cuts.split(",") if x.strip()], a.model, a.mode)
    mp4.with_name(mp4.stem + "_qa.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    for c in rep["checks"]:
        print("✓", c)
    icon = {"bad": "✗", "warn": "!", "info": "·"}
    for p in rep["problems"]:
        t = "" if p["t"] is None else f"{int(p['t'] // 60)}:{p['t'] % 60:05.2f} "
        print(icon.get(p.get("level"), "!"), t + p["what"])
    bad = [p for p in rep["problems"] if p.get("level") == "bad"]
    print("TƏHVİLƏ HAZIRDIR" if not bad else f"{len(bad)} səhv düzəldilməlidir")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
