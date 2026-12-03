"""BTS / gülməli an modulu: namizəd aşkarlama, təsnifat, razılıq bayraqları.

Qaydalar (CLAUDE.md): gülməli anlar/bloperlər HAM təhvil verilir (orijinal səs, musiqisiz, altyazısız, effektsiz) — istifadəçinin CapCut redaktəsi üçün.
Yaradıcı emal YALNIZ açıq icazə ilə; razılıq/məxfilik statusu 'UNVERIFIED' olduqca nə paylaşım, nə Drive-a köçürmə, nə ictimai kontentə daxil etmə.
Orijinal fayla toxunulmur: ham kəsik `-c copy` ilə (yenidən kodlaşdırmasız) müştəri iş qovluğuna çıxarılır.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

LAUGH_WORDS = ("ha", "haha", "hahaha", "gülürəm", "gülmək", "dayan", "yenə", "yox yox", "aman", "kəsin", "kəs")
CATEGORIES = ("funny", "blooper", "behind_the_scenes", "private_unclear")
CONSENT = ("UNVERIFIED", "GRANTED", "DENIED")
PRIVATE_HINTS = ("şəxsi", "private", "ailə", "uşaq", "ev", "telefon nömrə", "kart")


def candidates(path: Path, words: list[dict[str, Any]] | None = None, *, window: float = 8.0) -> list[dict[str, Any]]:
    """Səs partlayışı (qəfil gur pik) + transkriptdə gülüş/kəsmə sözləri → namizəd pəncərələri. Hamısı 'UNVERIFIED'."""
    from montaj import qc as qcm
    from montaj.studio.pipeline import mean_volume, probe

    dur = probe(path)["duration"]
    jumps = list(qcm.loud_jumps(path, over=7.0)) if probe(path)["acodec"] else []
    hits: list[tuple[float, str]] = [(t, "audio_burst") for t in jumps]
    for w in words or []:
        t = re.sub(r"[^\wəğıöüşç]", "", w["w"].lower())
        if t in LAUGH_WORDS or t.startswith("haha"):
            hits.append((w["s"], "speech_marker"))
    hits.sort()
    out: list[dict[str, Any]] = []
    for t, why in hits:
        a, b = max(0.0, t - window / 2), min(dur, t + window / 2)
        if out and a <= out[-1]["end"]:
            out[-1]["end"] = round(b, 3)
            out[-1]["reasons"] = sorted({*out[-1]["reasons"], why})
        else:
            out.append({"start": round(a, 3), "end": round(b, 3), "reasons": [why]})
    txt_of = lambda c: " ".join(w["w"] for w in (words or []) if c["start"] <= w["s"] <= c["end"])
    res = []
    for i, c in enumerate(out, 1):
        txt = txt_of(c).lower()
        cat = "private_unclear" if any(h in txt for h in PRIVATE_HINTS) else "funny" if "speech_marker" in c["reasons"] else "behind_the_scenes"
        res.append({"id": f"bts-{i:02d}", **c, "category": cat, "text": txt, "consent": "UNVERIFIED", "volume": mean_volume(path), "raw_only": True,
                    "publishable": False, "note": "razılıq/məxfilik təsdiqlənməyib → paylaşıla/ötürülə bilməz"})
    return res


def export_raw(path: Path, cand: dict[str, Any], outdir: Path) -> dict[str, Any]:
    """Ham təhvil: orijinal səs, effektsiz, `-c copy` (açar kadra görə kəsik ±1–2 s ola bilər — qeyd olunur)."""
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"{cand['id']}_{Path(path).stem}_RAW.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-ss", str(cand["start"]), "-i", str(path), "-t", str(round(cand["end"] - cand["start"], 3)), "-c", "copy", str(out)],
                       capture_output=True, text=True, check=False)
    if r.returncode != 0 or not out.is_file():
        raise RuntimeError("ham kəsik alınmadı: " + r.stderr[-200:])
    return {"path": str(out), "raw": True, "music": False, "subtitles": False, "effects": False, "keyframe_cut_note": "-c copy: sərhəd ən yaxın açar kadra düşə bilər"}


def can_publish(cand: dict[str, Any]) -> tuple[bool, str]:
    if cand.get("consent") != "GRANTED":
        return False, "razılıq/məxfilik icazəsi yoxdur"
    if cand.get("category") == "private_unclear":
        return False, "şəxsi/qeyri-müəyyən məzmun"
    return True, "icazə var (yenə də istifadəçi təsdiqi lazımdır)"


def creative_treatment(cand: dict[str, Any], *, permission: bool = False) -> dict[str, Any]:
    """Yaradıcı kontentə çevirmə: yalnız razılıq GRANTED və açıq icazə ilə; əks halda ham qalır."""
    ok, why = can_publish(cand)
    if not (ok and permission):
        return {"allowed": False, "reason": why if not ok else "yaradıcı emal üçün istifadəçi icazəsi verilməyib", "deliver": "RAW"}
    return {"allowed": True, "idea": "qısa 'kamera arxası' Reels: ham an + sadə altyazı (istifadəçi təsdiqi ilə)", "deliver": "DRAFT_FOR_APPROVAL"}


def write_report(outdir: Path, cands: list[dict[str, Any]]) -> Path:
    p = outdir / "bts_candidates.json"
    outdir.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
    return p
