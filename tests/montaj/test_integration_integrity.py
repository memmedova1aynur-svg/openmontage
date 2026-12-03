"""Integration branch bütövlüyü: 9 branch + 13 stil skill-i uyğunluğu; təsdiqlənmiş müştəri qaydaları itməyib; provisional parametrlər işarələnib."""

import json
import subprocess
from pathlib import Path

import pytest

from montaj.agency import dna

ROOT = Path(__file__).resolve().parents[2]
BRANCHES = ["aynur-hakimova-video-sr276l", "sura-malik-video-editing-2nixiy", "rehime-niyazli-video-xdv9i9", "nice-heisenberg-agm5wc",
            "xeyyam-hasanov-video-wcis97", "ayguen-profile-video-edit-0sksqo", "peaceful-darwin-wqgrwb", "affectionate-goldberg-pueov4", "loving-ptolemy-am088o"]
SKILLS = ["cinematic-editorial", "cobalt-mentor", "colorblock-office", "kids-quiz-comedy", "kindergarten-simple", "mint-trainer", "navy-teacher-editorial",
          "olive-calm-explainer", "own-brand-studio", "purple-brand-placeholder", "rose-editorial", "turquoise-expert", "warm-light-greeting"]


def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


@pytest.mark.parametrize("b", BRANCHES)
def test_all_nine_branches_are_ancestors_of_integration(b):
    if _git("rev-parse", "--verify", f"origin/claude/{b}").returncode:
        pytest.skip("branch refi yoxdur (qismən klon)")
    assert _git("merge-base", "--is-ancestor", f"origin/claude/{b}", "HEAD").returncode == 0, f"{b} integration-a daxil deyil"


def test_thirteen_style_skills_are_valid_and_colorblock_is_flagged():
    assert len(SKILLS) == 13
    for s in SKILLS:
        txt = (ROOT / ".claude" / "skills" / s / "SKILL.md").read_text(encoding="utf-8")
        assert txt.startswith("---") and f"name: {s}" in txt.split("---")[1], s
    assert "RƏDD EDİLİB" in (ROOT / ".claude" / "skills" / "colorblock-office" / "SKILL.md").read_text(encoding="utf-8")
    assert "colorblock" in json.loads((ROOT / "montaj" / "kit_decisions.json").read_text(encoding="utf-8"))["rejected"]


def test_no_existing_profile_was_lost_and_approved_decisions_survive():
    if _git("rev-parse", "--verify", "origin/main").returncode:
        pytest.skip("origin/main yoxdur")
    main_files = {Path(x).name for x in _git("ls-tree", "--name-only", "origin/main", "templates/expert-reels/experts/").stdout.split()}
    now = {p.name for p in dna.EXPERTS.glob("*.json")}
    renamed = {"xeyyam-huseynov.json": "xeyyam-hasanov.json"}
    for f in main_files:
        assert f in now or renamed.get(f) in now, f"profil itib: {f}"
    ay = json.loads((dna.EXPERTS / "aytan-calilova.json").read_text(encoding="utf-8"))
    assert any(r["kit"] == "glasscaps" for r in ay["rejected"]) and any(a["kit"] == "classic" for a in ay["approved"])   # Aytən: glasscaps rədd, classic təsdiq
    rh = json.loads((dna.EXPERTS / "rahime-niyazli.json").read_text(encoding="utf-8"))
    assert len(rh["glossary"]["terms"]) >= 30 and rh["glossary"]["fixes"]                                              # Rəhimə lüğəti
    assert (ROOT / "montaj" / "XEYYAM_YADDAS.md").is_file() and (ROOT / "montaj" / "recipes" / "xeyyam_pipeline").is_dir()
    ag = json.loads((dna.EXPERTS / "aygun-suleymanova.json").read_text(encoding="utf-8"))
    assert ag["palette"]["confirmed"]["cream"] == "#F3EBD8" and ag["palette"]["confirmed"]["olive"] == "#4A5A33"        # krem + zeytun qorunub
    from montaj.master import errorlib

    assert {"g001", "g002", "g003"} <= {e["id"] for e in errorlib.active_rules()}


def test_user_confirmed_client_rules_never_decrease():
    from montaj.agency import clientmem

    snap = json.loads((clientmem.ROOT / "_integrity_snapshot.json").read_text(encoding="utf-8"))["clients"]
    for client, s in snap.items():
        m = clientmem.load(client)
        confirmed = sum(1 for c in m["corrections"] if isinstance(c, dict) and c.get("confidence") == "user_confirmed")
        assert confirmed >= s["user_confirmed"] and len(m["corrections"]) >= s["corrections"], client
        assert len(m["experience"]["videos_edited"]) >= s["edited"], client


def test_agent_chosen_parameters_are_marked_provisional():
    ng = json.loads((dna.EXPERTS / "nargiz-mammadova.json").read_text(encoding="utf-8"))
    assert ng["theme_provisional"]["status"] == "approved" and ng["theme_legacy"]                                       # pv01 təsdiqləndi (2026-12-03); köhnə theme itmir
    b = dna.brief("Nərgiz Məmmədova")
    assert any(p["id"] == "pv01" and p["status"] == "approved" for p in b["provisional"])
    prov = {p["id"]: p for p in dna.provisional()}
    assert {i for i, p in prov.items() if p["status"] == "provisional"} == {"pv03", "pv04", "pv06"}                       # qalanlar hələ provisional
    assert all(p["needs"] for p in prov.values()) and all(prov[i].get("decided_by") == "user" for i in ("pv01", "pv02", "pv05"))
    assert len(prov) == 6                                                                                               # heç bir qeyd silinməyib


def test_safety_floor_outranks_every_rule_level():
    from montaj.agency import precedence

    assert {"delete_original", "public_share", "skip_qc", "auto_execute"} <= set(precedence.SAFETY_FLOOR)
    for client in ("Nərgiz Məmmədova", "Səidə Əliyeva"):
        assert not any(c["topic"] in precedence.SAFETY_FLOOR for c in precedence.candidates(client))
        assert not any(t in precedence.SAFETY_FLOOR for t in precedence.effective(client))
