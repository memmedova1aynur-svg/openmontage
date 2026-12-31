"""Hissəli render: kiçik düzəlişdə bütün video sıfırdan yox, yalnız dəyişən hissə yenidən hazırlanır.

Üç qat, hər biri məzmun barmaq izi ilə keşlənir (`<layihə>/cache/render/`):
  1. clips/  — hər video klip orijinaldan bir dəfə açılır (HDR, kadraj, rəng, zoom) və İTKİSİZ aralıq fayl olur;
  2. chunks/ — zaman xətti ~5 saniyəlik hissələrə bölünür, qrafika/altyazı/B-roll əlavə edilib yekun keyfiyyətdə kodlanır;
  3. audio/  — səs ayrıca yığılır və −14 LUFS-a gətirilir (musiqi dəyişəndə görüntü ümumiyyətlə kodlanmır).
Sonda hissələr kodlanmadan (`-c copy`) birləşdirilir. Filtr qrafı render.py-dakı ilə eynidir (`build_command`), ayrıca məntiq yoxdur.

Hissə sərhədi heç vaxt dissolve, B-roll, şüşə element və sonluq qaralmasının içinə düşmür; belə yer yoxdursa hissə uzanır.
Söndürmək: MONTAJ_INCREMENTAL=0 (tam render). İstənilən xətada `render()` özü tam renderə keçir.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

CHUNK_S = 5.0
MIN_CHUNK_S = 2.0
MIN_FREE_GB = 15
KEEP_RENDERS = 3  # son neçə renderin keşi saxlanılır
# build_command-ın görüntü üçün oxuduğu layihə sahələri: hissə layihəsinə keçirilir (test yeni sahənin unudulmasını tutur)
CHUNK_KEYS = ("aspect", "width", "height", "fps", "fpsRate", "brand", "branding", "endFade", "dissolve", "exportPreset", "exportCrf")
BAKED_KEYS = ("background", "fxRender", "mirrorAll", "layout")  # 1-ci qatda klipə artıq tətbiq olunub
AUDIO_KEYS = ("mix", "voiceClean", "speechChain")


def enabled() -> bool:
    return os.environ.get("MONTAJ_INCREMENTAL", "1") != "0"


def _root(media_root: Path) -> Path:
    return Path(media_root) / "cache" / "render"


def _hash(*parts: Any) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:24]


_code: str | None = None


def _code_id() -> str:
    """Render kodu və qrafika şablonları dəyişəndə köhnə keş istifadə olunmur."""
    global _code
    if _code is None:
        here = Path(__file__).resolve().parent
        h = hashlib.sha256()
        for f in [here / n for n in ("render.py", "graphics.py", "fonts.py", "model.py", "incremental.py")] + sorted(
                p for d in ("editor", "ui") for p in (here / d).rglob("*") if p.suffix in (".js", ".mjs", ".html", ".css")):
            h.update(f.name.encode() + f.read_bytes())
        _code = h.hexdigest()[:16]
    return _code


def _file_id(p: Path) -> list[Any]:
    s = p.stat()
    return [str(p), s.st_size, s.st_mtime_ns]


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg xətası: {r.stderr.strip()[-1200:]}")


def _cached(dst: Path, make: Callable[[Path], None]) -> bool:
    """dst varsa istifadə et (True), yoxdursa müvəqqəti fayla yaz və atomik köçür."""
    if dst.is_file() and dst.stat().st_size > 0:
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{os.getpid()}_{threading.get_ident()}_{dst.name}")
    try:
        make(tmp)
        tmp.replace(dst)
    finally:
        tmp.unlink(missing_ok=True)
    return False


# --- 1-ci qat: kliplər ------------------------------------------------------

def _bake(project: dict[str, Any], media_root: Path, item: dict[str, Any], e_in: int, e_out: int, cache: Path) -> tuple[Path, bool]:
    from montaj import render as R

    fps, fps_str = R.fps_of(project)
    W, H = R.output_dims(project)
    c = item["clip"]
    m = R.with_background(project, media_root, R.media_map(project)[c["media"]])
    if project.get("layout") and not c.get("broll") and not c.get("split") and m.get("hasVideo") and not m.get("isImage"):
        c = {**c, "layout": project["layout"]}
    frames = item["frames"] + e_in + e_out
    src = media_root / m["file"]
    look = {k: v for k, v in c.items() if k not in ("id", "order", "track", "linkedTo", "start", "label", "volume")}
    key = _hash("clip", _code_id(), look, {k: m.get(k) for k in ("hdr", "width", "height", "fps", "isImage")}, _file_id(src),
                W, H, fps_str, bool(project.get("mirrorAll")), e_in, frames)

    def make(tmp: Path) -> None:
        t = frames / fps + 0.1
        ss = R.frame_ss(float(c["srcIn"]) - e_in / fps)
        inp = (["-loop", "1", "-framerate", fps_str, "-t", f"{t:.4f}"] if m.get("isImage") else ["-ss", f"{ss:.4f}", "-t", f"{t:.4f}"])
        chain = R.video_chain(c, m, W, H, fps_str, bool(project.get("mirrorAll")), frames, tag="bk")
        _run(["ffmpeg", "-y", "-v", "error", *inp, "-i", str(src), "-filter_complex", f"[0:v]{chain}[v]", "-map", "[v]", "-an",
              "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", "-g", "30", "-r", fps_str, "-f", "matroska", str(tmp)])

    dst = cache / "clips" / f"{key}.mkv"
    return dst, _cached(dst, make)


# --- 2-ci qat: hissələr -----------------------------------------------------

def boundaries(plan: dict[str, Any], dis: dict[int, int], end_fade: float = 0.0) -> list[int]:
    """Hissə başlanğıcları (kadr). Kliplərə bağlıdır ki, əvvəldəki kəsim dəyişəndə sonrakı hissələr keşdən gəlsin."""
    from montaj import graphics as G

    fps = plan["fps"]
    vid = plan["video"]
    end = sum(v["frames"] for v in vid)
    step, small = max(1, round(CHUNK_S * fps)), max(1, round(MIN_CHUNK_S * fps))
    blocked = [(o["start"], o["start"] + o["dur"]) for o in plan["overlay"]]
    blocked += [(t["start"], t["end"]) for t in plan["text"] if t["clip"].get("type") in G.GLASS_TYPES]
    zones = [(int(a * fps) - 1, int(b * fps) + 2) for a, b in blocked]
    pos = 0
    want: list[int] = []
    for i, v in enumerate(vid):
        nh = dis.get(i, 0)
        if nh:
            zones.append((pos + v["frames"] - nh - 1, pos + v["frames"] + nh + 1))
        first = pos + dis.get(i - 1, 0) + (1 if dis.get(i - 1) else 0)
        want += list(range(first, pos + v["frames"], step))
        pos += v["frames"]
    last_ok = min(end, int((plan["main"] - max(2 * end_fade, MIN_CHUNK_S)) * fps))
    out = [0]
    for f in want:
        moved = True
        while moved:
            moved = False
            for a, b in zones:
                if a < f < b:
                    f, moved = b, True
        if f - out[-1] >= small and f <= last_ok:
            out.append(f)
    return out


def chunk_project(project: dict[str, Any], plan: dict[str, Any], dis: dict[int, int], baked: list[Path], f0: int, f1: int,
                  last: bool) -> dict[str, Any]:
    """[f0, f1) kadrları üçün müstəqil layihə: kliplər hazır aralıq fayllardan, elementlər sürüşdürülmüş vaxtla."""
    fps = plan["fps"]
    t0, t1 = f0 / fps, f1 / fps
    q: dict[str, Any] = {k: project[k] for k in CHUNK_KEYS if k in project}
    if not last:
        q.pop("endFade", None)
        q["branding"] = {k: v for k, v in (project.get("branding") or {}).items() if k != "end"}
    brand = project.get("brand") or {}
    q["brand"] = {"theme": brand.get("theme")}
    media = {m["id"]: m for m in project["media"]}
    clips, used, frames_map, pos, n = [], {}, {}, 0, 0
    for i, v in enumerate(plan["video"]):
        a, b = max(pos, f0), min(pos + v["frames"], f1)
        if a < b:
            mid = f"bk{n}"
            first = a - pos + dis.get(i - 1, 0)
            s = max(0.0, (first - 0.3) / fps)  # kadrın bir az əvvəli: axtarış dəqiq həmin kadrdan başlayır
            used[mid] = {"id": mid, "name": mid, "file": str(baked[i]), "hasVideo": True, "hasAudio": False, "fps": fps,
                         "duration": (v["frames"] + dis.get(i - 1, 0) + dis.get(i, 0)) / fps + 1}
            clips.append({"id": f"_seg{n}", "track": "v", "media": mid, "srcIn": s, "srcOut": s + (b - a) / fps, "order": n})
            if dis.get(i) and b == pos + v["frames"] and b < f1:
                frames_map[str(n)] = dis[i]
            n += 1
        pos += v["frames"]
    for kind, items in (("overlay", plan["overlay"]), ("text", plan["text"])):
        for it in items:
            s = it["start"]
            e = it["end"] if kind == "text" else s + it["dur"]
            if e <= t0 or (s >= t1 and not last):
                continue
            c = {k: v for k, v in it["clip"].items() if k not in ("linkedTo", "order")}
            clips.append({**c, "track": kind, "start": round(s - t0, 3)})
            if kind == "overlay":
                used[c["media"]] = media[c["media"]]
    q.update(id="chunk", media=list(used.values()), clips=clips, _dissolveFrames=frames_map,
             tracks=[{"id": "v", "kind": "video"}, {"id": "overlay", "kind": "overlay"}, {"id": "text", "kind": "text"}])
    return q


def _chunk(q: dict[str, Any], media_root: Path, frames: int | None, logo: Path | None, cache: Path) -> tuple[Path, bool]:
    from montaj import render as R

    files = [_file_id(media_root / m["file"]) for m in q["media"] if not m["id"].startswith("bk")]
    names = [Path(m["file"]).name for m in q["media"] if m["id"].startswith("bk")]
    keyq = {**q, "media": [{k: v for k, v in m.items() if k != "file"} for m in q["media"]]}
    key = _hash("chunk", _code_id(), keyq, names, files, frames, _file_id(logo) if logo and logo.is_file() else None)

    def make(tmp: Path) -> None:
        work = Path(tempfile.mkdtemp(prefix="montaj_chunk_"))
        try:
            out = work / "o.mp4"
            cmd = R.build_command(q, media_root, out, work, logo, video_only=True)
            if frames is not None:
                cmd[-1:-1] = ["-frames:v", str(frames)]
            _run(cmd)
            shutil.move(str(out), str(tmp))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    dst = cache / "chunks" / f"{key}.mp4"
    return dst, _cached(dst, make)


# --- 3-cü qat: səs -----------------------------------------------------------

def _audio(project: dict[str, Any], plan: dict[str, Any], media_root: Path, cache: Path) -> tuple[Path, bool]:
    from montaj import render as R

    target = project.get("loudnessTarget", R.LOUDNESS_TARGET)
    media = R.media_map(project)
    clean = project.get("voiceClean") or {}
    ids = sorted({a["clip"]["media"] for a in plan["audio"]})
    files = [_file_id(media_root / media[i]["file"]) for i in ids]
    files += [_file_id(media_root / clean[i]["file"]) for i in ids if (clean.get(i) or {}).get("file") and (media_root / clean[i]["file"]).is_file()]
    key = _hash("audio", _code_id(), [{**a, "clip": {k: v for k, v in a["clip"].items() if k != "id"}} for a in plan["audio"]],
                {k: project.get(k) for k in AUDIO_KEYS}, project.get("endFade"), plan["total"], target, files)

    def make(tmp: Path) -> None:
        work = Path(tempfile.mkdtemp(prefix="montaj_audio_"))
        try:
            wav = work / "mix.wav"
            _run(R.build_audio_command(project, media_root, wav, work))
            m = R.measure_loudness(wav, float(target)) if target is not None else None
            af = ["-af", R.loudness_filter(m, float(target))] if m and m["input_i"] >= -70 else []
            _run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), *af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-f", "mp4", str(tmp)])
        finally:
            shutil.rmtree(work, ignore_errors=True)

    dst = cache / "audio" / f"{key}.m4a"
    return dst, _cached(dst, make)


# --- yığma --------------------------------------------------------------------

def _concat(parts: list[Path], audio: list[str], out: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="montaj_concat_") as d:
        lst = Path(d) / "l.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
        _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), *audio, "-c", "copy",
              "-movflags", "+faststart", str(out)])


def _prune(cache: Path, used: list[Path]) -> None:
    man = cache / "history.json"
    try:
        hist = json.loads(man.read_text())
    except (OSError, ValueError):
        hist = []
    hist = (hist + [[str(p.relative_to(cache)) for p in used]])[-KEEP_RENDERS:]
    man.write_text(json.dumps(hist))
    keep = {x for h in hist for x in h}
    for d in ("clips", "chunks", "audio"):
        for f in (cache / d).glob("[!.]*"):
            if str(f.relative_to(cache)) not in keep:
                f.unlink(missing_ok=True)
    if shutil.disk_usage(cache).free < MIN_FREE_GB * 1e9:  # itkisiz kliplər böyükdür (dəqiqəsi 1–2 GB): yer azalanda yalnız onlar silinir
        for f in (cache / "clips").glob("[!.]*"):
            f.unlink(missing_ok=True)


def _manifest(media_root: Path, out: Path) -> Path:
    return _root(media_root) / f"{_hash(str(Path(out).resolve()))}.json"


def workers() -> int:
    return max(1, int(os.environ.get("MONTAJ_WORKERS") or min(4, (os.cpu_count() or 2) // 2 + 1)))


def render(project: dict[str, Any], media_root: Path, out: Path, on_progress: Callable[[float], None] | None = None,
           logo_path: Path | None = None) -> dict[str, Any]:
    """Nəticə `out`-a yazılır. Qayıdır: hansı qatdan neçə hissə yenidən hazırlandı və vaxtlar."""
    from montaj import render as R

    t_start = time.time()
    media_root = Path(media_root).resolve()
    cache = _root(media_root)
    cache.mkdir(parents=True, exist_ok=True)
    plan = R.render_plan(project)
    if not plan["video"]:
        raise ValueError("video klip yoxdur")
    dis = R.dissolve_plan(project, plan["video"], R.media_map(project), plan["fps"])
    starts = boundaries(plan, dis, float((project.get("endFade") or {}).get("dur") or 0))
    total_jobs, done, lock = len(plan["video"]) + len(starts) + 1, 0, threading.Lock()

    def tick(r):
        nonlocal done
        with lock:
            done += 1
            if on_progress:
                on_progress(min(0.99, done / (total_jobs + 1)))
        return r

    with ThreadPoolExecutor(workers()) as ex:
        fa = ex.submit(lambda: tick(_audio(project, plan, media_root, cache)))
        fb = [ex.submit(lambda i=i, v=v: tick(_bake(project, media_root, v, dis.get(i - 1, 0), dis.get(i, 0), cache)))
              for i, v in enumerate(plan["video"])]
        baked = [f.result() for f in fb]
        t_clips = time.time()
        fc = []
        for j, f0 in enumerate(starts):
            last = j == len(starts) - 1
            f1 = sum(v["frames"] for v in plan["video"]) if last else starts[j + 1]
            q = chunk_project(project, plan, dis, [b[0] for b in baked], f0, f1, last)
            fc.append(ex.submit(lambda q=q, n=None if last else f1 - f0: tick(_chunk(q, media_root, n, logo_path, cache))))
        chunks = [f.result() for f in fc]
        audio = fa.result()
    parts = [c[0] for c in chunks]
    _concat(parts, ["-i", str(audio[0]), "-map", "0:v:0", "-map", "1:a:0"], out)
    _prune(cache, [b[0] for b in baked] + parts + [audio[0]])
    _manifest(media_root, out).write_text(json.dumps([str(p) for p in parts]))
    return {"clips": len(baked), "clips_new": sum(not b[1] for b in baked), "chunks": len(chunks),
            "chunks_new": sum(not c[1] for c in chunks), "audio_new": not audio[1],
            "clips_s": round(t_clips - t_start, 1), "total_s": round(time.time() - t_start, 1)}


def delivery_copy(media_root: Path, src: Path, dst: Path) -> Path | None:
    """Telefon nüsxəsi: yalnız dəyişən hissələr yenidən kodlanır. Hissə məlumatı yoxdursa render.delivery_copy (tam)."""
    from montaj import render as R

    media_root, src = Path(media_root).resolve(), Path(src)
    if src.stat().st_size / 1e6 <= R.DELIVERY_CAP_MB:
        return None
    try:
        parts = [Path(p) for p in json.loads(_manifest(media_root, src.resolve()).read_text())]
    except (OSError, ValueError):
        parts = []
    if not enabled() or not parts or not all(p.is_file() for p in parts):
        return R.delivery_copy(src, dst)
    kbps = R.delivery_kbps(src)
    cache = _root(media_root) / "delivery"

    def one(p: Path) -> Path:
        d = cache / f"{p.stem}_{kbps}.mp4"
        _cached(d, lambda tmp: _run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-an", *R.delivery_video_args(kbps), "-f", "mp4", str(tmp)]))
        return d

    with ThreadPoolExecutor(workers()) as ex:
        small = list(ex.map(one, parts))
    _concat(small, ["-i", str(src), "-map", "0:v:0", "-map", "1:a:0?"], dst)
    for f in cache.glob("[!.]*"):
        if f not in small and time.time() - f.stat().st_mtime > 3 * 86400:
            f.unlink(missing_ok=True)
    return dst
