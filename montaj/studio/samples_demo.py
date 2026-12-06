"""Sintetik nümunə istehsalat (sınaq müştərisi «Sınaq Müştəri»; real müştəri/registry/Drive istifadə olunmur). `python -m montaj.studio.samples_demo <çıxış_qovluğu>`"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from montaj.studio import bts, design, feed, mentor, pipeline, profile
from montaj.studio import dept as dp

C = "Sınaq Müştəri"
W = [{"w": w, "s": round(0.4 + i * 0.42, 2), "e": round(0.4 + i * 0.42 + 0.35, 2), "p": 0.95} for i, w in enumerate(["Salam", "dostlar", "bu", "gün", "sizə", "vacib", "bir", "məsləhət", "verəcəyəm", "əlaqə", "üçün", "yazın"])]


def main(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    import os
    tmp = Path(tempfile.mkdtemp())
    os.environ["MONTAJ_PROFILES_DIR"] = str(tmp / "profiles")
    src = tmp / "src"
    src.mkdir()
    m = src / "main.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=12", "-f", "lavfi", "-i", "sine=f=300:duration=4", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2",
                    "-f", "lavfi", "-i", "sine=f=400:duration=6", "-filter_complex", "[1:a][2:a][3:a]concat=n=3:v=0:a=1[a]", "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(m)], check=True)
    profile.set_section(C, "brand", {"summary": "sınaq"}, by="sistem", source="sintetik", status="DERIVED")
    profile.set_section(C, "editing", {"summary": "sınaq"}, by="sistem", source="sintetik", status="DERIVED")
    j = pipeline.Job(root=out / "jobs", folder_name="Sınaq Müştəri — Çəkiliş 05.12.26", files=[m], mode="synthetic", names=[C], transcriber=lambda p: [dict(w) for w in W],
                     options={"hook_text": "Vacib məsləhət", "cover_title": "Vacib məsləhət", "purpose": "məlumatlandırma", "package_ok": True, "cta": "Yazın: əlaqə üçün"})
    st = j.run()
    d = out / "design"
    cs = design.render_carousel(C, [{"title": "Ə, ğ, ı, ö, ü, ş, ç düzgün çıxır", "body": "Azərbaycan hərfləri yoxlanıldı"}, {"title": "Növbəti addım", "body": "Əlaqə üçün yazın"}], d)
    po = design.render_poster(C, "Böyük tədbir", "Şənbə günü saat 15:00", d)
    hc = design.render_highlight_cover(C, "Ə", d)
    cv = design.render_reels_cover(C, "Vacib məsləhət", d)
    ver = [design.verify(x)["ok"] for x in (*cs, po, hc, cv)]
    fd = out / "feed"
    fd.mkdir(exist_ok=True)
    tiles = []
    for i, p in enumerate([cs[0]["path"], cs[1]["path"], po["path"], cv["path"]]):
        tiles.append(feed.tile(p, f"real{i}"))
    tiles += [feed.tile(None, f"fikir {i}") for i in range(11)]
    fr = feed.render_all(tiles, fd)
    cands = bts.candidates(m, [{"w": "haha", "s": 3.0, "e": 3.4, "p": 1}])
    raw = bts.export_raw(m, cands[0], out / "bts")
    ob = out / "dept_exchange"
    dp.chain("T-DEMO-1", "CL-sinaq", "sintetik", ob, result={"final": "jobs/…/final.mp4"})
    rep = mentor.build("weekly", [{"client": C, "qc": st["qc"]["score"]}], dp.read_all(ob), pending=[{"id": "P1"}])
    (out / "mentor_report.txt").write_text(mentor.to_text(rep), encoding="utf-8")
    Image.open(cv["path"]).resize((270, 480)).save(out / "cover_preview.png")
    summary = {"job_status": st["status"], "total_seconds": st.get("total_seconds"), "timing": st["timing"], "qc": {k: st["qc"]["score"][k] for k in ("decision", "auto_total_pct", "needs_human")},
               "design_verified": ver, "feed": {k: v["status"] for k, v in fr.items()}, "bts_raw": raw["path"].split("/")[-1], "mentor_leaks": mentor.leaks(rep)}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1] if len(sys.argv) > 1 else "montaj/studio/samples")), ensure_ascii=False, indent=1))
