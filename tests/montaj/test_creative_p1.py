"""P1 (creative editing intelligence): nisbi səs balansı, _latest_render, preflight kontrastı."""

from __future__ import annotations

import numpy as np

from montaj import premix, preflight


def test_gain_matches_manual_tuning():
    # Sura sınağı: danışıq −34.7 LUFS, musiqi −11.3 LUFS → əl ilə tapılan 0.012 (15 LU) / hesablanan 16 LU ≈ 0.0107
    g = premix.gain(-34.7 - premix.MUSIC_UNDER_LU, -11.3)
    assert 0.009 < g < 0.013
    # SFX pik −0.9 dBFS, danışıq piki −14.8 dBFS → 12 dB aşağı ≈ 0.05
    assert 0.045 < premix.gain(-14.8 - premix.SFX_UNDER_DB, -0.9) < 0.056


def test_gain_clamped():
    assert premix.gain(-80, 0) == premix.MIN_GAIN
    assert premix.gain(10, -40) == premix.MAX_GAIN


def test_auto_detection():
    assert premix._is_auto(None) and premix._is_auto("auto") and premix._is_auto(" AUTO ")
    assert not premix._is_auto(0.12) and not premix._is_auto(0)


def test_explicit_volume_kept(tmp_path):
    out = premix.resolve({"media": [], "clips": [], "tracks": []}, tmp_path,
                         [{"file": "x.mp3", "volume": 0.12}], [{"kind": "pop", "vol": 0.2}], {})
    assert out["music"][0]["volume"] == 0.12 and out["sfx"][0]["vol"] == 0.2 and out["report"]["speech"] is None


def test_latest_render_ignores_ig_copy(tmp_path, monkeypatch):
    from montaj import session

    monkeypatch.setattr(session, "out_dir", lambda pid: tmp_path)
    for n in ("p_r3.mp4", "p_r10.mp4", "p_r10_ig.mp4", "p_r10_yoxlama.json"):
        (tmp_path / n).write_bytes(b"x")
    assert session._latest_render("p").name == "p_r10.mp4"


def _frame(rgb, w=360, h=640):
    return np.full((h, w, 3), rgb, dtype=np.uint8)


def test_caption_contrast_stroke_on_beige_is_low():
    clip = {"color": "#C9577D", "activeColor": "#C9577D", "bg": "none"}  # çəhrayı mətn, bej fon (sınaqdakı hal)
    r = preflight.caption_contrast(_frame((225, 205, 185)), clip)
    assert not r["ok"] and r["mode"] == "stroke"


def test_caption_contrast_white_on_dark_ok():
    r = preflight.caption_contrast(_frame((30, 30, 40)), {"color": "#FFFFFF", "bg": "none"})
    assert r["ok"]


def test_caption_contrast_box_ok():
    r = preflight.caption_contrast(_frame((225, 205, 185)), {"color": "#9E3D5E", "activeColor": "#C9577D", "bg": "#F2E4D6@0.85"})
    assert r["mode"] == "box" and r["ok"]


def test_single_rule_file_is_entry_point():
    import glob
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    rules = (root / "montaj" / "MONTAJ_QAYDALARI.md").read_text(encoding="utf-8")
    guide = (root / "AGENT_GUIDE.md").read_text(encoding="utf-8")
    assert "montaj/MONTAJ_QAYDALARI.md" in guide
    for must in ("framefix", "hook-design", "caption-typography", "broll-function", "look: auto", "--remember", '"auto"',
                 "3 storyboard", "variants <pid>", "fikir bitəndən sonra", "montaj.kits", "montaj.refstyle", "atelier", "--rejected"):
        assert must in rules
    # `tighten.py` Xəyyam resepti skriptidir (montaj/recipes/xeyyam_pipeline, integration branch-dan) — köhnə silinmiş alət deyil
    assert (root / "montaj" / "recipes" / "xeyyam_pipeline" / "tighten.py").exists()
    assert "tighten" not in rules.replace("tighten.py", "") and "standart 1 variant" not in rules
    # köhnə qayda faylları silinib, istinad qalmayıb
    for gone in ("SESSIYA_TELIMATI", "YENI_SESSIYA_PROMPTU", "KURS_SESSIYA_PROMPTU", "BUDCE_YOLU", "KINO_DILI"):
        assert not (root / "montaj" / f"{gone}.md").exists()
    # profillərdə ümumi qayda təkrarı yoxdur (yalnız müştəriyə aid məlumat)
    for f in glob.glob(str(root / "templates" / "expert-reels" / "experts" / "*.json")):
        txt = Path(f).read_text(encoding="utf-8")
        json.loads(txt)
        assert "Ümumi istifadəçi qaydası" not in txt and "hflip ilə çevir" not in txt


def test_segment_and_punchin_checks():
    from montaj import preflight

    assert preflight.MIN_SEG >= 2.0


def test_white_text_on_orange_wall_is_flagged_for_scrim():
    # Sura divarı (narıncı/çəhrayı) üzərində ağ serif yazı: kontrast <3 → preflight scrim əlavə edir
    r = preflight.caption_contrast(_frame((232, 132, 90)), {"color": "#FFFFFF", "bg": "none"}, y=0.2)
    assert not r["ok"] and r["ratio"] < 3.0
    assert preflight.caption_contrast(_frame((30, 30, 40)), {"color": "#FFFFFF", "bg": "none"}, y=0.2)["ok"]
