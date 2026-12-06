"""Avtomatik video istehsalat pipeline-ı: material → müştəri → təsnifat → transkripsiya → təmizləmə → kəsim/montaj → altyazı →
musiqi/SFX/səs → Reels ixracı → cover/caption → QC → müştəriyə aid arxiv.

Qorumalar
* Orijinal fayllar YALNIZ oxunur; işin əvvəlində və sonunda SHA-256 müqayisə olunur (dəyişiklik = xəta). Çıxışlar həmişə `<kök>/<müştəri>/…` altındadır.
* Təkrar əməliyyat: (client_id, md5) üçün `processed.json`; eyni material ikinci dəfə emal olunmur. Yarımçıq iş `resume()` ilə qaldığı mərhələdən davam edir.
* Yanlış müştəri: qovluq adından müştəri aşkarlanır; elan olunan client_id ilə uyğun gəlməsə BLOK.
* `mode="real"`: readiness + yaradıcı qapı + arxiv siyasəti + `queue.can_enable()` — qapı bağlıdırsa yalnız DRY_RUN (render yoxdur). Bu modul qapını AÇMIR.
* `mode="synthetic"`: sınaq materialı ilə tam icra (real müştəri və registry toxunulmur).
Heç nə Drive-a yüklənmir və heç yerə paylaşılmır.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from montaj.studio import design, profile, scoring

STAGES = ("identify", "classify", "transcribe", "clean", "cut", "subtitles", "audio", "export", "cover", "caption", "qc", "archive")
ARCHIVE_CUTOFF = "2026-12-01"
FOLDER_RE = re.compile(r"^(?P<client>.+?)\s*[—–-]\s*Çəkiliş\s+(?P<d>\d{2})\.(?P<m>\d{2})\.(?P<y>\d{2})\s*$")
BTS_HINTS = ("bts", "funny", "blooper", "behind", "gülməli", "kamera arxası")
FAULT: dict[str, Any] = {}                             # sınaq üçün: {"stage": "cut", "times": 1} — bir dəfə sınıq simulyasiyası


class PipelineError(Exception):
    pass


def sh(cmd: list[str], *, timeout: int = 600) -> subprocess.CompletedProcess[str]:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    if r.returncode != 0:
        raise PipelineError(f"{cmd[0]} xətası: {r.stderr.strip()[-400:]}")
    return r


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def probe(path: Path) -> dict[str, Any]:
    j = json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), {})
    num, _, den = (v.get("r_frame_rate") or "0/1").partition("/")
    return {"width": v.get("width"), "height": v.get("height"), "vcodec": v.get("codec_name"), "acodec": a.get("codec_name"),
            "fps": round(float(num) / float(den or 1), 2) if v else 0, "duration": float(j["format"].get("duration") or 0), "size": int(j["format"].get("size") or 0)}


def mean_volume(path: Path) -> float | None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True, check=False)
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None


def silences(path: Path, noise_db: int = -32, min_d: float = 0.6) -> list[tuple[float, float]]:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"silencedetect=noise={noise_db}dB:d={min_d}", "-vn", "-f", "null", "-"], capture_output=True, text=True, check=False)
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", r.stderr)]
    return [(max(0.0, a), b) for a, b in zip(st, en, strict=False)]


def _protect(cuts: list[tuple[float, float]], words: list[dict[str, Any]], fillers: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Sükut kəsimi heç vaxt danışılan sözün içinə düşməsin: kəsim aralığı qonşu sözlərin arasına sıxılır (Whisper vaxtları qeyri-dəqiq ola bilər)."""
    fset = {(round(a, 2), round(b, 2)) for a, b in fillers}
    spoken = [w for w in words if not any(abs(w["s"] - a) < 0.2 and abs(w["e"] - b) < 0.2 for a, b in fset)]
    out = []
    for ca, cb in cuts:
        for _ in range(6):
            hit = next((w for w in spoken if w["e"] + 0.06 > ca and w["s"] - 0.06 < cb), None)
            if not hit:
                break
            if hit["s"] - ca < cb - hit["e"]:
                ca = max(ca, hit["e"] + 0.06)
            else:
                cb = min(cb, hit["s"] - 0.06)
        if cb - ca >= 0.2:
            out.append((ca, cb))
    return out


def keep_segments(dur: float, sil: list[tuple[float, float]], fillers: list[tuple[float, float]], pad: float = 0.2, min_keep: float = 0.5,
                  words: list[dict[str, Any]] | None = None) -> list[tuple[float, float]]:
    scut = [(a + pad, b - pad) for a, b in sil if b - a > 2 * pad + 0.2]
    if words:
        scut = _protect(scut, words, fillers)
    cut = scut + [(max(0.0, a - 0.03), b + 0.03) for a, b in fillers]
    cut.sort()
    merged: list[list[float]] = []
    for a, b in cut:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    keep, t = [], 0.0
    for a, b in merged:
        if a - t >= min_keep:
            keep.append((round(t, 3), round(a, 3)))
        t = max(t, b)
    if dur - t >= min_keep:
        keep.append((round(t, 3), round(dur, 3)))
    return keep or [(0.0, round(dur, 3))]


def remap(words: list[dict[str, Any]], keep: list[tuple[float, float]]) -> list[dict[str, Any]]:
    out, off = [], 0.0
    for a, b in keep:
        for w in words:
            if w["s"] >= a - 1e-6 and w["e"] <= b + 1e-6:
                out.append({**w, "s": round(w["s"] - a + off, 3), "e": round(w["e"] - a + off, 3)})
        off += b - a
    return out


def _ass_t(t: float) -> str:
    h, rem = divmod(max(0.0, t), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def captions_from_words(words: list[dict[str, Any]], max_words: int = 4, max_chars: int = 26) -> list[tuple[float, float, str]]:
    caps, cur = [], []
    for w in words:
        trial = " ".join([*(x["w"] for x in cur), w["w"]])
        if cur and (len(cur) >= max_words or len(trial) > max_chars or w["s"] - cur[-1]["e"] > 0.8):
            caps.append((cur[0]["s"], cur[-1]["e"] + 0.05, " ".join(x["w"] for x in cur)))
            cur = []
        cur.append(w)
    if cur:
        caps.append((cur[0]["s"], cur[-1]["e"] + 0.05, " ".join(x["w"] for x in cur)))
    return caps


def write_ass(path: Path, caps: list[tuple[float, float, str]], hook: str | None, font: str, hook_until: float = 2.5, fontfile: Path | None = None) -> None:
    allt = " ".join([c[2] for c in caps] + ([hook] if hook else []))
    miss = design.missing_glyphs(allt, fontfile or design.font_path("Inter", True))
    if miss:
        raise PipelineError(f"altyazı şrifti glifləri yoxdur: {''.join(miss)}")
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Italic,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\n"
            f"Style: Cap,{font},64,&H00FFFFFF,&H00000000,&H64000000,1,0,1,5,0,2,90,90,360\n"
            f"Style: Hook,{font},84,&H0000D7FF,&H00000000,&H64000000,1,0,1,6,0,8,90,90,260\n\n"
            "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = []
    if hook:
        ev.append(f"Dialogue: 1,{_ass_t(0.0)},{_ass_t(hook_until)},Hook,,0,0,0,,{hook}")
    for a, b, t in caps:
        ev.append(f"Dialogue: 0,{_ass_t(a)},{_ass_t(b)},Cap,,0,0,0,,{t}")
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def loudnorm_two_pass(src: Path, dst: Path, *, extra_inputs: list[str] | None = None, filt: str | None = None, target: float = -14.0) -> None:
    """Hədəf −14 LUFS, pik ≤ −1.5 dBTP: əvvəl ölçür, sonra xətti tətbiq edir (tək keçid ±1 LU-dan çox sapa bilər)."""
    base = ["ffmpeg", "-y", "-hide_banner", "-i", str(src), *(extra_inputs or [])]
    pre = f"{filt}," if filt else ""
    m = subprocess.run([*base, "-filter_complex", f"{pre}loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json[m]", "-map", "[m]", "-f", "null", "-"], capture_output=True, text=True, check=False)
    j = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", m.stderr, re.DOTALL)
    if m.returncode != 0 or not j:
        raise PipelineError("loudnorm ölçməsi alınmadı: " + m.stderr[-300:])
    s = json.loads(j.group(0))
    ln = (f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={s['input_i']}:measured_TP={s['input_tp']}:measured_LRA={s['input_lra']}"
          f":measured_thresh={s['input_thresh']}:offset={s['target_offset']}:linear=true")
    sh([*base, "-filter_complex", f"{pre}{ln},aresample=48000[o]", "-map", "[o]", "-c:a", "pcm_s16le", str(dst)])


def parse_folder(name: str) -> dict[str, Any] | None:
    m = FOLDER_RE.match(name)
    if not m:
        return None
    return {"client_name": m["client"].strip(), "shoot_date": f"20{m['y']}-{m['m']}-{m['d']}"}


def _atomic_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


class Job:
    """Bir müştəri + bir çəkiliş qovluğu = bir iş. `run()` tam icra, `resume()` qaldığı yerdən."""

    def __init__(self, *, root: Path, folder_name: str, files: list[Path], declared_client_id: str | None = None, mode: str = "synthetic",
                 names: list[str] | None = None, transcriber: Callable[[Path], list[dict[str, Any]]] | None = None, options: dict[str, Any] | None = None,
                 direct_authorized: bool = False, resolve_client: Callable[[str], dict[str, Any]] | None = None):
        self.root, self.folder_name, self.files = Path(root), folder_name, [Path(f) for f in files]
        self.declared_client_id, self.mode, self.names = declared_client_id, mode, names
        self.transcriber, self.options, self.direct = transcriber, options or {}, direct_authorized
        self.resolve_client = resolve_client
        self.state: dict[str, Any] = {}
        self.dir: Path | None = None

    # ── yardımçılar ────────────────────────────────────────────────────────
    def _sig(self) -> str:
        return hashlib.sha1("|".join(sorted(sha(f) for f in self.files) + [self.folder_name]).encode()).hexdigest()[:12]

    def _path(self, name: str) -> Path:
        assert self.dir is not None
        p = (self.dir / name).resolve()
        if not str(p).startswith(str(self.dir.resolve())):
            raise PipelineError("çıxış yolu müştəri iş qovluğundan kənardadır")
        return p

    def _save(self) -> None:
        _atomic_json(self._path("job.json"), self.state)

    # ── mərhələlər ────────────────────────────────────────────────────────
    def st_identify(self) -> dict[str, Any]:
        info = parse_folder(self.folder_name)
        if not info:
            raise PipelineError("qovluq adı «Müştəri — Çəkiliş DD.MM.YY» formatında deyil")
        if self.mode == "real":
            res = (self.resolve_client or _resolve_real)(info["client_name"])
        else:
            nm = self.names or []
            hit = [n for n in nm if n.lower() == info["client_name"].lower()]
            res = {"client": hit[0] if len(hit) == 1 else None, "client_id": f"CL-{profile.slug(hit[0])}" if len(hit) == 1 else None, "technical_ready": True, "blockers": []}
        if not res.get("client"):
            return {"ok": False, "block": "MÜŞTƏRİ_TANINMADI", "detail": info["client_name"]}
        if self.declared_client_id and self.declared_client_id != res["client_id"]:
            return {"ok": False, "block": "YANLIŞ_MÜŞTƏRİ", "detail": f"elan olunan {self.declared_client_id} ≠ aşkarlanan {res['client_id']}"}
        out = {"ok": True, **res, **info, "archive": info["shoot_date"] < ARCHIVE_CUTOFF}
        if out["archive"] and not self.direct:
            return {**out, "ok": False, "block": "ARXİV_MATERİAL", "detail": f"çəkiliş {info['shoot_date']} < {ARCHIVE_CUTOFF}: yalnız istifadəçinin birbaşa tapşırığı ilə"}
        if self.mode == "real":
            from montaj.agency import queue
            blockers = list(res.get("blockers") or [])
            gate = profile.production_gate(res["client"])
            if not gate["ok"]:
                blockers.append("yaradıcı məlumat çatışmır: " + ", ".join(gate["missing"]))
            if blockers:
                return {**out, "ok": False, "block": "HAZIRLIQ_BLOKU", "detail": "; ".join(blockers)}
            ok_p, why_p = queue.production_allowed(res["client"], "MONTAGE")
            if not ok_p:
                return {**out, "ok": False, "block": "DRY_RUN_AVTOMATİKA_BAĞLI", "detail": f"istehsalat icazəsi yoxdur: {why_p}; render edilmir"}
        return out

    def st_classify(self) -> dict[str, Any]:
        seen: dict[str, str] = {}
        items = []
        for f in self.files:
            m5 = md5(f)
            p = probe(f)
            vol = mean_volume(f) if p["acodec"] else None
            dup = seen.get(m5)
            seen.setdefault(m5, f.name)
            low = f.name.lower()
            role = "duplicate" if dup else "bts_candidate" if any(h in low for h in BTS_HINTS) else "unusable" if p["duration"] < 1.0 else "main" if (vol is not None and vol > -45) else "broll"
            items.append({"name": f.name, "path": str(f), "md5": m5, "sha256": sha(f), "role": role, "duplicate_of": dup, "mean_volume": vol, **p})
        mains = sorted((i for i in items if i["role"] == "main"), key=lambda i: -i["duration"])
        if not mains:
            return {"ok": False, "block": "ƏSAS_VİDEO_YOXDUR", "items": items}
        return {"ok": True, "items": items, "main": mains[0]["path"], "bts": [i["path"] for i in items if i["role"] == "bts_candidate"],
                "duplicates": [i["name"] for i in items if i["role"] == "duplicate"]}

    def st_transcribe(self) -> dict[str, Any]:
        main = Path(self.state["classify"]["main"])
        if self.transcriber:
            words, engine = self.transcriber(main), "injected"
        else:
            from montaj import transcribe
            words, engine = transcribe.transcribe(main, 0, probe(main)["duration"], "az")["words"], "faster-whisper"
        return {"words": words, "engine": engine, "n_words": len(words)}

    def st_clean(self) -> dict[str, Any]:
        main = Path(self.state["classify"]["main"])
        dur = probe(main)["duration"]
        from montaj import transcribe
        fill = transcribe.filler_ranges(self.state["transcribe"]["words"])
        sil = silences(main, min_d=float(self.options.get("silence_min_s", 0.6)))
        keep = keep_segments(dur, sil, fill, words=self.state["transcribe"]["words"])
        return {"duration": dur, "silences": sil, "fillers": fill, "keep": keep, "kept_s": round(sum(b - a for a, b in keep), 2), "removed_s": round(dur - sum(b - a for a, b in keep), 2)}

    def st_cut(self) -> dict[str, Any]:
        main = Path(self.state["classify"]["main"])
        keep = self.state["clean"]["keep"]
        parts_v = "".join(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS[a{i}];" for i, (a, b) in enumerate(keep))
        cat = "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[cv][ca]"
        color = self.options.get("color_vf", "eq=contrast=1.03:saturation=1.05:gamma=1.0,colorbalance=rs=0.01:bs=-0.01")       # təbii: yüngül kontrast/doyma, dəri tonuna toxunmur
        flip = "hflip," if self.options.get("hflip") else ""
        zoom = ""
        zmax = float(self.options.get("zoom_max", 0))
        if zmax > 1.0:
            wk = remap(self.state["transcribe"]["words"], keep)
            ends = [w["e"] for w in wk if w["w"].rstrip().endswith((".", "?", "!"))]
            tot = sum(b - a for a, b in keep)
            marks = [0.0]
            for e_ in ends + [tot]:
                if e_ - marks[-1] >= 3.0:
                    marks.append(round(e_, 2))
            if marks[-1] < tot - 1e-3:
                marks[-1] = round(tot, 2)
            expr = "1"
            for i in range(len(marks) - 1, 0, -1):
                a, b = marks[i - 1], marks[i]
                lo, hi = (1.0, zmax) if (i % 2) else (zmax, 1.0)
                seg = f"{lo}+({hi}-{lo})*(t-{a})/{max(b - a, 0.1)}"
                expr = f"if(lt(t,{b}),{seg},{expr})"
            zoom = f"scale=w='trunc(1080*({expr})/2)*2':h='trunc(1920*({expr})/2)*2':eval=frame,crop=1080:1920,"
        vf = f"[cv]{flip}scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zoom}{color},fps=30,format=yuv420p[vo]"
        out = self._path("cut.mp4")
        sh(["ffmpeg", "-y", "-hide_banner", "-i", str(main), "-filter_complex", parts_v + cat + ";" + vf, "-map", "[vo]", "-map", "[ca]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(out)])
        words = remap(self.state["transcribe"]["words"], keep)
        from montaj import transcribe as _tr
        fill_n = len(_tr.filler_ranges(self.state["transcribe"]["words"]))
        lost = len(self.state["transcribe"]["words"]) - len(words) - fill_n
        if lost > 0:
            raise PipelineError(f"kəsim {lost} sözü itirdi (söz kəsilməməlidir)")
        return {"path": str(out), "words": words, "duration": probe(out)["duration"], "boundaries": [round(sum(b - a for a, b in keep[: i + 1]), 3) for i in range(len(keep) - 1)],
                "color": self.options.get("color_vf", "eq contrast 1.03 / saturation 1.05 + yüngül colorbalance (təbii)"), "hflip": bool(self.options.get("hflip")), "zoom_max": float(self.options.get("zoom_max", 0)), "reframe": "9:16 mərkəz kəsik"}

    def st_subtitles(self) -> dict[str, Any]:
        words = self.state["cut"]["words"]
        caps = captions_from_words(words)
        hook = self.options.get("hook_text")
        ass = self._path("subs.ass")
        ff_ = self.options.get("font_file")
        write_ass(ass, caps, hook, self.options.get("font_family", "Inter"), fontfile=Path(ff_) if ff_ else None)
        out = self._path("subbed.mp4")
        sh(["ffmpeg", "-y", "-hide_banner", "-i", self.state["cut"]["path"], "-vf", f"ass={ass}:fontsdir={self.options.get('font_dir') or design.FONT_DIRS[0]}", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(out)], timeout=900)
        longest = max((len(c[2]) for c in caps), default=0)
        cps = max(((len(c[2]) / max(0.2, c[1] - c[0])) for c in caps), default=0)
        return {"path": str(out), "ass": str(ass), "n_captions": len(caps), "max_chars": longest, "max_cps": round(cps, 1), "subtitles_ok": bool(caps) and longest <= 28 and cps <= 25, "hook_text": hook}

    def st_audio(self) -> dict[str, Any]:
        cut = self.state["cut"]
        mus, sfx = self.options.get("music_path"), bool(self.options.get("sfx"))
        notes = []
        ins = ["-i", self.state["cut"]["path"]]
        has_mus = bool(mus)
        vc = self.options.get("voice_filter", "")
        vc = f"{vc}," if vc else ""
        filt = [f"[0:a]{vc}aresample=48000,volume=1.0,asplit=2[vo][vosc]"] if has_mus else [f"[0:a]{vc}aresample=48000,volume=1.0[vo]"]
        mix = "[vo]"
        idx = 1
        if mus:
            ins += ["-stream_loop", "-1", "-i", str(mus)]
            filt.append(f"[{idx}:a]aresample=48000,volume={self.options.get("music_gain", 0.22)}[mu];[mu][vosc]sidechaincompress=threshold=0.04:ratio=8:attack=20:release=400[duck]")
            mix += "[duck]"
            idx += 1
        else:
            notes.append("musiqi seçilmədi (lisenziyalı trek verilməyib)")
        sfx_times = []
        if sfx and cut["boundaries"]:
            for t in cut["boundaries"][:3]:
                sfx_times.append(t)
                ins += ["-f", "lavfi", "-t", "0.4", "-i", "anoisesrc=d=0.4:c=pink:r=48000:a=0.5"]
                filt.append(f"[{idx}:a]highpass=f=800,lowpass=f=6000,afade=t=in:d=0.12,afade=t=out:st=0.2:d=0.2,volume=0.35,adelay={int(max(0, t - 0.25) * 1000)}|{int(max(0, t - 0.25) * 1000)}[s{idx}]")
                mix += f"[s{idx}]"
                idx += 1
        n = mix.count("[") // 1
        filt.append(f"{mix}amix=inputs={n}:duration=first:normalize=0[mx]")
        out = self._path("mix.wav")
        tmp = self._path("mix_pre.wav")
        sh(["ffmpeg", "-y", "-hide_banner", *ins, "-filter_complex", ";".join(filt), "-map", "[mx]", "-t", str(cut["duration"]), "-c:a", "pcm_s16le", str(tmp)])
        loudnorm_two_pass(tmp, out)
        return {"path": str(out), "music": bool(mus), "sfx_at": sfx_times, "notes": notes, "target_lufs": -14, "voice_filter": self.options.get("voice_filter", "")}

    def st_export(self) -> dict[str, Any]:
        out = self._path("final.mp4")
        sh(["ffmpeg", "-y", "-hide_banner", "-i", self.state["subtitles"]["path"], "-i", self.state["audio"]["path"], "-map", "0:v", "-map", "1:a", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)])
        p = probe(out)
        mm = self.options.get("max_mb")
        if mm and p["size"] > mm * 1e6:
            # həddi aşan fayl: bitrate-i müddətə görə hesablayıb yenidən kodla (rədd etmə)
            dur = max(float(p.get("duration") or 1), 1.0)
            vb = int((mm * 0.93 * 8e6 / dur) - 192_000)
            big = out
            out = self._path("final_small.mp4")
            sh(["ffmpeg", "-y", "-hide_banner", "-i", str(big), "-c:v", "libx264", "-preset", "medium", "-b:v", str(max(vb, 600_000)),
                "-maxrate", str(max(int(vb * 1.2), 700_000)), "-bufsize", str(max(vb * 2, 1_400_000)), "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart", str(out)])
            p = probe(out)
            if p["size"] > mm * 1e6:
                raise PipelineError(f"ixrac faylı {p['size'] / 1e6:.1f} MB > {mm} MB (yenidən kodlamadan sonra)")
        if (p["width"], p["height"], p["vcodec"]) != (1080, 1920, "h264"):
            raise PipelineError(f"ixrac formatı yanlışdır: {p}")
        return {"path": str(out), **p}

    def st_cover(self) -> dict[str, Any]:
        fr = self._path("frame.png")
        sh(["ffmpeg", "-y", "-hide_banner", "-ss", "1.0", "-i", self.state["export"]["path"], "-frames:v", "1", str(fr)])
        title = self.options.get("cover_title") or self.options.get("hook_text") or " ".join(w["w"] for w in self.state["cut"]["words"][:6])
        meta = design.render_reels_cover(self.state["identify"]["client"], title, self._path("cover"), frame=fr)
        ver = design.verify(meta)
        return {**meta, "verify": ver, "ok": ver["ok"], "problems": ver["problems"], "glyphs_ok": not design.missing_glyphs(title, design.font_path("Inter", True))}

    def st_caption(self) -> dict[str, Any]:
        words = self.state["cut"]["words"]
        text = " ".join(w["w"] for w in words)
        sent = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        first = self.options.get("hook_text") or (sent[0] if sent else "")
        body = " ".join(sent[1:3]) if len(sent) > 1 else text
        cp = profile.load(self.state["identify"]["client"])["sections"]["copywriting"]["data"]
        hc = cp.get("hook_cta")
        cta = self.options.get("cta") or (hc[0] if isinstance(hc, list) and hc else None)
        parts = [first, "", body] + (["", cta] if cta else [])
        cap = "\n".join(p for p in parts)
        return {"text": cap, "draft": True, "needs_review": True, "cta_source": "seçim/profil" if cta else None, "hashtags": [],
                "note": "şablon əsaslı qaralama (heç bir LLM/uydurma yoxdur); hashtag və CTA yalnız profildə/seçimdə varsa; mətni insan yoxlayır"}

    def _first_sentence(self) -> str:
        t = " ".join(w["w"] for w in self.state["cut"]["words"])
        m = re.split(r"(?<=[.!?])\s+", t)
        return m[0] if m else t

    def st_qc(self) -> dict[str, Any]:
        from montaj import final_qa
        from montaj import qc as qcm
        fin = Path(self.state["export"]["path"])
        lufs, tp = final_qa.loudness(fin)
        black = qcm.black_frames(fin)
        frozen = qcm.frozen_frames(fin)
        words = self.state["cut"]["words"]
        pauses = final_qa.pauses(words)
        keep = self.state["clean"]["keep"]
        rules = list(self.options.get("applied_rules") or [])
        prof = profile.load(self.state["identify"]["client"])
        gate = profile.production_gate(self.state["identify"]["client"])
        sub = self.state["subtitles"]
        client = self.state["identify"]["client"]
        ctx = {"gate": gate, "tokens": profile.visual_tokens(client),
               "confirmed_rules": [r["rule"] for r in prof["custom_rules"] if r["confirmed"]], "hook_text": self.options.get("hook_text") or (self._first_sentence() if self.options.get("hook_from_speech") else None),
               "video": {"probe": probe(fin), "lufs": lufs, "true_peak": tp, "black": black, "frozen": frozen, "long_pauses": len(pauses), "avg_shot_s": round(sum(b - a for a, b in keep) / len(keep), 2),
                         "subtitles_ok": sub["subtitles_ok"], "first_caption_start": (words[0]["s"] if words else None), "applied_rules": rules},
               "cover": {**self.state["cover"]["verify"], "glyphs_ok": self.state["cover"]["glyphs_ok"]}, "caption": self.state["caption"]["text"],
               "feed": self.options.get("feed"), "purpose": {"declared": self.options.get("purpose"), "cta_in_caption": bool(self.state["caption"]["cta_source"]), "package_ok": self.options.get("package_ok")},
               "facts": {"fact_errors": self.options.get("fact_errors", [])}, "privacy": {"violations": self.options.get("privacy_violations", [])},
               "client_check": {"declared": self.declared_client_id or self.state["identify"]["client_id"], "detected": self.state["identify"]["client_id"],
                                "match": (self.declared_client_id or self.state["identify"]["client_id"]) == self.state["identify"]["client_id"]},
               "human": self.options.get("human"), "human_is_simulated": bool(self.options.get("human_is_simulated"))}
        return {"score": scoring.score(ctx), "ctx_summary": {"lufs": lufs, "true_peak": tp, "black": black, "frozen": frozen, "long_pauses": len(pauses)}}

    def st_archive(self) -> dict[str, Any]:
        client = self.state["identify"]["client"]
        arch = self.root / profile.slug(client) / "archive" / self.state["job_id"]
        (arch / "outputs").mkdir(parents=True, exist_ok=True)
        outs = {}
        for name, src in (("final.mp4", self.state["export"]["path"]), ("cover.png", self.state["cover"]["path"])):
            shutil.copy2(src, arch / "outputs" / name)
            outs[name] = sha(arch / "outputs" / name)
        (arch / "outputs" / "caption.txt").write_text(self.state["caption"]["text"], encoding="utf-8")
        for f in self.files:                                   # orijinallar dəyişməyib?
            before = next(i["sha256"] for i in self.state["classify"]["items"] if i["name"] == f.name)
            if sha(f) != before:
                raise PipelineError(f"ORİJİNAL DƏYİŞİB: {f.name}")
        man = {"job_id": self.state["job_id"], "client": client, "client_id": self.state["identify"]["client_id"], "shoot_date": self.state["identify"]["shoot_date"], "mode": self.mode,
               "sources": [{"name": i["name"], "md5": i["md5"], "sha256": i["sha256"], "role": i["role"]} for i in self.state["classify"]["items"]], "originals_unchanged": True,
               "outputs": outs, "qc": {"decision": self.state["qc"]["score"]["decision"], "total": self.state["qc"]["score"]["total"], "auto_pct": self.state["qc"]["score"]["auto_total_pct"]},
               "stage_seconds": self.state["timing"], "uploaded_to_drive": False, "published": False, "synthetic": self.mode == "synthetic"}
        _atomic_json(arch / "manifest.json", man)
        return {"archive_dir": str(arch), "manifest": str(arch / "manifest.json"), "originals_unchanged": True}

    # ── icra ───────────────────────────────────────────────────────────────
    def _registry(self) -> Path:
        return self.root / "processed.json"

    def _processed(self) -> dict[str, Any]:
        p = self._registry()
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}

    def run(self, resume: bool = False) -> dict[str, Any]:
        t0 = time.time()
        # ilkin: dir/identify
        if not self.state:
            self.state = {"status": "NEW", "stages": {}, "timing": {}}
        if not self.files or any(not f.is_file() for f in self.files):
            raise PipelineError("mənbə fayllardan biri yoxdur")
        tmp_dir = self.root / "_pending"
        self.dir = tmp_dir
        ident = self.st_identify()
        self.state["identify"] = ident
        if not ident["ok"]:
            self.state.update(status="BLOCKED", block=ident["block"], detail=ident.get("detail"))
            return self.state
        client = ident["client"]
        self.dir = self.root / profile.slug(client) / self._sig()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.state["job_id"] = self._sig()
        self.state["stages"]["identify"] = "DONE"
        prior = self._path("job.json")
        if prior.is_file() and resume:
            old = json.loads(prior.read_text(encoding="utf-8"))
            if old.get("status") == "DONE":
                return {**old, "status": "ALREADY_DONE"}
            self.state = {**old, "identify": ident}
        else:
            keys = []
            for f in self.files:
                keys.append(f"{ident['client_id']}:{md5(f)}")
            reg = self._processed()
            dup = [k for k in keys if k in reg and reg[k]["status"] == "DONE"]
            if dup and not resume:
                self.state.update(status="DUPLICATE_BLOCKED", detail=f"artıq emal olunub: {dup[0]} → {reg[dup[0]]['job_id']}")
                return self.state
        for stage in STAGES[1:]:
            if self.state["stages"].get(stage) == "DONE":
                continue
            s0 = time.time()
            try:
                if FAULT.get("stage") == stage and FAULT.get("times", 0) > 0:
                    FAULT["times"] -= 1
                    raise PipelineError(f"sınaq xətası ({stage})")
                res = getattr(self, f"st_{stage}")()
                if isinstance(res, dict) and res.get("ok") is False and stage in ("classify",):
                    self.state[stage] = res
                    self.state.update(status="BLOCKED", block=res["block"])
                    self.state["stages"][stage] = "BLOCKED"
                    self._save()
                    return self.state
                self.state[stage] = res
                self.state["stages"][stage] = "DONE"
                self.state["timing"][stage] = round(time.time() - s0, 2)
                self._save()
            except Exception as e:  # noqa: BLE001 — hər xəta qeyd olunur, iş bərpa oluna bilər
                self.state["stages"][stage] = "FAILED"
                self.state.update(status="FAILED_RECOVERABLE", error=f"{stage}: {e}")
                self._save()
                return self.state
        self.state.update(status="DONE", total_seconds=round(time.time() - t0, 2))
        self._save()
        reg = self._processed()
        for f in self.files:
            reg[f"{ident['client_id']}:{md5(f)}"] = {"job_id": self.state["job_id"], "status": "DONE", "client": client, "file": f.name}
        _atomic_json(self._registry(), reg)
        return self.state

    def resume(self) -> dict[str, Any]:
        return self.run(resume=True)


def _resolve_real(name: str) -> dict[str, Any]:
    """Real müştəri: ad → canonical → readiness (texniki) nəticəsi. Heç nə yazmır."""
    from montaj.agency import dna, names, readiness, workspace
    c = names.canonical(name)
    if c not in dna.known_names():
        found = dna.find_clients(name, dna.known_names())
        c = found[0] if len(found) == 1 else None
    if not c:
        return {"client": None}
    rd = readiness.check(c)
    w = workspace.registry().get(c) or {}
    return {"client": c, "client_id": w.get("client_id") or rd.get("client_id"), "technical_ready": rd["ready"], "blockers": rd["blockers"]}
