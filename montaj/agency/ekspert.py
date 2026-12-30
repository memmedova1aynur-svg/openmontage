"""Ekspert: videonu ölçür, müştərinin BƏYƏNDİYİ videolardan öyrənilmiş profil ilə tutuşdurur, səhvi, yerini və düzəlişi deyir.

  olc    — ölçülər (kadr, üz, saç, rəng, hərəkət, səs); hökm vermir.
  oyret  — bəyənilən videolardan ölçü hədlərini çıxarır, bəyənilməyənlərdə sınayır (nə tutulur, nə tutulmur — açıq yazılır).
  yoxla  — hazır video: problem + saniyə + necə düzəltməli; bloklayan problem varsa təhvil verilmir.
  plan   — montajdan ƏVVƏL xam material: hansı kadr ölçüsü, rəng fərqi, səs gücü lazımdır, risklər hansılardır.

Ölçmədir: musiqinin zövqü, əl-altyazı toxunuşu, stolun üstündəki əşya kimi şeylər «gözlə/qulaqla bax» siyahısında açıq göstərilir,
«yoxlandı» kimi təqdim olunmur. Profil faylında yalnız rəqəmlər olur (media, mətn, ad yoxdur).
"""

from __future__ import annotations

import itertools
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

W, H, SR = 1080, 1920, 16000
MODELS = Path(os.environ.get("MONTAJ_MODELS", Path.home() / ".cache" / "montaj_models"))
URLS = {
    "face_landmarker.task": "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
    "selfie_multiclass.tflite": "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite",
}
_mp_cache: dict[str, Any] = {}


# ---------------------------------------------------------------- ölçmə: kadr
def _model(name: str) -> str:
    p = MODELS / name
    if not p.exists():
        import urllib.request

        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(URLS[name], tmp)
        tmp.replace(p)
    return str(p)


def _detectors() -> tuple[Any, Any, Any]:
    if not _mp_cache:
        import mediapipe as mp
        from mediapipe.tasks import python as mt
        from mediapipe.tasks.python import vision as vi

        base = lambda n: mt.BaseOptions(model_asset_path=_model(n))
        _mp_cache["mp"] = mp
        _mp_cache["face"] = vi.FaceLandmarker.create_from_options(
            vi.FaceLandmarkerOptions(base_options=base("face_landmarker.task"), min_face_detection_confidence=0.3))
        _mp_cache["seg"] = vi.ImageSegmenter.create_from_options(
            vi.ImageSegmenterOptions(base_options=base("selfie_multiclass.tflite"), output_confidence_masks=True))
    return _mp_cache["mp"], _mp_cache["face"], _mp_cache["seg"]


def frame_metrics(bgr: np.ndarray) -> dict[str, float] | None:
    """Bir kadrın ölçüləri (1080x1920 koordinatında). Üz tapılmasa None."""
    import cv2

    mp, face, seg = _detectors()
    h = cv2.resize(bgr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    img = lambda a: mp.Image(image_format=mp.ImageFormat.SRGB, data=a[..., ::-1].copy())
    pts = None
    for y in (120, 300, 0, 420):
        r = face.detect(img(h[y:y + W // 2]))
        if r.face_landmarks:
            pts = np.array([(p.x * W, (p.y * W / 2 + y) * 2) for p in r.face_landmarks[0]])
            break
    if pts is None:
        return None
    (x0, y0), (x1, y1) = pts.min(0), pts.max(0)
    fh = float(y1 - y0)
    top = int(max(0, min(H / 2 - W / 2, y0 / 2 - W * 0.22)))   # model üçün kvadrat pəncərə: üz + saç + çiyin
    m = [np.squeeze(k.numpy_view()) for k in seg.segment(img(h[top:top + W // 2])).confidence_masks]
    lab = cv2.cvtColor(np.float32(h[top:top + W // 2]) / 255, cv2.COLOR_BGR2LAB)
    out = {"uz_h": fh, "uz_x": float(x0 + x1) / 2, "uz_y": float(y0 + y1) / 2}
    med = lambda k: np.median(lab[k], 0) if k.sum() > 200 else np.full(3, np.nan)
    skin = med(m[3] > 0.8)
    out.update(deri_L=float(skin[0]), deri_a=float(skin[1]), deri_b=float(skin[2]))
    cloth = med(m[4] > 0.8)
    out.update(geyim_L=float(cloth[0]), geyim_a=float(cloth[1]), geyim_b=float(cloth[2]))
    yy = np.arange(W // 2)[:, None] * 2 + top * 2
    hair = (m[1] > 0.85) & (yy < y0 + fh * 0.12)   # yalnız baş saçı (saqqal yox)
    hair = cv2.erode(hair.astype(np.uint8), np.ones((5, 5))) > 0
    if hair.sum() > 300:
        hl, hc = lab[..., 0][hair], np.hypot(lab[..., 1], lab[..., 2])[hair]
        rows = np.flatnonzero(hair.sum(1) > 6)
        out.update(sac_L=float(np.median(hl)), sac_parilti=float(np.percentile(hl, 97) - np.median(hl)),
                   sac_ag=float(((hl > np.median(hl) + 14) & (hc < 14)).mean() * 100), bas_ust=float(rows[0] * 2 + top * 2))
    full = cv2.cvtColor(np.float32(h) / 255, cv2.COLOR_BGR2LAB)[..., 0]
    out["yanmis_ag"] = float((full > 98.5).mean() * 100)
    a, b, c, d = (int(max(0, v)) for v in (y0, y1, x0, x1))
    crop = cv2.cvtColor(bgr[a:b, c:d], cv2.COLOR_BGR2GRAY)
    if crop.size:
        crop = cv2.resize(crop, (200, 260), interpolation=cv2.INTER_AREA)
        out["keskinlik"] = float(cv2.Laplacian(cv2.GaussianBlur(crop, (3, 3), 0), cv2.CV_32F).std())
    return {k: round(v, 2) for k, v in out.items()}


def _probe(v: Path) -> dict[str, Any]:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,nb_frames,duration,avg_frame_rate:format=duration,size",
                        "-of", "json", str(v)], capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    vs = next(s for s in j["streams"] if s["codec_type"] == "video")
    au = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    n, d = (int(x) for x in vs["avg_frame_rate"].split("/"))
    return {"w": vs["width"], "h": vs["height"], "fps": n / max(1, d), "codec": vs["codec_name"], "dur": float(vs.get("duration") or j["format"]["duration"]),
            "adur": float(au["duration"]) if au and au.get("duration") else None, "mb": int(j["format"]["size"]) / 1e6}


def _frames(v: Path, times: list[float]) -> list[tuple[float, np.ndarray]]:
    import cv2

    def one(t: float) -> tuple[float, np.ndarray] | None:
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-ss", f"{t:.3f}", "-i", str(v), "-frames:v", "1", "-vf",
                            f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=area,crop={W}:{H}", "-f", "image2pipe", "-c:v", "bmp", "-"], capture_output=True, check=False)
        a = cv2.imdecode(np.frombuffer(r.stdout, np.uint8), 1) if r.stdout else None
        return (t, a) if a is not None else None

    with ThreadPoolExecutor(2) as ex:
        return [x for x in ex.map(one, times) if x]


# ---------------------------------------------------------------- ölçmə: hərəkət və səs
def motion_metrics(small: np.ndarray, fps: float) -> dict[str, Any]:
    """small: (n,96,54,3) bütün kadrlar. Kadr dəyişimi, yeni qrafika, ən uzun hərəkətsiz (yeniliksiz) hissə, titrəmə, donma."""
    g = small.astype(np.float32).mean(3)
    d = np.abs(np.diff(g, axis=0))
    whole = d.mean((1, 2))
    k = max(1, round(fps * 0.4))
    top = np.abs(g[k:, 4:40] - g[:-k, 4:40])
    new = (top > 28).mean((1, 2)) * 100   # yuxarı hissədə yeni yazı/qrafika
    ev = sorted([float(i / fps) for i in np.flatnonzero(whole > 9)] + [float((i + k) / fps) for i in np.flatnonzero(new > 1.6)])
    times: list[float] = []
    for t in ev:
        if not times or t - times[-1] > 0.7:
            times.append(round(t, 2))
    dur = len(g) / fps
    edges = [0.0, *times, dur]
    gaps = [(b - a, a) for a, b in itertools.pairwise(edges)]
    longest = max(gaps)
    blip = [round(i / fps, 2) for i in range(1, len(g) - 2)
            if whole[i - 1] > 6 and whole[i] > 6 and np.abs(g[i + 1] - g[i - 1]).mean() < 2]
    col = small.astype(np.float32).reshape(len(small), -1, 3).mean(1)
    jump = np.abs(np.diff(col, axis=0)).max(1)
    flick = [round((i + 1) / fps, 2) for i in range(1, len(jump) - 1) if jump[i] > 4 and whole[i] < 3]
    still = mx = at = 0
    for i, v in enumerate(whole):
        still = still + 1 if v < 0.004 else 0
        if still > mx:
            mx, at = still, i
    return {"hadise_10s": round(len(times) / dur * 10, 2), "en_uzun_bos": round(longest[0], 2), "en_uzun_bos_t": round(longest[1], 2),
            "ilk_hereket": round(float(whole[:max(1, round(fps / 2))].mean()), 3), "sicrayis": blip[:8], "titreme": flick[:8],
            "donma_s": round(mx / fps, 2), "donma_t": round((at - mx) / fps, 2), "qara": [round(i / fps, 2) for i in np.flatnonzero(g[:-max(1, round(fps / 3))].mean((1, 2)) < 10)][:4]}


def audio_metrics(a: np.ndarray, sr: int = SR) -> dict[str, Any]:
    """Nitqin fondan üstünlüyü, uzun pauza, sonun kəsilməsi. `a` — mono float."""
    w = int(sr * 0.05)
    n = len(a) // w
    if n < 20:
        return {}
    db = 20 * np.log10(np.sqrt((a[:n * w].reshape(n, w).astype(np.float64) ** 2).mean(1)) + 1e-6)
    sp = float(np.percentile(db, 85))
    s = np.convolve(db, np.ones(3) / 3, "same")
    body = s[4:max(8, n - 30)]
    quiet, run, pauses = body < sp - 28, 0, []
    for i, q in enumerate(np.append(quiet, False)):
        if q:
            run += 1
        else:
            if run * 0.05 >= 0.6:
                pauses.append((round((i - run + 4) * 0.05, 2), round(run * 0.05, 2)))
            run = 0
    return {"nitq_db": round(sp, 1), "nitq_fon": round(sp - float(np.percentile(body, 8)), 1), "pauza": pauses[:8],
            "son_kesik": round(float(db[-1] - sp), 1), "baslangic_s": round(float(np.argmax(db > sp - 12)) * 0.05, 2)}


def measure(video: str | Path, n: int = 20, start: float = 0, stop: float | None = None) -> dict[str, Any]:
    """start/stop: uzun xam faylın yalnız lazım olan hissəsi oxunur (vaxtlar faylın öz vaxtıdır)."""
    v = Path(video)
    p = _probe(v)
    cut = ["-ss", f"{start:.3f}", "-t", f"{(stop or p['dur']) - start:.3f}"] if start or stop else []

    def lowres() -> np.ndarray:
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", *cut, "-i", str(v), "-vf", "scale=54:96:flags=area", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], capture_output=True, check=False)
        return np.frombuffer(r.stdout, np.uint8).reshape(-1, 96, 54, 3)

    def sound() -> tuple[np.ndarray, str]:
        a = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *cut, "-i", str(v), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=False).stdout
        e = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *cut, "-i", str(v), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, check=False, text=True).stderr
        return np.frombuffer(a, np.float32), e

    end = max(start + 1.0, (stop or p["dur"]) - 2.6)   # son kart üz ölçülərinə qarışmasın
    with ThreadPoolExecutor(3) as ex:
        fl, fs = ex.submit(lowres), ex.submit(sound) if p["adur"] else None
        fr = [(t, frame_metrics(f)) for t, f in _frames(v, [round(float(t), 3) for t in np.linspace(start + 0.3, end, n)])]
        mot = motion_metrics(fl.result(), p["fps"])
        aud: dict[str, Any] = {}
        if fs:
            a, e = fs.result()
            aud = audio_metrics(a)
            i, pk = re.findall(r"I:\s+(-?[\d.]+) LUFS", e), re.findall(r"Peak:\s+(-?[\d.]+)", e)
            aud.update(lufs=float(i[-1]) if i else None, pik=float(pk[-1]) if pk else None)
    return {"fayl": v.name, "probe": p, "kadrlar": [{"t": t, **m} for t, m in fr if m], "uzsuz": [t for t, m in fr if not m], "hereket": mot, "ses": aud}


# ---------------------------------------------------------------- xülasə, hədlər, profil
# ad: (izah, aşağı olsa necə düzəltməli, yuxarı olsa necə düzəltməli, minimum ehtiyat payı). None — o tərəf problem sayılmır.
LEARNED: dict[str, tuple[str, str | None, str | None, float]] = {
    "uz_boy": ("üzün kadrda ölçüsü", "kadrı yaxınlaşdır", "kadr çox yaxındır — uzaqlaşdır", 18),
    "uz_maks": ("ən yaxın kadrda üzün ölçüsü", None, "zoom çoxdur — bu yerdə azalt", 25),
    "bas_boslugu": ("başın üstündəki boşluq", "baş yuxarıya çox yaxındır — kadrı aşağı sür", "başın üstündə boşluq çoxdur — kadrı yuxarı sür və ya yaxınlaşdır", 40),
    "merkez": ("danışanın mərkəzdən sürüşməsi", None, "danışanı mərkəzə gətir", 25),
    "deri_L": ("dərinin işığı", "üz tünddür — işığı bir az qaldır", "üz çox işıqlıdır — işığı azalt", 1.5),
    "deri_a": ("dərinin qırmızılığı", "üz solğundur", "üz qırmızıya çalır — qırmızını azalt", 1.0),
    "deri_b": ("dərinin sarılığı", "üz soyuqdur (göyümtül)", "sarımtıl görünür — istiliyi azalt", 0.8),
    "geyim_b": ("geyimin sarılığı", None, "ağ geyim sarıya çalır — ağ balansını düzəlt", 1.0),
    "sac_parilti": ("saçda ağ parıltı", None, "saçda ağlıq var — yalnız ləkəni yumşalt, saçı tündləşdirmə", 1.0),
    "sac_L": ("saçın tündlüyü", "saç qapqara olub — tündləşdirməni götür", None, 1.5),
    "yanmis_ag": ("yanmış ağ sahə (%)", None, "ağ yerlər yanıb — işığı azalt", 1.0),
    "keskinlik": ("üzün aydınlığı", "görüntü bulanıqdır — orijinaldan, daha az böyütmə ilə yığ", None, 0.4),
    "nitq_fon": ("səsin musiqidən üstünlüyü (dB)", "musiqi/effekt səsi örtür — musiqini azalt", None, 0.8),
    "hadise_10s": ("10 saniyədə yenilik sayı", "video durğundur — zoom/yazı/kadr dəyişimi əlavə et", "hərəkət həddən çoxdur — bir hissəsini götür", 1.0),
    "en_uzun_bos": ("ən uzun yeniliksiz hissə (s)", None, "burada uzun müddət heç nə dəyişmir — zoom və ya yazı qoy", 0.6),
}
LOOK = ("əl altyazının üstünə düşürmü", "stolun üstündə telefon/artıq əşya varmı", "yazılarda hərf səhvi varmı", "yazı rəfin/üzün üstünə düşürmü",
        "kamera və telefon kadrlarının rəngi bir-birinə uyğundurmu", "musiqi videonun mövzusuna uyğundurmu (qulaqla)", "son söz tam bitirmi (qulaqla)")


def summary(m: dict[str, Any]) -> dict[str, tuple[float, float]]:
    """{ad: (dəyər, ən pis kadrın saniyəsi)} — profil və yoxlama eyni rəqəmləri işlədir."""
    k = m["kadrlar"]
    out: dict[str, tuple[float, float]] = {}
    if k:
        def col(n: str) -> list[tuple[float, float]]:
            return [(f[n], f["t"]) for f in k if n in f and np.isfinite(f[n])]

        def med(name: str, src: list[tuple[float, float]]) -> None:
            if src:
                v = float(np.median([x for x, _ in src]))
                out[name] = (v, max(src, key=lambda q: abs(q[0] - v))[1])

        med("uz_boy", col("uz_h"))
        out["uz_maks"] = max(col("uz_h"))
        med("bas_boslugu", col("bas_ust"))
        med("merkez", [(abs(x - W / 2), t) for x, t in col("uz_x")])
        for n in ("deri_L", "deri_a", "deri_b", "geyim_b", "sac_parilti", "sac_L", "yanmis_ag", "keskinlik"):
            med(n, col(n))
    for grp, n, t in (("ses", "nitq_fon", None), ("hereket", "hadise_10s", None), ("hereket", "en_uzun_bos", "en_uzun_bos_t")):
        if m[grp].get(n) is not None:
            out[n] = (float(m[grp][n]), float(m[grp][t]) if t else 0.0)
    return out


def learn(good: list[dict[str, Any]]) -> dict[str, Any]:
    """Bəyənilən videoların ölçülərindən hədlər: ən aşağı/ən yuxarı ± ehtiyat payı."""
    rows = [summary(m) for m in good]
    lim = {}
    for n, (_, _, _, pad) in LEARNED.items():
        v = [r[n][0] for r in rows if n in r]
        if len(v) >= 3:
            p = max(pad, 0.1 * (max(v) - min(v)))
            lim[n] = {"min": round(min(v) - p, 2), "max": round(max(v) + p, 2), "orta": round(float(np.median(v)), 2)}
    return {"versiya": 1, "video_sayi": len(good), "hedler": lim}


def _universal(m: dict[str, Any], max_s: float) -> list[dict[str, Any]]:
    p, h, s, out = m["probe"], m["hereket"], m["ses"], []

    def bad(ad: str, t: float, fix: str, blok: bool = True) -> None:
        out.append({"ad": ad, "t": t, "duzelis": fix, "blok": blok})

    if (p["w"], p["h"]) != (W, H):
        bad(f"ölçü {p['w']}x{p['h']}", 0, "1080x1920 yığ")
    if p["dur"] > max_s:
        bad(f"uzunluq {p['dur']:.0f} s", max_s, f"{max_s:.0f} saniyəyə qədər qısalt")
    if not p["adur"]:
        bad("səs yoxdur", 0, "səsi qoş")
    elif abs(p["adur"] - p["dur"]) > 0.15:
        bad(f"səs və görüntü uzunluğu fərqlidir ({p['adur'] - p['dur']:+.2f} s)", min(p["adur"], p["dur"]), "səsi görüntüyə bərabərləşdir")
    if h["donma_s"] > 0.4:
        bad(f"donmuş görüntü ({h['donma_s']} s)", h["donma_t"], "bu yerə hərəkət ver və ya kəs")
    if h["ilk_hereket"] < 0.15:
        bad("ilk yarım saniyə hərəkətsizdir", 0, "ilk kadrdan zoom və ya yazı hərəkəti ver")
    for key, ad, fix in (("qara", "qara kadr", "qara kadrı kəs"), ("sicrayis", "bir kadrlıq sıçrayış", "kəsimi bir kadr sürüşdür"), ("titreme", "işıq titrəməsi", "işığı kadrlar arasında bərabərləşdir")):
        if h[key]:
            bad(ad, h[key][0], fix, key != "titreme")
    if s:
        if s.get("lufs") is not None and not -18 <= s["lufs"] <= -13:
            bad(f"ümumi səs {s['lufs']} LUFS", 0, "−16 LUFS-a gətir")
        if s.get("pik") is not None and s["pik"] > -0.9:
            bad(f"səs pikdə kəsilir ({s['pik']} dB)", 0, "piki −1.5 dB-ə endir")
        for t, d in s.get("pauza", []):
            bad(f"boşluq {d} s", t, "pauzanı kəs")
        if s.get("son_kesik", -99) > -12:
            bad("son söz kəsilmiş ola bilər", p["dur"] - 0.1, "sonu 0.3 s uzat")
        if s.get("baslangic_s", 0) > 0.7:
            bad(f"danışıq gec başlayır ({s['baslangic_s']} s)", 0, "əvvəldəki boşluğu kəs")
    return out


def judge(m: dict[str, Any], profile: dict[str, Any] | None = None, max_s: float = 90) -> list[dict[str, Any]]:
    """Problemlər: ad, saniyə, düzəliş, blok (True — təhvil verilmir; False — həddi az keçib, gözlə bax)."""
    out = _universal(m, max_s)
    s = summary(m)
    for n, lim in (profile or {}).get("hedler", {}).items():
        if n not in s:
            continue
        (v, t), (ad, lo, hi, _) = s[n], LEARNED[n]
        fix = lo if v < lim["min"] else hi if v > lim["max"] else None
        if fix:
            out.append({"ad": f"{ad}: {v:.1f} (bəyənilənlərdə {lim['min']:g}–{lim['max']:g})", "t": t, "duzelis": fix, "blok": max(lim["min"] - v, v - lim["max"]) > LEARNED[n][3] / 2, "olcu": n})
    return out


def validate(good: list[dict[str, Any]], bad: list[dict[str, Any]]) -> dict[str, Any]:
    """Dürüst sınaq: hər bəyənilən video ÖZÜ olmadan öyrənilmiş profillə yoxlanır (yalan həyəcan), pislər tam profillə."""
    false = {g["fayl"]: [x["ad"] for x in judge(g, learn(good[:i] + good[i + 1:])) if x["blok"]] for i, g in enumerate(good)}
    prof = learn(good)
    hit = {b["fayl"]: [x["ad"] for x in judge(b, prof) if x["blok"]] for b in bad}
    return {"yalan_heyecan": {k: v for k, v in false.items() if v}, "beyenilen": len(good), "tutulan": {k: v for k, v in hit.items() if v}, "tutulmayan": [k for k, v in hit.items() if not v]}


def profile_path(client: str) -> Path:
    from montaj.agency import workspace

    return workspace._dir(client) / "montaj_profili.json"


def load_profile(client: str | None) -> dict[str, Any] | None:
    p = profile_path(client) if client else None
    return json.loads(p.read_text(encoding="utf-8")) if p and p.exists() else None


def sheet(video: str | Path, times: list[float], out: str | Path) -> None:
    """Gözlə baxmaq üçün bir şəkil: riskli saniyələr + bərabər paylanmış kadrlar."""
    import cv2

    tiles = []
    for t, f in _frames(Path(video), sorted({round(max(0.0, x), 2) for x in times})[:15]):
        g = cv2.resize(f, (324, 576), interpolation=cv2.INTER_AREA)
        cv2.putText(g, f"{t:.1f}s", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
        tiles.append(g)
    while len(tiles) % 5:
        tiles.append(np.zeros((576, 324, 3), np.uint8))
    cv2.imwrite(str(out), np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]))


def raw_advice(m: dict[str, Any], profile: dict[str, Any] | None) -> list[str]:
    """Xam material: montajdan əvvəl nə etmək lazımdır (profil yoxdursa ümumi standart)."""
    s, tips, lim = summary(m), [], (profile or {}).get("hedler", {})
    mid = lambda n, d: lim.get(n, {}).get("orta", d)
    if "uz_boy" in s:
        q = mid("uz_boy", 295) / s["uz_boy"][0]
        tips.append(f"kadr: {q:.2f} dəfə {'yaxınlaşdır' if q >= 1 else 'uzaqlaşdır'}" + (" — çox böyütmədir, keyfiyyət itə bilər; ən çox 1.4 saxla" if q > 1.4 else ""))
        if q < 0.98:
            tips.append("üz onsuz da yaxındır: kənar çatmırsa fonu uzatmaq lazım gələcək, əlavə zoom vermə")
        if s["merkez"][0] > 60:
            tips.append(f"danışan mərkəzdən {s['merkez'][0]:.0f} px kənardadır — mərkəzə gətir")
        for n, ad in (("deri_L", "işıq"), ("deri_a", "qırmızılıq"), ("deri_b", "sarılıq")):
            if n in s and n in lim and not lim[n]["min"] <= s[n][0] <= lim[n]["max"]:
                tips.append(f"dəridə {ad}: {lim[n]['orta'] - s[n][0]:+.1f} vahid düzəliş (Lab), BİR dəfə, orijinaldan")
        if s["yanmis_ag"][0] > 3:
            tips.append("ağ yerlər artıq yanıb — işığı qaldırma")
        if s.get("sac_parilti", (0,))[0] > lim.get("sac_parilti", {}).get("max", 25):
            tips.append("saçda ağ ləkə var — özül mərhələsində «sac»: true")
    else:
        tips.append("üz tapılmadı — kadrlara gözlə bax")
    if m["ses"].get("lufs") is not None:
        tips.append(f"səs: {-16 - m['ses']['lufs']:+.1f} dB lazımdır")
        if m["ses"].get("nitq_fon", 99) < 25:
            tips.append(f"fon səsi hiss olunur ({m['ses']['nitq_fon']} dB fərq) — səs təmizləmə işlət")
    if m["ses"].get("pauza"):
        tips.append(f"{len(m['ses']['pauza'])}+ uzun pauza kəsilməlidir")
    return tips
