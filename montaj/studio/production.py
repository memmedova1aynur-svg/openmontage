"""Real istehsalat icraçısı: icazəli tapşırıq → Drive-dan yüklə → pipeline (müştəri DNA parametrləri) → QC → müştərinin Drive təhvil qovluğuna yüklə → AWAITING_APPROVAL.

Qaydalar: orijinallar yalnız oxunur; hazır fayl YENİ fayl kimi yüklənir (üzərinə yazılmır/paylaşılmır/silinmir); icazə `queue.production_allowed`;
qorunan (təsdiqli/paylaşılmış) və artıq işlənmiş mənbə rədd edilir; yekun status həmişə AWAITING_APPROVAL (insan baxışı olmadan COMPLETED yoxdur).
Dürüstlük: transkript ASR-dır (Azərbaycan dili üçün səhv ola bilər) → altyazı mətni insan yoxlaması tələb edir (`subtitle_review_required`).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from montaj import fonts, music
from montaj.agency import drive_exchange as dx
from montaj.agency import drive_flow as df
from montaj.agency import gdrive_transfer as gt
from montaj.agency import queue, records, services, workspace
from montaj.studio import pipeline, profile

SCOPE = Path(__file__).with_name("production_scope.json")
WORK = Path("/tmp/prod")
UNSHARP = "unsharp=5:5:0.14:5:5:0.0"
ADAPTERS: dict[str, dict[str, Any]] = {
    "_default": {"hflip": False, "color_vf": "eq=contrast=1.02:saturation=1.0", "silence_min_s": 0.5, "music_query": "upbeat corporate", "music_gain": 0.10, "font": ("Montserrat", 700),
                 "dna_note": "təsdiqli Editing DNA yoxdur → neytral təbii parametrlər (provisional)"},
    # client_memory.approved_style (user_confirmed): güzgü çəkilişi → hflip; təbii rəng (yalnız yüngül kəskinlik); sükut ≥0,28 s kəsilir; Mixkit kids dinamik −21 dB + ducking
    "Günel Dəmirova": {"hflip": True, "color_vf": UNSHARP, "silence_min_s": 0.3, "zoom_max": 1.08, "voice_filter": "highpass=f=150,afftdn=nf=-25", "hook_from_speech": True,
                       "applied_rules": ["Bütün videolarda reklamdakı təbii rəng", "Böyütmə ≤~1,2×", "Hər videoya ayrıca IG versiyası (≤48 MB)", "Caption-lar uzunmüddətli yaddaşa yazılmır"], "music_query": "kids happy upbeat", "music_gain": 0.09, "font": ("Montserrat", 700),
                       "dna_note": "client_memory: hflip, təbii rəng+unsharp 0.14, sükut ≥0.28 s, musiqi −21 dB + ducking, Montserrat Bold; sarı marker/kart altyazı HƏLƏ tətbiq olunmur"},
}


class ProductionError(Exception):
    pass


def _corrections(client: str) -> dict[str, str]:
    p = workspace._dir(client) / "asr_corrections.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _make_transcriber(client: str):
    """faster-whisper + müştəri üzrə YOXLANMIŞ orfoqrafiya düzəlişləri (yalnız aydın ASR səhvləri; mənanı dəyişən təxmin yoxdur)."""
    import re as _re

    from montaj import transcribe
    corr = {k.lower(): v for k, v in _corrections(client).items()}

    def run(path: Path) -> list[dict[str, Any]]:
        dur = pipeline.probe(path)["duration"]
        words = transcribe.transcribe(path, 0, dur, "az")["words"]
        for w in words:
            m = _re.match(r"^(\W*)(.*?)(\W*)$", w["w"], _re.DOTALL)
            pre, core, post = m.groups()
            fix = corr.get(core.lower())
            if fix:
                w["w"] = pre + (fix[0].upper() + fix[1:] if core[:1].isupper() else fix) + post
                w["corrected"] = True
        return words
    return run


def scope() -> dict[str, Any]:
    return json.loads(SCOPE.read_text(encoding="utf-8"))


def _ledger_path(client: str) -> Path:
    return workspace._dir(client) / "production_ledger.json"


def ledger(client: str) -> dict[str, Any]:
    p = _ledger_path(client)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"client": client, "items": {}}


def _save_ledger(client: str, led: dict[str, Any]) -> None:
    p = _ledger_path(client)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(led, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def in_client_tree(client: str, file_id: str, max_depth: int = 8) -> bool:
    roots = set(scope()["raw_roots"].get(client, []))
    cur, depth = file_id, 0
    while cur and depth < max_depth:
        m = gt.metadata(cur) if depth == 0 else dx._file_meta(cur)
        if not m or m.get("trashed"):
            return False
        par = (m.get("parents") or [None])[0]
        if par in roots:
            return True
        cur, depth = par, depth + 1
    return False


def check_source(client: str, file_id: str) -> dict[str, Any]:
    ok, why = queue.production_allowed(client, "MONTAGE")
    if not ok:
        raise ProductionError(f"icazə yoxdur: {why}")
    sc = scope()
    prot = sc["protected_sources"].get(client) or {}
    meta = gt.metadata(file_id)
    if any(meta["name"].upper().startswith(pf) for pf in prot.get("prefixes", [])):
        raise ProductionError(f"qorunan mənbə (təsdiqlənib/paylaşılıb): {meta['name']}")
    if prot.get("names") and not prot.get("prefixes"):
        raise ProductionError(prot["reason"])
    if not str(meta.get("mimeType", "")).startswith("video/"):
        raise ProductionError("mənbə video deyil")
    if not in_client_tree(client, file_id):
        raise ProductionError("mənbə bu müştərinin raw qovluğunun altında deyil (yanlış müştəri riski)")
    prior = ledger(client)["items"].get(file_id)
    if prior and prior.get("status") in ("AWAITING_APPROVAL", "COMPLETED"):
        raise ProductionError(f"bu mənbə artıq işlənib: {prior['status']}")
    return meta


def run_montage(client: str, file_id: str, *, work: Path = WORK, upload: bool = True, direct: bool = True) -> dict[str, Any]:
    t0 = time.time()
    meta = check_source(client, file_id)
    cdir = work / profile.slug(client)
    src_dir = cdir / "src"
    src_dir.mkdir(parents=True, exist_ok=True)
    local = src_dir / meta["name"]
    dl = gt.download(file_id, local)
    if meta.get("md5Checksum") and dl["md5"] != meta["md5Checksum"]:
        raise ProductionError("yüklənmiş mənbənin MD5-i Drive ilə uyğun gəlmir")
    from montaj.studio.pipeline import sha
    src_hash = sha(local)
    ad = {**ADAPTERS["_default"], **ADAPTERS.get(client, {})}
    fam, wt = ad["font"]
    ttf = fonts.ttf_path(fam, wt)
    shoot = (meta.get("createdTime") or "2026-12-03")[:10]
    folder = f"{client} — Çəkiliş {shoot[8:10]}.{shoot[5:7]}.{shoot[2:4]}"
    mus_path, mus_info = None, None
    try:
        found, _notes = music.find(ad["music_query"], [], 25, 140, 3)
        if found:
            got = music.download(found[:1], cdir / "music")
            if got:
                mus_path, mus_info = got[0].get("file"), {k: got[0].get(k) for k in ("name", "url", "license", "author", "source") if got[0].get(k)}
    except Exception as e:  # noqa: BLE001 — musiqi tapılmasa musiqisiz davam, açıq qeyd
        mus_info = {"error": str(e)[:120]}
    month_ok = services.is_service_allowed(client, "Montaj", services.current_month())[0]
    transcriber = _make_transcriber(client)
    opts = {"zoom_max": ad.get("zoom_max", 0), "voice_filter": ad.get("voice_filter", ""), "hook_from_speech": ad.get("hook_from_speech", False), "applied_rules": ad.get("applied_rules", []), "max_mb": 48,
            "hflip": ad["hflip"], "color_vf": ad["color_vf"], "silence_min_s": ad["silence_min_s"], "music_path": mus_path, "music_gain": ad["music_gain"], "sfx": True,
            "font_family": fam, "font_file": ttf, "font_dir": str(Path(ttf).parent), "purpose": "montaj tapşırığı", "package_ok": bool(month_ok)}
    job = pipeline.Job(root=cdir / "jobs", folder_name=folder, files=[local], mode="real", options=opts, direct_authorized=direct, transcriber=transcriber)
    # cover/caption mətni transkriptdən (uydurma yoxdur): ilk cümlənin başlanğıcı
    st = job.run(resume=True)
    if st["status"] != "DONE":
        return {"ok": False, "status": st["status"], "block": st.get("block"), "detail": st.get("detail") or st.get("error")}
    res = {"ok": True, "state": st, "local_final": st["export"]["path"], "src_sha256": src_hash, "music": mus_info, "adapter_note": ad["dna_note"],
           "seconds_total": round(time.time() - t0, 1)}
    if st["subtitles"]["max_chars"] > 0:
        res["subtitle_review_required"] = True
    if upload and scope().get("drive_upload", True):
        delivery = workspace.load(client, df.FOLDERS, {}).get("delivery")
        if not delivery:
            raise ProductionError("təhvil qovluğu qeydə alınmayıb")
        name = f"{profile.slug(client)}_{meta['name'][:8]}_montaj_v1_AWAITING_APPROVAL.mp4"
        up = gt.upload(Path(st["export"]["path"]), delivery, name)
        ver = dx.verify_destination(client, up["id"], up["md5"])
        res["drive"] = {"id": up["id"], "name": up["name"], "link": ver["link"], "md5": up["md5"], "size": up["size"], "folder": delivery}
        led = ledger(client)
        led["items"][file_id] = {"name": meta["name"], "status": "AWAITING_APPROVAL", "output_id": up["id"], "link": ver["link"], "date": time.strftime("%Y-%m-%d"), "qc": st["qc"]["score"]["decision"]}
        _save_ledger(client, led)
        records.record(source_file_id=file_id, client=client, montage_date=time.strftime("%Y-%m-%d"), status="WAITING APPROVAL", output_link=ver["link"])
    return res
