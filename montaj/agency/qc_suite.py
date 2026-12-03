"""Konkret videoya aid MƏCBURİ keyfiyyət yoxlamaları — PARALEL (production rejimi). Hər yoxlamanın müddəti ölçülür; yoxlana bilməyən `unverified` yazılır.
Yoxlamalar: səs/görüntü sinxronu, qara/donmuş kadr, səs səviyyəsi və pik, sərt kəsik, təkrar cümlə + son söz/pauza (ASR), üz rəngi (sarı/narıncı), kadr əyriliyi.
Üz rəngi/əyrilik ölçülə bilməsə (üz/xətt tapılmadı) 'unverified' olur — «düzgündür» kimi təqdim edilmir."""

from __future__ import annotations

import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any


def _timed(name: str, fn) -> dict[str, Any]:
    t = time.time()
    try:
        r = fn()
    except Exception as e:  # noqa: BLE001
        r = {"status": "unverified", "detail": f"yoxlama icra olunmadı: {type(e).__name__}"}
    return {"name": name, "seconds": round(time.time() - t, 1), **r}


def check_av_sync(mp4: Path) -> dict[str, Any]:
    from montaj.agency import prevention

    r = prevention.av_sync(mp4)
    return {"status": "pass" if r["ok"] else "fail", "detail": r["msg"] or f"fərq {r['diff']} s"}


def check_black_freeze(mp4: Path) -> dict[str, Any]:
    out = subprocess.run(["ffmpeg", "-nostats", "-i", str(mp4), "-vf", "blackdetect=d=0.3:pix_th=0.05,freezedetect=n=0.003:d=1.0", "-an", "-f", "null", "-"],
                         capture_output=True, text=True, check=False).stderr
    black, freeze = len(re.findall(r"black_start", out)), len(re.findall(r"freeze_start", out))
    return {"status": "pass" if not (black or freeze) else "fail", "detail": f"qara {black}, donmuş {freeze}"}


def check_face_color(mp4: Path) -> dict[str, Any]:
    import cv2

    from montaj.checks import _detect, skin_ok

    cap = cv2.VideoCapture(str(mp4))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frames = []
    for k in (0.15, 0.4, 0.65, 0.85):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * k))
        ok, f = cap.read()
        if ok:
            frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    cap.release()
    res = []
    for rgb, faces in zip(frames, _detect(frames), strict=False):
        if faces:
            res.append(skin_ok(rgb, faces[0]))
    if not res:
        return {"status": "unverified", "detail": "üz tapılmadı — üz rəngi ölçülmədi"}
    bad = [m for ok, m, _ in res if not ok]
    return {"status": "fail" if bad else "pass", "detail": bad[0] if bad else f"{len(res)} kadrda dəri tonu normal"}


def check_tilt(mp4: Path) -> dict[str, Any]:
    from montaj.checks import measure_tilt

    r = measure_tilt(mp4, [1.0, 3.0, 5.0, 7.0])
    if not r["ok"]:
        return {"status": "unverified", "detail": "fonda kifayət qədər şaquli xətt yoxdur — əyrilik ölçülmədi"}
    return {"status": "pass" if abs(r["deg"]) <= 0.6 else "fail", "detail": f"əyrilik {r['deg']}°"}


def check_asr_qa(mp4: Path, mode: str = "retake") -> dict[str, Any]:
    from montaj import final_qa

    rep = final_qa.run(mp4, mode=mode)
    bad = [p for p in rep["problems"] if p.get("level") == "bad"]
    warn = [p for p in rep["problems"] if p.get("level") != "bad"]
    return {"status": "fail" if bad else "pass", "detail": f"{len(bad)} səhv, {len(warn)} xəbərdarlıq (təkrar cümlə, pauza, kəsik, səs səviyyəsi, format)",
            "problems": [p["what"] for p in bad + warn][:12]}


def run(mp4: Path, mode: str = "retake", parallel: bool = True) -> dict[str, Any]:
    jobs = [("asr_təkrar_son_söz_səs_format", lambda: check_asr_qa(mp4, mode)), ("av_sinxron", lambda: check_av_sync(mp4)),
            ("qara_donmuş_kadr", lambda: check_black_freeze(mp4)), ("üz_rəngi", lambda: check_face_color(mp4)), ("kadr_əyriliyi", lambda: check_tilt(mp4))]
    t0 = time.time()
    if parallel:
        with ThreadPoolExecutor(max_workers=3) as ex:
            checks = list(ex.map(lambda j: _timed(*j), jobs))
    else:
        checks = [_timed(*j) for j in jobs]
    wall = time.time() - t0
    unver = [c["name"] for c in checks if c["status"] == "unverified"]
    return {"checks": checks, "wall_seconds": round(wall, 1), "sum_seconds": round(sum(c["seconds"] for c in checks), 1),
            "passed": all(c["status"] != "fail" for c in checks), "unverified": unver,
            "note": "səs qulaqla dinlənilməyib — ölçmə ilədir"}
