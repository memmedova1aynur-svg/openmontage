"""Master Editing System: error library, repurpose, metadata, handoff (sintetik məlumatla, şəbəkəsiz)."""

import subprocess

import numpy as np
import pytest

from montaj.errors import UserError
from montaj.master import errorlib, handoff, metadata, repurpose


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("MONTAJ_OUT_DIR", str(tmp_path / "out"))
    monkeypatch.setenv("MONTAJ_ERRORLIB_DIR", str(tmp_path / "errs"))


def test_errorlib_policy():
    c = errorlib.add(type="subtitle", cause="c", fix="f", rule="r", scope="client", client="Aytən Cəlilova")
    g = errorlib.add(type="cut", cause="c", fix="f", rule="r2", scope="general")
    assert c["status"] == "approved" and g["status"] == "pending"
    assert [e["id"] for e in errorlib.active_rules("Aytən Cəlilova")] == [c["id"]]
    assert errorlib.active_rules("Başqa") == []          # müştəri qaydası başqasına keçmir
    errorlib.approve(g["id"])
    assert len(errorlib.active_rules("Başqa")) == 1
    with pytest.raises(UserError):
        errorlib.add(type="cut", cause="", fix="f", rule="r", scope="general")


def test_repo_seed_rules_present():
    import os
    os.environ.pop("MONTAJ_ERRORLIB_DIR")
    assert {e["id"] for e in errorlib.active_rules()} >= {"g001", "g002", "g003"}


def test_unused_and_classify():
    assert repurpose.unused_ranges(60, [(5, 20), (25, 50)]) == [(0.1, 4.9), (20.1, 24.9), (50.1, 59.9)]
    assert repurpose.unused_ranges(10, [(0, 10)]) == []
    assert repurpose.classify("bağışlayın yenidən başlayaq", True)[0] == "Bloopers"
    assert repurpose.classify("zəng edin +994 50 123 45 67", True)[2] is True
    assert repurpose.classify("", False)[1] == "needs_review"


def test_loud_nonspeech():
    sr = 16000
    t = np.arange(sr * 6) / sr
    x = np.zeros(sr * 6, np.float32)
    x[: sr * 2] = 0.2 * np.sin(2 * np.pi * 200 * t[: sr * 2])          # danışıq 0–2 s
    x[sr * 3: sr * 4] = 0.3 * np.random.RandomState(0).randn(sr)       # səs-küy 3–4 s (danışıq yox)
    words = [{"w": "a", "s": 0.0, "e": 2.0}]
    r = repurpose.loud_nonspeech(x, sr, words)
    assert len(r) == 1 and 2.9 <= r[0][0] <= 3.1 and 3.9 <= r[0][1] <= 4.1


def test_metadata_validate_and_export(tmp_path):
    d = metadata.prefill("Müştəri", "reel1", [{"w": "Salam", "s": 0, "e": 1}, {"w": "dünya.", "s": 1, "e": 2}, {"w": "x", "s": 2, "e": 3}], 31.04)
    assert d["hook_draft"] == "Salam dünya." and d["hook"] is None
    assert any("hook" in b for b in metadata.validate(d))
    metadata.save(d, tmp_path)
    jp, cp, notready = metadata.export_planner(tmp_path)
    assert jp.is_file() and cp.is_file() and notready


def test_handoff_never_touches_original_and_isolates_clients(tmp_path):
    src = tmp_path / "orig.mp4"
    src.write_bytes(b"x" * 5000)
    before = src.read_bytes()
    handoff.init("A", "b1")
    dst = handoff.place("A", "b1", "02", src, qc={"found": ["x"], "fixed": ["x"]})
    assert src.read_bytes() == before and dst.read_bytes() == before and dst != src
    handoff.init("B", "b1")
    with pytest.raises(UserError):
        handoff.place("B", "b1", "02", src)                  # başqa müştərinin faylı
    assert handoff.ledger_check("fp:" + handoff.fingerprint(src), "A")["status"] == "processed"
    with pytest.raises(UserError):
        handoff.place("A", "b1", "01", src)                  # 01-ə fiziki surət yoxdur
    rep = handoff.report("A", "b1")
    assert "1 / 1" in rep and "Yoxlanmayan" in rep
    assert handoff.drive_plan("A", "b1").is_file()


def test_scan_media_audio_candidate(tmp_path):
    f = tmp_path / "a.wav"
    sr = 16000
    x = (0.3 * np.random.RandomState(1).randn(sr * 8)).astype(np.float32)
    x[: sr * 3] = 0
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", str(f)],
                   input=x.tobytes(), check=True)
    m = {"id": "m1", "duration": 8.0, "hasAudio": True}
    c = repurpose.scan_media(m, f, [], [])
    assert any(k["kind"] == "loud_nonspeech" for k in c) and all(k["decision"] is None for k in c)
