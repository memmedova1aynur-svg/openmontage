"""Hissəli render: tam renderlə eyni görüntü, düzəlişdə yalnız dəyişən hissə; reseptlər kitabının uyğunluğu."""

import copy
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest

from montaj import incremental, playbook
from montaj import render as R
from montaj.media import probe

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def media_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("inc")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=360x640:r=30:d=20", "-f", "lavfi", "-i", "sine=f=300:d=20",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(d / "s.mp4")], check=True)
    return d


def project(d):
    m = {"id": "S", "name": "s", "file": "s.mp4", **probe(d / "s.mp4")}
    clips = []
    for i, (a, b) in enumerate([(0.5, 6.0), (7.0, 13.0), (14.0, 19.0)]):
        clips += [{"id": f"v{i}", "track": "v1", "media": "S", "srcIn": a, "srcOut": b, "order": i, "adjust": {"contrast": 1.05}},
                  {"id": f"a{i}", "track": "a1", "media": "S", "srcIn": a, "srcOut": b, "linkedTo": f"v{i}", "volume": 1}]
    clips += [{"id": f"t{i}", "track": "t1", "media": None, "srcIn": 0, "srcOut": 2.5, "start": i * 3.0 + 0.2, "text": f"Söz {i}"} for i in range(5)]
    return {"id": "p", "title": "p", "width": 360, "height": 640, "fps": 30, "media": [m], "clips": clips, "endFade": {"dur": 0.4},
            "dissolve": {"auto": "all", "dur": 0.3}, "tracks": [{"id": "v1", "kind": "video"}, {"id": "a1", "kind": "speech"}, {"id": "t1", "kind": "text"}]}


def gray(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(np.float32)


def test_same_picture_as_full_render_and_only_changed_part_rebuilt(media_dir, tmp_path, monkeypatch):
    p = project(media_dir)
    monkeypatch.setenv("MONTAJ_INCREMENTAL", "0")
    full = gray(R.render(p, media_dir, tmp_path / "full.mp4"))
    first = incremental.render(p, media_dir, tmp_path / "inc.mp4")
    inc = gray(tmp_path / "inc.mp4")
    assert first["chunks"] >= 3 and first["chunks_new"] == first["chunks"]
    assert len(full) == len(inc)
    assert np.abs(full - inc).mean(axis=(1, 2)).max() < 2.5, "hər kadr tam renderlə eyni olmalıdır"
    pts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time", "-of", "csv=p=0",
                          str(tmp_path / "inc.mp4")], capture_output=True, text=True, check=True).stdout.replace(",", "").split()
    assert np.allclose(np.diff(sorted(map(float, pts))), 1 / 30, atol=0.002), "hissə birləşməsində kadr boşluğu olmamalıdır"
    a, v = (float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", s, "-show_entries", "stream=duration", "-of", "csv=p=0",
                                  str(tmp_path / "inc.mp4")], capture_output=True, text=True).stdout.strip(", \n")) for s in ("a", "v"))
    assert abs(a - v) < 0.06

    again = incremental.render(p, media_dir, tmp_path / "again.mp4")
    assert (again["clips_new"], again["chunks_new"], again["audio_new"]) == (0, 0, False)

    word = copy.deepcopy(p)
    next(c for c in word["clips"] if c["id"] == "t2")["text"] = "Düzəldi"
    st = incremental.render(word, media_dir, tmp_path / "word.mp4")
    assert st["clips_new"] == 0 and not st["audio_new"] and 1 <= st["chunks_new"] < st["chunks"]
    diff = np.abs(gray(tmp_path / "word.mp4") - inc).mean(axis=(1, 2))
    assert diff[200:250].max() > 0.3 and diff[:100].max() == 0, "yalnız həmin hissə dəyişir"

    vol = copy.deepcopy(p)
    next(c for c in vol["clips"] if c["id"] == "a1")["volume"] = 0.5
    st = incremental.render(vol, media_dir, tmp_path / "vol.mp4")
    assert st["chunks_new"] == 0 and st["audio_new"], "səs dəyişəndə görüntü kodlanmır"

    (media_dir / "s.mp4").touch()
    assert incremental.render(p, media_dir, tmp_path / "t.mp4")["clips_new"] == 3, "mənbə dəyişəndə köhnə keş işlənmir"


def test_boundaries_avoid_dissolve_overlay_and_glass(media_dir):
    p = project(media_dir)
    p["clips"].append({"id": "g", "track": "t1", "media": None, "type": "gbanner", "srcIn": 0, "srcOut": 4, "start": 3.5, "text": "x"})
    plan = R.render_plan(p)
    dis = R.dissolve_plan(p, plan["video"], R.media_map(p), 30)
    assert dis
    for f in incremental.boundaries(plan, dis, 0.4)[1:]:
        assert not 3.5 < f / 30 < 7.5
        pos = 0
        for i, v in enumerate(plan["video"]):
            pos += v["frames"]
            assert abs(f - pos) >= dis.get(i, 0)


def test_every_project_field_used_by_render_is_known_to_chunks():
    src = (ROOT / "montaj" / "render.py").read_text(encoding="utf-8")
    body = src[src.index("def _audio_filters("):src.index("def conversions(")]
    used = set(re.findall(r'project(?:\.get\(|\[)"(\w+)"', body))
    known = set(incremental.CHUNK_KEYS + incremental.BAKED_KEYS + incremental.AUDIO_KEYS)
    assert used <= known, f"yeni sahə incremental.py-da nəzərə alınmayıb: {used - known}"


def test_failure_falls_back_to_full_render(media_dir, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MONTAJ_INCREMENTAL", "1")
    monkeypatch.setattr(incremental, "render", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("sınaq")))
    out = R.render(project(media_dir), media_dir, tmp_path / "o.mp4")
    assert out.is_file() and "tam render" in capsys.readouterr().out


def test_playbook_matches_engine():
    assert playbook.validate() == []
    assert all(playbook.describe(k) for k in playbook.recipes())


def test_playbook_never_suggests_without_material():
    for k, r in playbook.suggest("satış", ["danışıq"]):
        assert set(r["needs"]) <= {"danışıq"}, k
    pack = playbook.starter("güvən", ["danışıq", "rəy", "b-roll"])
    assert len(pack) == 5 and len({r["group"] for _, r in pack}) == 4


def test_playbook_plan_has_no_invented_text():
    q = playbook.plan("D3", 40)
    assert q["graphics"] == [] and q["_beats"][-1]["end"] == 40


def test_color_after_downscale_looks_the_same(tmp_path):
    src = tmp_path / "big.mkv"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1440x2560:r=30:d=0.1", "-frames:v", "1",
                    "-pix_fmt", "yuv420p", "-c:v", "ffv1", str(src)], check=True)
    adj = {"contrast": 1.05, "depth": 0.4, "highlights": 1.0, "vibrance": 0.1, "temperature": 6200}
    clip = {"id": "v", "srcIn": 0, "srcOut": 1, "adjust": adj}
    new = R.video_chain(clip, {"width": 1440, "height": 2560}, 720, 1280, "30", False, 1)
    fit, col = "scale=720:1280:force_original_aspect_ratio=decrease:flags=lanczos", ",".join(R.color_filters(adj))
    assert f"{fit},{col}" in new, "böyük mənbədə rəng kiçildilmədən sonra gəlir"
    assert f"{col},{fit}" in R.video_chain(clip, {"width": 720, "height": 1280}, 720, 1280, "30", False, 1)
    noisy = {**clip, "adjust": {**adj, "denoise": 0.5}}
    assert R.video_chain(noisy, {"width": 1440, "height": 2560}, 720, 1280, "30", False, 1).index("hqdn3d") < \
        R.video_chain(noisy, {"width": 1440, "height": 2560}, 720, 1280, "30", False, 1).index(fit), "təmizləmə mənbə ölçüsündə qalır"

    def frame(chain):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", chain, "-frames:v", "1", "-f", "rawvideo", "-"],
                             capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.uint8)[:720 * 1280].astype(np.float32)

    d = frame(new) - frame(new.replace(f"{fit},{col}", f"{col},{fit}"))
    assert abs(d.mean()) < 0.5 and d.std() < 3
