"""Sürətli mühərrik, ilk yığım və ekspert analizi — modelsiz və şəbəkəsiz testlər."""

import copy
import json

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from montaj.agency import ekspert, suretli, tez

FONT = str(tez.Path(ekspert.__file__).resolve().parents[1] / "assets/fonts/Onest.ttf")


def _m(name="a.mp4", **kw):
    f = {"uz_h": 290.0, "uz_x": 540.0, "uz_y": 1000.0, "deri_L": 55.0, "deri_a": 13.0, "deri_b": 16.0, "geyim_b": 3.0, "sac_parilti": 10.0, "sac_L": 18.0, "bas_ust": 700.0, "yanmis_ag": 0.1, "keskinlik": 5.5}
    f.update({k: v for k, v in kw.items() if k in f})
    return {"fayl": name, "probe": {"w": kw.get("w", 1080), "h": 1920, "fps": 30, "codec": "h264", "dur": kw.get("dur", 30.0), "adur": kw.get("adur", 30.0), "mb": 1},
            "kadrlar": [{"t": t, **f} for t in (1.0, 5.0, 9.0)], "uzsuz": [],
            "hereket": {"hadise_10s": 11.0, "en_uzun_bos": 2.0, "en_uzun_bos_t": 4.0, "ilk_hereket": 1.0, "sicrayis": [], "titreme": [], "donma_s": kw.get("donma_s", 0.0), "donma_t": 3.0, "qara": []},
            "ses": {"nitq_db": -14, "nitq_fon": kw.get("nitq_fon", 16.0), "pauza": kw.get("pauza", []), "son_kesik": -50, "baslangic_s": 0.05, "lufs": -16.0, "pik": -1.5}}


GOOD = [_m(f"{i}.mp4", uz_h=285 + 5 * i, deri_b=15.5 + 0.3 * i) for i in range(4)]


def test_judge_passes_approved_and_names_the_fault_with_second_and_fix():
    prof = ekspert.learn(GOOD)
    assert ekspert.judge(GOOD[1], prof) == []
    r = ekspert.judge(_m(sac_parilti=18.0, pauza=[(7.4, 0.9)]), prof)
    assert {x.get("olcu") for x in r} >= {"sac_parilti"}
    assert any(x["t"] == 7.4 and "kəs" in x["duzelis"] for x in r) and all(x["blok"] for x in r)


def test_judge_slight_overflow_is_a_warning_not_a_block():
    prof = ekspert.learn(GOOD)
    r = ekspert.judge(_m(deri_b=prof["hedler"]["deri_b"]["max"] + 0.1), prof)
    assert [x["blok"] for x in r] == [False]


def test_universal_checks_work_without_a_client_profile():
    ad = " ".join(x["ad"] for x in ekspert.judge(_m(w=720, dur=95.0, adur=94.0, donma_s=1.2)))
    for part in ("720x1920", "uzunluq", "səs və görüntü", "donmuş"):
        assert part in ad


def test_validate_reports_missed_versions_honestly():
    r = ekspert.validate(GOOD, [_m("pis.mp4", geyim_b=8.0), _m("musiqi_zovqu.mp4")])
    assert list(r["tutulan"]) == ["pis.mp4"] and r["tutulmayan"] == ["musiqi_zovqu.mp4"]


def test_cut_segments_drops_retake_and_pause_without_clipping_words():
    ws = [{"w": w, "s": s, "e": e} for w, s, e in (("a", 1.0, 1.3), ("b", 1.35, 1.7), ("a", 3.0, 3.3), ("b", 3.35, 3.7), ("c", 5.0, 5.4))]
    segs = tez.cut_segments(ws, [(1.0, 3.0)])
    assert len(segs) == 2 and segs[0][0] < 3.0 and segs[0][0] >= 1.7
    assert all(any(a <= w["s"] and w["e"] <= b for a, b in segs) for w in ws[2:])


def test_drop_silence_cuts_only_long_quiet_and_keeps_margin():
    sr = 8000
    t = np.arange(sr * 3) / sr
    a = np.sin(2 * np.pi * 200 * t) * 0.3
    a[int(1.0 * sr):int(1.9 * sr)] = 0
    a[int(2.4 * sr):int(2.6 * sr)] = 0
    segs = tez.drop_silence([[0.0, 3.0]], a, sr)
    assert len(segs) == 2 and 1.0 <= segs[0][1] <= 1.2 and 1.7 <= segs[1][0] <= 1.9


def test_captions_follow_output_time():
    segs = [[1.0, 2.0], [5.0, 6.0]]
    c = tez.captions([{"w": "bir", "s": 1.1, "e": 1.4}, {"w": "iki.", "s": 1.5, "e": 1.9}, {"w": "üç", "s": 5.2, "e": 5.6}], segs)
    assert [e["setir"] for e in c] == [["bir iki."], ["üç"]] and c[1]["a"] == pytest.approx(1.2)


def test_framing_never_leaves_the_source_or_over_enlarges():
    for h, x, y in ((150, 100, 50), (290, 540, 700), (600, 1000, 1500)):
        q, dx, dy = tez.framing(h, x, y, None)
        assert 1 <= q <= 1.4 and 0 <= dx <= 1 - 1 / q + 1e-3 and 0 <= dy <= 1 - 1 / q + 1e-3


def test_mix_keeps_voice_above_music():
    t = np.arange(48000 * 2) / 48000
    v = np.stack([np.sin(2 * np.pi * 300 * t)] * 2, 1) * 0.1
    m = np.random.default_rng(1).standard_normal(v.shape)
    rest = tez.mix(v, m, [], -13) - v
    assert 20 * np.log10(np.sqrt((v ** 2).mean()) / np.sqrt((rest ** 2).mean())) > 12


def _plan(tmp_path, src):
    return {"menbe": str(src), "hisseler": [[0.0, 1.5], [2.0, 4.0]], "lut": [], "sac": False, "is": str(tmp_path / "is"), "kadr": [1.1, 0.02, 0.03], "merkez": [540, 790],
            "zoom": [[0, 1.5, 1.0, 1.05, "s"], [1.5, 3.5, 1.05, 1.0, "e"]], "kecid": [{"t": 1.5, "nov": "sol"}], "son": 3.5, "kart_s": 0.5, "srift": FONT, "ses": None,
            "ust": [{"nov": "soz", "m": "Başlıq", "a": 0.1, "b": 1.2, "x": 70, "y": 300, "olcu": 90, "giris": g, "qat": 2} for g in "hmpsq"],
            "alt": [{"a": 2.0, "b": 3.0, "setir": ["bir", "iki"], "xett": "iki"}], "kart": [{"nov": "daire", "a": 0, "b": 2, "yer": [540, 700, 90]}]}


def test_chunk_key_changes_only_where_the_edit_is_visible(tmp_path):
    p = _plan(tmp_path, "x.mp4")
    q = copy.deepcopy(p)
    q["ust"][0]["m"] = "Başqa"
    ch = suretli._chunks(suretli._sizes(p)[2])
    diff = [u for u, a, b in ch if suretli.chunk_key(p, a, b, "k") != suretli.chunk_key(q, a, b, "k")]
    assert diff == [0]


def test_render_is_frame_exact_and_small_fix_rerenders_one_chunk(tmp_path, monkeypatch):
    import subprocess

    src = tmp_path / "s.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4.5", "-c:v", "libx264", "-preset", "ultrafast", str(src)], check=True)
    monkeypatch.setattr(suretli, "person_hair", lambda f, y=0: (np.zeros((960, 540), np.uint8), np.zeros((960, 540), np.float32)))
    monkeypatch.setattr(suretli, "_workers", lambda plan, kind, jobs, n=4: [
        suretli._base_chunk(json.loads(plan.read_text()), *j) if kind == "ozul" else suretli._gfx_chunk(json.loads(plan.read_text()), j[0], j[1], tmp_path / "is" / j[2]) for j in jobs])
    f, out, before = tmp_path / "p.json", tmp_path / "o.mp4", src.read_bytes()
    p = _plan(tmp_path, src)
    f.write_text(json.dumps(p))
    r = suretli.render(f, out)
    assert r["kadr"] == 120 and r["yenilenen_hisse"] == "3/3"
    ts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(out)], capture_output=True, text=True, check=True).stdout.split()
    d = np.diff(sorted(float(x.strip(",")) for x in ts))
    assert len(ts) == 120 and np.allclose(d, 1 / 30, atol=1e-3)
    p["ust"][0]["m"] = "Yeni"
    f.write_text(json.dumps(p))
    assert suretli.render(f, out)["yenilenen_hisse"] == "1/3"
    assert src.read_bytes() == before


def _prebuilt(tmp_path):
    p = _plan(tmp_path, "x.mp4")
    p.update(ozul_kadr=100, sira=[[2.0, 3.0], [0.0, 2.0]], son=3.0, kart_s=0, kart=[], kecid=[])
    return p


def test_hook_order_moves_a_sentence_to_the_front(tmp_path):
    p = _prebuilt(tmp_path)
    assert suretli.order({}) is None and suretli.base_count(p) == 100
    q = suretli.order(p)
    assert len(q) == 90 and q[0] == 60 and q[30] == 0 and q[-1] == 59
    assert max(suretli.order({**p, "sira": [[3.0, 9.0]]})) == 99   # özüldən kənara çıxmır


def test_reordering_changes_only_the_reordered_chunks(tmp_path):
    p = {**_prebuilt(tmp_path), "sira": [[0.0, 3.0]]}
    q = {**p, "sira": [[0.0, 2.0], [2.2, 3.2]]}
    ch = suretli._chunks(90)
    assert [u for u, a, b in ch if suretli.chunk_key(p, a, b, "k") != suretli.chunk_key(q, a, b, "k")] == [1]


def test_prebuilt_base_refuses_missing_chunks(tmp_path):
    p = _prebuilt(tmp_path)
    d = suretli.Path(p["is"])
    d.mkdir()
    for u in range(2):
        for k in "bm":
            (d / f"{k}{u:03d}.mkv").touch()
    f = tmp_path / "p.json"
    f.write_text(json.dumps(p))
    with pytest.raises(RuntimeError, match="çatmır"):
        suretli.build_base(f)
    for k in "bm":
        (d / f"{k}002.mkv").touch()
    assert suretli.build_base(f)["yeni"] == 0


def test_ready_png_layers_show_only_in_their_time_and_stay_in_frame(tmp_path):
    o = np.zeros((40, 60, 4), np.uint8)
    o[...] = (0, 0, 200, 128)
    cv2.imwrite(str(tmp_path / "k.png"), o)
    p = {"qatlar": [{"qovluq": str(tmp_path), "a": 1.0, "b": 2.0, "yer": [1050, 1900], "fayllar": {"0": "k.png"}}]}
    assert suretli._layers(p, 29, 1.0) == [] and suretli._layers(p, 31, 1.0) == []
    (r, x, y, back), = suretli._layers(p, 30, 1.0)
    assert (x, y, back) == (1050, 1900, False) and r.shape == (20, 30, 4)
    assert abs(r[0, 0, 2] - 200 * 128 / 255) < 1   # premultiplied


def test_long_videos_get_a_lower_rate_so_the_file_stays_sendable(tmp_path):
    p = _prebuilt(tmp_path)
    assert suretli._rate(p) == 14000
    p.update(ozul_kadr=2700, sira=None, son=90.0)
    r = suretli._rate(p)
    assert r < 14000 and (r + 260) * 1000 / 8 * 90 < 100e6


def test_end_card_background_continues_from_the_last_frame_without_a_jump():
    r = [suretli.tail(i, 100) for i in range(90, 300)]
    assert r[9:12] == [99, 99, 98] and all(abs(a - b) <= 1 for a, b in zip(r, r[1:])) and max(r) == 99
