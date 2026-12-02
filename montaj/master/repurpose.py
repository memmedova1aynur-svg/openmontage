"""İstifadə edilməmiş materialın analizi (Content Repurposing).

Nə edir (real, yoxlanıla bilən):
  * `unused_ranges` — mənbə video minus montajda işlənmiş hissələr;
  * transkriptə görə söz-işarə təsnifatı (bloopers, BTS, ekspert söhbəti…) — HEURİSTİKA, `confidence: "heuristic"`;
  * `loud_nonspeech` — danışıq olmayan, amma yüksək səsli hissələr (gülüş/reaksiya NAMİZƏDİ — dinləmək lazımdır);
  * məxfilik işarələri (`private_flag`) — belə hissələr heç vaxt ictimai kontentə təklif olunmur;
  * `sheet` — namizədlərdən kontakt şəkli (agent baxıb vizual kateqoriyanı təyin edir).
Nə edə BİLMİR: kadrın məzmununu özü tanımır (Before&After, Day in My Life, Showreel və s. vizual qərardır) —
bunlar `needs_review` olaraq qalır; agent kontakt şəklinə baxıb `category`-ni doldurur.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

CATEGORIES = ["Funny Moments", "Bloopers", "Behind the Scenes", "Creative Director at Work", "Expert Conversations",
              "Cinematic B-roll", "Client Experience", "Before & After", "Day in My Life", "Agency Showreel",
              "Personal Brand Content"]
# təhvil qovluğu (handoff.FOLDERS açarı) — kateqoriya → qovluq
FOLDER_OF = {"Funny Moments": "04", "Bloopers": "04", "Behind the Scenes": "04", "Personal Brand Content": "05",
             "Creative Director at Work": "06", "Agency Showreel": "06", "Client Experience": "06",
             "Expert Conversations": "06", "Cinematic B-roll": "07", "Before & After": "08", "Day in My Life": "05"}

CUES = {
    "Bloopers": r"\b(bağışlay\w*|yenid?ən başla\w*|səhv oldu|səhv dedim|dayan\w*|təkrar edim|alınmad\w*|yenə cəhd)\b",
    "Funny Moments": r"\b(ha ?ha|gülmə\w*|gülürəm|gülməli|zarafat\w*|dayana bilmir\w*)\b",
    "Behind the Scenes": r"\b(kamera\w*|mikrofon\w*|işıq\w*|çəkir\w*|çəkiliş\w*|hazırsan\w*|başlay[ae]q|motor)\b",
    "Creative Director at Work": r"\b(konsept\w*|ideya\w*|referans\w*|kadr\w*|montaj\w*|storyboard\w*|brend\w*)\b",
    "Expert Conversations": r"\b(məsləhət\w*|tövsiyə\w*|çox vacib\w*|əsas səbəb\w*|təcrübə\w*|nəticə\w*)\b",
    "Client Experience": r"\b(müştəri\w*|təşəkkür\w*|razı qal\w*|nəticə əldə|rəy\w*)\b",
}
PRIVATE = re.compile(r"(məxfi|paylaşma|yazma\b|çəkmə\b|kəsin|bunu kəs|off the record|\+?\d[\d\s\-]{8,}|@\w{3,}|\b\w+@\w+\.\w+)", re.IGNORECASE)


def unused_ranges(duration: float, used: list[tuple[float, float]], min_len: float = 2.0, pad: float = 0.1
                  ) -> list[tuple[float, float]]:
    """[0, duration] minus `used`; `min_len`-dən qısa boşluqlar atılır, sərhədlərə `pad` qədər ehtiyat verilir."""
    cur, out = 0.0, []
    for s, e in sorted((max(0.0, a), min(duration, b)) for a, b in used if b > a):
        if s - cur >= min_len + 2 * pad:
            out.append((round(cur + pad, 3), round(s - pad, 3)))
        cur = max(cur, e)
    if duration - cur >= min_len + 2 * pad:
        out.append((round(cur + pad, 3), round(duration - pad, 3)))
    return out


def words_in(words: list[dict[str, Any]], s: float, e: float) -> list[dict[str, Any]]:
    return [w for w in words if w["s"] >= s - 0.02 and w["e"] <= e + 0.05]


def classify(text: str, has_speech: bool) -> tuple[str | None, str, bool]:
    """(kateqoriya | None, etibar, məxfi?) — yalnız söz işarələrinə görə; əmin deyilsə kateqoriya None."""
    private = bool(PRIVATE.search(text))
    for cat in ("Bloopers", "Funny Moments", "Behind the Scenes", "Client Experience", "Creative Director at Work",
                "Expert Conversations"):
        if re.search(CUES[cat], text, re.IGNORECASE):
            return cat, "heuristic", private
    if not has_speech:
        return None, "needs_review", private  # danışıqsız hissə: B-roll/Day in My Life/Before&After — vizual qərar
    return None, "needs_review", private


def loud_nonspeech(wav: Any, sr: int, words: list[dict[str, Any]], min_dur: float = 0.4, max_dur: float = 5.0,
                   win: float = 0.1) -> list[tuple[float, float]]:
    """Danışıq sözləri olmayan, amma səs səviyyəsi danışıq medianının 0.5-ni keçən hissələr (gülüş/alqış NAMİZƏDİ)."""
    import numpy as np

    x = np.asarray(wav, dtype=np.float32)
    n = max(1, int(sr * win))
    k = len(x) // n
    if k < 3:
        return []
    rms = np.sqrt((x[: k * n].reshape(k, n) ** 2).mean(axis=1))
    speech = np.zeros(k, dtype=bool)
    for w in words:
        speech[int(w["s"] / win): int(w["e"] / win) + 1] = True
    ref = float(np.median(rms[speech])) if speech.any() else float(np.percentile(rms, 90))
    loud = (rms > 0.5 * ref) & (~speech) & (rms > 1e-3)
    out, i = [], 0
    while i < k:
        if loud[i]:
            j = i
            while j < k and loud[j]:
                j += 1
            if min_dur <= (j - i) * win <= max_dur:
                out.append((round(i * win, 2), round(j * win, 2)))
            i = j
        else:
            i += 1
    return out


def decode_mono(path: Path, sr: int = 16000) -> Any:
    import numpy as np

    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=False)
    return np.frombuffer(p.stdout, dtype=np.float32) if p.returncode == 0 else np.zeros(0, dtype=np.float32)


def scan_media(m: dict[str, Any], src: Path, words: list[dict[str, Any]], used: list[tuple[float, float]],
               use_audio: bool = True) -> list[dict[str, Any]]:
    """Bir media faylın istifadə olunmamış namizədləri."""
    dur = float(m.get("duration") or 0)
    cands: list[dict[str, Any]] = []
    for s, e in unused_ranges(dur, used):
        ws = words_in(words, s, e)
        text = " ".join(w["w"] for w in ws)
        cat, conf, priv = classify(text, bool(ws))
        cands.append({"media": m["id"], "s": s, "e": e, "dur": round(e - s, 2), "text": text[:400], "category": cat,
                      "confidence": conf, "private_flag": priv, "kind": "unused"})
    if use_audio and m.get("hasAudio") and src.is_file():
        sr = 16000
        for s, e in loud_nonspeech(decode_mono(src, sr), sr, words):
            if any(a <= s and e <= b for a, b in used):
                continue  # montajda artıq işlənib
            cands.append({"media": m["id"], "s": max(0.0, s - 1.0), "e": min(dur, e + 1.0), "dur": round(e - s + 2, 2),
                          "text": "", "category": "Funny Moments", "confidence": "audio_candidate",
                          "private_flag": False, "kind": "loud_nonspeech",
                          "note": "yüksək səsli, danışıqsız hissə — gülüş/reaksiya ola bilər; DİNLƏ, sonra seç"})
    for i, c in enumerate(cands, 1):
        c["id"] = f"{m['id']}-{i:02d}"
        c["decision"] = None  # agent doldurur: {"category", "use": true/false, "reason"}
    return cands


def sheet(src: Path, cands: list[dict[str, Any]], out: Path, cols: int = 4) -> Path:
    """Namizədlərin orta kadrlarından kontakt şəkli (agent baxıb vizual kateqoriyanı təyin edir)."""
    tmp = out.parent / (out.stem + "_frames")
    tmp.mkdir(parents=True, exist_ok=True)
    files = []
    for i, c in enumerate(cands[:24], 1):
        f = tmp / f"{i:02d}.jpg"
        t = (c["s"] + c["e"]) / 2
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1",
                        "-vf", f"scale=270:-2,drawtext=text='{i} {c['dur']}s':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6",
                        str(f)], capture_output=True, check=False)
        if f.is_file():
            files.append(f)
    if not files:
        raise RuntimeError("kadr çıxarıla bilmədi")
    inp = [x for f in files for x in ("-i", str(f))]
    layout = "|".join(f"{(i % cols) * 270}_{(i // cols) * 480}" for i in range(len(files)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex",
                    f"xstack=inputs={len(files)}:layout={layout}:fill=black", "-frames:v", "1", str(out)], capture_output=True, check=False)
    if not out.is_file():  # xstack alınmasa — ilk kadrı ver
        files[0].replace(out)
    return out
