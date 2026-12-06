"""Final Build: studio paketi — sintetik material ilə tam istehsalat testi (real müştəri/registry/Drive toxunulmur)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from montaj.studio import (
    bts,
    dept,
    design,
    feed,
    mentor,
    pending,
    pipeline,
    profile,
    scoring,
)

CLIENT = "Sınaq Müştəri"
FOLDER = "Sınaq Müştəri — Çəkiliş 05.12.26"
WORDS = [{"w": w, "s": round(0.4 + i * 0.42, 2), "e": round(0.4 + i * 0.42 + 0.35, 2), "p": 0.95} for i, w in enumerate(
    ["Salam", "dostlar", "bu", "gün", "sizə", "vacib", "bir", "məsləhət", "verəcəyəm", "əlaqə", "üçün", "yazın"])]


def ff(*a: str) -> None:
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *a], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_PROFILES_DIR", str(tmp_path / "profiles"))
    src = tmp_path / "src"
    src.mkdir()
    main = src / "main.mp4"          # 12 s: ton (danışıq əvəzi) + 2 s sükut + ton; video test naxışı
    ff("-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=12", "-f", "lavfi", "-i", "sine=f=300:duration=4",
       "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2", "-f", "lavfi", "-i", "sine=f=400:duration=6",
       "-filter_complex", "[1:a][2:a][3:a]concat=n=3:v=0:a=1[a]", "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(main))
    profile.set_section(CLIENT, "brand", {"summary": "sınaq"}, by="sistem", source="test", status="DERIVED")
    profile.set_section(CLIENT, "editing", {"summary": "sınaq"}, by="sistem", source="test", status="DERIVED")
    return {"root": tmp_path / "out", "src": src, "main": main, "tmp": tmp_path}


def job(env, **kw):
    opts = {"hook_text": "Vacib məsləhət", "cover_title": "Vacib məsləhət: ə ğ ı ö ü ş ç", "purpose": "məlumatlandırma", "package_ok": True, "cta": "Yazın: əlaqə üçün",
            **kw.pop("options", {})}
    return pipeline.Job(root=env["root"], folder_name=kw.pop("folder", FOLDER), files=kw.pop("files", [env["main"]]), mode="synthetic", names=[CLIENT],
                        transcriber=lambda p: [dict(w) for w in WORDS], options=opts, **kw)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def test_full_pipeline_and_originals_untouched(env):
    before = sha(env["main"])
    j = job(env)
    st = j.run()
    assert st["status"] == "DONE", st.get("error")
    assert sha(env["main"]) == before
    p = pipeline.probe(Path(st["export"]["path"]))
    assert (p["width"], p["height"], p["vcodec"]) == (1080, 1920, "h264") and p["acodec"] == "aac"
    assert st["clean"]["removed_s"] > 0.25           # sükut kəsildi (söz-qoruyucu kəsim: sərhədlər qorunur)
    assert st["subtitles"]["subtitles_ok"] and st["cover"]["ok"] and st["cover"]["glyphs_ok"]
    assert st["qc"]["score"]["decision"] == scoring.AWAITING   # insan baxışı olmadan yekun qərar yoxdur
    lufs, _ = __import__("montaj.final_qa", fromlist=["x"]).loudness(Path(st["export"]["path"]))
    assert lufs is not None and abs(lufs + 14) <= 1.5
    man = json.loads(Path(st["archive"]["manifest"]).read_text(encoding="utf-8"))
    assert man["originals_unchanged"] and man["uploaded_to_drive"] is False and man["published"] is False and man["synthetic"]
    assert Path(st["archive"]["archive_dir"]).is_relative_to(env["root"] / profile.slug(CLIENT))


def test_duplicate_prevention(env):
    assert job(env).run()["status"] == "DONE"
    assert job(env).run()["status"] in ("DUPLICATE_BLOCKED", "ALREADY_DONE")
    assert job(env).resume()["status"] == "ALREADY_DONE"


def test_failure_recovery_resumes_without_redoing(env):
    pipeline.FAULT.update(stage="cut", times=1)
    j = job(env)
    st = j.run()
    assert st["status"] == "FAILED_RECOVERABLE" and "cut" in st["error"]
    assert st["stages"]["transcribe"] == "DONE"
    done_before = dict(st["stages"])
    st2 = job(env).resume()
    pipeline.FAULT.clear()
    assert st2["status"] == "DONE"
    assert all(v == "DONE" for v in st2["stages"].values()) and done_before["classify"] == "DONE"


def test_wrong_client_blocked(env):
    st = job(env, declared_client_id="CL-baska-musteri").run()
    assert st["status"] == "BLOCKED" and st["block"] == "YANLIŞ_MÜŞTƏRİ"
    assert not (env["root"] / profile.slug(CLIENT)).exists()      # heç nə yazılmayıb


def test_unknown_client_and_bad_folder(env):
    assert job(env, folder="Naməlum — Çəkiliş 05.12.26").run()["block"] == "MÜŞTƏRİ_TANINMADI"
    with pytest.raises(pipeline.PipelineError):
        job(env, folder="səhv qovluq adı").st_identify()


def test_archive_material_blocked_unless_direct(env):
    st = job(env, folder="Sınaq Müştəri — Çəkiliş 20.11.26").run()
    assert st["block"] == "ARXİV_MATERİAL"
    assert job(env, folder="Sınaq Müştəri — Çəkiliş 20.11.26", direct_authorized=True).run()["status"] == "DONE"


def test_real_mode_blocks_dna_missing_and_gate_closed(env, monkeypatch):
    # Kənan: yaradıcı DNA çatışır (real müştəri, yalnız oxuma); icra qapısı bağlıdır → render yoxdur
    j = pipeline.Job(root=env["root"], folder_name="Kənan Zərbiyev — Çəkiliş 05.12.26", files=[env["main"]], mode="real")
    st = j.run()
    assert st["status"] == "BLOCKED" and st["block"] in ("HAZIRLIQ_BLOKU", "DRY_RUN_AVTOMATİKA_BAĞLI")
    assert not (env["root"] / "kenan-zerbiyev").exists()
    from montaj.agency import queue
    assert queue.can_enable() is False


def test_real_mode_gate_closed_even_if_ready(env, monkeypatch):
    monkeypatch.setattr(pipeline, "_resolve_real", lambda n: {"client": CLIENT, "client_id": "CL-x", "technical_ready": True, "blockers": []})
    j = pipeline.Job(root=env["root"], folder_name=FOLDER, files=[env["main"]], mode="real")
    st = j.run()
    assert st["block"] == "DRY_RUN_AVTOMATİKA_BAĞLI"
    assert not any(env["root"].rglob("final.mp4"))


def test_design_outputs_real_files_and_az_glyphs(env):
    out = env["tmp"] / "design"
    cs = design.render_carousel(CLIENT, [{"title": "Əhmədov: çətin ğ ı ö ü ş", "body": "İşlər yaxşıdır"}, {"title": "Növbəti addım", "body": "Əlaqə"}], out)
    po = design.render_poster(CLIENT, "Böyük tədbir", "Şənbə günü saat 15:00", out)
    hc = design.render_highlight_cover(CLIENT, "Ə", out)
    cv = design.render_reels_cover(CLIENT, "Çətin ğ ı", out)
    for m in (*cs, po, hc, cv):
        v = design.verify(m)
        assert v["ok"], v
        assert Image.open(m["path"]).size == tuple(m["size"])
        assert m["provisional"] is True                       # təsdiqli vizual DNA yoxdur → provisional
    with pytest.raises(design.DesignError):
        design.render_poster(CLIENT, "日本語", "x", out)        # çatışan glif = xəta, sessiz əvəz yoxdur


def test_feed_previews_and_concept_marking(env):
    out = env["tmp"] / "feed"
    real = []
    for i, c in enumerate([(200, 180, 160), (190, 175, 150), (205, 185, 165), (195, 170, 155)]):
        p = out / f"r{i}.png"
        out.mkdir(exist_ok=True)
        Image.new("RGB", (1080, 1350), c).save(p)
        real.append(feed.tile(p, f"r{i}"))
    tiles = real + [feed.tile(None, f"fikir {i}") for i in range(11)]
    res = feed.render_all(tiles, out)
    assert set(res) == {"3x3", "3x4", "3x6"}
    for r in res.values():
        assert Path(r["path"]).is_file() and r["status"] in ("QARIŞIQ", "KONSEPT")
        assert r["path"].endswith("_KONSEPT.png")
    assert res["3x6"]["size"][0] == 3 * 360 + 4 * 6
    assert res["3x3"]["compatibility"]["fit_with_existing"] is None   # mövcud paylaşım yoxdur → qiymətləndirilmir
    ex = [feed.tile(real[0]["path"], "m")]
    assert feed.compatibility(real, ex)["fit_with_existing"] is not None


def test_scoring_blockers_and_bands():
    s = scoring.score({"client_check": {"match": False, "declared": "a", "detected": "b"}})
    assert s["decision"] == scoring.BLOCKED
    s = scoring.score({"client_check": {"match": True}, "facts": {"fact_errors": ["x"]}})
    assert s["decision"] == scoring.BLOCKED
    s = scoring.score({"client_check": {"match": True}, "privacy": {"violations": ["y"]}})
    assert s["decision"] == scoring.BLOCKED
    assert scoring.band(90) == scoring.PRESENT and scoring.band(89.9) == scoring.REVISE and scoring.band(79.9) == scoring.REDO
    assert sum(scoring.MAX.values()) == 100


def test_scoring_with_full_human_review_is_flagged_simulated():
    ctx = {"client_check": {"match": True}, "gate": {"missing": []}, "tokens": {"provisional": False}, "confirmed_rules": [], "hook_text": "h",
           "video": {"probe": {"width": 1080, "height": 1920, "vcodec": "h264", "acodec": "aac", "duration": 20}, "lufs": -14.2, "true_peak": -2, "black": [], "frozen": [],
                     "long_pauses": 0, "avg_shot_s": 3, "subtitles_ok": True, "first_caption_start": 0.5, "applied_rules": []},
           "cover": {"ok": True, "problems": [], "contrast": 7, "glyphs_ok": True}, "caption": "x" * 80, "feed": {"fit_with_existing": 80, "internal_harmony": 80},
           "purpose": {"declared": "x", "cta_in_caption": True, "package_ok": True}, "human_is_simulated": True,
           "human": {k: True for k in ("tone_matches_brand", "no_rejected_patterns", "hook_clarity", "cover_matches_brand", "caption_tone", "matches_task_brief")}}
    s = scoring.score(ctx)
    assert s["total"] == 100 and s["decision"] == scoring.PRESENT and s["simulated_review"] is True


def test_bts_raw_only_and_no_publish(env):
    c = bts.candidates(env["main"], [{"w": "haha", "s": 3.0, "e": 3.4, "p": 1}])
    assert c and all(x["consent"] == "UNVERIFIED" and x["publishable"] is False for x in c)
    raw = bts.export_raw(env["main"], c[0], env["tmp"] / "bts")
    assert Path(raw["path"]).is_file() and raw["raw"] and not raw["music"] and not raw["subtitles"]
    assert bts.can_publish(c[0])[0] is False
    assert bts.creative_treatment(c[0], permission=True)["allowed"] is False
    granted = {**c[0], "consent": "GRANTED"}
    assert bts.creative_treatment(granted, permission=False)["allowed"] is False
    assert bts.creative_treatment(granted, permission=True)["allowed"] is True
    assert bts.creative_treatment({**granted, "category": "private_unclear"}, permission=True)["allowed"] is False


def test_dept_exchange_format_and_idempotency(tmp_path):
    ob = tmp_path / "ob"
    ps = dept.chain("T-1", "CL-x", "Management", ob, result={"ok": True})
    assert len(ps) == 4 and all(not r["_valid"] is False for r in dept.read_all(ob))
    again = dept.chain("T-1", "CL-x", "Management", ob, result={"ok": True})  # eyni qeyd təkrar yazılmır, xəta yoxdur
    assert [p.name for p in again] == [p.name for p in ps] and len(list(ob.glob("*.json"))) == 4
    with pytest.raises(FileExistsError):
        dept.write_outbox(dept.make("TASK", "T-1", "CL-x", "Management", "Management", "Creative Production", status="ASSIGNED", priority="HIGH", seq=1), ob)
    with pytest.raises(ValueError):
        dept.make("TASK", "T-2", "CL-x", "s", "Management", "Naməlum", status="NEW")
    with pytest.raises(ValueError):
        dept.make("TASK", "T-3", None, "Management", "Management", "Strategy")
    with pytest.raises(ValueError):
        dept.make("RESULT", "T-4", "CL-x", "s", "Management", "Strategy", result="Bearer abcdefghijklmnopqrstuvwxyz0123")
    assert dept.STATE["chatgpt_side_verified"] is False


def test_mentor_report_whitelist_and_redaction(tmp_path):
    jobs = [{"client": "A", "qc": {"decision": "AWAITING_HUMAN_REVIEW"}}, {"client": "A", "qc": {"decision": "PRESENT_FOR_APPROVAL"}}]
    recs = dept.read_all(tmp_path)
    ps = dept.chain("T-9", "CL-a", "Management", tmp_path)
    recs = dept.read_all(tmp_path)
    rep = mentor.build("weekly", jobs, recs, pending=[{"id": "P1"}])
    assert rep["per_client_results"]["A"] == {"completed": 1, "awaiting_review": 1, "blocked": 0, "last_decision": "PRESENT_FOR_APPROVAL"}
    assert not mentor.leaks(rep) and "Həftəlik" not in mentor.to_text(rep) and ps
    assert mentor.access()["grants"] == [] and mentor.access()["auto_email"] is False
    with pytest.raises(ValueError):
        mentor.build("weekly", [{"client": "A /home/user/x.mp4", "qc": {}}], recs)
    with pytest.raises(ValueError):
        mentor.build("weekly", [{"client": "bts raw footage", "qc": {}}], recs)


def test_pending_does_not_block_and_profile_no_invention(env):
    p = pending.all_pending([CLIENT, "Boş Müştəri"])
    assert {x["id"] for x in p} >= {"P1", "P2", "P3", "P4", "P5", "P6"} and all(x["blocks_project"] is False for x in p)
    assert any(x["client"] == "Boş Müştəri" and x["auto"] for x in p)
    g = profile.production_gate("Boş Müştəri")
    assert g["ok"] is False and profile.production_gate(CLIENT)["ok"] is True      # natamam profil yalnız öz müştərisini bloklayır
    with pytest.raises(PermissionError):
        profile.set_section(CLIENT, "visual", {"palette": {"bg": "#fff"}}, by="sistem", source="x", status="APPROVED")
    profile.set_section(CLIENT, "visual", {"palette": {"bg": "#101010", "fg": "#F0F0F0", "accent": "#C0A060"}}, by="istifadəçi", source="təsdiq", status="APPROVED")
    profile.set_section(CLIENT, "visual", {"palette": {"bg": "#FFFFFF"}}, by="sistem", source="x", status="DERIVED")      # APPROVED əzilmir
    t = profile.visual_tokens(CLIENT)
    assert t["palette"]["bg"] == "#101010" and t["provisional"] is False
    assert any(h["kind"] == "SKIPPED_DERIVED_OVER_APPROVED" for h in profile.load(CLIENT)["history"])


def test_studio_never_mutates_registries():
    import re
    src = "".join(p.read_text(encoding="utf-8") for p in Path("montaj/studio").glob("*.py"))
    assert not re.search(r"services\.(set_|update_|change_|apply_|write)|registry_drive\.(push|write|update)|queue\.(enable|set_)|user_enabled_automation\s*=\s*True", src)
