"""Sessiya CLI-si: Drive linki -> storyboard -> düzəliş -> tətbiq -> render -> layihə faylı."""

from __future__ import annotations

import http.server
import json
import shutil
import threading

import pytest

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("node")), reason="ffmpeg/node yoxdur")

from tests.montaj.test_montaj import make_silence_source, make_sync_source  # noqa: E402
from tests.montaj.test_v2 import _FakeDrive  # noqa: E402


def test_session_cli_end_to_end(tmp_path, monkeypatch, capsys):
    from montaj import media, session, store

    src = make_silence_source(tmp_path / "s.mp4")
    big = make_sync_source(tmp_path / "big.mp4")
    _FakeDrive.payload = src.read_bytes()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _FakeDrive)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("MONTAJ_OUT_DIR", str(tmp_path / "out"))
    monkeypatch.setattr(session.drive, "DOWNLOAD_URL", f"http://127.0.0.1:{srv.server_port}/download")
    try:
        assert session.main(["new", "--title", "Sınaq", "--link", "https://drive.google.com/file/d/PUBLICPUBLICPUBLICPUBLIC/view",
                             "--file", str(big), "--client", "Lamiyə", "--goal", "sales"]) == 0
    finally:
        srv.shutdown()
    pid = "sinaq"
    p = store.load(pid)
    assert [m["source"]["type"] for m in p["media"]] == ["drive", "upload"]
    orig = store.project_dir(pid) / p["media"][0]["file"]
    assert orig.read_bytes() == src.read_bytes(), "Drive orijinalı dəyişmədən saxlanılır"
    assert (p["width"], p["height"]) == (202, 360), "çıxış ölçüsü ən böyük mənbəyə görədir"
    assert p["brand"]["name"] == "Lamiyə"
    assert session.main(["storyboard", pid]) == 0
    out = tmp_path / "out" / pid
    assert (out / "storyboard.jpg").stat().st_size > 5000
    assert session.main(["edit", pid, "--exclude", "2", "--text", "1=Salam"]) == 0
    sb = json.loads((store.project_dir(pid) / "storyboard_draft.json").read_text())
    assert sb["cards"][1]["include"] is False and sb["cards"][0]["onScreenText"] == "Salam"
    rev_before = store.load(pid)["revision"]
    assert store.load(pid)["clips"] == [], "storyboard təsdiqlənmədən montaj boşdur"
    assert session.main(["apply", pid]) == 0
    p2 = store.load(pid)
    assert p2["revision"] > rev_before and any(c.get("text") == "Salam" for c in p2["clips"])
    assert session.main(["render", pid]) == 0
    mp4 = next(out.glob("*.mp4"))
    info = media.probe(mp4)
    assert info["hasVideo"] and info["hasAudio"] and (info["width"], info["height"]) == (202, 360)
    assert session.main(["export", pid]) == 0
    exported = json.loads((out / f"{pid}.montaj.json").read_text())
    assert exported["id"] == pid and exported["clips"], "panel formatında layihə faylı"
    capsys.readouterr()


def test_session_cli_bad_link_message(tmp_path, monkeypatch, capsys):
    from montaj import session

    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path / "data"))
    rc = session.main(["new", "--title", "X", "--link", "https://example.com/file/d/1AbCdEfGhIjKlMnOpQrStUvWxYz0"])
    err = capsys.readouterr().err
    assert rc == 2 and "Drive linki deyil" in err and "NƏ ETMƏLİ" in err


def test_editor_page_and_edits_roundtrip(tmp_path, monkeypatch):
    """Redaktor səhifəsi şəxsi məlumat daşımır; düzəliş faylı tətbiq olunur və render orijinaldan hazırlanır."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tests.montaj import editor_fixture
    from tests.montaj.test_montaj import beep_onsets, flash_onsets

    monkeypatch.setenv("MONTAJ_OUT_DIR", str(tmp_path / "out"))
    pid = editor_fixture.make(tmp_path / "data", tmp_path)
    from montaj import session, store

    assert session.main(["editor", pid]) == 0
    html = (tmp_path / "out" / pid / "editor" / "index.html").read_text()
    assert "media/originals" not in html and "drive" not in html.lower() and "window.TL" in html
    p = store.load(pid)
    v1 = [c for c in p["clips"] if c["track"] == "v1"][0]
    txt = [c for c in p["clips"] if c["track"] == "t1"][0]
    edits = {"schema": 1, "projectId": pid, "baseRevision": p["revision"],
             "clips": {v1["id"]: {"srcIn": 0.5, "srcOut": 5.5, "base": {"srcIn": 0.5, "srcOut": 3.6}}},
             "texts": {txt["id"]: {"x": 0.3, "y": 0.62, "base": {"x": None, "y": None}}}}
    f = tmp_path / "edits.json"
    f.write_text(json.dumps({"data": edits}))
    assert session.main(["apply-edits", pid, str(f)]) == 0
    p2 = store.load(pid)
    assert [c["srcOut"] for c in p2["clips"] if c["id"] == v1["id"]] == [5.5]
    bad = dict(edits, projectId="basqa")
    f.write_text(json.dumps(bad))
    assert session.main(["apply-edits", pid, str(f)]) == 2
    assert session.main(["render", pid]) == 0
    mp4 = next((tmp_path / "out" / pid).glob("*.mp4"))
    fl, bp = flash_onsets(mp4), beep_onsets(mp4)
    assert len(fl) == 8 and max(abs(a - b) for a, b in zip(fl, bp)) <= 1 / 30 + 0.005



def _fixture(tmp_path, monkeypatch):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from tests.montaj import editor_fixture

    monkeypatch.setenv("MONTAJ_OUT_DIR", str(tmp_path / "out"))
    return editor_fixture.make(tmp_path / "data", tmp_path)


def _draft_and_analysis(pid):
    """Fixture-in saxta söz vaxtları ilə storyboard qaralaması və analiz faylı (Whisper işlədilmir)."""
    from montaj import analysis, session, store
    from tests.montaj.editor_fixture import WORDS

    p = store.load(pid)
    mid = p["media"][0]["id"]
    f = analysis.analysis_path(store.project_dir(pid), mid)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"mediaId": mid, "words": [dict(w, p=0.4 if w["w"] == "üç" else 0.95) for w in WORDS],
                             "model": "test"}), encoding="utf-8")
    frame = next(c["frame"] for c in p["clips"] if c["track"] == "v1")
    cards = [{"id": f"c{i + 1}", "mediaId": mid, "srcIn": a, "srcOut": b, "include": True,
              "words": [w for w in WORDS if a <= w["s"] and w["e"] <= b]} for i, (a, b) in enumerate([(0.5, 3.6), (6.5, 9.6)])]
    for c in cards:
        c["text"] = " ".join(w["w"] for w in c["words"])
    session._save_draft(pid, {"generator": "rules", "musicMood": "", "musicNote": "", "overallNote": "", "removed": {},
                              "subtitles": True, "candidates": {mid: [{"words": WORDS}]}, "cards": cards,
                              "frames": {mid: frame}, "status": "draft", "options": {}})
    return mid


def test_plan_look_choice_and_manual_color_kept(tmp_path, monkeypatch):
    """Rəng: standart adaptiv ("auto", şablon yox); seçilən şablon (C) render filtrinə düşür; əl ilə rəngə toxunulmur;
    "look": null götürür."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import render, session, store

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"captions": {"enabled": True, "style": {"type": "caption"}}}))
    assert session.main(["plan", pid, str(plan)]) == 0
    vids = [c for c in store.load(pid)["clips"] if c["track"] == "v1"]
    assert vids and all(c["adjust"]["look"] == "auto" for c in vids), "standart: adaptiv (hazır şablon yox)"
    assert all(0 < c["adjust"]["sharpen"] <= 0.3 and c["adjust"].get("saturation", 1) == 1 for c in vids), \
        "yalnız yüngül kəskinlik, doyma artmır"
    plan.write_text(json.dumps({"look": "C"}))
    assert session.main(["plan", pid, str(plan)]) == 0
    v = next(c for c in store.load(pid)["clips"] if c["track"] == "v1")
    chain = render.video_chain(v, {"width": 202, "height": 360}, 202, 360, "30", False, 30)
    assert "curves=master=" in chain and "colortemperature=temperature=6700" in chain
    assert "unsharp" not in chain, "süni kəskinlik yoxdur"

    p = store.load(pid)  # bir klipin rəngi əl ilə dəyişdirilir (look işarəsi yoxdur)
    p["clips"] = [dict(c, adjust={"contrast": 1.2, "mirror": True}) if c["id"] == vids[0]["id"] else c for c in p["clips"]]
    store.save(pid, p, p["revision"])
    plan.write_text(json.dumps({"look": None}))
    assert session.main(["plan", pid, str(plan)]) == 0
    after = {c["id"]: c.get("adjust") for c in store.load(pid)["clips"] if c["track"] == "v1"}
    assert after[vids[0]["id"]] == {"contrast": 1.2, "mirror": True}, "əl ilə rəng qorunur"
    assert all(after[c["id"]] is None for c in vids[1:]), "plan şablonu götürülür"
    plan.write_text(json.dumps({"look": "Z"}))
    assert session.main(["plan", pid, str(plan)]) == 2


def test_looks_sheet(tmp_path, monkeypatch):
    """`looks`: 3 kadr × (Orijinal + bütün şablonlar, D yalnız qaranlıqda) müqayisə şəkli; aralıq fayllar silinir."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, session

    assert session.main(["looks", pid]) == 0
    sheet = tmp_path / "out" / pid / "reng_variantlari.jpg"
    info = media.probe(sheet)
    cols = 2 + len([k for k in session.LOOKS if k != "D"])  # orijinal + auto + şablonlar (D yalnız qaranlıq kadrda)
    assert info["width"] == cols * 360 and info["height"] == 3 * 202, "3 sətir (640x360 mənbə → 360x202)"
    assert not list((tmp_path / "out" / pid).glob("reng_*.png"))


def test_adaptive_enhance_only_what_is_needed():
    """Adaptive Image Enhancement: yaxşı kadrda yalnız yüngül kəskinlik; qaranlıq, solğun, rəng çaları, yanan ağlar
    ölçülüb qismən düzəlir; doyma heç vaxt artmır, denoise/yumşaltma yoxdur; hədlər sərtdir."""
    import numpy as np

    from montaj import quality, render

    rng = np.random.default_rng(0)
    h, w = 360, 640
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]

    def scene(gain=1.0, cast=(1.0, 1.0, 1.0), sat=1.0, offset=0.0, scale=1.0):
        gray = 0.08 + 0.84 * (xx + yy) / 2 + 0.03 * rng.standard_normal((h, w))  # tam diapazonlu səhnə + toxuma
        col = np.stack([gray * 1.35, gray, gray * 0.7], -1)                      # dəri/geyim kimi rəngli hissə
        img = np.where((xx > 0.55)[..., None], col, gray[..., None].repeat(3, -1))  # sol yarı neytral (divar)
        img = gray[..., None] + (img - gray[..., None]) * sat
        img = (img * scale + offset) * gain * np.array(cast)
        return np.clip(img, 0, 1).astype(np.float32)

    good, why = quality.enhance_params([scene()])
    assert set(good) == {"sharpen"} and 0.1 <= good["sharpen"] <= 0.3, (good, why)

    dark, _ = quality.enhance_params([scene(gain=0.45)])
    assert dark.get("shadows", 0) > 0 and 0 < dark.get("brightness", 0) <= 0.03 and dark["sharpen"] <= 0.15

    warm, _ = quality.enhance_params([scene(cast=(1.12, 1.0, 0.86))])
    assert 6500 < warm["temperature"] <= 7200, warm       # isti çalar → qismən soyudulur
    cool, _ = quality.enhance_params([scene(cast=(0.88, 1.0, 1.14))])
    assert 5800 <= cool["temperature"] < 6500, cool
    green, _ = quality.enhance_params([scene(cast=(0.95, 1.06, 0.95))])
    assert 0 < green["tint"] <= 0.03

    pale, _ = quality.enhance_params([scene(sat=0.25, scale=0.45, offset=0.3)])
    assert 0 < pale["vibrance"] <= 0.06 and 1 < pale["contrast"] <= 1.06

    blown, _ = quality.enhance_params([scene(gain=1.6)])
    assert blown.get("highlights", 0) > 0 and blown.get("brightness", 0) <= 0

    for adj in (good, dark, warm, cool, green, pale, blown):
        assert "saturation" not in adj and "denoise" not in adj and "soften" not in adj
        chain = ",".join(render.color_filters(adj))
        assert "hqdn3d" not in chain and "smartblur" not in chain


def test_cut_safe_boundary_keeps_words(tmp_path, monkeypatch, capsys):
    """`cut`: aralıq qaralamadan çıxarılır, sərhəd söz içinə düşmür; layihə təsdiqsiz dəyişmir."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store
    from tests.montaj.editor_fixture import WORDS

    _draft_and_analysis(pid)
    rev = store.load(pid)["revision"]
    assert session.main(["cut", pid, "1.45-1.95"]) == 0  # "iki" (2.0–2.4) saxlanmalı: aralıq onun yanındadır
    assert session.main(["cut", pid, "1.50-2.95"]) == 0  # "iki" çıxarılır
    d = session._load_draft(pid)["cards"]
    for c in d:
        for t in (c["srcIn"], c["srcOut"]):
            assert not any(w["s"] + 0.01 < t < w["e"] - 0.01 for w in WORDS), f"kəsim sözün içində: {t}"
    kept = [w["w"] for c in d for w in c["words"]]
    assert "iki" not in kept and "bir" in kept and "üç" in kept, kept
    assert len(d) == 3, "birinci kart iki yerə bölünür"
    assert store.load(pid)["revision"] == rev, "storyboard təsdiqlənmədən montaj dəyişmir"


def test_music_plan_preview_verify_words(tmp_path, monkeypatch, capsys):
    """Musiqi: plan ilə m1 trekinə (yumşaq giriş/çıxış, ducking); dinləmə nümunəsi; render yoxlaması; şübhəli sözlər."""
    import subprocess

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, session, store

    mus = tmp_path / "sinaq_musiqi.m4a"  # yalnız test üçün sintez səs
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=20", "-c:a", "aac", str(mus)], check=True)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"look": None, "music": {"file": str(mus), "volume": 0.1}}))
    assert session.main(["plan", pid, str(plan)]) == 0
    p = store.load(pid)
    m1 = [c for c in p["clips"] if c["track"] == "m1"]
    assert len(m1) == 1 and m1[0]["volume"] == 0.1 and m1[0]["fadeIn"] > 0 and m1[0]["fadeOut"] > 0 and p["mix"]["duck"]
    assert session.main(["plan", pid, str(plan)]) == 0
    assert len([c for c in store.load(pid)["clips"] if c["track"] == "m1"]) == 1, "təkrar plan musiqini ikiləşdirmir"
    assert session.main(["music-preview", pid, str(mus), "--seconds", "5"]) == 0
    prev = tmp_path / "out" / pid / "musiqi_1.m4a"
    assert media.probe(prev)["hasAudio"] and 4.5 < media.probe(prev)["duration"] < 5.6
    assert session.main(["render", pid]) == 0
    _draft_and_analysis(pid)
    capsys.readouterr()
    assert session.main(["verify", pid, "--no-asr"]) == 0
    out = capsys.readouterr().out
    assert "kəsim sərhədi" in out and "səs/görüntü uzunluğu" in out and "yoxlanılmayıb" in out
    assert session.main(["words", pid]) == 0
    assert "“üç”" in capsys.readouterr().out, "aşağı əminlikli söz siyahıda"


def test_variants_and_choose(tmp_path, monkeypatch):
    """2 storyboard variantı önizlənir (layihə dəyişmir); seçilən variant tətbiq olunur."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, session, store

    _draft_and_analysis(pid)
    rev = store.load(pid)["revision"]
    a = tmp_path / "A.json"
    b = tmp_path / "B.json"
    a.write_text(json.dumps({"title": "Sakit", "look": "A", "graphics": [{"type": "title", "text": "Başlıq A", "start": 0.2, "dur": 2}]}))
    b.write_text(json.dumps({"title": "Dinamik", "look": "C", "storyboard": {"order": [2, 1]},
                             "graphics": [{"type": "card", "heading": "Kart", "text": "B", "start": 1, "dur": 2}]}))
    assert session.main(["variants", pid, str(a), str(b)]) != 0, "dəstsiz (köhnə) iki plan eyni dəst sayılır — fərq yoxlaması rədd edir"
    assert session.main(["variants", pid, str(a), str(b), "--force"]) == 0
    o = tmp_path / "out" / pid
    assert media.probe(o / "storyboard_variantlari.jpg")["height"] > 400
    assert media.probe(o / "variant_B.mp4")["width"] == 360, "standart: 360p proksi önizləmə (saniyələr); 540p video üçün --mp4"
    assert store.load(pid)["revision"] == rev, "önizləmə layihəni dəyişmir"
    assert session.main(["choose", pid, str(b)]) == 0
    p = store.load(pid)
    assert any(c.get("type") == "card" for c in p["clips"]) and p["planApplied"]["look"] == "C"


def test_framefix_tilt_and_center(tmp_path):
    """Əyrilik fondakı xətlərdən ölçülür (işarə ffmpeg rotate ilə uyğun); ortalama pəncərəsi həddi aşmır."""
    import subprocess

    from montaj import framefix

    src = tmp_path / "xetler.mp4"  # üfüqi zolaqlar, 2.5° saat əqrəbi istiqamətində fırladılmış
    vf = ("drawbox=y=500:w=iw:h=6:color=white:t=fill,drawbox=y=900:w=iw:h=6:color=white:t=fill,"
          "drawbox=y=1300:w=iw:h=6:color=white:t=fill,rotate=2.5*PI/180:ow=iw:oh=ih:c=gray")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:d=2", "-vf", vf,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src)], check=True)
    t = framefix.detect_tilt(src, 0, 2)
    assert t["angle"] is not None and 2.0 < t["angle"] < 3.0, t
    flat = tmp_path / "duz.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:d=2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(flat)], check=True)
    assert framefix.detect_tilt(flat, 0, 2)["angle"] is None, "xətt yoxdursa bucaq uydurulmur"
    s, cx, cy = framefix.center_window(0.62, 0.2, 1.12)
    assert s >= 1 / 1.12 - 1e-6 and cx > 0.5 and abs(cx - 0.62) < 0.08, "qismən ortalama, yaxınlaşma həddində"
    assert framefix.center_window(0.51, 0.2, 1.12)[0] == 1.0, "artıq ortadadırsa yaxınlaşma yoxdur"


def test_broll_cover_pip_insert(tmp_path, monkeypatch):
    """B-roll: cover (danışıq + altyazı davam edir), pip (küncdə), insert (əsas video təbii pauzada dayanır).
    B-roll mediası storyboard kartlarına düşmür."""
    import subprocess

    import numpy as np

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, render, server, session, store

    red = tmp_path / "qirmizi.mp4"   # 16:9, səssiz — cover və pip üçün
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=640x360:d=5", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(red)], check=True)
    blue = tmp_path / "goy.mp4"      # səsli — insert üçün
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=360x640:d=3", "-f", "lavfi",
                    "-i", "sine=f=880:d=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(blue)], check=True)
    assert session.main(["add-broll", pid, "--file", str(red), "--file", str(blue)]) == 0
    p = store.load(pid)
    assert sum(1 for m in p["media"] if m.get("role") == "broll") == 2
    sb = server.build_storyboard(pid, {"aspect": "9:16", "useAi": False})
    brolls = {m["id"] for m in p["media"] if m.get("role") == "broll"}
    assert not any(c["mediaId"] in brolls for c in sb["cards"]), "B-roll storyboard kartına düşmür"

    before = sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", p))
    def sub_text(x):
        return " ".join(c["text"] for c in sorted((c for c in x["clips"] if c["track"] == "c1" and not c.get("hidden")),
                                                   key=lambda c: c["start"]))
    subs_before = sub_text(p)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"look": None, "broll": [
        {"name": "qirmizi.mp4", "mode": "cover", "at": 1.0, "dur": 1.5},
        {"name": "qirmizi.mp4", "mode": "pip", "at": 4.5, "dur": 1.0, "scale": 0.4, "x": 0.7, "y": 0.3},
        {"name": "goy.mp4", "mode": "insert", "at": 5.0, "dur": 1.0}]}))
    assert session.main(["plan", pid, str(plan)]) == 0
    q = store.load(pid)
    after = sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", q))
    assert abs(after - before - 1.0) < 0.01, "insert müddəti əlavə edir"
    assert sub_text(q) == subs_before, "altyazı sözləri itmir (insert yerində altyazı iki yerə bölünə bilər)"
    assert len([c for c in q["clips"] if c["track"] == "v2"]) == 2
    assert session.main(["plan", pid, str(plan)]) == 0, "təkrar plan"
    q2 = store.load(pid)
    assert len([c for c in q2["clips"] if c["track"] == "v2"]) == 2 and \
        abs(sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", q2)) - after) < 0.01, "ikiləşmir"

    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    W, H = q2["width"], q2["height"]

    def frame(t):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t}", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(int)

    f = frame(1.7)
    assert f[H // 2, W // 2, 0] > 180 and f[H // 2, W // 2, 2] < 80, "cover: kadr B-roll ilə örtülür"
    f = frame(0.5)
    assert not (f[H // 2, W // 2, 0] > 180 and f[H // 2, W // 2, 2] < 80), "cover-dən əvvəl əsas video"
    seq = session.node_tl("videoClips", q2)
    acc, ins = 0.0, None
    for c in seq:
        if c.get("broll"):
            ins = acc
        acc += c["srcOut"] - c["srcIn"]
    f = frame(round(ins + 0.5, 2))
    assert f[H // 2, W // 2, 2] > 180 and f[H // 2, W // 2, 0] < 80, "insert: göy kadr"
    assert media.probe(mp4)["duration"] > before + 0.9


def test_voice_clean_render_uses_clean_track(tmp_path, monkeypatch):
    """Arxa səs təmizləmə: təmizlənmiş nüsxə eyni uzunluqda yazılır, orijinal dəyişmir, render danışıq qatında
    onu işlədir; "off" söndürür. Model yoxdursa test atlanır."""
    import hashlib

    from montaj import voiceclean
    st = voiceclean.available()
    if not (st["installed"] and st["model"]):
        pytest.skip("DeepFilterNet quraşdırılmayıb")
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, render, session, store

    p = store.load(pid)
    m = p["media"][0]
    orig = store.project_dir(pid) / m["file"]
    h0 = hashlib.sha1(orig.read_bytes()).hexdigest()
    assert session.main(["voice-clean", pid, "--mode", "on"]) == 0
    q = store.load(pid)
    vc = q["voiceClean"][m["id"]]
    cf = store.project_dir(pid) / vc["file"]
    assert cf.is_file() and abs(media.probe(cf)["duration"] - m["duration"]) < 0.05, "eyni uzunluq (sinxron)"
    assert hashlib.sha1(orig.read_bytes()).hexdigest() == h0, "orijinal dəyişmir"
    cmd = render.build_command(q, store.project_dir(pid), tmp_path / "x.mp4", tmp_path)
    assert any(str(a).endswith(".clean.wav") for a in cmd), "render təmizlənmiş danışığı işlədir"
    assert session.main(["voice-clean", pid, "--mode", "off"]) == 0
    assert store.load(pid)["voiceClean"] == {}


def test_broll_insert_near_clip_boundary(tmp_path, monkeypatch):
    """Araya kadr vaxtı klip sərhədinə çox yaxın olanda (bölmə mümkün deyil) həmin sərhədə qoyulur."""
    import subprocess

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    blue = tmp_path / "goy.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=360x640:d=2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(blue)], check=True)
    assert session.main(["add-broll", pid, "--file", str(blue)]) == 0
    p = session.node_tl("migrate", store.load(pid))
    seq = session.node_tl("videoClips", p)
    edge = seq[0]["srcOut"] - seq[0]["srcIn"]  # birinci klipin sonu (zaman xəttində)
    q = session._apply_broll(pid, p, {"name": "goy.mp4", "mode": "insert", "at": edge + 0.05, "dur": 1.0})
    seq2 = session.node_tl("videoClips", q)
    assert [c.get("broll", False) for c in seq2] == [False, True, False], "sərhədə qoyulur, klip bölünmür"


def test_claude_broll_scene_render_and_plan(tmp_path, monkeypatch):
    """Claude-un hazırladığı B-roll: kataloq; səhnə layihə rəngində render olunur (keş), plan "make" ilə
    insert kimi qoyulur, təkrar plan media ikiləşdirmir. Remotion yoxdursa atlanır."""
    from montaj import sceneclip
    if not sceneclip.NODE_MODULES.is_dir():
        pytest.skip("remotion-composer/node_modules yoxdur")
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, session, store

    cat = sceneclip.catalog()
    assert len(cat) >= 30 and {"checklist", "stat", "chat", "timeline"} <= set(cat) and "items" in cat["checklist"]["props"]
    before = sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", store.load(pid)))
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"look": None, "broll": [{"make": {"kind": "checklist", "props": {
        "label": "Sınaq", "title": "Üç addım", "items": ["bir", "iki", "üç"], "times": [0.1, 0.4, 0.7]}},
        "mode": "insert", "at": 1.0, "dur": 1.5}]}))
    assert session.main(["plan", pid, str(plan)]) == 0
    p = store.load(pid)
    gen = [m for m in p["media"] if (m.get("source") or {}).get("type") == "generated"]
    assert len(gen) == 1 and gen[0]["role"] == "broll"
    assert media.probe(store.project_dir(pid) / gen[0]["file"])["width"] == 1080
    after = sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", p))
    assert abs(after - before - 1.5) < 0.02, "insert müddəti əlavə edir"
    assert session.main(["plan", pid, str(plan)]) == 0
    assert len([m for m in store.load(pid)["media"] if (m.get("source") or {}).get("type") == "generated"]) == 1, "keş: ikiləşmir"


def test_loudness_delivery_retakes(tmp_path, monkeypatch):
    """Render səsi −14 LUFS-a gətirir (video kopyalanır); böyük fayl üçün yüngül nüsxə; təkrar cümlə tapılır."""
    import subprocess

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import quality, render, session

    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    lo = render.measure_loudness(mp4)
    assert lo and abs(lo["input_i"] - render.LOUDNESS_TARGET) < 1.0 and lo["input_tp"] <= -1.0
    big = tmp_path / "big.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:d=4", "-f", "lavfi", "-i",
                    "sine=d=4", "-shortest", "-c:v", "libx264", "-crf", "0", "-c:a", "aac", str(big)], check=True)
    cap = big.stat().st_size / 1e6 / 3
    ig = render.delivery_copy(big, tmp_path / "ig.mp4", cap_mb=cap)
    assert ig and ig.stat().st_size / 1e6 <= cap * 1.05
    assert render.delivery_copy(ig, tmp_path / "x.mp4", cap_mb=cap * 2) is None, "kiçik faylda nüsxə yoxdur"

    def W(txt, t0):
        return [{"w": w, "s": round(t0 + i * 0.35, 2), "e": round(t0 + i * 0.35 + 0.3, 2)} for i, w in enumerate(txt.split())]
    words = W("Salam əziz analar.", 0) + W("Bu gün sizə laktasiya haqqında", 1.6) + W("Bu gün sizə laktasiya haqqında danışacam.", 4.0) + W("Sonra su için.", 7.5)
    r = quality.find_retakes(words)
    assert len(r) == 1 and r[0]["drop"]["s"] == 1.6 and r[0]["drop"]["e"] == 4.0
    assert quality.find_retakes(W("Bir iki üç dörd.", 0) + W("Beş altı yeddi.", 2)) == []


def test_glossary_save_restore_layout_lowlight(tmp_path, monkeypatch):
    """Müştəri lüğəti (fix-word --remember + plan); layihə paketi bərpası; kart təhlükəsiz zonada; D (zəif işıq)."""
    import shutil as sh

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import quality, render, session, store

    prof = tmp_path / "test-musteri.json"
    prof.write_text(json.dumps({"name": "Test Müştəri", "theme": session.DEFAULT_SCENE_THEME}), encoding="utf-8")
    monkeypatch.setattr(session, "profile_path", lambda name: prof)
    monkeypatch.setattr(session, "expert_profile", lambda name: json.loads(prof.read_text(encoding="utf-8")))
    p = store.load(pid)
    p["brand"] = {"name": "Test Müştəri"}
    store.save(pid, p, p["revision"])
    assert session.main(["fix-word", pid, "yeddi", "Yeddi", "--remember"]) == 0
    g = json.loads(prof.read_text(encoding="utf-8"))["glossary"]
    assert g["fixes"] == [{"from": "yeddi", "to": "Yeddi"}] and session.glossary_terms(json.loads(prof.read_text())) == ["Yeddi"]

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"look": "D", "graphics": [{"type": "title", "text": "Yuxarıda başlıq", "start": 0.2, "dur": 2, "y": 0.02}]}))
    assert session.main(["plan", pid, str(plan)]) == 0
    q = store.load(pid)
    assert any(c.get("from") == "yeddi" for c in q["subtitles"]["corrections"]), "lüğət düzəlişi plana düşür"
    v = next(c for c in q["clips"] if c["track"] == "v1")
    assert "hqdn3d" in ",".join(render.color_filters(v["adjust"])) and v["adjust"]["look"] == "D"
    lay = quality.layout_check(q, store.project_dir(pid), tmp_path / "lay")
    assert any("yuxarı" in x["what"] for x in lay), lay

    pack = tmp_path / "paket.tar.gz"
    assert session.main(["save", pid, "--out", str(pack)]) == 0
    m = q["media"][0]
    orig = store.project_dir(pid) / m["file"]
    keep = tmp_path / "orijinal.mp4"
    sh.copyfile(orig, keep)
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path / "data2"))
    monkeypatch.setenv("MONTAJ_OUT_DIR", str(tmp_path / "out2"))
    assert session.main(["restore", str(pack), "--file", f"{m['id']}={keep}"]) == 0
    r = store.load(pid)
    assert r["revision"] == q["revision"] and r["clips"] == q["clips"]
    assert (store.project_dir(pid) / m["file"]).read_bytes() == keep.read_bytes()


def test_ad_scan_plan_variants(tmp_path, monkeypatch, capsys):
    """Reklam: faktlar danışıqdan tapılır (qiymət, tarix, yer, çağırış, fayda), uydurulmur; 3 plan; plan render olunur."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import ad, analysis, graphics, session, store

    def W(txt, t0):
        return [{"w": w, "s": round(t0 + i * 0.3, 2), "e": round(t0 + i * 0.3 + 0.25, 2), "p": 0.9} for i, w in enumerate(txt.split())]
    words = (W("Satışda çətinlik çəkirsiniz?", 0.5) + W("Təlimdə danışmağı öyrənəcəksiniz.", 1.6) + W("Qiyməti 250 manat.", 6.6)
             + W("Cəmi 10 yer var.", 7.9) + W("Şərhlərdə SATIŞ yazın.", 9.0))
    p = store.load(pid)
    mid = p["media"][0]["id"]
    f = analysis.analysis_path(store.project_dir(pid), mid)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"mediaId": mid, "words": words, "model": "test"}), encoding="utf-8")
    frame = next(c["frame"] for c in p["clips"] if c["track"] == "v1")
    cards = [{"id": "c1", "mediaId": mid, "srcIn": 0.3, "srcOut": 10.5, "include": True, "words": words, "text": ""}]
    session._save_draft(pid, {"generator": "rules", "musicMood": "", "musicNote": "", "overallNote": "", "removed": {},
                              "subtitles": True, "candidates": {mid: [{"words": words}]}, "cards": cards, "frames": {mid: frame},
                              "status": "draft", "options": {}})
    r = ad.scan(words)
    kinds = {x["kind"]: x for x in r["facts"]}
    assert r["offer"] == "təlim" and kinds["price"]["value"] == "250 AZN" and kinds["seats"]["value"] == "Son 10 yer"
    assert kinds["cta"]["keyword"] == "SATIŞ" and "benefit" in kinds
    assert ad.scan(W("Bu gün hava gözəldir.", 0))["facts"] == [], "fakt yoxdursa heç nə uydurulmur"
    assert session.main(["ad-scan", pid]) == 0 and session.main(["ad-plan", pid]) == 0
    o = tmp_path / "out" / pid
    plans = {k: json.loads((o / f"ad_plan_{k}.json").read_text(encoding="utf-8")) for k in "ABC"}
    types = {k: {g["type"] for g in v["graphics"]} for k, v in plans.items()}
    assert all({"offer", "cta", "badge"} <= t for t in types.values()) and "list" in types["B"] and plans["C"]["broll"]
    cta = next(g for g in plans["A"]["graphics"] if g["type"] == "cta")
    assert cta["keyword"] == "SATIŞ" and abs(cta["start"] - (9.0 - 0.3)) < 0.05, "vaxt zaman xəttinə çevrilir"
    assert {"offer", "cta", "badge"} <= graphics.TYPES
    (o / "plan_A.json").write_text(json.dumps({k: v for k, v in plans["A"].items() if not k.startswith("_")}), encoding="utf-8")
    assert session.main(["choose", pid, str(o / "plan_A.json")]) == 0
    assert session.main(["render", pid]) == 0
    assert any(c.get("type") == "offer" for c in store.load(pid)["clips"])


def test_seminar_highlights_extract(tmp_path, monkeypatch, capsys):
    """Seminar: müstəqil hissələr (təşkilati/asılı başlanğıc seçilmir), hissə ayrıca layihəyə çıxır —
    orijinal hard link (surət yox), analiz təkrar istifadə olunur, kart aralığı düzgündür."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import analysis, seminar, session, store

    def W(txt, t0):
        return [{"w": w, "s": round(t0 + i * 0.35, 2), "e": round(t0 + i * 0.35 + 0.3, 2), "p": 0.9} for i, w in enumerate(txt.split())]
    words, t = [], 0.0
    for s in ["Salam, xoş gəlmisiniz.", "Niyə uşaq ağlayanda onu susdurmaq səhvdir?", "Çünki hissini tanımır.",
              "Yəni, ən vacib addım hissi tanımaqdır.", "Kimin sualı var?", "Bu barədə sonra danışarıq."]:
        ws = W(s, t); words += ws; t = ws[-1]["e"] + 0.9
    hs = seminar.highlights(words, min_s=3, max_s=12)
    assert hs and hs[0]["start_text"].startswith("Niyə") and hs[0]["end_text"].endswith("tanımaqdır.")
    assert not any(h["start_text"].startswith(("Salam", "Kimin", "Bu")) for h in hs)

    p = store.load(pid)
    m = p["media"][0]
    f = analysis.analysis_path(store.project_dir(pid), m["id"])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"mediaId": m["id"], "words": [dict(w, s=w["s"] + 0.5, e=w["e"] + 0.5) for w in words], "model": "test"}))
    assert session.main(["highlights", pid, "--min", "3", "--max", "12"]) == 0
    assert "extract" in capsys.readouterr().out
    assert session.main(["extract", pid, f"{m['id']}:2.0-6.5", "--title", "Hissə bir"]) == 0
    c = store.load("hisse-bir")
    assert c["parent"]["id"] == pid and c["width"] == p["width"] and [x["id"] for x in c["media"]] == [m["id"]]
    a_src, a_dst = store.project_dir(pid) / m["file"], store.project_dir("hisse-bir") / m["file"]
    assert a_dst.stat().st_ino == a_src.stat().st_ino or a_dst.read_bytes() == a_src.read_bytes()
    assert analysis.analysis_path(store.project_dir("hisse-bir"), m["id"]).is_file(), "analiz təkrar istifadə olunur"
    card = session._load_draft("hisse-bir")["cards"][0]
    assert (card["srcIn"], card["srcOut"]) == (2.0, 6.5) and all(2.0 - 0.02 <= w["s"] and w["e"] <= 6.55 for w in card["words"])


def test_motion_graphics_scenes_scan_cover_pip(tmp_path, monkeypatch):
    """Motion graphics: 7 qrafik səhnə render olunur; danışıqdakı rəqəmlər tapılır (birləşmir); cover_pip-də
    səhnə kadrı tutur, danışan isə dairədə görünür. Remotion yoxdursa atlanır."""
    import subprocess

    import numpy as np

    from montaj import ad, sceneclip
    if not sceneclip.NODE_MODULES.is_dir():
        pytest.skip("remotion-composer/node_modules yoxdur")

    def W(txt, t0=0):
        return [{"w": w, "s": round(t0 + i * 0.35, 2), "e": round(t0 + i * 0.35 + 0.3, 2)} for i, w in enumerate(txt.split())]
    r = ad.scan_numbers(W("2022-ci ildə 120, 2023-də 260, 2024-də 410.") + W("Əvvəl 8 saat, indi isə 1 saat.", 6) + W("Bu gün hava gözəldir.", 10))
    assert [n["value"] for n in r[0]["numbers"]] == [2022, 120, 2023, 260, 2024, 410] and r[0]["suggest"].startswith("mg_line")
    assert r[1]["suggest"] == "mg_compare" and len(r) == 2, "rəqəmsiz cümlə siyahıya düşmür"

    cat = sceneclip.catalog()
    mg = {"mg_bar": {"items": [{"label": "A", "value": 3}]}, "mg_line": {"points": [{"label": "1", "value": 1}, {"label": "2", "value": 2}]},
          "mg_donut": {"value": 50}, "mg_compare": {"a": {"label": "A", "value": 1}, "b": {"label": "B", "value": 2}},
          "mg_steps": {"steps": ["bir", "iki"]}, "mg_code": {"lines": ["print(1)"]}, "mg_kpi": {"items": [{"value": 1200, "label": "x"}]}}
    assert set(mg) <= set(cat)
    th = {"primary": "#203040", "primaryDeep": "#101820", "accent": "#F2C94C", "accentSoft": "#DDDDDD", "text": "#FFFFFF", "onAccent": "#101820", "cardAlpha": 0.94}
    for k, props in mg.items():
        png = sceneclip.render(k, props, 2.0, th, tmp_path / "scenes", still=True)
        assert png.stat().st_size > 10000, k

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"look": None, "broll": [{"make": {"kind": "mg_donut", "props": {"value": 50}}, "mode": "cover_pip", "at": 0.5, "dur": 2.0}]}))
    assert session.main(["plan", pid, str(plan)]) == 0
    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    q = store.load(pid)
    Wd, Hd = q["width"], q["height"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.5", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(Hd, Wd, 3).astype(int)
    D = int(Wd * 0.3) // 2 * 2
    cx, cy = int(Wd * 0.07) + D // 2, int(Hd * 0.6)
    inside = fr[cy - D // 6: cy + D // 6, cx - D // 6: cx + D // 6]
    scene_bg = fr[int(Hd * 0.08), Wd // 2]
    assert np.abs(inside.mean(axis=(0, 1)) - scene_bg).sum() > 30, "dairədə danışanın görüntüsü olmalıdır (səhnə fonu deyil)"
    th0 = session.DEFAULT_SCENE_THEME  # fixture-də müştəri yoxdur → neytral tema; fon primary → primaryDeep qradiyenti
    hexrgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)])
    px = fr[int(Hd * 0.3), int(Wd * 0.9)]
    assert min(np.abs(px - hexrgb(th0["primary"])).sum(), np.abs(px - hexrgb(th0["primaryDeep"])).sum()) < 45, "dairədən kənarda səhnə kadrı tutur"


def test_tale_plan_scenes_sticker(tmp_path, monkeypatch):
    """Nağıl: obraz/məkan/hərəkət danışıqdan, obraz yeri video boyu eyni, kitabxanada olmayan obraz uydurulmur;
    tale_scene render olunur; şəffaf obraz (sticker) real kadrın üstündə alfa ilə görünür."""
    import subprocess

    import numpy as np

    from montaj import sceneclip, tale

    def W(txt, t0):
        return [{"w": w, "s": round(t0 + i * 0.4, 2), "e": round(t0 + i * 0.4 + 0.35, 2)} for i, w in enumerate(txt.split())]
    words, t = [], 0.0
    for s in ["Meşədə bir tülkü yaşayırmış.", "Tülkü dovşanla rastlaşdı.", "Tülkü dedi: «Gəl dost olaq».", "Dovşan sevindi.", "Canavar baxırdı."]:
        ws = W(s, t); words += ws; t = ws[-1]["e"] + 0.8
    r = tale.plan(words, lambda x: round(x, 2), t)
    scenes = [b["make"]["props"] for b in r["broll"]]
    assert r["_characters"] == ["fox", "rabbit"] and scenes[0]["bg"] == "forest"
    fox_x = {c["x"] for s in scenes for c in s["chars"] if c["kind"] == "fox"}
    assert len(fox_x) == 1, "obraz öz yerində qalır"
    assert any(c.get("action") == "talk" for c in scenes[2]["chars"]) and scenes[3]["chars"][0]["action"] == "jump"
    assert any("canavar" in x for x in r["_review"]) and not any(c["kind"] == "wolf" for s in scenes for c in s["chars"])
    if not sceneclip.NODE_MODULES.is_dir():
        pytest.skip("remotion-composer/node_modules yoxdur")
    th = {"primary": "#203040", "primaryDeep": "#101820", "accent": "#F2C94C", "accentSoft": "#DDDDDD", "text": "#FFFFFF", "onAccent": "#101820", "cardAlpha": 0.94}
    assert sceneclip.render("tale_scene", scenes[1], 2.0, th, tmp_path / "scenes", still=True).stat().st_size > 20000

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"look": None, "broll": [{"make": {"kind": "tale_char", "props": {"transparent": True,
        "char": {"kind": "fox", "x": 540, "y": 1500, "scale": 2.0, "enterFrom": "none"}}}, "mode": "sticker", "at": 0.3, "dur": 2.0}]}))
    assert session.main(["plan", pid, str(plan)]) == 0
    gen = [m for m in store.load(pid)["media"] if (m.get("source") or {}).get("type") == "generated"]
    assert gen and gen[0]["file"].endswith(".mov"), "şəffaf obraz ProRes 4444 (alfa)"
    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    q = store.load(pid)
    Wd, Hd = q["width"], q["height"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.5", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(Hd, Wd, 3).astype(int)
    body = fr[int(Hd * (1500 - 120 * 2) / 1920), int(Wd * (540 - 125) / 1080)]  # tülkünün gövdəsinin yan hissəsi (narıncı; ortası ağ qarındır)
    assert body[0] > 170 and body[2] < 120, f"obraz görünür: {body}"
    corner = fr[int(Hd * 0.1), int(Wd * 0.1)]
    assert not (corner[0] > 170 and corner[2] < 120), "obrazdan kənarda əsas video (alfa şəffafdır)"


def test_video_carousel(tmp_path, monkeypatch):
    """Video karusel: sıra sözləri ilə fikir slaydları, örtük/çağırış, slayd əsas montajdan kəsilir (əsas dəyişmir),
    hər slayd 1080x1350 MP4, sayğac və başlıq; örtük və ümumi şəkil."""
    import subprocess

    from montaj import carousel

    def W(txt, t0):
        return [{"w": w, "s": round(t0 + i * 0.4, 2), "e": round(t0 + i * 0.4 + 0.35, 2)} for i, w in enumerate(txt.split())]
    words, t = [], 0.0
    for s in ["Satışda üç səhv var.", "Birincisi, qiymət yazmırsınız heç vaxt orada.", "Bu müştərini itirir tamamilə.",
              "İkincisi, cavab gec gəlir sizdən.", "Müştəri gözləmir.", "Üçüncüsü, çağırış yoxdur sonda heç.", "Direktə yazın."]:
        ws = W(s, t); words += ws; t = ws[-1]["e"] + 0.5
    ideas = carousel.split_ideas(words, min_s=1.0)
    assert [i["first"].split()[0] for i in ideas] == ["Satışda", "Birincisi,", "İkincisi,", "Üçüncüsü,"]
    r = carousel.plan(words, lambda x: x, t, {"tl": words[-1]["s"], "value": "Direktə yazın", "keyword": ""})
    sl = r["slides"]
    assert len(sl) == 3 and sl[0]["cover"] and sl[0]["title"].startswith("Satışda") and sl[-1].get("cta")
    assert sl[1]["title"].startswith("Cavab"), sl[1]["title"]
    assert all(s["to"] - s["from"] <= carousel.MAX_SLIDE + 1 for s in sl)
    assert all(x["to"] <= y["from"] for x, y in zip(sl, sl[1:])), "slaydlar üst-üstə düşmür"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    before = json.dumps(store.load(pid)["clips"], sort_keys=True)
    q = session.node_tl("migrate", store.load(pid))
    total = sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", q))
    part = carousel.slice_project(q, 1.0, 4.0, session.node_tl)
    assert abs(sum(c["srcOut"] - c["srcIn"] for c in session.node_tl("videoClips", part)) - 3.0) < 0.05
    plan = tmp_path / "carousel.json"
    plan.write_text(json.dumps({"slides": [{"from": 0, "to": 3.0, "title": "Vacib mövzu", "cover": True},
                                           {"from": 3.0, "to": round(total, 2), "title": "İkinci fikir", "cta": {"text": "Yazın"}}]}))
    assert session.main(["carousel", pid, str(plan)]) == 0
    assert json.dumps(store.load(pid)["clips"], sort_keys=True) == before, "əsas montaj dəyişmir"
    o = tmp_path / "out" / pid / "carousel"
    for i, d in ((1, 3.0), (2, total - 3.1)):
        info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                               "-of", "json", str(o / f"slide_{i:02d}.mp4")], capture_output=True, text=True, check=True).stdout
        js = json.loads(info)
        assert (js["streams"][0]["width"], js["streams"][0]["height"]) == (1080, 1350)
        assert abs(float(js["format"]["duration"]) - d) < 0.3
    assert (o / "ortuk.jpg").stat().st_size > 5000 and (o / "karusel.jpg").stat().st_size > 5000


def test_video_type_registry(tmp_path, monkeypatch, capsys):
    """Növ reyestri: ardıcıllıq, sorğu, layihədə növ qeydi, növün formatı, verify qaydaları, müştəri tarixçəsi."""
    from pathlib import Path

    from montaj import types

    fam = [n for f in types.FAMILIES.values() for n in f["types"]]
    assert sorted(fam) == sorted(types.TYPES), "hər növ bir ailədədir"
    for n, t in types.TYPES.items():
        assert all(a in types.APPROACHES for a in t["approaches"]) and t["status"] in types.STATUS_LABEL
        assert len(t["variants"]) == 3 or t["status"] == "planned", n
        assert t["status"] == "ready" or t.get("gaps"), f"{n}: çatışmayan yazılmalıdır"
        for r in t.get("rules", []):
            assert r in ("source_order", "horizontal", "graphic_numbers_spoken")
    doc = (Path(__file__).resolve().parents[2] / "templates/expert-reels/VIDEO_TYPES.md").read_text(encoding="utf-8")
    assert all(f"| {n} |" in doc for n in types.TYPES), "VIDEO_TYPES.md ilə reyestr uyğundur"
    sv = types.survey()
    assert len(sv["family"]) <= 4 and all(2 <= len(v) <= 4 for v in sv["type_by_family"].values())
    assert not any(o["type"] == 17 for v in sv["type_by_family"].values() for o in v), "planlaşdırılan növ sorğuda yoxdur"
    assert types._numbers("350 AZN, 1 200 nəfər, 4,5 ay") == {350, 1200, 4}

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    _draft_and_analysis(pid)
    assert session.main(["set-type", pid, "3", "--goal", "reklam/satış"]) == 0
    p = store.load(pid)
    assert p["videoType"]["type"] == 3 and p["videoType"]["approaches"] == ["M01"]
    assert any("storyboard A" in x for x in session._type_hints(p))
    rep = session.type_checks(pid, p, {})
    assert not rep["problems"] and any("ardıcıllığı qorunub" in c for c in rep["checks"])

    q = session.node_tl("addGraphic", session.node_tl("migrate", p), {"type": "offer", "text": "Təlim", "price": "350 AZN",
                                                                       "heading": "2 ay", "start": 0.5, "dur": 2, "origin": "plan"})
    rep = session.type_checks(pid, q, {})
    assert [x["what"] for x in rep["problems"]] == ["növ qaydası: qrafikada danışıqda olmayan rəqəm(lər): 350 — uydurma olmamalıdır"]

    assert session.main(["edit", pid, "--order", "2,1"]) == 0 and session.main(["apply", pid]) == 0
    rep = session.type_checks(pid, store.load(pid), {})
    assert any("ardıcıllığı dəyişib" in x["what"] for x in rep["problems"]), "reklamda hook əvvələ çəkilmir"

    prof = tmp_path / "x.json"
    prof.write_text(json.dumps({"name": "Sınaq", "history": []}), encoding="utf-8")
    monkeypatch.setattr(session, "profile_path", lambda name: prof)
    p = store.load(pid)
    p["brand"] = {"name": "Sınaq"}
    store.save(pid, p, p["revision"])
    _draft_and_analysis(pid)
    plan = tmp_path / "A.json"
    plan.write_text(json.dumps({"title": "Təmiz + vurğu", "approach": "M04 + punch-in", "look": None}), encoding="utf-8")
    assert session.main(["choose", pid, str(plan), "--remember"]) == 0
    h = json.loads(prof.read_text(encoding="utf-8"))["history"][-1]
    assert h["type"] == 3 and h["approach"] == "M04" and h["variant"] == "Təmiz + vurğu" and h["engine"] == "montaj"
    assert store.load(pid)["videoType"]["approaches"] == ["M04"]

    src = tmp_path / "sinxron.mp4"
    capsys.readouterr()
    assert session.main(["new", "--title", "Dərs 1", "--file", str(src), "--type", "15"]) == 0
    out = capsys.readouterr().out
    pid2 = out.split("layihə: ")[1].split()[0]
    p2 = store.load(pid2)
    assert p2["aspect"] == "16:9" and p2["width"] > p2["height"] and p2["videoType"]["type"] == 15
    assert session.main(["types", "99"]) == 2


def test_event_montage_beats(tmp_path, monkeypatch):
    """M09: musiqi vuruşları (±10 ms), zəif kadr (bulanıq) seçilmir, kəsimlər vuruşa düşür, görüntünün öz səsi söndürülür."""
    import subprocess

    import numpy as np

    from montaj import event

    sr = 22050
    y = np.random.default_rng(1).standard_normal(sr * 20) * 0.01 + 0.15 * np.sin(2 * np.pi * 220 * np.arange(sr * 20) / sr)
    true = np.arange(0.25, 20, 0.5)
    for k, t in enumerate(true):
        i, n = int(t * sr), int(0.06 * sr)
        y[i:i + n] += (0.9 if k % 4 == 0 else 0.5) * np.sin(2 * np.pi * (110 if k % 2 == 0 else 880) * np.arange(n) / sr) * np.exp(-np.arange(n) / (0.015 * sr))
    mus = tmp_path / "musiqi.wav"  # yalnız test üçün sintez ritm
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", str(mus)],
                   input=y.astype(np.float32).tobytes(), check=True)
    bt = event.beats(mus)
    assert abs(bt["tempo"] - 120) < 1.5
    assert all(min(abs(true - b)) < 0.02 for b in bt["beats"]), "vuruş zərbə ilə eyni anda (±20 ms, 30 fps-də kadrdan az)"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import server, session, store

    srcs = {"a_zal": "testsrc2", "b_sehne": "smptebars", "c_bulaniq": "testsrc2", "d_final": "testsrc"}
    for name, lav in srcs.items():
        f = tmp_path / f"{name}.mp4"
        vf = ["-vf", "boxblur=12:2"] if "bulaniq" in name else []
        r = 60 if name == "d_final" else 25  # final kadr 60 fps — yavaşlatma real kadrlarla
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{lav}=s=640x360:r={r}:d=6", "-f", "lavfi", "-i", "sine=f=300:d=6",
                        *vf, "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(f)], check=True)
        tmp = store.originals_dir(pid) / f".{name}.part"
        tmp.write_bytes(f.read_bytes())
        server._register(pid, tmp, f.name)
    p = store.load(pid)
    p["media"] = [m for m in p["media"] if m["name"] != "sinxron.mp4"]  # yalnız tədbir kadrları
    p["clips"] = []
    store.save(pid, p, p["revision"])
    session._save_draft(pid, {"generator": "rules", "subtitles": False, "candidates": {}, "cards": [], "frames": {}, "options": {}})
    assert session.main(["set-type", pid, "5"]) == 0
    assert session.main(["event-scan", pid, "--no-faces"]) == 0
    shots = json.loads((tmp_path / "out" / pid / "shots.json").read_text())
    blur = {s["media"] for s in shots if "bulanıq" in s["weak"]}
    assert len(blur) == 1
    assert session.main(["event-plan", pid, "--music", str(mus), "--target", "8", "--variants", "A"]) == 0
    plan = json.loads((tmp_path / "out" / pid / "event_A.json").read_text())
    cards = plan["storyboard"]["cards"]
    assert cards[0]["role"] == "açılış" and cards[-1]["role"] == "final" and not any(c["mediaId"] in blur for c in cards)
    if cards[-1].get("slowmo"):  # final 60 fps kadrdan seçilibsə — yavaşladılmış törəmə media
        assert cards[-1]["mediaId"].startswith("slow_")
    assert session.main(["choose", pid, str(tmp_path / "out" / pid / "event_A.json")]) == 0
    q = store.load(pid)
    assert all(c["volume"] == 0 for c in q["clips"] if c["track"] == "a1"), "görüntünün öz səsi söndürülür"
    m1 = next(c for c in q["clips"] if c["track"] == "m1")
    assert abs(m1["srcIn"] - plan["music"]["from"]) < 0.01
    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    W, H = q["width"], q["height"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "scale=64:112", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 112, 64).astype(float)
    fps = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True).stdout.strip().split("/")[0])
    cuts = [(i + 1) / fps for i in np.where(np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2)) > 25)[0]]
    beats_out = np.array(plan["music"]["from"] and [b - plan["music"]["from"] for b in bt["beats"]])
    assert len(cuts) == len(cards) - 1 and W and H
    assert all(min(abs(beats_out - c)) < 1.5 / fps for c in cuts), f"kəsimlər vuruşda: {cuts}"


def test_qa_fast_questions(tmp_path, monkeypatch):
    """M10: sual/cavab cütləri (sual işarəsi, sual sözü, ədat), ölü pauza çıxır, reaksiya qalır, B-də sual səsi yoxdur,
    sual yazısı danışıqdan; kadrarxası səs (ağız tərpənmir) sual tərəfinə düşür."""
    import numpy as np

    from montaj import qa

    assert qa.is_question("Ən sevdiyin yemək nədir") and qa.is_question("Sən heç Bakıya gəlmisənmi") and not qa.is_question("Plov.")
    assert not qa.is_question("Onun kimi") and not qa.is_question("Bu elmi") and qa.is_question("Hazırsan mı")

    def W(txt, t0, step=0.35):
        return [{"w": w, "s": round(t0 + i * step, 2), "e": round(t0 + i * step + 0.3, 2)} for i, w in enumerate(txt.split())]
    words = W("Ən sevdiyin yemək nədir?", 0.5) + W("Plov.", 2.6) + W("Çünki çox dadlıdır.", 4.6) + \
        W("Səhər nə vaxt durursan?", 6.4) + W("Heç vaxt.", 8.6) + W("Zarafat edirəm.", 9.6)
    rms = np.full(1200, 0.002)
    for w in words:
        rms[int(w["s"] * 100):int(w["e"] * 100)] = 0.1
    rms[300:440] = 0.08  # "Plov."-dan sonra gülüş (sözsüz səs)
    ss = __import__("montaj.quality", fromlist=["x"]).sentences(words, gap=0.5)
    assert qa.classify(ss) == ["q", "a", "a", "q", "a", "a"]
    assert qa.classify(ss, [3.0, 3.0, 3.0, 3.0, 0.2, 3.0]) == ["q", "a", "a", "q", "q", "a"], "ağız tərpənmir → kadrarxası"
    react = qa.reactions(words, rms)
    assert any(a <= 3.1 and b >= 4.4 for a, b in react)
    r = qa.plans(words, "m1", rms)
    assert r["pairs"] == 2
    A, B, C = (r["plans"][k] for k in "ABC")
    durA = sum(c["srcOut"] - c["srcIn"] for c in A["storyboard"]["cards"])
    durB = sum(c["srcOut"] - c["srcIn"] for c in B["storyboard"]["cards"])
    assert durB < durA, "B-də sual səsi çıxır"
    assert not any(c["srcIn"] < 2.0 for c in B["storyboard"]["cards"]), "B birinci sualın səsini saxlamır"
    assert any(c["srcIn"] <= 3.1 and c["srcOut"] >= 4.5 for c in A["storyboard"]["cards"]), "gülüş pauzası saxlanılır"
    assert [g["text"] for g in A["graphics"]] == ["Ən sevdiyin yemək nədir?", "Səhər nə vaxt durursan?"]
    assert A["zooms"] and A["sfx"] and not C["graphics"] and C["approach"] == "M01"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import analysis, session, store

    mid = _draft_and_analysis(pid)
    f = analysis.analysis_path(store.project_dir(pid), mid)
    f.write_text(json.dumps({"mediaId": mid, "words": words, "model": "test"}), encoding="utf-8")
    assert session.main(["qa-plan", pid, "--no-faces"]) == 0
    plan = tmp_path / "out" / pid / "qa_A.json"
    assert session.main(["choose", pid, str(plan)]) == 0
    q = store.load(pid)
    assert len([c for c in q["clips"] if c["track"] == "t1" and c.get("origin") == "plan"]) == 2
    assert session.main(["render", pid]) == 0


def test_duo_switch_split(tmp_path, monkeypatch):
    """Növ 11: növbələr (qısa növbə birləşir, uzun cümlə bölünür), kəsim boşluqda; bölünmüş ekran — yuxarı yarı soldakı,
    aşağı yarı sağdakı pəncərədən; kadrda iki nəfər yoxdursa aydın xəta."""
    import subprocess

    import numpy as np

    from montaj import duo, render

    def W(txt, t0):
        return [{"w": w, "s": round(t0 + i * 0.4, 2), "e": round(t0 + i * 0.4 + 0.3, 2)} for i, w in enumerate(txt.split())]
    words = W("bir iki üç dörd beş altı yeddi səkkiz", 0.0) + W("doqquz on", 3.5)
    ss = [{"s": words[0]["s"], "e": words[7]["e"], "words": words[:8], "text": ""},
          {"s": words[8]["s"], "e": words[9]["e"], "words": words[8:], "text": ""}]
    ch = duo.chunks(words, ss, 2.0)
    assert len(ch) == 3 and all(c["e"] - c["s"] <= 2.0 for c in ch)
    rs = duo.runs([{"s": 0, "e": 3}, {"s": 3.2, "e": 3.8}, {"s": 4, "e": 7}, {"s": 7.2, "e": 10}], [0, 1, 0, 1])
    assert [r["speaker"] for r in rs] == [0, 1] and rs[0]["e"] == 7, "qısa növbə (0.6 s) birləşir"
    assert duo.cut_points(rs) == [7.02], "J-cut: kadr yeni danışana o başlamazdan əvvəl, əvvəlki bitəndən sonra keçir"
    spec = duo.split_spec([{"cx": 0.7, "cy": 0.4, "w": 0.1}, {"cx": 0.3, "cy": 0.4, "w": 0.1}], 1920, 1080, 1080, 1920)
    assert spec["top"]["x"] < 0.3 < spec["bottom"]["x"], "yuxarıda soldakı şəxs"
    assert abs(spec["top"]["w"] * 1920 / (spec["top"]["h"] * 1080) - 1080 / 960) < 0.01

    src = tmp_path / "sol_sag.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=320x360", "-f", "lavfi", "-i", "color=blue:s=320x360",
                    "-filter_complex", "[0][1]hstack", "-frames:v", "1", str(src)], check=True)
    sp = {"top": {"x": 0.0, "y": 0.0, "w": 0.4, "h": 0.8}, "bottom": {"x": 0.6, "y": 0.0, "w": 0.4, "h": 0.8}}
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-filter_complex", f"[0:v]{render.split_graph(sp, 180, 320, 't')}",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(320, 180, 3).astype(int)
    assert fr[60, 90, 0] > 200 and fr[60, 90, 2] < 60, "yuxarı yarı — sol (qırmızı)"
    assert fr[260, 90, 2] > 200 and fr[260, 90, 0] < 60, "aşağı yarı — sağ (göy)"
    assert fr[160, 90].min() > 180, "ortada ayırıcı xətt"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session

    assert session.main(["duo", pid, "--mode", "split"]) == 2, "üzsüz kadrda aydın xəta"


def test_virtual_multicam(tmp_path, monkeypatch, capsys):
    """Virtual multikamera: keyfiyyət ehtiyatına görə plan ölçüləri, cümlə sərhədində kəsim, eyni ölçü ardıcıl deyil,
    vurğuda yaxın plan; 1x ehtiyatda dürüst xəbərdarlıq; yavaş yaxınlaşma (push) render olunur."""
    from montaj import multicam, render

    assert list(multicam.tiers(2.0)) == ["wide", "medium", "close"] and multicam.tiers(2.0)["close"] == 2.0
    assert multicam.tiers(1.0) == {"wide": 1.0, "close": 1.12}
    assert multicam.tiers(0.56) == {"wide": 1.0}, "16:9 → 9:16 (artıq böyüdülür): yaxınlaşma yoxdur"
    sents = [{"s": i * 3.0, "e": i * 3.0 + 2.5, "text": t} for i, t in enumerate(
        ["Salam.", "Bu gün danışacağıq.", "Ən vacib qayda budur!", "Sonra davam edək.", "Və bitirək.", "Sağ olun.", "Görüşənədək."])]
    segs = multicam.segments(sents, 21.0, 5.0)
    assert segs[0]["a"] == 0 and segs[-1]["b"] == 21.0 and all(x["b"] == y["a"] for x, y in zip(segs, segs[1:]))
    names = multicam.assign(segs, multicam.tiers(2.0))
    assert names[0] == "wide" and all(x != y for x, y in zip(names, names[1:]))
    assert names[[i for i, g in enumerate(segs) if g["emph"]][0]] == "close"
    chain = render.video_chain({"srcIn": 0, "srcOut": 4, "frame": {"mode": "auto", "s": 0.5, "baseW": 1, "baseH": 1, "push": 1.08,
                                "keys": [{"t": 0, "cx": 0.5, "cy": 0.5}]}}, {"width": 1920, "height": 1080}, 540, 960, "30", False, 120)
    assert "eval=frame" in chain and "perspective=" in chain, "yaxınlaşma subpiksel perspective filtri ilə (pilləsiz)"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    _draft_and_analysis(pid)
    capsys.readouterr()
    assert session.main(["multicam", pid]) == 0
    out = capsys.readouterr().out
    assert "XƏBƏRDARLIQ" in out and "4K" in out, "1x ehtiyatda dürüst xəbərdarlıq"
    q, rep = session._apply_multicam(pid, session.node_tl("migrate", store.load(pid)), {"min_len": 2.0})  # qısa sınaq videosu
    vs = session.node_tl("videoClips", q)
    ss = [round(c["frame"]["s"], 3) for c in vs]
    pl = [n for _, _, n in rep["plans"]]
    assert len(pl) >= 2 and len(set(ss)) == 2 and all(x != y for x, y in zip(pl, pl[1:])), (pl, ss)
    assert abs(min(ss) - 1 / 1.123) < 0.01, "yaxın plan 1.12x (1x ehtiyat)"
    c = vs[0]
    c["frame"]["push"] = 1.06
    store.save(pid, q, q["revision"])
    assert session.main(["render", pid]) == 0


def test_background_replace(tmp_path, monkeypatch, capsys):
    """Arxa fon: seçimlərin yoxlanması, qradiyent, masa zolağı, birləşdirmə; tam emal — kadr sayı orijinalla eyni,
    insansız kadrda nəticə fon rəngidir; layihədə törəmə video, render onu götürür, --off geri qaytarır; önizləmə şəkli."""
    import subprocess

    import numpy as np

    from montaj import background

    with pytest.raises(ValueError):
        background.normalize({"mode": "color"})
    with pytest.raises(ValueError):
        background.normalize({"mode": "sky"})
    g = background._gradient({"color": "#FF0000", "color2": "#0000FF"}, 4, 10)
    assert g[0, 0, 0] == 255 and g[-1, 0, 2] == 255
    k = background.keep_mask(100, 10, 0.8)
    assert k[50, 0, 0] == 0 and k[99, 0, 0] == 1
    out = background.composite(np.full((2, 2, 3), 200, np.uint8), np.array([[[1.0], [0.0]], [[0.5], [0.0]]], np.float32),
                               np.zeros((2, 2, 3), np.float32), None)
    assert out[0, 0, 0] == 200 and out[0, 1, 0] == 0 and 99 <= out[1, 0, 0] <= 101
    try:
        background.model_path("fast")
    except Exception:  # noqa: BLE001
        pytest.skip("seqmentasiya modeli endirilmədi (şəbəkə)")

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    capsys.readouterr()
    assert session.main(["bg", pid, "--preview", "--spec", '{"mode":"blur","model":"fast"}',
                         "--spec", '{"mode":"color","color":"#10A040","model":"fast"}']) == 0
    assert (tmp_path / "out" / pid / "arxafon.jpg").stat().st_size > 5000
    assert store.load(pid).get("background") in (None, {}), "önizləmə layihəni dəyişmir"
    assert session.main(["bg", pid, "--mode", "color", "--color", "#10A040", "--fast"]) == 0
    q = store.load(pid)
    mid = q["media"][0]["id"]
    der = store.project_dir(pid) / q["background"][mid]["file"]
    cnt = lambda f: int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                        "stream=nb_read_frames", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip())
    src = store.project_dir(pid) / q["media"][0]["file"]
    assert abs(cnt(der) - cnt(src)) <= 1, "kadr sayı orijinalla eyni (vaxt sürüşmür)"
    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    W, H = q["width"], q["height"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.0", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    px = np.frombuffer(raw, np.uint8).reshape(H, W, 3)[H // 3, W // 2].astype(int)
    assert abs(px[0] - 0x10) < 40 and abs(px[1] - 0xA0) < 40 and abs(px[2] - 0x40) < 40, f"insansız kadr — fon rəngi: {px}"
    assert session.main(["bg", pid, "--off"]) == 0 and not store.load(pid)["background"]


def test_background_natural(tmp_path, monkeypatch):
    """Təbii fon: masa xətti tapılır, kitabxana otaq işığına görə sıralayır, rəng/parlaqlıq uyğunlaşması orijinal otağa
    doğrudur, "auto" seçimlər konkretləşir, ayaqüstə şəxsin altında kölgə, oturanda yox."""
    import numpy as np
    from PIL import Image

    from montaj import background as bgm

    g = np.full((200, 100), 180.0)
    g[160:] = 90.0  # masanın üst xətti y=0.8
    m = np.zeros((200, 100), np.float32)
    m[40:170, 35:65] = 1  # insan (masanın arxasında)
    y, strength = bgm._table_edge(g, m)
    assert abs(y - 0.8) < 0.02 and strength > 6

    monkeypatch.setenv("MONTAJ_BG_DIR", str(tmp_path / "fonlar"))
    files = []
    for name, col in (("aciq_isti.png", (230, 200, 160)), ("qaranliq_soyuq.png", (30, 40, 70))):
        f = tmp_path / name
        Image.new("RGB", (90, 160), col).save(f)
        files.append(f)
    recs = bgm.lib_add(files, ["sınaq"])
    assert len(bgm.lib_load()) == 2
    an = {"w": 1080, "h": 1920, "oldbg": {"rgb": [220, 195, 165], "bright": 193, "warm": 55}, "noise": 4.0, "table": 0.79,
          "posture": "seated"}
    assert bgm.lib_rank(an, 1)[0]["source"] == "aciq_isti.png", "açıq, isti otağa açıq, isti fon"
    bgm.lib_add([files[1]], ["ayaqüstə"])
    dark_an = {**an, "oldbg": {"rgb": [120, 120, 120], "bright": 120, "warm": 0}}
    assert bgm.lib_rank({**dark_an, "posture": "standing"}, 1)[0]["source"] == "qaranliq_soyuq.png", "duruş teqi üstünlük verir"
    gains = bgm.harmonize_gains(an, [100.0, 100.0, 100.0])
    assert all(x > 1 for x in gains) and gains[0] > gains[2], "qaranlıq fon açılır, isti otağa doğru"
    spec = bgm.resolve(bgm.normalize({"mode": "image", "lib": recs[1]["id"]}), an)
    assert spec["keepBelow"] == 0.79 and spec["shadow"] is False and spec["grain"] == 5.6 and isinstance(spec["focus"], float)
    assert bgm.resolve(bgm.normalize({"mode": "image", "lib": recs[0]["id"]}), {**an, "posture": "standing", "table": None})["shadow"] is True
    stand = np.zeros((100, 60), np.float32)
    stand[10:85, 25:35] = 1  # ayaqlar kadrın içində
    sh = bgm._shadow(stand)
    assert sh[83:90].max() > 0.15 and sh[:60].max() < 0.01
    sit = np.zeros((100, 60), np.float32)
    sit[20:, 20:40] = 1  # kadrın altına qədər — kölgə yoxdur
    assert bgm._shadow(sit).max() == 0


def test_quality_control(tmp_path, monkeypatch, capsys):
    """QC: qara və donmuş kadr, qəfil səs sıçrayışı, yazının oxunma müddəti; material yoxlaması (partlayan səs, qaranlıq,
    fərqli fps); davamlı bölünmə (plan ölçüsü) kəsim sayılmır."""
    import subprocess

    from montaj import qc

    v = tmp_path / "qc.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=2", "-f", "lavfi", "-i",
                    "color=black:s=320x240:r=25:d=0.6", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=1",
                    "-f", "lavfi", "-i", "sine=f=300:d=6:sample_rate=48000", "-f", "lavfi", "-i", "sine=f=900:d=0.5:sample_rate=48000",
                    "-filter_complex", "[2:v]trim=0:0.04,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=2[fz];"
                    "[0:v][1:v][fz][2:v]concat=n=4:v=1:a=0[v];[3:a]volume=0.03[q];[4:a]volume=0.9,adelay=4500:all=1[l];"
                    "[q][l]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(v)], check=True)
    bl = qc.black_frames(v)
    assert len(bl) == 1 and abs(bl[0][0] - 2.0) < 0.1
    fz = qc.frozen_frames(v)
    assert any(abs(s - 2.6) < 0.3 for s, _ in fz)
    assert any(abs(t - 4.5) < 0.8 for t in qc.loud_jumps(v)), "qəfil səs sıçrayışı"
    proj = {"width": 320, "height": 240, "clips": [
        {"track": "t1", "type": "title", "text": "Bu çox uzun bir başlıq mətnidir oxumaq lazımdır", "srcIn": 0, "srcOut": 1.0, "start": 0},
        {"track": "t1", "type": "badge", "text": "1/3", "srcIn": 0, "srcOut": 0.5, "start": 0},
        {"track": "t1", "type": "title", "text": "Qısa", "srcIn": 0, "srcOut": 0.6, "start": 2}]}
    rt = qc.reading_time(proj)
    assert len(rt) == 1 and "oxumaq üçün" in rt[0]["what"]
    r = qc.final(proj, v)
    assert any("qara kadr" in x["what"] for x in r["problems"]) and any("donub" in x["what"] for x in r["problems"])

    dark = tmp_path / "qaranliq.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=30:d=3", "-f", "lavfi", "-i",
                    "sine=f=200:d=3", "-vf", "eq=brightness=-0.6", "-af", "volume=30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", str(dark)], check=True)
    from montaj import media as mediautil

    ms = []
    for f in (v, dark):
        info = mediautil.probe(f)
        ms.append({"id": f.stem, "name": f.name, "file": f.name, **info})
    rep = qc.intake({"media": ms, "width": 320, "height": 240}, tmp_path)
    w = " ".join(rep["items"][1]["warnings"])
    assert "partlayır" in w and "qaranlıq" in w
    assert any("kadr tezlik" in n for n in rep["notes"]), "25 və 30 fps"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import quality, session, store

    _draft_and_analysis(pid)
    assert session.main(["render", pid]) == 0
    p = session.node_tl("migrate", store.load(pid))
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    base = quality.verify(p, store.project_dir(pid), mp4, session._analyses(pid, p), asr=False)["checks"]
    c0 = session.node_tl("videoClips", p)[0]
    p2 = session.node_tl("split", p, c0["id"], (c0["srcOut"] - c0["srcIn"]) / 2)
    after = quality.verify(p2, store.project_dir(pid), mp4, session._analyses(pid, p2), asr=False)["checks"]
    pick = lambda xs: next(x for x in xs if "kəsim sərhədi" in x)
    assert pick(base) == pick(after), "davamlı bölünmə əlavə kəsim sayılmır"
    capsys.readouterr()
    assert session.main(["intake", pid]) == 0 and "material" in capsys.readouterr().out


def test_shoot_guide(capsys):
    """Çəkiliş tövsiyəsi: hər növ üçün plan və vacib qeydlər; ümumi texniki siyahı; danışıqsız növdə danışıq məsləhəti yoxdur;
    modul dərs üfüqi; loqo üçün yalnız fayl tələbi."""
    from montaj import session, shoot, types

    assert set(shoot.SHOOT) == set(types.TYPES), "hər növün çəkiliş tövsiyəsi var"
    t1 = shoot.text(1, "Sınaq")
    assert "4K" in t1 and "HDR" in t1 and "10 saniyə" in t1 and "cümlə" in t1 and "(Sınaq)" in t1
    assert "cümlə" not in shoot.text(5) and "Açılış" in shoot.text(5)
    assert "üfüqi (16:9)" in shoot.text(15) and "Birincisi" in shoot.text(12)
    assert "PNG" in shoot.text(17) and "HDR" not in shoot.text(17)
    assert "Hazırlıq" not in shoot.text(1, compact=True)
    capsys.readouterr()
    assert session.main(["types", "11", "--shoot"]) == 0 and "30–45°" in capsys.readouterr().out


def test_slowmo_real_frames(tmp_path, monkeypatch, capsys):
    """Yavaşlatma: 60 fps → 30 fps çıxışda 0.5x, bütün kadrlar fərqli (təkrar yox), müddət 2 qat; 30 fps materialda
    hamar yavaşlatma mümkün deyil — aydın xəta / xəbərdarlıq."""
    import subprocess

    import numpy as np

    from montaj import slowmo

    assert slowmo.min_clean_speed(60, 30) == 0.5 and slowmo.verdict(60, 30, 0.5) is None
    assert "60 fps" in slowmo.verdict(30, 30, 0.5)
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import server, session, store

    src = tmp_path / "hizli.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=60:d=4", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(src)], check=True)
    tmp = store.originals_dir(pid) / ".hizli.part"
    tmp.write_bytes(src.read_bytes())
    m = server._register(pid, tmp, "hizli.mp4")["media"]
    p = store.load(pid)
    p["fps"], p["fpsRate"] = 30, "30/1"
    store.save(pid, p, p["revision"])
    capsys.readouterr()
    assert session.main(["slowmo", pid, "--media", m["id"], "--from", "1.0", "--to", "2.0"]) == 0
    out = capsys.readouterr().out
    assert "0.5x" in out and "XƏBƏRDARLIQ" not in out
    rec = next(x for x in store.load(pid)["media"] if x["id"].startswith("slow_"))
    assert abs(rec["duration"] - 2.0) < 0.1 and rec["role"] == "broll"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(store.project_dir(pid) / rec["file"]), "-vf", "scale=64:36",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 36, 64).astype(int)
    assert 58 <= len(fr) <= 62, "2 s × 30 fps"
    diffs = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    assert (diffs > 0.05).mean() > 0.95, "kadrlar təkrarlanmır (real kadrlar)"
    assert session.main(["slowmo", pid, "--media", "sinxron.mp4", "--from", "1", "--to", "2"]) == 2, "30 fps — hamar yavaşlatma yoxdur"


def test_jl_cut_and_speech_edges(tmp_path, monkeypatch):
    """J/L-cut: görüntü kəsimi sürüşür, səs yerində qalır (fərqli kameralar avtomatik, eyni kamerada yox); real kəsimdə
    danışıq səsinə qısa keçid, davamlı bölünmədə yox; M09 plan ölçüsü təsnifatı."""
    from montaj import event, render

    def clip(cid, media, a, b):
        return {"id": cid, "track": "v1", "media": media, "srcIn": a, "srcOut": b}
    vplan = [{"clip": clip("v1", "A", 2.0, 5.0), "start": 0.0, "frames": 90, "dur": 3.0},
             {"clip": clip("v2", "B", 4.0, 7.0), "start": 3.0, "frames": 90, "dur": 3.0},
             {"clip": clip("v3", "B", 7.0, 9.0), "start": 6.0, "frames": 60, "dur": 2.0}]
    proj = {"jl": {"auto": True, "lead": 0.3}, "media": [{"id": "A", "duration": 10}, {"id": "B", "duration": 10}]}
    render._jl_cuts(proj, vplan, 30.0)
    assert vplan[0]["frames"] == 81 and vplan[1]["frames"] == 99 and abs(vplan[1]["clip"]["srcIn"] - 3.7) < 1e-6, "J: B kadrı 0.3 s əvvəl"
    assert vplan[1]["aSrcIn"] == 4.0 and vplan[1]["aStart"] == 3.0, "səs sərhədi orijinal"
    assert vplan[2]["frames"] == 60 and vplan[2]["clip"]["srcIn"] == 7.0, "eyni kamera (davamlı) — toxunulmur"
    assert abs(vplan[2]["start"] - 6.0) < 1e-6
    vp2 = [{"clip": clip("v1", "A", 2.0, 5.0), "start": 0.0, "frames": 90, "dur": 3.0},
           {"clip": clip("v2", "B", 4.0, 7.0), "start": 3.0, "frames": 90, "dur": 3.0}]
    render._jl_cuts({"jl": {"cuts": {"v2": -0.2}}, "media": proj["media"]}, vp2, 30.0)
    assert vp2[0]["frames"] == 96 and abs(vp2[0]["clip"]["srcOut"] - 5.2) < 1e-6, "L: A kadrı 0.2 s davam edir"

    vp = [{"clip": clip("x1", "A", 0, 3)}, {"clip": clip("x2", "A", 3, 5)}, {"clip": clip("x3", "A", 6, 8)}]
    ap = [{"clip": {"id": f"a{i}", "linkedTo": f"x{i}"}, "kind": "speech"} for i in (1, 2, 3)]
    render._speech_edges({}, vp, ap)
    assert ap[0]["edgeOut"] == 0 and ap[1]["edgeIn"] == 0, "davamlı bölünmə — keçid yoxdur"
    assert ap[1]["edgeOut"] == render.EDGE_FADE and ap[2]["edgeIn"] == render.EDGE_FADE, "real kəsim — qısa keçid"
    assert "afade=t=in" in render._afades({}, 2.0, 0.012, 0.0)
    # yaxınlaşma üçün bölünmüş davamlı danışıq bir səs parçası kimi oxunur, real kəsim ayrı qalır
    sp = [{"clip": clip("s1", "A", 0, 3), "start": 0.0, "dur": 3.0, "kind": "speech"},
          {"clip": clip("s2", "A", 3, 5), "start": 3.0, "dur": 2.0, "kind": "speech", "edgeOut": 0.012},
          {"clip": clip("s3", "A", 6, 8), "start": 5.0, "dur": 2.0, "kind": "speech", "edgeIn": 0.012}]
    j = render._join_audio(sp)
    assert [(x["start"], x["dur"]) for x in j] == [(0.0, 5.0), (5.0, 2.0)] and j[0]["edgeOut"] == 0.012
    assert j[0]["clip"]["srcOut"] == 5 and sp[0]["dur"] == 3.0, "giriş dəyişmir"
    loud = [dict(sp[0]), {**sp[1], "clip": {**sp[1]["clip"], "volume": 0.5}}]
    assert len(render._join_audio(loud)) == 2, "səviyyə fərqlidirsə birləşmir"

    shots = [{"faces": 0, "face": 0.0, "sharp": 0.7, "bright": 120, "shake": 1}, {"faces": 1, "face": 0.02, "sharp": 0.7, "bright": 120, "shake": 1},
             {"faces": 1, "face": 0.08, "sharp": 0.7, "bright": 120, "shake": 1}]
    event._score(shots)
    assert [s["size"] for s in shots] == ["wide", "medium", "close"]

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    _draft_and_analysis(pid)
    p = store.load(pid)
    p["jl"] = {"auto": True}
    store.save(pid, p, p["revision"])
    assert session.main(["render", pid]) == 0, "J/L ayarı ilə render (eyni kamera — dəyişiklik yoxdur)"


def test_style_variation(tmp_path, monkeypatch):
    """Davamlılıq + müxtəliflik: tonlar eyni ailədə (krem varsa krem də), son videolardan fərqli ton və altyazı üslubu
    təklif olunur; plan "variation" tətbiq olunur; plan qrafikası klip bölünəndə kəsilmir."""
    import colorsys

    from montaj import variation

    theme = {"primary": "#C9577D", "primaryDeep": "#9E3D5E", "accent": "#F7C6D4", "text": "#FFFFFF"}
    ts = variation.tones(theme, "yumşaq çəhrayı, isti krem")
    assert [t["name"] for t in ts] == ["əsas", "açıq", "tünd", "solğun", "krem"]
    hue = lambda c: colorsys.rgb_to_hls(*variation._hex(c))[0]
    assert all(abs(hue(t["primary"]) - hue(theme["primary"])) < 0.03 for t in ts[:4]), "eyni rəng ailəsi"
    assert "krem" not in [t["name"] for t in variation.tones(theme, "göy")]
    prof = {"palette": {"family": "çəhrayı"}, "history": [{"tone": "#C9577D", "captions": "box", "anim": "pop"}]}
    sg = variation.suggest(prof, theme)
    assert sg["primary"] != "#C9577D" and sg["captions"] == "stroke" and sg["anim"] != "pop", "son videonun kopyası deyil"

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    q = session.node_tl("migrate", store.load(pid))
    c0 = session.node_tl("videoClips", q)[0]
    plan = {"look": None, "captions": {"enabled": True, "style": {"type": "caption"}},
            "variation": {"primary": "#F2E4D6", "primaryDeep": "#C9577D", "text": "#9E3D5E", "accent": "#C9577D",
                          "onAccent": "#FFFFFF", "captions": "box", "anim": "slide-up"},
            "graphics": [{"type": "title", "text": "Uzun başlıq", "start": 0.2, "dur": 4.5}]}
    r = session.apply_plan(pid, q, plan)
    assert r["brand"]["theme"]["primary"] == "#F2E4D6" and r["brand"]["baseTheme"]["primary"] != "#F2E4D6"
    assert r["subtitles"]["style"]["color"] == "#9E3D5E" and r["subtitles"]["style"]["activeColor"] == "#C9577D"
    g = next(c for c in r["clips"] if c["track"] == "t1" and c.get("origin") == "plan")
    assert g["anim"]["in"] == "slide-up"
    assert abs(g["srcOut"] - 4.5) < 0.01, "plan qrafikası birinci klipin (3.1 s) sonunda kəsilmir"
    r2 = session.node_tl("split", r, session.node_tl("videoClips", r)[0]["id"], 1.0)
    g2 = next(c for c in r2["clips"] if c["id"] == g["id"])
    assert abs(g2["srcOut"] - 4.5) < 0.01, "bölünmədən sonra da müddət qalır"


def test_editor_studio_requests(tmp_path, monkeypatch):
    """Redaktorun Studiya bölməsi (Chromium, telefon emulyasiyası): ton, altyazı, kitabxanadan fon, plan ölçüləri seçilir;
    apply-edits seçimləri icra edir — ton brend temasına, fon törəmə videoya, plan ölçüləri kliplərə yazılır."""
    import subprocess
    from pathlib import Path

    if subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode != 0:
        pytest.skip("playwright (node) yoxdur")
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import background, session, store

    try:
        background.model_path("accurate")
    except Exception:  # noqa: BLE001
        pytest.skip("seqmentasiya modeli endirilmədi (şəbəkə)")
    p = store.load(pid)
    p["brand"] = {"name": "Sura Malik"}
    store.save(pid, p, p["revision"])
    assert session.main(["editor", pid, "--local"]) == 0
    html = tmp_path / "out" / pid / "editor" / "index.html"
    out = tmp_path / "studio_edits.json"
    r = subprocess.run(["node", str(Path(__file__).parent / "e2e_editor_studio.mjs"), str(html), str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    ed = json.loads(out.read_text())
    assert session.main(["apply-edits", pid, str(out)]) == 0
    q = store.load(pid)
    assert q["brand"]["theme"]["primary"] == ed["requests"]["variation"]["primary"], "ton tətbiq olundu"
    assert q["subtitles"]["style"]["bg"] == "none"
    assert q["background"] and next(iter(q["background"].values()))["spec"]["lib"] == ed["requests"]["bg"]["lib"]
    assert len(session.node_tl("videoClips", q)) >= 2
    assert session.main(["render", pid]) == 0


def test_lesson_layout_graphics_captions(tmp_path, monkeypatch, capsys):
    """Dərs videosu: şaquli çəkiliş 16:9 kadrda (danışan solda, sağda rəngli sahə), ad-titul lövhəsi, seçim kartı (doğru
    variant `at` anında) + avtomatik "ding", sadə dərs altyazısı (söz-söz effekti yox), SRT/VTT faylı; stok axtarışında
    yalnız qeyd tələb etməyən lisenziyalar."""
    import subprocess

    import numpy as np

    from montaj import graphics, render, stock

    g = render.layout_geometry({"speaker": "left", "width": 0.42}, 1920, 1080)
    assert g["pw"] == 806 and g["x"] == 58
    assert render.layout_side_center({"speaker": "left"}) > 0.6 and render.layout_side_center({"speaker": "right"}) < 0.4
    assert graphics.state_points({"type": "choice", "at": 1.2, "srcIn": 0, "srcOut": 4}) == [0.0, 1.2]
    assert graphics.state_points({"type": "caption", "plain": True, "words": [{"s": 0.5}], "srcIn": 0, "srcOut": 2}) == [0.0]
    img = tmp_path / "a.png"
    from PIL import Image
    Image.new("RGB", (8, 8), (255, 0, 0)).save(img)
    inl = graphics._inline_images({"type": "choice", "items": [{"text": "A", "img": str(img)}]})
    assert inl["items"][0]["img"].startswith("data:image/png;base64,")

    html = '<a href="x"><video src="https://assets.mixkit.co/videos/111/111-720.mp4"></video></a>' \
           '<source src="https://assets.mixkit.co/videos/111/111-1080.mp4"><source src="https://assets.mixkit.co/videos/222/222-360.mp4">'
    wiki = {"query": {"pages": {"1": {"pageid": 1, "title": "File:a.jpg", "imageinfo": [{"thumburl": "u1", "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]},
                                "2": {"pageid": 2, "title": "File:b.jpg", "imageinfo": [{"thumburl": "u2", "extmetadata": {"LicenseShortName": {"value": "CC0"}}}]}}}}
    monkeypatch.setattr(stock, "_get", lambda url, timeout=30: html.encode() if "mixkit" in url else json.dumps(wiki).encode())
    mk = stock.mixkit("breast feeding", 5)
    assert [m["id"] for m in mk] == ["111", "222"] and mk[0]["url"].endswith("111-1080.mp4")
    assert [w["id"] for w in stock.wikimedia("bottle")] == ["2"], "CC BY-SA (müəllif qeydi tələb edir) seçilmir"
    monkeypatch.delenv("PIXABAY_API_KEY", raising=False)
    assert stock.pixabay("x") == []

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    p = store.load(pid)
    p["width"], p["height"], p["aspect"] = 640, 360, "16:9"
    store.save(pid, p, p["revision"])
    plan = tmp_path / "ders.json"
    plan.write_text(json.dumps({"look": None, "layout": {"speaker": "left", "bg": "#20C040"},
                                "captions": {"enabled": True, "style": {"preset": "lesson"}},
                                "graphics": [{"type": "lower", "text": "Sura Malik", "sub": "Mütəxəssis", "start": 0.2, "dur": 2},
                                             {"type": "choice", "items": [{"text": "A"}, {"text": "B"}], "correct": 1, "at": 0.5, "start": 3, "dur": 2}]}))
    assert session.main(["plan", pid, str(plan)]) == 0
    q = store.load(pid)
    ch = next(c for c in q["clips"] if c.get("type") == "choice")
    assert ch["x"] > 0.6, "seçim kartı boş tərəfdə"
    assert any(c["track"] == "s1" and c.get("media") == "sfx_ding" and abs(float(c["start"]) - 3.5) < 0.05 for c in q["clips"])
    subs = [c for c in q["clips"] if c["track"] == "c1" and c.get("autoSub")]
    assert subs and all(c.get("plain") and c.get("bg") == "#000000@0.45" for c in subs)
    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.0", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(360, 640, 3).astype(int)
    px = fr[60, 560]
    assert px[1] > 150 and px[0] < 90 and px[2] < 110, f"sağ tərəf — layout fonu (yaşıl): {px}"
    capsys.readouterr()
    assert session.main(["captions-file", pid, "--format", "srt"]) == 0
    srt = (tmp_path / "out" / pid / f"{pid}.srt").read_text(encoding="utf-8")
    assert srt.startswith("1\n00:00:") and " --> " in srt


def test_output_size_keeps_landscape_quality():
    """Üfüqi (dərs) layihə mənbənin keyfiyyətində qalır: 4K → 4K, Full HD → Full HD; şaquli Reels davranışı dəyişmir."""
    from montaj.reframe import output_size

    assert output_size({"width": 3840, "height": 2160}, "16:9") == (3840, 2160)
    assert output_size({"width": 1920, "height": 1080}, "16:9") == (1920, 1080)
    assert output_size({"width": 1080, "height": 1920}, "9:16") == (1080, 1920)
    assert output_size({"width": 1920, "height": 1080}, "9:16") == (608, 1080)


def test_music_auto_cc0_and_course_placement(tmp_path, monkeypatch):
    """Musiqi soruşulmur: sorğu profil/növə görə, yalnız CC0, piano/yavaş atılır; kurs dərsində yalnız açılış və sonluq
    (dərs boyu musiqi yoxdur); plan `music` siyahısı (hissə uzunluğu `dur`)."""
    import io
    import subprocess

    from montaj import music

    q, avoid = music.auto_query({"activity": "Uşaq inkişafı, laktasiya"}, 1)
    assert "kids" in q and "piano" in avoid
    assert music.auto_query({"music": {"query": "happy jazz"}}, 1)[0] == "happy jazz"
    assert music.auto_query({"activity": "Uşaq inkişafı"}, 15)[0] == music.BY_TYPE[15], "kursda uşaq musiqisi yox"
    assert music.auto_query(None, 3)[0].startswith("corporate")
    res = {"results": [
        {"id": 1, "name": "Sad piano", "tags": ["piano"], "license": "http://creativecommons.org/publicdomain/zero/1.0/", "duration": 60},
        {"id": 2, "name": "Happy uke", "tags": ["ukulele"], "license": "https://creativecommons.org/licenses/by/4.0/", "duration": 60},
        {"id": 3, "name": "Happy kids", "tags": ["kids"], "license": "http://creativecommons.org/publicdomain/zero/1.0/", "duration": 60}]}
    seen = {}

    def fake_open(req, timeout=30):
        seen["url"] = req.full_url
        return io.BytesIO(json.dumps(res).encode())
    monkeypatch.setenv("FREESOUND_API_KEY", "test")
    monkeypatch.setattr(music.urllib.request, "urlopen", fake_open)
    got = music.search("kids happy", ["piano"], 20, 90, 3)
    assert [s["id"] for s in got] == [3], "yalnız CC0, piano atılır"
    assert "Creative+Commons+0" in seen["url"] or "Creative%20Commons%200" in seen["url"] or "Creative Commons 0" in seen["url"]
    pl = music.placement(15, 300)
    assert len(pl) == 2 and pl[0]["dur"] == 7.0 and pl[1]["start"] == 295.0 and all(x["volume"] == "auto" and x["under"] >= 20 for x in pl)  # səviyyə danışığa görə (premix), dərsdə daha yumşaq
    assert music.placement(1, 40) == [{"start": 0.0, "volume": "auto", "fadeIn": 1.2, "fadeOut": 2.0, "duck": True}]

    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    mus = tmp_path / "m.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=330:d=30", "-c:a", "aac", str(mus)], check=True)
    plan = {"look": None, "music": [{**x, "file": str(mus)} for x in music.placement(15, 6.2)]}
    q = session.apply_plan(pid, store.load(pid), plan)
    m1 = sorted((c for c in q["clips"] if c["track"] == "m1"), key=lambda c: c["start"])
    assert len(m1) == 2 and abs(m1[0]["srcOut"] - m1[0]["srcIn"] - 6.2) < 0.05 and m1[1]["start"] > 0


def test_music_mixkit_fallback(monkeypatch):
    """Mixkit musiqisi (açarsız): kateqoriya səhifəsindən ad, müəllif, etiket, müddət; piano/yavaş və bayram mövzusu atılır;
    Freesound açarı yoxdursa yalnız Mixkit."""
    from montaj import music

    def card(mid, title, tags, dur):
        links = "".join(f'<a class="meta-links__link" data-x="1" href="/free-stock-music/tag/{t}/">{t}</a>' for t in tags)
        return (f'<div class="item-grid__item"><div data-audio-player-item-id-value="{mid}" x="1"></div>'
                f'<h2 class="item-grid-card__title"> {title} </h2><p class="item-grid-music-preview__author"> by A B </p>{links}'
                f'<div class="item-grid-music-preview__meta-time" data-test-id="duration"> {dur} </div></div>')
    html = card(1, "Classical vibes", ["Piano", "Slow"], "1:53") + card(2, "Happy Christmas", ["Happy"], "2:00") + \
        card(3, "Smile", ["Happy", "Fun"], "1:37") + card(4, "Tiny", ["Happy"], "0:10")
    got = music.mixkit_search("kids happy", music.AVOID, 20, 200, 3, get=lambda u: html)
    assert [g["id"] for g in got] == ["mixkit-3"] and got[0]["duration"] == 97 and got[0]["username"] == "A B"
    assert got[0]["previews"]["preview-hq-mp3"].endswith("/music/3/3.mp3") and "qeydi tələb etmir" in got[0]["license"]
    assert music._mixkit_pages("kids happy ukulele")[0] == "children/"
    monkeypatch.delenv("FREESOUND_API_KEY", raising=False)
    monkeypatch.setattr(music, "mixkit_search", lambda *a, **k: [{"id": "mixkit-9", "source": "mixkit"}])
    tracks, notes = music.find("kids", music.AVOID, 20, 200, 3)
    assert tracks == [{"id": "mixkit-9", "source": "mixkit"}] and any("yalnız Mixkit" in x for x in notes)


def test_depth_fx_cli(tmp_path, monkeypatch, capsys):
    """fx: effekt əlavə et → önizləmə (layihə dəyişmir) → tətbiq (törəmə video, kadr sayı eyni, səs effektləri s1-də)
    → render törəməni götürür → --clear hamısını geri qaytarır."""
    import subprocess

    import numpy as np

    from montaj import background

    try:
        background.model_path("accurate")
    except Exception:  # noqa: BLE001
        pytest.skip("seqmentasiya modeli endirilmədi (şəbəkə)")
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import session, store

    monkeypatch.setattr(session, "data_dir", lambda: tmp_path / "data")
    capsys.readouterr()
    assert session.main(["fx", pid, "--add", '{"type":"behind","start":0.5,"dur":1}']) != 0  # text yoxdur
    assert session.main(["fx", pid, "--add", '{"type":"behind","text":"SİRR","start":0.4,"dur":1.6,"color":"#FF2020","y":0.45}']) == 0
    assert store.load(pid)["fx"][0]["anim"] == "stagger"
    assert session.main(["fx", pid, "--preview"]) == 0
    assert (tmp_path / "out" / pid / "effektler.jpg").stat().st_size > 5000
    assert not store.load(pid).get("fxRender"), "önizləmə layihəni dəyişmir"
    assert session.main(["fx", pid, "--apply"]) == 0
    q = store.load(pid)
    mid = q["media"][0]["id"]
    der = store.project_dir(pid) / q["fxRender"][mid]["file"]
    cnt = lambda f: int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                        "stream=nb_read_frames", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip())
    assert abs(cnt(der) - cnt(store.project_dir(pid) / q["media"][0]["file"])) <= 1
    fx_clips = [c for c in q["clips"] if c.get("origin") == "fx"]
    from montaj.config import REPO_ROOT
    if (REPO_ROOT / ".venv-earshot" / "bin" / "earshot").is_file():
        assert fx_clips and all(c["track"] == "s1" for c in fx_clips), "effektin səsi s1 trekində"
    assert session.main(["render", pid]) == 0
    mp4 = sorted((tmp_path / "out" / pid).glob(f"{pid}_r*.mp4"))[-1]
    W, H = q["width"], q["height"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.5", "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    px = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(int)
    red = ((px[..., 0] > 150) & (px[..., 1] < 90) & (px[..., 2] < 90)).sum()
    assert red > 300, "render effektli törəməni götürür (qırmızı yazı görünür)"
    assert session.main(["fx", pid, "--clear"]) == 0
    q = store.load(pid)
    assert not q.get("fx") and not q.get("fxRender") and not [c for c in q["clips"] if c.get("origin") == "fx"]


def test_smooth_zoom_ramp_vs_step(tmp_path, monkeypatch):
    """zooms standart olaraq HAMARDIR: ortadakı hissə smoothstep push, ardınca qısa hamar pull; smooth:false — köhnə sıçrayış."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import media, render, session, store
    from montaj.session import node_tl

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    p = store.load(pid)
    m0 = p["media"][0]
    p.update(aspect="source", width=m0["width"], height=m0["height"])  # zoom yalnız mənbə ilə eyni ölçülü kadrda qurulur
    total = sum(c["srcOut"] - c["srcIn"] for c in node_tl("videoClips", p))
    z = {"from": 1.0, "to": min(2.6, total - 0.5), "scale": 1.12}
    q = session.apply_plan(pid, p, {"look": None, "zooms": [z]})
    frs = [c.get("frame") or {} for c in node_tl("videoClips", q)]
    assert any(f.get("push") == 1.12 and f.get("ease") for f in frs), "yaxınlaşma smoothstep ilə"
    assert any(f.get("pull") == 1.12 and f.get("ease") for f in frs), "hamar geri çəkilmə"
    assert not any(f.get("planZoom") for f in frs)
    out = tmp_path / "z.mp4"
    q["width"], q["height"] = 270, int(round(270 * m0["height"] / m0["width"] / 2) * 2)
    render.render(q, store.project_dir(pid), out, lambda x: None)  # filtr zənciri etibarlıdır
    assert media.probe(out)["duration"] > 1.5
    q2 = session.apply_plan(pid, p, {"look": None, "zooms": [{**z, "smooth": False}]})
    assert any((c.get("frame") or {}).get("planZoom") for c in node_tl("videoClips", q2)), "köhnə sıçrayış rejimi qalır"


def test_variants_require_different_kits_and_respect_client_memory(tmp_path, monkeypatch, capsys):
    """variants: eyni dəstdən iki plan rədd olunur; fərqli dəstlər keçir və yeni qrafika növləri (block/type) proksi render olunur."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import kits, media, session

    _draft_and_analysis(pid)
    content = {"hook": {"text": "Birinci sual?", "short": "SUAL", "kicker": "MÖVZU", "start": 0.2, "dur": 1.6}}
    plans = {}
    for name, kit in (("A", "editorial"), ("B", "classic"), ("C", "editorial")):
        pl = {**kits.build(kit, content, {"primary": "#C9577D"}), "title": f"{name}:{kit}", "look": None}
        pl["zooms"] = []
        f = tmp_path / f"{name}.json"
        f.write_text(json.dumps(pl))
        plans[name] = f
    assert session.main(["variants", pid, str(plans["A"]), str(plans["C"])]) != 0, "eyni dəst — fərqsiz variantlar rədd olunur"
    assert "eyni üslub dəstindədir" in capsys.readouterr().out
    assert session.main(["variants", pid, str(plans["A"]), str(plans["B"])]) == 0
    o = tmp_path / "out" / pid
    assert media.probe(o / "storyboard_variantlari.jpg")["height"] > 400
    assert session.main(["variants", pid, str(plans["A"]), str(plans["C"]), "--force"]) == 0, "--force yoxlamanı keçir"


def test_kit_graphic_props_survive_apply_plan(tmp_path, monkeypatch):
    """Üslub dəstlərinin sahələri (kicker, chip, mark, seq, bleed, h…) addGraphic-də itmir (əvvəl whitelist onları atırdı)."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import kits, session, store

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    content = {"hook": {"text": "Sual?", "short": "SUAL", "kicker": "MÖVZU", "start": 0.2, "dur": 1.6},
               "words": [{"w": "SUAL", "s": 0.2}, {"w": "CAVAB", "s": 0.9}], "duration": 5}
    want = {"editorial": "kicker", "colorblock": "chip", "handnote": "mark", "kinetic": "seq"}  # rədd edilmiş dəstlər də texniki olaraq işləyir
    for kit, key in want.items():
        b = kits.build(kit, content, {"primary": "#C9577D"})
        q = session.apply_plan(pid, store.load(pid), {"look": None, "graphics": b["graphics"]})
        gs = [c for c in q["clips"] if c["track"] == "t1" and c.get("type") in ("type", "block", "note", "bars")]
        assert gs and any(key in g for g in gs), (kit, key, gs)
        if kit in ("colorblock", "kinetic"):
            assert all(g.get("bleed") for g in gs), "tam enli elementlər kənarsız yerləşir"


def test_preflight_adds_veil_under_unreadable_text(tmp_path, monkeypatch):
    """Kartsız yazı fon üzərində oxunmursa preflight onun ALTINA yumşaq üst qradiyent (veil) əlavə edir, ləkə yox."""
    pid = _fixture(tmp_path, monkeypatch)
    from montaj import preflight, session, store

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    q = session.apply_plan(pid, store.load(pid), {"look": None, "graphics": [
        {"type": "type", "font": "serif", "text": "Başlıq", "start": 0.2, "dur": 1.5, "y": 0.2},
        {"type": "note", "text": "qeyd", "start": 2.0, "dur": 1.2, "y": 0.2}]})
    q2, n = preflight.add_veils(q)
    assert n == 2
    order = [c["type"] for c in q2["clips"] if c["track"] == "t1" and c.get("type") in ("veil", "type", "note")]
    assert order == ["veil", "type", "veil", "note"], "veil yazının altında (əvvəl) çəkilir"
    assert preflight.add_veils(q2)[1] == 0, "təkrar əlavə olunmur"


def test_slate_covers_captions_and_hides_expert(tmp_path, monkeypatch):
    """İntertitle kartı (slate) tam kadrdır: ekspertin də, altyazının da üstündən çəkilir; kartdan kənarda ekspert görünür."""
    pid = _fixture(tmp_path, monkeypatch)
    from PIL import Image

    from montaj import render, session, store
    from montaj import media as mediautil

    _draft_and_analysis(pid)
    assert session.main(["apply", pid]) == 0
    slate = {"type": "slate", "bleed": True, "x": 0.5, "y": 0.5, "bg": "#F2E4D6", "accent": "#9E3D5E", "kicker": "NÜMUNƏ", "items": [{"text": "Bir", "at": 0.1}, {"text": "İki", "at": 0.5}],
             "size": 0.06, "start": 1.0, "dur": 2.0, "anim": {"in": "none", "out": "none"}}
    q = session.apply_plan(pid, store.load(pid), {"look": None, "graphics": [slate]})
    q["width"], q["height"] = 202, 360
    out = tmp_path / "s.mp4"
    render.render(q, store.project_dir(pid), out, lambda x: None)
    assert mediautil.probe(out)["duration"] > 3
    def px(t):
        f = tmp_path / f"f{t}.png"
        import subprocess
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(out), "-frames:v", "1", str(f)], check=True)
        im = Image.open(f).convert("RGB")
        return [im.getpixel((x, y)) for x, y in ((8, 8), (190, 8), (8, 350), (190, 350), (100, 20))]
    inside = px(2.0)
    assert all(abs(p[0] - 242) < 14 and abs(p[1] - 228) < 14 and abs(p[2] - 214) < 14 for p in inside[:4]), inside  # krem kartın künc pikselləri
    outside = px(0.3)
    assert not all(abs(p[0] - 242) < 14 and abs(p[1] - 228) < 14 for p in outside[:4]), "kartdan kənarda video görünür"


def test_crisp_replaces_plain_sharpen():
    from montaj import render
    assert render.sharpen_filter({"sharpen": 0.14}) == ["unsharp=5:5:0.14:5:5:0"]
    f = render.sharpen_filter({"sharpen": 0.14, "crisp": 1})
    assert f == ["unsharp=13:13:0.120:13:13:0", "cas=0.450:planes=1", "unsharp=5:5:0.350:5:5:0"], f
    assert render.sharpen_filter({"crisp": 0}) == [] and render.sharpen_filter({"crisp": 5}) == f
