"""AGENCY 2027 inteqrasiyası (sintetik; şəbəkəsiz)."""

import pytest

from montaj.agency import dna, reports, tasks

REG = """# AGENCY 2027 — Brand & Editing DNA Registry
## başlıq
# Nərgiz Məmmədova
Brand DNA — İngilis dili mentoru.
Editing DNA — Açıq krem və qırmızı, premium cover.
# Aygün Süleymanova
Brand DNA — Psixologiya tələbəsi.
Editing DNA — Səmimi refleksiya.
# Aynur Həkimova
Brand DNA — Bağça rəhbərliyi.
Editing DNA — Rəhbər portreti.
# Aynur Məmmədova — Personal Brand
Brand DNA — Brend menecer.
Editing DNA — BTS, gülməli kadrlar orijinal səslə.
"""


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path))


def test_parse_and_brief():
    reg = dna.parse_registry(REG)
    assert set(reg) == {"Nərgiz Məmmədova", "Aygün Süleymanova", "Aynur Həkimova", "Aynur Məmmədova — Personal Brand"}
    p = dna.registry_path()
    p.parent.mkdir(parents=True)
    p.write_text(REG, encoding="utf-8")
    b = dna.brief("Nərgiz Məmmədova")
    assert b["profile_file"] == "nargiz-mammadova" and b["conflicts"]          # registry rəngi ↔ təsdiqli profil
    ay = dna.brief("Aygün Süleymanova")
    assert ay["profile_status"] == "active" and ay["profile_palette"] is None   # real profil: palette.confirmed var, family yoxdur


def test_find_clients_ambiguous_and_diacritics():
    names = list(dna.PROFILE_OF)
    assert dna.find_clients("Seide 29.11.26", names) == ["Səidə Əliyeva"]
    assert dna.find_clients("Xalidə 26.11.26", names) == ["Xalidə Baycan"]
    assert len(dna.find_clients("Aynur x 24.11.26", names)) == 2              # Həkimova / Məmmədova — qeyri-müəyyən
    assert dna.find_clients("Ülkər", names) == []                             # registry-də yoxdur


FOLDERS = {"r": {"title": "Montaj ✅", "parent": None},
           "f1": {"title": "Seide 29.11.26", "parent": None}, "f2": {"title": "Sura ✅", "parent": "r"},
           "1S-CnA8fCuct8EeqAUK2wHFKgPBAOyos8": {"title": "Aynur x 24.11.26", "parent": None}, "f1s": {"title": "alt qovluq", "parent": "f1"},
           "f4": {"title": "Ülkər", "parent": None}}
F = lambda i, p, d="2026-12-01": {"id": i * 28, "title": "x.mp4", "parentId": p, "createdTime": d}
ROW = "| Səidə Əliyeva | CP-1 | Drive | nəticə | — | {st} | n |\n"


def _rep(st, fid):
    return "| a | b | c |\n" + ROW.format(st=st).replace("Drive", f"fayl {fid * 28}")


def test_scan_requires_authority_and_status_semantics():
    names = list(dna.PROFILE_OF)
    files = [F("A", "f1"), F("B", "f1"), F("C", "f2")]
    r = {c["folder"]: c for c in tasks.scan(files, FOLDERS, names)}
    assert r["Seide 29.11.26"]["status"] == "BLOCKED" and "təyinat" in r["Seide 29.11.26"]["reason"]   # səlahiyyət yoxdur
    assert r["Sura ✅"]["status"] == "MARKED_DONE"
    # BLOCKED/FAILED işlənmiş sayılmır → retry; COMPLETED isə dublikat
    blocked = [("2026-12-02", _rep("BLOCKED", "A")), ("2026-12-01", _rep("COMPLETED", "A"))]
    s = tasks.scan(files[:1], FOLDERS, names, blocked, direct=["Səidə Əliyeva"])[0]
    assert s["status"] == "PENDING" and s["retry"] == 1 and s["authority"] == "user"
    done = [("2026-12-02", _rep("COMPLETED", "A"))]
    assert tasks.scan(files[:1], FOLDERS, names, done, direct=["Səidə Əliyeva"])[0]["status"] == "DUPLICATE"
    failed_after_done = [("2026-12-01", _rep("COMPLETED", "A")), ("2026-12-02", _rep("FAILED", "A"))]
    assert tasks.scan(files[:1], FOLDERS, names, failed_after_done, direct=["Səidə Əliyeva"])[0]["retry"] == 1


def test_management_assignment_and_subfolder_and_confirmed_map():
    names = list(dna.PROFILE_OF)
    mgmt = "| Səidə Əliyeva | MG-7 | Creative Production — montaj | PENDING |\n| x | y | z |"
    asg = tasks.parse_assignments(mgmt)
    assert asg and asg[0]["client"] == "Səidə Əliyeva"
    r = tasks.scan([F("A", "f1s")], FOLDERS, names, None, asg)[0]                  # alt qovluq → üst qovluğun müştərisi
    assert r["client"] == "Səidə Əliyeva" and r["status"] == "PENDING" and r["authority"] == "management"
    a = tasks.scan([F("D", "1S-CnA8fCuct8EeqAUK2wHFKgPBAOyos8")], FOLDERS, names, None, None, ["Aynur Həkimova"])[0]
    assert a["client"] == "Aynur Həkimova" and a["how"] == "confirmed_map" and a["status"] == "PENDING"   # qeyri-müəyyənlik yoxdur


def test_hold_for_unconfirmed_clients_but_user_can_override():
    names = list(dna.PROFILE_OF)
    h = tasks.scan([F("E", "f4")], FOLDERS, names)[0]
    assert h["client"] == "Ülkər Rəşidova" and h["status"] == "HOLD"               # profil silinmir, amma avtomatik növbədə deyil
    u = tasks.scan([F("E", "f4")], FOLDERS, names, direct=["Ülkər Rəşidova"])[0]
    assert u["status"] == "PENDING" and u["authority"] == "user"                   # istifadəçinin birbaşa göstərişi keçir
    cs = tasks.client_status()
    assert sum(1 for v in cs.values() if not v["auto_queue"]) == 7                    # köhnə 5 + Personal Brand + Company Brand
    assert "Ülkər Rəşidova" in cs and "Company Brand" in cs


def test_profiles_preserved_and_new_profiles_load():
    from montaj import session

    for stem in ("kenan-zarbiyev", "psixosen", "rashad-rashidov", "sevinc-mahsimova", "ulker-rashidova"):
        assert (dna.EXPERTS / f"{stem}.json").is_file()                            # köhnə profillər silinməyib
    for n in ("Aygün Süleymanova", "Aynur Məmmədova", "Company Brand", "Aynur Həkimova"):
        assert session.expert_profile(n)
    assert session.expert_profile("Aynur Məmmədova")["name"] != session.expert_profile("Aynur Həkimova")["name"]
    assert session.expert_profile("Aygün Süleymanova")["palette"]["confirmed"]["cream"] == "#F3EBD8"   # real profil bərpa olundu
    assert session.expert_profile("Aynur Həkimova")["drive_folders"][0]["folder_id"].startswith("1S-CnA8")


def test_nargiz_standards_kept_separate():
    s = dna.standards("Nərgiz Məmmədova")
    assert set(s["standards"]) == {"registry_visual_identity", "video_montage_profile"} and s["active_standard"] is None
    prof = dna.profile("Nərgiz Məmmədova")
    assert "lacivərt" in str(prof["palette"]) or "lacivərt" in str(prof)             # mövcud profil dəyişməyib


def test_drive_pages_complete_flag(tmp_path):
    import json

    from montaj.agency import drive_pages

    def pg(n, ids, tok):
        p = tmp_path / n
        p.write_text(json.dumps({"files": [{"id": i} for i in ids], **({"nextPageToken": "t"} if tok else {})}))
        return p
    ok = drive_pages.merge_pages([pg("1", ["a", "b"], True), pg("2", ["b", "c"], False)])
    assert ok["complete"] and len(ok["files"]) == 3 and ok["duplicates"] == 1
    assert not drive_pages.merge_pages([pg("3", ["a"], True)])["complete"]            # yarımçıq siyahı tam sayılmır


def test_report_versioning_keeps_previous():
    base = "2026-12-02 — Creative Production"
    assert reports.next_version("2026-12-02", []) == 1 and reports.next_version("2026-12-02", [base]) == 2
    assert reports.next_version("2026-12-02", [base, base + " v2"]) == 3
    assert reports.title("2026-12-02", version=2) == base + " v2"
    assert "Əvvəlki versiya" in reports.build_html("2026-12-02", [], version=2, previous_link="https://x")
    assert "FAILED" in reports.STATUSES


def test_report_validate_and_readback():
    row = {"client": "X", "task_id": "CP-1", "source": "Drive", "result": "r", "file_link": "", "status": "COMPLETED", "next_step": "n"}
    assert any("link" in b for b in reports.validate([row]))                    # linksiz COMPLETED olmaz
    row["status"] = "PENDING"
    assert reports.validate([row]) == []
    assert "CP-1" in reports.build_html("2026-12-02", [row]) and reports.title("2026-12-02") == "2026-12-02 — Creative Production"
    assert reports.verify_readback([row], "CP-1 PENDING") == []
    assert reports.verify_readback([row], "boş")


def test_readback_unescapes_underscores():
    row = {"client": "X", "task_id": "CP-1", "source": "s", "result": "r", "file_link": "https://d/a_b_c", "status": "PENDING", "next_step": "n"}
    assert reports.verify_readback([row], "CP-1 PENDING https://d/a\\_b\\_c") == []


def test_client_memory_is_additive_and_flags_bad_confidence(tmp_path, monkeypatch):
    import pytest

    from montaj.agency import clientmem

    monkeypatch.setenv("MONTAJ_CLIENT_MEMORY_DIR", str(tmp_path))
    clientmem.merge("Test Müştəri", {"sources": [{"type": "session", "ref": "s1"}], "approved_style": {"music": ["Mixkit"]},
                                      "corrections": [{"quote": "q", "confidence": "user_confirmed"}],
                                      "experience": {"videos_edited": ["v1"]}})
    m = clientmem.merge("Test Müştəri", {"approved_style": {"music": ["Mixkit", "CC0"]}, "experience": {"videos_edited": ["v1", "v2"]},
                                         "conflicts": [{"topic": "güzgü", "status": "open"}]})
    assert m["approved_style"]["music"] == ["Mixkit", "CC0"] and m["experience"]["videos_edited"] == ["v1", "v2"]   # silinmir, dublikat yoxdur
    assert clientmem.summary("Test Müştəri")["open_conflicts"] == 1 and clientmem.open_conflicts()[0]["client"] == "Test Müştəri"
    with pytest.raises(ValueError):
        clientmem.merge("Test Müştəri", {"approved_style": {"naməlum": ["x"]}})
    with pytest.raises(ValueError):
        clientmem.merge("Test Müştəri", {"corrections": [{"quote": "x", "confidence": "bəlkə"}]})


def test_brief_surfaces_confirmed_rules_and_conflicts(tmp_path, monkeypatch):
    from montaj.agency import clientmem

    monkeypatch.setenv("MONTAJ_CLIENT_MEMORY_DIR", str(tmp_path))
    clientmem.merge("Sura Malik", {"corrections": [{"quote": "q", "rule": "R1", "confidence": "user_confirmed"},
                                                  {"quote": "q2", "rule": "R2", "confidence": "reported"}],
                                   "conflicts": [{"topic": "T", "status": "open", "note": "N"}]})
    b = dna.brief("Sura Malik")["client_memory"]
    assert b["confirmed_rules"] == ["R1"] and b["open_conflicts_list"][0]["topic"] == "T"


def test_shipped_client_memory_is_consistent():
    import json

    from montaj.agency import clientmem

    files = sorted(clientmem.ROOT.glob("*.json"))
    assert len(files) >= 20
    for f in files:
        m = json.loads(f.read_text(encoding="utf-8"))
        assert m["client"] and m["sources"], f.name                                      # mənbəsiz qeyd yoxdur
        assert all(c.get("confidence") in clientmem.CONF for c in m["corrections"] if isinstance(c, dict)), f.name
        assert not any("+994" in json.dumps(m, ensure_ascii=False) or "050 3" in json.dumps(m, ensure_ascii=False) for _ in [0]), f.name   # telefon nömrəsi yox
