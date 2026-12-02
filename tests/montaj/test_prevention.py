"""Error Prevention System + qaydaların üstünlük sırası (sintetik, şəbəkəsiz)."""

import subprocess
from pathlib import Path

import numpy as np
import pytest

from montaj.agency import precedence, prevention

ROOT = Path(__file__).resolve().parents[2]


def _ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def test_face_warm_tone_is_detected():
    face = {"x": 0.3, "y": 0.2, "w": 0.4, "h": 0.4}
    def img(rgb):
        a = np.zeros((200, 200, 3), np.uint8)
        a[:] = rgb
        return a
    assert prevention.warm_face(img((215, 160, 130)), face)["ok"]                 # neytral/təbii dəri
    yellow = prevention.warm_face(img((230, 190, 60)), face)
    assert not yellow["ok"] and "sarı" in yellow["msg"]                            # sarı/narıncı
    assert not prevention.warm_face(img((230, 60, 40)), face)["ok"]               # qırmızı


def test_av_sync_drift_is_detected(tmp_path):
    ok, bad = tmp_path / "ok.mp4", tmp_path / "bad.mp4"
    for out, adur in ((ok, 3), (bad, 2.2)):
        _ff("-f", "lavfi", "-i", "color=c=gray:s=160x120:d=3", "-f", "lavfi", "-i", f"sine=f=300:d={adur}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", str(out))
    assert prevention.av_sync(ok)["ok"]
    r = prevention.av_sync(bad)
    assert not r["ok"] and r["diff"] > 0.5


def test_repeated_phrase_is_detected():
    from montaj.final_qa import word_repeats

    ws = [{"w": w, "s": i * 0.4, "e": i * 0.4 + 0.3} for i, w in enumerate(["bir", "dəqiqə", "gözləyin", "bir", "dəqiqə", "gözləyin", "sonra"])]
    r = word_repeats(ws)
    assert r and r[0]["level"] == "bad"
    assert word_repeats([{"w": "salam", "s": 0, "e": 0.3}, {"w": "dostlar", "s": 0.4, "e": 0.8}]) == []


def test_caption_overlap_is_detected():
    from montaj.final_qa import caption_checks

    assert any("üst-üstə" in p["what"] for p in caption_checks([[0, 2, "a"], [1.5, 3, "b"]]))
    assert any("qısa" in p["what"] for p in caption_checks([[0, 0.1, "x"]]))
    assert caption_checks([[0, 1, "salam"], [1.1, 2.5, "dünya"]]) == []


def test_hard_cut_is_detected(tmp_path):
    from montaj.final_qa import hard_cuts

    v = tmp_path / "cut.mp4"
    _ff("-f", "lavfi", "-i", "color=c=black:s=160x120:d=1:r=25", "-f", "lavfi", "-i", "color=c=white:s=160x120:d=1:r=25",
        "-filter_complex", "[0][1]concat=n=2:v=1:a=0", "-pix_fmt", "yuv420p", str(v))
    assert any(0.8 < t < 1.2 for t in hard_cuts(v))
    s = tmp_path / "same.mp4"
    _ff("-f", "lavfi", "-i", "color=c=gray:s=160x120:d=2:r=25", "-pix_fmt", "yuv420p", str(s))
    assert hard_cuts(s) == []


def test_tilt_is_measured(tmp_path):
    import cv2

    from montaj.checks import measure_tilt

    H, W = 1920, 1080
    img = np.full((H, W, 3), 235, np.uint8)
    dx = int(np.tan(np.radians(3)) * 900)
    for x in (60, 130, 200, 270, 340, 410):                                        # 6 şaquli xətt, 3° əyri; ROI = kadrın sol-üst hissəsi
        cv2.line(img, (x - dx // 2, 60), (x + dx // 2, 960), (40, 40, 40), 4)
    cv2.imwrite(str(tmp_path / "f.png"), img)
    v = tmp_path / "t.mp4"
    _ff("-loop", "1", "-i", str(tmp_path / "f.png"), "-t", "1", "-r", "10", "-pix_fmt", "yuv420p", str(v))
    r = measure_tilt(v, [0.3, 0.6])
    assert r["ok"] and 2.0 < abs(r["deg"]) < 4.0
    flat = np.full((H, W, 3), 235, np.uint8)
    cv2.imwrite(str(tmp_path / "g.png"), flat)
    _ff("-loop", "1", "-i", str(tmp_path / "g.png"), "-t", "1", "-r", "10", "-pix_fmt", "yuv420p", str(tmp_path / "g.mp4"))
    assert not measure_tilt(tmp_path / "g.mp4", [0.3])["ok"]                       # xətt yoxdursa ölçüyə inanılmır (süni düzəliş yoxdur)


def test_one_off_fix_is_not_permanent():
    with pytest.raises(PermissionError):
        precedence.promote({"scope": "video", "value": "bu videoda ikinci B-roll çıxar"})
    assert precedence.promote({"scope": "video", "value": "x"}, explicit=True)["scope"] == "client"   # heç vaxt avtomatik 'all'


def test_precedence_order_and_user_decisions():
    ng = precedence.effective("Nərgiz Məmmədova")
    assert ng["visual_identity"]["winner"]["id"] == "u001" and any(o["id"] == "r004" for o in ng["visual_identity"]["overridden"])
    ay = precedence.effective("Aygün Süleymanova")
    assert ay["straighten"]["winner"]["id"] == "u005" and ay["mirror"]["winner"]["level"] == 2          # son istifadəçi sözü > köhnə profil; mirror müştəri DNA
    xy = precedence.effective("Xəyyam Həsənov")
    assert xy["pauses"]["winner"]["id"] == "u007" and xy["color_grade"]["winner"]["id"] == "c006"       # ümumi son göstəriş > köhnə hədd; DNA rəng qalır
    assert precedence.effective("Rəhimə Niyazlı")["dissolve_cuts"]["winner"]["id"] == "c004"
    assert precedence.effective("Lamiyə İsmayılova")["broll_animation"]["winner"]["id"] == "u002"
    assert precedence.effective("Sura Malik")["positioning"]["winner"]["id"] == "u003"
    assert precedence.effective("Aynur Həkimova")["cut_rhythm"]["winner"]["id"] == "u004"
    assert precedence.effective("Səidə Əliyeva")["mirror"]["winner"]["id"] == "m001"                 # təsdiqli DNA yoxdur → Master (hflip yox)
    for c in ("Sura Malik", "Xəyyam Həsənov", "Nərgiz Məmmədova"):
        assert all(not r["conflict"] for r in precedence.effective(c).values())
    tie = precedence.resolve([{"id": "a", "level": 1, "date": "2026-12-02", "value": "x"}, {"id": "b", "level": 1, "date": "2026-12-02", "value": "y"}])
    assert tie["conflict"]                                                                            # eyni səviyyə+tarix+fərqli dəyər → istifadəçi həll edir


def test_prevention_registry_is_wired_to_real_checks_and_tests():
    reg = prevention.load()
    assert len(reg) >= 10
    for e in reg:
        assert all(e.get(k) for k in ("error", "cause", "fix", "clients", "scope", "applies_to", "check", "status")), e["id"]
        assert callable(prevention.resolve_check(e["check"])) or e["status"] == "manual", e["id"]
        if e["status"] == "automated":
            path, _, name = e["test"].partition("::")
            assert name in (ROOT / path).read_text(encoding="utf-8"), f"{e['id']}: test tapılmadı {e['test']}"
        else:
            assert e["test"] is None                                                                  # manual: avtomatik test yoxdur — açıq


def test_session_new_reads_client_rules_automatically():
    src = (ROOT / "montaj" / "session.py").read_text(encoding="utf-8")
    assert "prevention.summary(a.client)" in src
    assert "Error Library (təsdiqli)" in prevention.summary("Sura Malik")


def test_pilot_readiness_blocks_without_permission_and_access(monkeypatch):
    import datetime as dt

    from montaj.agency import pilot

    monkeypatch.delenv("GDRIVE_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("GDRIVE_PROXY_INJECTED", raising=False)
    fid = "1wtrbwGxhUdAnAs2GctFcoyyCfchkwX5b"
    meta = {"id": fid, "parentId": "1P8DegbANhE7eY5uO12gft-odd7F8FWFk", "createdTime": "2026-12-01T18:42:35Z", "modifiedTime": "2026-12-01T18:42:35Z",
            "fileSize": "44633670", "mimeType": "video/mp4"}
    folders = {"1P8DegbANhE7eY5uO12gft-odd7F8FWFk": {"title": "Seide 29.11.26", "parent": None}}
    now = dt.datetime(2026, 12, 2, 16, 0, tzinfo=dt.timezone.utc)
    r = pilot.readiness(meta, folders, "Səidə Əliyeva", now=now)
    assert r["classification"]["cls"] == "NEW_VERIFIED" and r["folder_resolution"] == "confirmed_map"      # 3 yoxlama keçdi, amma...
    assert not r["classification"]["executable"] and any("icazə yoxdur" in b for b in r["blockers"])        # ...icazəsiz icra olunmur
    assert any("fayla giriş" in b for b in r["blockers"]) and not r["technically_ready"]                  # 44,6 MB: konnektor 10 MB limiti, token yox
    ok = pilot.readiness(meta, folders, "Səidə Əliyeva", direct_ids=[fid], now=now)
    assert ok["classification"]["executable"] and ok["access"]["public_link_used"] is False
    monkeypatch.setenv("GDRIVE_ACCESS_TOKEN", "x")
    assert pilot.readiness(meta, folders, "Səidə Əliyeva", direct_ids=[fid], now=now)["technically_ready"]
