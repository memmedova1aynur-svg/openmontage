"""Sürət standartı: vaxt büdcəsi, performans qeydi, paralel QC, rejimlər, analiz keşi (sintetik)."""

import json
import subprocess

import pytest

from montaj import analysis
from montaj.agency import mode, perf, qc_suite


def _clock(vals):
    it = iter(vals)
    return lambda: next(it)


def test_budget_tiers_and_cause_detection():
    r = perf.Run("A" * 28, "Səidə Əliyeva", "standard")
    r.add("download", 40); r.add("transcription", 30); r.add("edit_render", 60); r.add("qc", 35); r.add("upload", 20)
    r.add("queue_wait", 900)                                                           # gözləmə büdcəyə daxil deyil
    ev = r.evaluate()
    assert ev["status"] == "ON_TARGET" and ev["minutes"] == pytest.approx(3.08, abs=0.02)
    r.add("edit_render", 200)
    ev = r.evaluate()
    assert ev["status"] == "OVER_TARGET" and ev["cause"]["stage"] == "edit_render" and "yenidən render" in ev["cause"]["fix"]
    c = perf.Run("B" * 28, "X", "complex"); c.add("qc", 6.5 * 60)
    assert c.evaluate()["status"] == "ON_TARGET" and perf.Run("C" * 28, "X").evaluate()["target_minutes"] == 5.0
    big = perf.Run("D" * 28, "X"); big.add("transcription", 11 * 60)
    assert big.evaluate()["status"] == "OVER_MAX"


def test_optional_work_is_skipped_when_budget_nearly_spent_and_work_is_kept():
    r = perf.Run("A" * 28, "X")
    r.add("edit_render", 60)
    assert not r.skip("extra_variants")
    r.add("qc", 8 * 60)
    assert r.skip("thorough_qc") and r.skipped == ["thorough_qc"] and r.stages["edit_render"] == 60      # görülmüş iş qorunur


def test_unverified_or_failed_video_is_never_completed():
    r = perf.Run("A" * 28, "X")
    r.add("qc", 10)
    assert r.final_status(True) == "COMPLETED"
    assert r.final_status(True, ["üz rəngi ölçülmədi"]) == "WAITING APPROVAL"                          # yoxlanmayan məqam → COMPLETED yox
    assert r.final_status(False) == "BLOCKED"
    assert perf.Run("B" * 28, "X").final_status(False) == "IN PROGRESS"


def test_stage_context_manager_records_each_stage_and_saves_json(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path))
    r = perf.Run("F4AAC616" + "x" * 20, "Səidə Əliyeva", clock=_clock([0, 1, 4, 5, 9, 10, 20]))
    with r.stage("download"):
        pass
    with r.stage("qc"):
        pass
    with pytest.raises(ValueError), r.stage("naməlum"):
        pass
    rec = json.loads(r.save().read_text(encoding="utf-8"))
    assert rec["stages_seconds"] == {"download": 3, "qc": 4} and rec["network_seconds"] == 3 and rec["queue_wait_seconds"] == 0
    assert len(perf.history()) == 1


def _clip(path, a_dur=3.0, with_tone=True):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x568:r=25:d=3", "-f", "lavfi", "-i", f"sine=f=300:d={a_dur}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True)


def test_qc_suite_runs_checks_in_parallel_and_reports_unverified(tmp_path, monkeypatch):
    monkeypatch.setattr(qc_suite, "check_asr_qa", lambda mp4, mode="retake": (__import__("time").sleep(0.6), {"status": "pass", "detail": "ok"})[1])
    clip = tmp_path / "c.mp4"
    _clip(clip)
    r = qc_suite.run(clip)
    names = {c["name"]: c for c in r["checks"]}
    assert set(names) == {"asr_təkrar_son_söz_səs_format", "av_sinxron", "qara_donmuş_kadr", "üz_rəngi", "kadr_əyriliyi"}
    assert names["av_sinxron"]["status"] == "pass" and names["qara_donmuş_kadr"]["status"] == "pass"
    assert names["üz_rəngi"]["status"] == "unverified" and names["kadr_əyriliyi"]["status"] in ("unverified", "pass")   # üz/xətt yoxdur → «düzgündür» deyil
    assert r["unverified"] and r["passed"] and r["wall_seconds"] <= r["sum_seconds"]                                      # paralel: divar vaxtı ≤ cəm
    bad = tmp_path / "bad.mp4"
    _clip(bad, a_dur=1.5)
    rb = qc_suite.run(bad)
    assert not rb["passed"] and {c["name"]: c for c in rb["checks"]}["av_sinxron"]["status"] == "fail"


def test_mode_fingerprint_triggers_full_tests_only_when_code_changes(tmp_path, monkeypatch):
    assert mode.current_mode() == "production"
    monkeypatch.setattr(mode, "STAMP", tmp_path / "stamp.json")
    assert mode.needs_full_tests()                                                     # stamp yoxdur → lazımdır
    mode.stamp(200, 0, 13)
    assert not mode.needs_full_tests()                                                 # kod eynidir → hər yeni video üçün tam test YOXDUR
    monkeypatch.setattr(mode, "code_fingerprint", lambda: "dəyişib")
    assert mode.needs_full_tests()                                                     # sistem dəyişdi → tam test
    with pytest.raises(ValueError):
        mode.stamp(199, 1)
    monkeypatch.setenv("MONTAJ_MODE", "development")
    assert mode.current_mode() == "development" and mode.production_plan("Sura Malik")["run_full_test_suite"] is True


def test_production_plan_lists_per_video_mandatory_checks():
    p = mode.production_plan("Aygün Süleymanova")
    assert p["per_video_checks"] and any("Üz sarı" in c for c in p["per_video_checks"]) and "qc_suite" in p["qc_suite"]


def test_global_analysis_cache_reuses_transcript_across_projects(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path / "data"))
    calls = {"t": 0, "s": 0}

    def fake_tr(*a, **k):
        calls["t"] += 1
        return {"words": [{"w": "salam", "s": 0, "e": 1, "p": 1}], "language": "az", "languageProbability": 1, "text": "salam", "model": "x"}

    def fake_sil(*a, **k):
        calls["s"] += 1
        return []
    monkeypatch.setattr(analysis.transcribe, "transcribe", fake_tr)
    monkeypatch.setattr(analysis.transcribe, "available", lambda: {"installed": True})
    monkeypatch.setattr(analysis.mediautil, "detect_silence", fake_sil)
    media = None
    for proj in ("p1", "p2"):
        pd = tmp_path / proj
        pd.mkdir()
        f = pd / "v.mp4"
        f.write_bytes(b"x" * 5000)                                                    # eyni baytlar = eyni fayl
        media = {"id": "m1", "file": "v.mp4", "size": 5000, "duration": 3.0, "hasAudio": True}
        res = analysis.analyze_media(pd, media)
    assert calls == {"t": 1, "s": 1} and res.get("reusedFromGlobalCache") and res["words"][0]["w"] == "salam"       # ikinci layihədə təkrar analiz yoxdur
    pd3 = tmp_path / "p3"
    pd3.mkdir()
    (pd3 / "v.mp4").write_bytes(b"y" * 5000)                                           # fərqli məzmun → keş istifadə olunmur
    analysis.analyze_media(pd3, media)
    assert calls["t"] == 2


def test_transcribe_model_is_loaded_once():
    from montaj import transcribe

    transcribe._MODELS.clear()
    transcribe._MODELS["fake"] = object()
    assert transcribe.get_model("fake") is transcribe.get_model("fake")                # eyni model yenidən yüklənmir
    transcribe._MODELS.clear()


def test_final_qa_default_is_fast_retake_mode_not_medium():
    import inspect

    from montaj import final_qa

    assert inspect.signature(final_qa.run).parameters["mode"].default == "retake"
    src = inspect.getsource(final_qa)
    assert 'model or "medium"' not in src and 'model or "small"' in inspect.getsource(final_qa.run)                    # CPU-da 124 s/39 s olan medium artıq standart deyil
