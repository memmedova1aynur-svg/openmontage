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


AYNUR = "1S-CnA8fCuct8EeqAUK2wHFKgPBAOyos8"          # təsdiqli xəritədə (Aynur Həkimova)
FOLDERS = {"r": {"title": "Montaj ✅", "parent": None},
           "f1": {"title": "Seide 29.11.26", "parent": None}, "f2": {"title": "Sura ✅", "parent": "r"},
           AYNUR: {"title": "Aynur x 24.11.26", "parent": None}, "f1s": {"title": "alt qovluq", "parent": "f1"},
           "f4": {"title": "Ülkər", "parent": None}}
OLD = "2026-11-20T10:00:00Z"        # 01.12.2026-dan əvvəl
NEW = "2026-12-01T18:00:00Z"        # dövr başladıqdan sonra (yükləmə çoxdan bitib)


def F(i, p, created=OLD, mod=None, size="1000000"):
    return {"id": i * 28, "title": "x.mp4", "parentId": p, "createdTime": created, "modifiedTime": mod or created, "fileSize": size,
            "mimeType": "video/mp4"}


def _rep(st, fid):
    return f"| a | b | c |\n| Səidə Əliyeva | CP-1 | fayl {fid * 28} | nəticə | — | {st} | n |\n"


def _names():
    return list(dna.PROFILE_OF)


def test_existing_archive_is_never_queued_regardless_of_checkmark_or_client():
    """İstifadəçi qaydası: 298 köhnə video ARCHIVE — UNVERIFIED; ✅ olmaması 'montaj edilməyib' demək deyil; avtomatik növbə yoxdur."""
    files = [F(c, f) for c in "ABCDE" for f in ("f1", "f2", AYNUR, "f4", "r")]
    rows = tasks.scan(files, FOLDERS, _names())
    assert all(r["status"] == "ARCHIVE — UNVERIFIED" and not r["executable_ids"] for r in rows)
    assert sum(r["counts"]["ARCHIVE_UNVERIFIED"] for r in rows) == len(files)
    from montaj.agency import queue

    assert queue.plan(rows)["tasks"] == [] and queue.plan(rows)["archive_untouched"] == len(files)


def test_new_material_needs_three_checks_and_is_still_not_executable():
    import datetime as dt

    now = dt.datetime(2026, 12, 2, 12, 0, tzinfo=dt.timezone.utc)
    ok = tasks.scan([F("A", AYNUR, NEW)], FOLDERS, _names(), now=now)[0]                      # təsdiqli müştəri, yükləmə bitib
    assert ok["status"] == "NEW — VERIFIED (təyinat gözləyir)" and ok["executable_ids"] == []   # yoxlamalar keçdi, amma icazə yoxdur
    guess = tasks.scan([F("B", "f1", NEW)], FOLDERS, _names(), now=now)[0]                    # müştəri yalnız ad təxminidir
    assert guess["status"] == "NEW — UNVERIFIED" and guess["executable_ids"] == []
    fresh = tasks.scan([F("C", AYNUR, NEW, mod="2026-12-02T11:55:00Z")], FOLDERS, _names(), now=now)[0]   # 5 dəq əvvəl dəyişib → yükləmə davam edə bilər
    assert fresh["status"] == "NEW — UNVERIFIED"
    assert tasks.scan([F("D", AYNUR, NEW, size="0")], FOLDERS, _names(), now=now)[0]["status"] == "NEW — UNVERIFIED"


def test_only_explicit_file_ids_authorize_and_folder_or_client_does_not():
    files = [F("A", AYNUR), F("B", AYNUR)]
    asg = tasks.parse_assignments(f"| Aynur Həkimova | MG-7 | Creative Production montaj {'A' * 28} | PENDING | APPROVED |")
    assert asg[0]["approved"] and asg[0]["ids"] == ["A" * 28]
    r = tasks.scan(files, FOLDERS, _names(), None, asg)[0]
    assert r["status"] == "PENDING" and r["executable_ids"] == ["A" * 28] and r["authority"]["A" * 28] == "management"   # B toxunulmaz arxivdir
    unapproved = tasks.parse_assignments(f"| Aynur Həkimova | MG-7 | Creative Production montaj {'A' * 28} | PENDING |")
    assert not unapproved[0]["approved"]
    assert tasks.scan(files, FOLDERS, _names(), None, unapproved)[0]["executable_ids"] == []             # təsdiqsiz Management sətri icazə deyil
    folder_only = tasks.parse_assignments(f"| Aynur Həkimova | MG-8 | Creative Production montaj {AYNUR} | PENDING | APPROVED |")
    assert tasks.scan(files, FOLDERS, _names(), None, folder_only)[0]["executable_ids"] == []            # qovluq ID-si icazə deyil
    d = tasks.scan(files, FOLDERS, _names(), direct_ids=["B" * 28])[0]
    assert d["executable_ids"] == ["B" * 28] and d["authority"]["B" * 28] == "user"                      # birbaşa istifadəçi tapşırığı


def test_blocked_failed_not_processed_and_done_not_repeated():
    f = [F("A", AYNUR)]
    for st, ex in (("BLOCKED", 1), ("FAILED", 1), ("PENDING", 1), ("COMPLETED", 0), ("WAITING APPROVAL", 0), ("IN PROGRESS", 0)):
        r = tasks.scan(f, FOLDERS, _names(), [("2026-12-02", _rep(st, "A"))], direct_ids=["A" * 28])[0]
        assert len(r["executable_ids"]) == ex, st
    later_fail = [("2026-12-01", _rep("COMPLETED", "A")), ("2026-12-02", _rep("FAILED", "A"))]
    r = tasks.scan(f, FOLDERS, _names(), later_fail, direct_ids=["A" * 28])[0]
    assert r["executable_ids"] and r["retry"] == 1                                                   # son status FAILED → yenidən icra


def test_hold_blocks_auto_but_not_direct_user_instruction_and_client_must_be_known():
    asg = [{"client": "Ülkər Rəşidova", "ids": ["E" * 28], "status": "PENDING", "approved": True}]
    assert tasks.scan([F("E", "f4")], FOLDERS, _names(), None, asg)[0]["status"] == "HOLD"
    assert tasks.scan([F("E", "f4")], FOLDERS, _names(), direct_ids=["E" * 28])[0]["status"] == "PENDING"
    unk = {"x": {"title": "Naməlum qovluq", "parent": None}}
    assert tasks.scan([F("Z", "x")], unk, _names(), direct_ids=["Z" * 28])[0]["status"] == "BLOCKED"


def test_mass_montage_guard_and_execute_disabled():
    import pytest

    from montaj.agency import archive, queue

    files = [F(c, AYNUR) for c in "ABCDEFG"]
    rows = tasks.scan(files, FOLDERS, _names(), direct_ids=[c * 28 for c in "ABCDEFG"])
    p = queue.plan(rows)
    assert p["mode"] == "dry-run" and len(p["tasks"]) == archive.MAX_PER_RUN and p["mass_guard"] and p["deferred"] == 4
    with pytest.raises(PermissionError):
        queue.execute(p)


def test_montage_record_requires_ids_date_status_and_link(tmp_path, monkeypatch):
    import pytest

    from montaj.agency import records
    from montaj.errors import UserError

    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path))
    ok = {"source_file_id": "A" * 28, "client": "Səidə Əliyeva", "montage_date": "2026-12-03", "status": "WAITING APPROVAL", "output_link": "https://d/x"}
    r = records.record(**ok)
    assert records.load()[0]["source_file_id"] == "A" * 28 and r["status"] == "WAITING APPROVAL"
    for bad in ({"source_file_id": "kisa"}, {"montage_date": "03.12.2026"}, {"status": "DONE"}, {"status": "COMPLETED", "output_link": ""}):
        with pytest.raises(UserError):
            records.record(**{**ok, **bad})
    assert reports.validate([records.report_row(r)]) == []
    assert reports.validate([{**records.report_row(r), "source_file_id": ""}])


def test_memory_migration_keeps_entries_and_marks_unverified(tmp_path, monkeypatch):
    from montaj.agency import clientmem

    monkeypatch.setenv("MONTAJ_CLIENT_MEMORY_DIR", str(tmp_path))
    clientmem.merge("T", {"experience": {"videos_not_edited": ["x video montaj edilməyib", "istifadəçi göstərişi ilə dayandırıldı: heç nə etmə"]}})
    assert clientmem.migrate_not_edited_to_archive() == 1
    m = clientmem.load("T")
    assert len(m["experience"]["videos_not_edited"]) == 1 and "ARCHIVE — UNVERIFIED" in m["experience"]["archive_unverified"][0]
    assert "x video" in m["experience"]["archive_unverified"][0]                                      # silinmir, köçürülür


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
    assert set(s["standards"]) == {"registry_visual_identity", "video_montage_profile"} and s["decision"]["date"] == "2026-12-02"
    prof = dna.profile("Nərgiz Məmmədova")
    assert "krem və qırmızı" in prof["palette"]["family"] and "lacivərt" in str(prof["palette"]["legacy"])    # yeni kimlik + köhnə saxlanıb
    assert prof["theme_legacy"]["primary"] and prof["theme"]["primary"] != prof["theme_legacy"]["primary"]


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

    files = sorted(f for f in clientmem.ROOT.glob("*.json") if not f.name.startswith("_"))
    assert len(files) >= 20
    for f in files:
        m = json.loads(f.read_text(encoding="utf-8"))
        assert m["client"] and m["sources"], f.name                                      # mənbəsiz qeyd yoxdur
        assert all(c.get("confidence") in clientmem.CONF for c in m["corrections"] if isinstance(c, dict)), f.name
        assert not any("+994" in json.dumps(m, ensure_ascii=False) or "050 3" in json.dumps(m, ensure_ascii=False) for _ in [0]), f.name   # telefon nömrəsi yox


def test_client_names_are_standardized_with_historical_aliases():
    from montaj import session
    from montaj.agency import clientmem, names

    for old, good in (("Aygün İsmayılova", "Aygün Süleymanova"), ("aygun ismayilova", "Aygün Süleymanova"), ("Xəyyam Hüseynov", "Xəyyam Həsənov"),
                      ("Xeyyam Huseynov", "Xəyyam Həsənov"), ("xeyyam-huseynov", "Xəyyam Həsənov")):
        assert names.canonical(old) == good and names.is_alias(old)
    assert names.canonical("Lamiyə İsmayılova") == "Lamiyə İsmayılova" and not names.is_alias("Aygün Süleymanova")   # başqa müştəri qarışmır
    assert session.expert_profile("Xəyyam Hüseynov")["name"] == "Xəyyam Həsənov"                                   # alias ilə profil tapılır
    assert session.expert_profile("Aygün İsmayılova")["name"] == "Aygün Süleymanova"
    assert dna.brief("Aygün İsmayılova")["client"] == "Aygün Süleymanova"
    assert clientmem.path("Xəyyam Hüseynov") == clientmem.path("Xəyyam Həsənov")
    assert tasks.task_id("2026-12-02", "Xəyyam Hüseynov", ["a"]) == tasks.task_id("2026-12-02", "Xəyyam Həsənov", ["a"])
    assert (dna.EXPERTS / "xeyyam-hasanov.json").is_file() and not (dna.EXPERTS / "xeyyam-huseynov.json").exists()


def test_active_files_use_only_correct_names():
    """Aktiv fayllarda (alias cədvəli və aliases sahələri istisna) səhv yazılış yoxdur."""
    import json

    from montaj.agency import names

    bad = [a for a in json.loads(names._F.read_text(encoding="utf-8"))["canonical"]["Xəyyam Həsənov"] + ["Aygün İsmayılova"] if " " in a]
    hits = []
    for base in (dna.EXPERTS, tasks.HERE / "rules", tasks.HERE.parent / "client_memory"):
        for f in base.glob("*.json"):
            txt = f.read_text(encoding="utf-8")
            if any(b in txt for b in bad) and "aliases" not in txt and "tarixi" not in txt and "alias" not in txt:
                hits.append(f.name)
    assert hits == [], hits


def test_new_upload_with_prior_edit_evidence_is_not_verified():
    import datetime as dt

    from montaj.agency import archive

    now = dt.datetime(2026, 12, 2, 12, 0, tzinfo=dt.timezone.utc)
    uuid_name = "F4AAC616-424C-43FF-ABAD-45CE41EF5A2E.mp4"
    base = {"parentId": AYNUR, "createdTime": NEW, "modifiedTime": NEW, "fileSize": "44633670", "mimeType": "video/mp4", "title": uuid_name}
    clean = tasks.scan([{**base, "id": "A" * 28}], FOLDERS, _names(), now=now, evidence_texts={"x": "başqa mətn"})[0]
    assert clean["status"] == archive.NEW_VERIFIED
    traced = tasks.scan([{**base, "id": "A" * 28}], FOLDERS, _names(), now=now, evidence_texts={"client_memory/x.json": "F4AAC616 montaj edildi v3"})[0]
    assert traced["status"] == archive.NEW_UNVERIFIED and traced["executable_ids"] == []                     # əvvəl montaj izi → doğrulanmır
    twins = tasks.scan([{**base, "id": "A" * 28}, {**base, "id": "B" * 28, "createdTime": OLD, "modifiedTime": OLD}], FOLDERS, _names(), now=now, evidence_texts={})[0]
    assert twins["counts"].get("NEW_UNVERIFIED") == 1 and twins["counts"].get("ARCHIVE_UNVERIFIED") == 1       # eyni ad+ölçülü köhnə fayl var
    assert archive.stem(uuid_name) == "F4AAC616" and archive.stem("IMG_2665.mov") == "IMG_2665"


def test_cli_commands_still_wired(tmp_path, capsys):
    """Əvvəlki mərhələlərdə yazılmış CLI əmrləri itməyib (regressiya: `drive merge`, `memory`, `report title`)."""
    import json

    from montaj.agency.__main__ import main

    p1 = tmp_path / "p1.json"
    p1.write_text(json.dumps({"files": [{"id": "a"}, {"id": "b"}]}))
    out = tmp_path / "o.json"
    assert main(["drive", "merge", "--pages", str(p1), "--out", str(out)]) == 0                     # tək səhifə, token yoxdur → siyahı tamdır
    assert json.loads(out.read_text())["files"]
    assert main(["memory", "conflicts"]) == 0
    assert main(["report", "title", "--date", "2026-12-02", "--existing", "2026-12-02 — Creative Production"]) == 0
    assert "v2" in capsys.readouterr().out


def test_automation_gate_blocks_trigger_until_pilot_and_real_management_format():
    from montaj.agency import queue

    g = queue.gate()
    assert set(g) - {"scoped_production"} == {"real_pilot_performed", "real_pilot_waived_by_user", "management_format_verified_on_real_report", "user_enabled_automation"}
    assert g["real_pilot_waived_by_user"] and not g["real_pilot_performed"]                              # waiver ≠ pilot keçirilib
    assert not queue.can_enable() and queue.plan([])["automation_enabled"] is False                        # hələ aktiv deyil
    bp = (tasks.HERE / "pilots" / "TRIGGER_BLUEPRINT.md").read_text(encoding="utf-8")
    assert "AKTİVLƏŞDİRİLMƏYİB" in bp and "pilot" in bp.lower()
