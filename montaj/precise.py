"""Dəqiq montaj mühərriki: söz sərhədləri, fasilə kəsimi, kafe səsi, kadraj, altyazı.

Niyə: energi həddi ilə kəsim söz sonlarını (x, s, ş, f kimi zəif samitləri) qırır və
sözlər arasındakı kafe səsini saxlayır. Burada hər söz MMS (wav2vec2, 1100+ dil, Azərbaycan
dili daxil) ilə səsə məcburi hizalanır, söz sonu səsin özü sönənə qədər qorunur, sözlərdən
kənar hər şey ya kəsilir, ya da susdurulur.

Addımlar (hamısı avtomatik, hər videoda eyni):
  1. Mətn:     faster-whisper large-v3-turbo (+ müştəri lüğəti, `az_fix.json` düzəlişləri);
               `--mms-check` → Meta MMS-1b-all (azj-script_latin) ikinci transkript, fərqlər hesabatda.
  2. Hizalama: MMS forced aligner → hər sözün dəqiq başlanğıc/sonu (20 ms).
  3. Qoruma:   söz sonu enerji + yüksək tezlik (sürtünən samit) sönənə qədər uzadılır (≤150 ms) + 60 ms ehtiyat;
               söz başlanğıcı geriyə ≤120 ms + 40 ms.
  4. Kəsim:    qorunan sözlər arası boşluq ≥ 0.10 s → kəsilir (kadr sərhədinə yuvarlaqlaşdırılır,
               həmişə səs tərəfə — söz heç vaxt qısalmır). Daha qısa boşluq → −24 dB susdurma (kafe səsi gedir).
  5. Nəzarət:  Silero VAD — kəsilən hissədə hizalanmamış SƏSLİ danışıq varsa (whisper sözü buraxıb) kəsilmir,
               `review` siyahısına düşür; səssiz (nəfəs, kafe səsi) isə kəsilir.
  6. Səs:      DeepFilterNet (20 dB, 2–8 kHz itkisi yoxlanır) + iki keçidli −14 LUFS / −1.5 dBTP.
  7. Kadraj:   üz → baş mərkəzdə; kamera əyriliyi fondakı şaquli xətlərdən düzəldilir (≤4°);
               göz xətti kadrın 33–42 %-ində (başın üstündə başlıq üçün yer);
               yaxınlaşma ≤1.15x və yalnız lazım olanda.
  8. Altyazı:  sabit üslub — Montserrat Bold, eni 1080 üçün 54 px (en × 0.05), ≤2 sətir, sətirdə ≤26 hərf,
               ağ + yumşaq kölgə; yeri sinədə: çənənin 8 %-i altı, 58–72 % arası, üzə heç vaxt düşmür.
               Vaxtlar hizalanmış sözlərdən gəlir (dəqiq sinxron).

İstifadə:
  python -m montaj.precise SRC OUT [--subs] [--frame] [--title "1-ci sətir|2-ci sətir"] [--cut 0:1.5 ...]
          [--text duzelis.txt] [--no-cut] [--keep 3.2:4.0 ...]
  Hesabat: OUT.json (kəsimlər, review, altyazı blokları).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

FPS_DEFAULT = 30
SR = 48000
ALIGN_REPO = "MahmoudAshraf/mms-300m-1130-forced-aligner"
MMS_ASR_REPO = "facebook/mms-1b-all"
FONT_DIR = "/root/montaj-data/fonts"
FIX_FILE = Path(__file__).with_name("az_fix.json")

# ---------------------------------------------------------------- köməkçilər


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(src: Path) -> dict:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", str(src)])
    j = json.loads(out)
    s = j["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    return {"w": s["width"], "h": s["height"], "fps": round(num / den), "dur": float(j["format"]["duration"])}


def read_audio(src: Path, sr: int) -> np.ndarray:
    raw = subprocess.check_output(["ffmpeg", "-v", "quiet", "-i", str(src), "-vn", "-ac", "1", "-ar", str(sr),
                                   "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32).copy()


def envelopes(a16: np.ndarray):
    """10 ms addımla: ümumi səviyyə (dB) və 3 kHz+ zolaq səviyyəsi (dB)."""
    hop, win = 160, 320
    n = max(1, (len(a16) - win) // hop)
    fr = np.lib.stride_tricks.sliding_window_view(a16, win)[::hop][:n]
    lvl = 10 * np.log10((fr ** 2).mean(1) + 1e-12)
    spec = np.abs(np.fft.rfft(fr * np.hanning(win), axis=1)) ** 2
    f = np.fft.rfftfreq(win, 1 / 16000)
    hf = 10 * np.log10(spec[:, f > 3000].sum(1) + 1e-12)
    return lvl, hf


# ---------------------------------------------------------------- mətn


def load_fixes() -> dict[str, str]:
    if FIX_FILE.is_file():
        return json.loads(FIX_FILE.read_text(encoding="utf-8"))
    return {}


def apply_fixes(word: str, fixes: dict[str, str]) -> str:
    core = re.sub(r"[^\wəğıöüşçİÖÜŞÇĞƏ'-]", "", word)
    low = core.lower()
    if low in fixes:
        rep = fixes[low]
        if core[:1].isupper():
            rep = rep[:1].upper() + rep[1:]
        return word.replace(core, rep)
    return word


def transcribe_words(src: Path, dur: float, hotwords: str | None = None) -> list[dict]:
    from montaj.transcribe import transcribe
    r = transcribe(src, 0.0, dur, hotwords=hotwords)
    fixes = load_fixes()
    return [{"w": apply_fixes(w["w"].strip(), fixes), "s": w["s"], "e": w["e"]} for w in r["words"] if w["w"].strip()]


def mms_transcribe(a16: np.ndarray) -> str:
    """Meta MMS-1b-all (Azərbaycan adapteri azj-script_latin) — whisperdən asılı olmayan ikinci rəy.
    CTC modelidir: "İzlədiyiniz üçün təşəkkürlər" kimi uydurma cümlə yazmır, amma durğu işarəsi qoymur."""
    import importlib.util as iu
    import torch
    _fs = iu.find_spec
    iu.find_spec = lambda n, *a, **k: None if n.split(".")[0] == "torchvision" else _fs(n, *a, **k)
    try:
        from transformers import AutoProcessor, Wav2Vec2ForCTC
    finally:
        iu.find_spec = _fs
    proc = AutoProcessor.from_pretrained(MMS_ASR_REPO, target_lang="azj-script_latin")
    model = Wav2Vec2ForCTC.from_pretrained(MMS_ASR_REPO, target_lang="azj-script_latin",
                                           ignore_mismatched_sizes=True).eval()
    out, step = [], 16000 * 20
    with torch.inference_mode():
        for i in range(0, len(a16), step):
            seg = a16[i:i + step]
            if len(seg) < 1600:
                continue
            lg = model(**proc(seg, sampling_rate=16000, return_tensors="pt")).logits
            out.append(proc.decode(lg[0].argmax(-1)))
    return " ".join(" ".join(out).split())


# ---------------------------------------------------------------- hizalama

_AZ = str.maketrans({"ə": "e", "Ə": "e", "ı": "i", "I": "i", "İ": "i", "ö": "o", "Ö": "o", "ü": "u", "Ü": "u",
                     "ş": "s", "Ş": "s", "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g"})
_NUM = {"0": "sifir", "1": "bir", "2": "iki", "3": "uc", "4": "dord", "5": "bes", "6": "alti", "7": "yeddi",
        "8": "sekkiz", "9": "doqquz"}


def romanize(w: str, vocab: dict) -> str:
    w = w.translate(_AZ).lower()
    w = "".join(_NUM.get(c, c) for c in w)
    return "".join(c for c in w if c in vocab and c != "'")


def align(a16: np.ndarray, words: list[dict]) -> list[dict]:
    """Hər sözə MMS hizalaması ilə dəqiq s/e verir (whisper vaxtları yalnız ehtiyat üçün)."""
    import torch
    import torchaudio.functional as F
    # quraşdırılmış torchvision torch ilə uyğun deyil; transformers-ə onu görünməz edirik (bizə lazım deyil)
    import importlib.util as iu
    _fs = iu.find_spec
    iu.find_spec = lambda n, *a, **k: None if n.split(".")[0] == "torchvision" else _fs(n, *a, **k)
    try:
        from transformers import Wav2Vec2ForCTC
    finally:
        iu.find_spec = _fs

    from huggingface_hub import snapshot_download
    path = snapshot_download(ALIGN_REPO)
    vocab = json.load(open(Path(path) / "vocab.json"))
    model = Wav2Vec2ForCTC.from_pretrained(path).eval()
    x = torch.from_numpy(a16).float()
    x = (x - x.mean()) / (x.std() + 1e-7)
    # uzun səs üçün 30 s pəncərələr (1 s örtüşmə), emissiyalar birləşdirilir
    chunk, ov = 16000 * 30, 16000
    ems = []
    with torch.inference_mode():
        i = 0
        while i < len(x):
            seg = x[max(0, i - ov): i + chunk]
            lg = torch.log_softmax(model(seg[None]).logits, -1)[0]
            drop = 0 if i == 0 else int(round(ov / 320))
            ems.append(lg[drop:])
            i += chunk
    em = torch.cat(ems)[None]
    stride = len(a16) / 16000 / em.shape[1]
    toks, lens = [], []
    for w in words:
        r = romanize(w["w"], vocab)
        lens.append(len(r))
        toks += [vocab[c] for c in r]
    if not toks:
        return words
    al, sc = F.forced_align(em, torch.tensor([toks], dtype=torch.int32), blank=0)
    spans = F.merge_tokens(al[0], sc[0].exp())
    out, k = [], 0
    for w, n in zip(words, lens):
        if n == 0:
            out.append(dict(w, s=w["s"], e=w["e"], conf=0.0))
            continue
        sp = spans[k:k + n]
        k += n
        out.append(dict(w, s=round(sp[0].start * stride, 3), e=round(sp[-1].end * stride, 3),
                        conf=round(float(np.mean([s.score for s in sp])), 3)))
    return out


# ---------------------------------------------------------------- kəsim planı


def vad_speech(a16: np.ndarray) -> list[tuple[float, float]]:
    import torch
    from silero_vad import get_speech_timestamps, load_silero_vad
    m = load_silero_vad()
    ts = get_speech_timestamps(torch.from_numpy(a16), m, sampling_rate=16000, threshold=0.45,
                               min_silence_duration_ms=60, speech_pad_ms=0, return_seconds=True)
    return [(t["start"], t["end"]) for t in ts]


def protect(words: list[dict], lvl: np.ndarray, hf: np.ndarray, dur: float):
    """Hər söz üçün qorunan [s, e]: səs sönənə qədər uzadılır."""
    nf, hnf = np.percentile(lvl, 10), np.percentile(hf, 10)
    act = (lvl > nf + 9) | (hf > hnf + 12)
    n = len(act)
    res = []
    for w in words:
        s, e = w["s"], w["e"]
        j, lim = int(e * 100), min(n, int((e + 0.15) * 100))
        while j < lim and act[j]:
            j += 1
        e2 = max(e + 0.08, j / 100 + 0.07)
        j, lim = int(s * 100), max(0, int((s - 0.12) * 100))
        while j > lim and act[j - 1]:
            j -= 1
        s2 = min(s - 0.07, j / 100 - 0.05)
        res.append((max(0.0, s2), min(dur, e2)))
    return res


def _norm(w):
    return re.sub(r"[^a-z]", "", w.translate(_AZ).lower())


def retakes(words, prot, n=4, window=30):
    """Təkrar çəkilmiş hissələr: eyni ≥4 söz ardıcıllığı yenidən deyilirsə, əvvəlki cəhd (yenisinə qədər) atılır."""
    nw = [_norm(w["w"]) for w in words]
    cuts, i = [], 0
    while i < len(words) - n:
        found = None
        for j in range(i + 1, min(len(words) - n + 1, i + window)):
            if nw[i:i + n] == nw[j:j + n] and all(nw[i:i + n]):
                found = j
        if found is not None:
            cuts.append((prot[i][0], prot[found][0], " ".join(w["w"] for w in words[i:found])))
            i = found
        else:
            i += 1
    return cuts


def voiced_frac(a16, a, b):
    """Boşluqda səsli (tonal, 50–400 Hz) kadrların payı. Nəfəs/kafe səsi ≈ 0, danışıq ≥ 0.3."""
    x = a16[int(a * 16000):int(b * 16000)]
    v = []
    for i in range(0, len(x) - 640, 320):
        f = x[i:i + 640] - x[i:i + 640].mean()
        e = (f ** 2).sum()
        if e < 1e-6:
            v.append(0.0)
            continue
        ac = np.correlate(f, f, "full")[639:] / e
        v.append(ac[40:320].max())
    return float((np.array(v) > 0.5).mean()) if v else 0.0


def plan(words, prot, speech, dur, fps, min_gap=0.10, extra_cut=(), extra_keep=(), a16=None):
    """Saxlanacaq kadr aralıqları + susdurulacaq qısa boşluqlar + nəzarət siyahısı."""
    isl = []
    for s, e in sorted(prot):
        if isl and s <= isl[-1][1]:
            isl[-1][1] = max(isl[-1][1], e)
        else:
            isl.append([s, e])
    gaps = []
    t = 0.0
    for s, e in isl:
        gaps.append((t, s))
        t = e
    gaps.append((t, dur))
    cuts, mutes, review = [], [], []
    for g0, g1 in gaps:
        if g1 - g0 <= 0:
            continue
        # hizalanmamış danışıq? (whisper sözü buraxıbsa kəsmə)
        sp = sum(max(0, min(g1, b) - max(g0, a)) for a, b in speech)
        if sp > 0.25 and g1 - g0 > 0.3 and (a16 is None or voiced_frac(a16, g0, g1) >= 0.25):
            review.append({"from": round(g0, 2), "to": round(g1, 2), "speech": round(sp, 2)})
            continue
        if g1 - g0 >= min_gap:
            cuts.append((g0, g1))
        else:
            mutes.append((g0, g1))
    for a, b in extra_cut:
        cuts.append((a, b))
    cuts = sorted(cuts)
    for a, b in extra_keep:  # əl ilə saxla
        new = []
        for c0, c1 in cuts:
            if c1 <= a or c0 >= b:
                new.append((c0, c1))
            else:
                if c0 < a:
                    new.append((c0, a))
                if c1 > b:
                    new.append((b, c1))
        cuts = new
    merged = []
    for s, e in cuts:
        if merged and s <= merged[-1][1] + 1 / fps:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    review = [r for r in review if not any(a <= r["from"] + 0.05 and r["to"] - 0.05 <= b for a, b in merged)]
    # kəsim kadr daxilində: başlanğıc yuxarı, son aşağı yuvarlanır → saxlanan səs heç vaxt qısalmır
    keep, t = [], 0
    nf = int(round(dur * fps))
    for s, e in merged:
        a, b = int(np.ceil(s * fps - 1e-6)), int(np.floor(e * fps + 1e-6))
        if b - a < 2:
            continue
        keep.append((t, a))
        t = b
    keep.append((t, nf))
    keep = [(a, b) for a, b in keep if b - a >= 2]
    return keep, merged, mutes, review


# ---------------------------------------------------------------- səs


def clean_audio(src: Path, mutes, atten=20.0):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from montaj import voiceclean as vc
    x = vc._read(src)
    y = vc.enhance(x, atten)
    g = np.clip(vc._speech_rms(x, y) / max(vc._speech_rms(y, y), 1e-7), 0.7, 1.6)
    y = y * g
    gain = np.ones(len(y), np.float32)
    low, ramp = 10 ** (-24 / 20), int(0.012 * SR)
    for a, b in mutes:
        i0, i1 = max(0, int(a * SR)), min(len(y), int(b * SR))  # fayl sərhədini keçməsin
        if i1 - i0 <= 2 * ramp:
            continue
        gain[i0 + ramp:i1 - ramp] = low
        gain[i0:i0 + ramp] = np.linspace(1, low, ramp)
        gain[i1 - ramp:i1] = np.linspace(low, 1, ramp)
    return np.clip(y * gain, -0.99, 0.99).astype(np.float32)


# ---------------------------------------------------------------- kadraj


def camera_tilt(src: Path, info: dict) -> float:
    """Fondakı şaquli xətlərdən (pəncərə, qapı, divar) kameranın əyilmə bucağı. ≤0.7° → 0."""
    import cv2
    from montaj.reframe import sample_frames
    devs = []
    for _, rgb in sample_frames(src, 0, info["dur"], step=max(1.0, info["dur"] / 8), width=720):
        g = cv2.Canny(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), 60, 160)
        h = g.shape[0]
        ls = cv2.HoughLinesP(g, 1, np.pi / 720, 80, minLineLength=int(h * 0.15), maxLineGap=8)
        for x1, y1, x2, y2 in (ls.reshape(-1, 4) if ls is not None else []):
            a = np.degrees(np.arctan2(x2 - x1, y2 - y1))
            a = (a + 90) % 180 - 90
            if abs(a) < 8:
                devs += [a] * int(np.hypot(x2 - x1, y2 - y1) // 20)
    if len(devs) < 10:
        return 0.0
    a = float(np.median(devs))
    return float(np.clip(a, -4, 4)) if abs(a) > 0.7 else 0.0


def framing(src: Path, info: dict, out_w=1080, out_h=1920, apply=True):
    """Üz mərkəzdə, göz xətti düz. ffmpeg vf zənciri + üz ölçüləri (çıxış koordinatında) qaytarır."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from montaj.reframe import face_model, sample_frames
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
        base_options=BaseOptions(model_asset_path=str(face_model())), min_detection_confidence=0.5))
    rows = []
    for _, rgb in sample_frames(src, 0, info["dur"], step=max(0.5, info["dur"] / 40), width=540):
        ds = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))).detections
        if not ds:
            continue
        d = max(ds, key=lambda d: d.bounding_box.width)
        b, kp = d.bounding_box, d.keypoints
        h, w = rgb.shape[:2]
        rows.append((b.origin_x / w, b.origin_y / h, b.width / w, b.height / h,
                     kp[0].x, kp[0].y, kp[1].x, kp[1].y))
    det.close()
    W, H = info["w"], info["h"]
    if not rows:
        return f"scale={out_w}:{out_h}:flags=lanczos", None
    r = np.median(np.array(rows), 0)
    fx, fy, fw, fh, ex1, ey1, ex2, ey2 = r
    ang = camera_tilt(src, info)  # başın əyilməsi yox, kameranın əyriliyi (fon şaquliləri)
    cx = fx + fw / 2
    if not apply:
        return None, {"top": fy, "bottom": fy + fh, "cx": cx, "angle": round(ang, 2), "zoom": 1.0, "shift": (0, 0)}
    eye_y = (ey1 + ey2) / 2
    # hədəf: baş mərkəzdə; göz xətti 0.30–0.40 arası (kənardadırsa 0.35-ə gətir)
    ty = eye_y if 0.33 <= eye_y <= 0.42 else 0.38  # başın üstündə başlıq üçün yer qalsın
    dx, dy = cx - 0.5, eye_y - ty
    if abs(dx) < 0.02:
        dx = 0.0
    rot_zoom = (abs(np.sin(np.radians(ang))) * (H / W) + np.cos(np.radians(ang))) if ang else 1.0
    # fırlatmadan qalan qara künclər: pəncərə bu kənarlardan içəridə qalmalıdır
    sn = abs(np.sin(np.radians(ang)))
    mx, my = (H / 2 * sn + 2, W / 2 * sn + 2) if ang else (0.0, 0.0)
    z = max(1.0, rot_zoom, W / max(1.0, W - 2 * mx - 2 * abs(dx) * W), H / max(1.0, H - 2 * my - 2 * abs(dy) * H))
    z = float(min(z, 1.15))
    cw, ch = W / z, H / z
    x0 = float(np.clip(cx * W - cw / 2 if dx else (W - cw) / 2, mx, max(mx, W - cw - mx)))
    y0 = float(np.clip(eye_y * H - ty * ch, my, max(my, H - ch - my)))
    vf = []
    if ang:
        vf.append(f"rotate={-np.radians(ang):.5f}:fillcolor=black@0")
    vf.append(f"crop={int(cw)//2*2}:{int(ch)//2*2}:{int(x0)}:{int(y0)}")
    vf.append(f"scale={out_w}:{out_h}:flags=lanczos")
    # üz çıxış koordinatında
    face = {"top": (fy * H - y0) / ch, "bottom": ((fy + fh) * H - y0) / ch, "cx": (cx * W - x0) / cw,
            "angle": round(ang, 2), "zoom": round(z, 3), "shift": (round(dx, 3), round(dy, 3))}
    return ",".join(vf), face


# ---------------------------------------------------------------- altyazı


def map_time(t, keep, fps):
    """Mənbə vaxtı → çıxış vaxtı (kəsilmiş hissədədirsə ən yaxın saxlanan nöqtəyə)."""
    acc = 0.0
    for a, b in keep:
        if t < a / fps:
            return acc
        if t <= b / fps:
            return acc + t - a / fps
        acc += (b - a) / fps
    return acc


SUB_SCALE, SUB_CHARS = 0.068, 20  # altyazı: 1080-də ~73 px, sətirdə ≤20 simvol (istifadəçi: əvvəlki 54 px çox kiçik idi)


def _rebalance(blocks, max_chars, max_lines, short=14):
    """Cümlənin qısa sonu ("var.", "etmək olar.") və blok sonundakı "və" tək qalmasın: söz növbəti bloka keçir."""
    def txt(b):
        return " ".join(x["w"] for x in b)

    for p, b in zip(blocks, blocks[1:]):
        if re.search(r"[.!?…,;:][”\"»]?$", p[-1]["w"]) or b[0]["s"] - p[-1]["e"] > 0.25:
            continue
        moved = False
        while len(p) > 2 and len(wrap(txt([p[-1]] + b), max_chars)) <= max_lines and (
                (not moved and p[-1]["w"].lower() == "və")
                or (len(txt(b)) <= short and not re.search(r"[,;:]$", p[-1]["w"]))):
            b.insert(0, p.pop())
            moved = True


def subtitle_blocks(words, keep, fps, max_chars=SUB_CHARS, max_lines=2):
    blocks, cur = [], []

    def flush():
        if cur:
            blocks.append(list(cur))
            cur.clear()

    for i, w in enumerate(words):
        cand = " ".join(x["w"] for x in cur + [w])
        if cur and len(wrap(cand, max_chars)) > max_lines:  # sətir sayı ilə yoxla (uzunluqla yox)
            flush()
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = nxt["s"] - w["e"] if nxt else 9.0
        if re.search(r"[.!?…][”\"»]?$", w["w"]) or (re.search(r"[,;:]$", w["w"])
                                             and len(" ".join(x["w"] for x in cur)) > (8 if w["w"].endswith(":") else 14)
                                             and not (nxt and re.search(r"[.!?…]$", nxt["w"]))):
            flush()
        elif gap > 0.6 or (gap > 0.25 and len(" ".join(x["w"] for x in cur)) >= 10):  # danışıq pauzası = yeni blok
            flush()
    flush()
    _rebalance(blocks, max_chars, max_lines)
    out = []
    for b in blocks:
        s, e = map_time(b[0]["s"], keep, fps), map_time(b[-1]["e"], keep, fps) + 0.12
        out.append({"s": s, "e": e, "text": " ".join(x["w"] for x in b)})
    for a, b in zip(out, out[1:]):  # boşluq olmasın, üst-üstə düşməsin
        a["e"] = min(max(a["e"], b["s"] - 0.25 if b["s"] - a["e"] < 0.25 else a["e"]), b["s"])
    for i, o in enumerate(out):  # ən az 0.6 s, amma növbəti blokun üstünə çıxmasın
        if o["e"] - o["s"] < 0.6:
            o["e"] = o["s"] + 0.6
        if i + 1 < len(out):
            o["e"] = min(o["e"], out[i + 1]["s"])
    return out


def wrap(text, max_chars=SUB_CHARS):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) == 2 and len(lines[0]) > 1.6 * len(lines[1]) + 4:  # balansla
        ws = text.split()
        best = min(range(1, len(ws)), key=lambda k: abs(len(" ".join(ws[:k])) - len(" ".join(ws[k:]))))
        lines = [" ".join(ws[:best]), " ".join(ws[best:])]
    return lines


TITLE_SIZE, TITLE_BOX = 64, "&H7D57C9&"  # başlıq: brend çəhrayısı #C9577D qutuda ağ qalın yazı (istifadəçi: sadə ağ başlıq oxunmurdu)


def title_card(title, head_top, W, H, ts, t0=0.25, t1=3.2):
    """Yuvarlaq künclü çəhrayı qutu + ağ mətn; qutu başın üstündə, kadrdan çıxmır."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(Path(FONT_DIR) / "montserrat-wght-700.ttf"), TITLE_SIZE)
    lines = title.split("|")
    tw = max(font.getlength(l) for l in lines)
    lh = TITLE_SIZE * 1.22
    px, py, r = 38, 28, 44
    bw, bh = int(tw + 2 * px), int(len(lines) * lh + 2 * py)
    bottom = max(0.17, head_top - 0.10) * H  # qutunun altı örpəyin üstündə (alın ~7 % yuxarıda örpək + boşluq)
    y0 = max(int(0.075 * H), int(bottom - bh))
    x0 = (W - bw) // 2
    w, h = bw, bh
    path = (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")
    fad = "\\fad(220,280)"
    box = (f"Dialogue: 1,{ts(t0)},{ts(t1)},Title,,0,0,0,,{{\\an7\\pos({x0},{y0})\\1c{TITLE_BOX}\\1a&H08&"
           f"\\bord0\\shad0{fad}\\p1}}{path}")
    out = [box]
    for i, l in enumerate(lines):  # hər sətir ayrıca ortalanır
        yc = int(y0 + py + lh * (i + 0.5))
        out.append(f"Dialogue: 2,{ts(t0)},{ts(t1)},Title,,0,0,0,,{{\\an5\\pos({W // 2},{yc}){fad}}}{l}")
    return out


def ass_file(blocks, face, path, W=1080, H=1920, title=None, ranking=None, map_t=None, words=None):
    size = round(W * SUB_SCALE)
    chin = face["bottom"] if face else 0.42
    yc = float(np.clip(chin + 0.08 + 0.04, 0.58, 0.72))  # blokun mərkəzi
    if face and yc - 0.04 < face["bottom"] + 0.02:
        yc = face["bottom"] + 0.06
    head_top = face["top"] if face else 0.2

    def ts(t):
        t = max(0.0, t)
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"

    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Montserrat,{size},&H00FFFFFF,&H00FFFFFF,&H64000000,&H8C000000,-1,0,0,0,100,100,0,0,1,3,3,5,50,50,0,1
Style: Title,Montserrat,{TITLE_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Rank,Montserrat,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev, hide = [], []
    sx, nch = W // 2, SUB_CHARS
    if ranking:  # sıralama qrafikası; ad+nömrə deyilən anlarda altyazı gizlənir
        from montaj import ranking as R
        rev, hide = R.build(R.load(ranking), words, map_t, ts, Path(FONT_DIR) / "montserrat-wght-700.ttf",
                            W, H, head_top=head_top, card_y=yc)
        ev += rev
        _sp = R.load(ranking).get("subs_pos")
        if _sp:  # altyazının yeri (siyahı ilə toqquşmasın deyə)
            sx, yc, nch = int(_sp["x"] * W), _sp["y"], _sp.get("chars", SUB_CHARS)
    for b in blocks:
        if any(b["s"] < e and b["e"] > s for s, e in hide):
            continue
        lines = wrap(b["text"], nch)
        ev.append(f"Dialogue: 0,{ts(b['s'])},{ts(b['e'])},Sub,,0,0,0,,{{\\pos({sx},{int(yc * H)})\\blur1}}"
                  + "\\N".join(lines))
    if title:
        ev += title_card(title, head_top, W, H, ts)
    Path(path).write_text(hdr + "\n".join(ev) + "\n", encoding="utf-8")
    return {"size": size, "y_center": round(yc, 3)}


# ---------------------------------------------------------------- render


def render(src, out, keep, fps, wav, vf_extra, ass, info):
    fc, n = [], len(keep)
    for i, (a, b) in enumerate(keep):
        d = (b - a) / fps
        spf = SR // fps
        fc.append(f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]")
        fi = "afade=t=in:d=0.008," if i > 0 else ""
        fo = f",afade=t=out:st={max(d - 0.008, 0):.4f}:d=0.008" if i < n - 1 else ""
        fc.append(f"[1:a]atrim=start_sample={a * spf}:end_sample={b * spf},asetpts=PTS-STARTPTS,{fi}anull{fo}[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    post = [vf_extra] if vf_extra else []
    if ass:
        post.append(f"subtitles={ass}:fontsdir={FONT_DIR}")
    fc.append(f"[vc]{','.join(post) if post else 'null'}[v]")
    fc.append("[ac]pan=stereo|c0=c0|c1=c0[a]")
    tmp = str(out) + ".tmp.mkv"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(wav), "-filter_complex", ";".join(fc),
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
         "-pix_fmt", "yuv420p", "-r", str(fps), "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-c:a", "pcm_s16le", tmp])
    m = subprocess.run(["ffmpeg", "-v", "info", "-i", tmp, "-vn", "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}"
          f":measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af",
         ln + ",aresample=48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    os.remove(tmp)


# ---------------------------------------------------------------- əsas


def process(src, out, subs=False, frame=False, title=None, extra_cut=(), extra_keep=(), text_file=None,
            do_cut=True, hotwords=None, words_json=None, mms_check=False, no_retakes=False, ranking=None):
    src, out = Path(src), Path(out)
    info = probe(src)
    fps = info["fps"]
    a16 = read_audio(src, 16000)
    if words_json:
        fixes = load_fixes()
        words = [dict(w, w=apply_fixes(w["w"], fixes)) for w in json.loads(Path(words_json).read_text(encoding="utf-8"))]
    else:
        words = transcribe_words(src, info["dur"], hotwords)
        if text_file:  # düzəldilmiş mətn: söz sayı eyni olmalı deyil — yenidən hizalanır
            txt = Path(text_file).read_text(encoding="utf-8").split()
            words = [{"w": t, "s": 0.0, "e": 0.0} for t in txt]
        words = align(a16, words)
    lvl, hf = envelopes(a16)
    prot = protect(words, lvl, hf, info["dur"])
    speech = vad_speech(a16)
    all_words = list(words)
    rt = []
    if do_cut:
        rt = [] if no_retakes else retakes(words, prot)
        keep, cuts, mutes, review = plan(words, prot, speech, info["dur"], fps,
                                         extra_cut=list(extra_cut) + [(a, b) for a, b, _ in rt], extra_keep=extra_keep,
                                         a16=a16)
        # subtitrdə atılan sözlər görünməsin
        words = [w for w in words if not any(a <= w["s"] and w["e"] <= b + 0.05 for a, b, _ in rt)]
    else:
        keep, cuts, mutes, review = [(0, int(round(info["dur"] * fps)))], [], [], []
    y = clean_audio(src, mutes)
    wav = str(out) + ".clean.wav"
    run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", wav],
        input=y.tobytes())
    vf, face = framing(src, info, apply=frame) if (frame or subs or title or ranking) else (None, None)
    if vf is None and (info["w"], info["h"]) != (1080, 1920):
        vf = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"
    ass, sub_info, blocks = None, None, []
    if subs or title or ranking:
        _ch = (__import__("montaj.ranking", fromlist=["load"]).load(ranking).get("subs_pos") or {}).get("chars", SUB_CHARS) if ranking else SUB_CHARS
        blocks = subtitle_blocks(words, keep, fps, max_chars=_ch) if subs else []
        ass = str(out) + ".ass"
        sub_info = ass_file(blocks, face, ass, title=title, ranking=ranking, words=words,
                            map_t=lambda t: map_time(t, keep, fps))
    render(src, out, keep, fps, wav, vf, ass, info)
    os.remove(wav)
    rep = {"retakes": [t for _, _, t in rt] if do_cut else [], "src": str(src), "src_dur": round(info["dur"], 2), "out_dur": round(sum(b - a for a, b in keep) / fps, 2),
           "cuts": [(round(a, 2), round(b, 2)) for a, b in cuts], "mutes": len(mutes), "review": review,
           "framing": face, "subs": sub_info, "blocks": blocks,
           "ranking": __import__("montaj.ranking", fromlist=["TIMES"]).TIMES if ranking else [],
           "words": [{k: w[k] for k in ("w", "s", "e")} for w in all_words]}
    if mms_check:  # whisper mətni ilə MMS mətnini yan-yana: fərqli yerlər = yoxlanacaq sözlər
        rep["mms_text"] = mms_transcribe(a16)
        rep["whisper_text"] = " ".join(w["w"] for w in all_words)
    Path(str(out) + ".json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def _ranges(v):
    return [tuple(map(float, x.split(":"))) for x in (v or [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--subs", action="store_true")
    ap.add_argument("--frame", action="store_true")
    ap.add_argument("--title")
    ap.add_argument("--cut", nargs="*")
    ap.add_argument("--keep", nargs="*")
    ap.add_argument("--text")
    ap.add_argument("--words")
    ap.add_argument("--hotwords")
    ap.add_argument("--no-cut", action="store_true")
    ap.add_argument("--no-retakes", action="store_true", help="təkrar çəkiliş axtarma (qəsdən təkrarlanan ifadələr üçün)")
    ap.add_argument("--mms-check", action="store_true", help="Meta MMS ilə ikinci transkript (mətn yoxlaması üçün)")
    ap.add_argument("--ranking", help="sıralama (top-N) qrafikası üçün spec JSON (montaj/ranking.py)")
    a = ap.parse_args()
    rep = process(a.src, a.out, a.subs, a.frame, a.title, _ranges(a.cut), _ranges(a.keep), a.text,
                  not a.no_cut, a.hotwords, a.words, a.mms_check, a.no_retakes, a.ranking)
    print(json.dumps({k: rep[k] for k in ("retakes", "src_dur", "out_dur", "cuts", "mutes", "review", "framing", "subs")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
