"""Phase 6: Management ↔ müştəri növbəsi, feedback kateqoriyaları, müştərilərin qarışmaması (sintetik; şəbəkəsiz)."""

import pytest

from montaj.agency import automation, feedback, taskmodel, workspace
from montaj.errors import UserError

F1 = "1" * 33
F2 = "2" * 33
F3 = "3" * 33


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path / "d"))
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp_path / "w"))
    monkeypatch.setenv("MONTAJ_ERRORLIB_DIR", str(tmp_path / "e"))


def rows(client, ids, archive=0):
    return [{"client": client, "executable_ids": ids, "authority": {i: "management" for i in ids}, "counts": {"ARCHIVE_UNVERIFIED": archive}, "folder": "x"}]


def test_ingest_routes_to_client_queue_and_dedupes():
    r = automation.ingest(rows("Səidə Əliyeva", [F1]), "2026-12-02")
    assert len(r["created"]) == 1 and not r["automation_execution_enabled"]
    again = automation.ingest(rows("Səidə Əliyeva", [F1]), "2026-12-02")
    assert again["created"] == [] and again["duplicates_skipped"] == [F1]
    t = workspace.load("Səidə Əliyeva", "queue.json", [])[0]
    for k in taskmodel.FIELDS:
        assert k in t
    assert t["client_id"] == "CL-seide-eliyeva" and t["session_id"].startswith("session_") and t["status"] == "PENDING"
    assert workspace.load("Nərgiz Məmmədova", "queue.json", []) == []   # müştərilər qarışmır


def test_archive_never_enqueued_and_unknown_profile_blocked():
    r = automation.ingest(rows("Səidə Əliyeva", [], archive=298), "2026-12-02")
    assert r["created"] == [] and r["archive_untouched"] == 298
    b = automation.ingest(rows("Ülkər Rəşidova", [F2]), "2026-12-02")
    assert len(b["blocked"]) == 1


def test_completed_needs_link_and_clean_qc_then_revision_history():
    automation.ingest(rows("Aytən Cəlilova", [F3]), "2026-12-02")
    tid = workspace.load("Aytən Cəlilova", "queue.json", [])[0]["task_id"]
    with pytest.raises(UserError):
        automation.complete("Aytən Cəlilova", tid, "COMPLETED", link="", qc={"passed": True, "unverified": []})
    with pytest.raises(UserError):
        automation.complete("Aytən Cəlilova", tid, "COMPLETED", link="https://drive.google.com/x", qc={"passed": True, "unverified": ["üz"]})
    ok = automation.complete("Aytən Cəlilova", tid, "COMPLETED", link="https://drive.google.com/x", qc={"passed": True, "unverified": []}, duration_s=240, date="2026-12-02")
    assert ok["report_row"]["status"] == "COMPLETED"
    automation.revision("Aytən Cəlilova", tid, "son söz kəsilib")
    t = workspace.load("Aytən Cəlilova", "queue.json", [])[0]
    assert t["status"] == "REVISION" and len(t["history"]) >= 3


def test_route_message_flags_peer_message_not_user_instruction():
    automation.ingest(rows("Nilufər Mehdiyeva", [F1]), "2026-12-02")
    m = automation.route(automation.next_tasks("Nilufər Mehdiyeva")[0])
    assert m["via"] == "claude_session" and "istifadəçi göstərişi deyil" in m["message"] and F1 in m["message"]


def test_feedback_three_categories():
    v = feedback.record(category=None, client="Sura Malik", type="cut", cause="c", fix="f", rule="r", source_file_id=F1)
    assert v["category"] == "VIDEO RULE"                       # defolt: birdəfəlik, daimi deyil
    c = feedback.record(category="CLIENT RULE", client="Sura Malik", type="color", cause="c", fix="f", rule="client-r")
    g = feedback.record(category="GLOBAL RULE", client="Sura Malik", type="sync", cause="c", fix="f", rule="global-r")
    assert g["status"] == "pending" and c["status"] == "approved"
    cats = [r["category"] for r in feedback.rules_for("Sura Malik", F1)]
    assert cats == ["VIDEO RULE", "CLIENT RULE"]                # global təsdiqsiz tətbiq olunmur
    assert [r["category"] for r in feedback.rules_for("Sura Malik", F2)] == ["CLIENT RULE"]   # başqa videoya sızmır
    assert feedback.rules_for("Nərgiz Məmmədova", F1) == []                                   # başqa müştəriyə sızmır
    with pytest.raises(UserError):
        feedback.record(category="VIDEO RULE", client="Sura Malik", type="cut", cause="c", fix="f", rule="r")


def test_every_dna_client_has_workspace():
    from montaj.agency import dna

    reg = workspace.registry()
    assert set(dna.PROFILE_OF) <= set(reg)
    assert len({v["client_id"] for v in reg.values()}) == len(reg)


def _doc(items_json, date="2026-12-02", extra="", enabled="true"):
    return ("2026-12-02 — Management\n\nASSIGNMENTS\\_JSON\n\n"
            '{"schema\\_version":"1.0","date":"' + date + '","execution\\_enabled":' + enabled + ',"assignments":' + items_json + "}"
            "\n\nEND\\_ASSIGNMENTS\\_JSON\n" + extra)


def test_real_management_report_v1_empty_queue_is_zero_tasks():
    from pathlib import Path

    from montaj.agency import mgmt

    txt = (Path(__file__).parent / "fixtures" / "management_doc_real_v1.md").read_text(encoding="utf-8")
    rep = mgmt.parse_report(txt, "2026-12-02 — Management")
    assert rep["format"] == "json" and rep["items"] == [] and rep["errors"] == [] and rep["meta"]["execution_enabled"] is False
    assert mgmt.assignments(txt, "2026-12-02 — Management") == [] == mgmt.parse_assignments(txt, "2026-12-02 — Management")
    assert mgmt.assignments(txt, "2026-12-02 — Strategy") == []     # yalnız Management başlığı


def test_json_assignments_authorization_rules():
    import json

    from montaj.agency import mgmt

    ok = {"task_id": "CP-1", "client_id": "CL-x", "client_name": "Xəyyam Həsənov", "source_file_ids": [F1], "upload_verified": True,
          "prior_edit_checked": True, "authorization": "APPROVED", "priority": "P1", "editing_instructions": "sürətli", "status": "PENDING", "output_url": ""}
    bad_up = {**ok, "task_id": "CP-2", "upload_verified": False}
    bad_auth = {**ok, "task_id": "CP-3", "authorization": "PENDING"}
    folder = {**ok, "task_id": "CP-4", "source_file_ids": ["short"]}
    alias = {**ok, "task_id": "CP-5", "client_name": "Xəyyam Həsənov".replace("Həsənov", "Həsənov"), "status": "WAITING APPROVAL"}
    res = mgmt.assignments(_doc(json.dumps([ok, bad_up, bad_auth, folder, alias]).replace("[", "\\[").replace("]", "\\]")), "2026-12-02 — Management")
    flags = {r["task_id"]: r["approved"] for r in res}
    assert flags == {"CP-1": True, "CP-2": False, "CP-3": False, "CP-4": False, "CP-5": False}
    assert res[0]["priority"] == "P1" and res[0]["client"] == "Xəyyam Həsənov"
    # səhv tarix / schema → heç nə icazəli deyil
    assert mgmt.assignments(_doc(json.dumps([ok]), date="2026-11-01"), "2026-12-02 — Management") == []
    assert mgmt.assignments(_doc("[]").replace('"1.0"', '"9"'), "2026-12-02 — Management") == []


def test_legacy_table_format_still_works():
    from montaj.agency import mgmt

    tbl = "| Müştəri | Tapşırıq ID | Mənbə fayl ID | Status |\n|--|--|--|--|\n| Səidə Əliyeva | CP-9 | " + F1 + " | PENDING |\n"
    r = mgmt.assignments(tbl, "2026-12-02 — Management")
    assert r and not r[0]["approved"] and "execution_enabled" in r[0]["why_not"]          # bayraq yoxdur → icazə yoxdur (2026-12-03 qaydası)
    r = mgmt.assignments(tbl + "\nexecution_enabled: true\n", "2026-12-02 — Management")
    assert r and r[0]["approved"] and r[0]["ids"] == [F1]


def test_session_registry_marks_only_tested_link_verified():
    rd = {r["client"]: r for r in workspace.readiness()}
    assert rd["Xəyyam Həsənov"]["link_status"] == "VERIFIED"
    assert sorted(c for c, r in rd.items() if r["link_status"] == "VERIFIED") == ["Aygün Süleymanova", "Aynur Həkimova", "Aytən Cəlilova", "DataClone", "Günel Dəmirova", "Kənan Zərbiyev", "Lamiyə İsmayılova", "Murad Elxan", "Nərgiz Məmmədova", "Rəhimə Niyazlı", "Sura Malik", "Səidə Əliyeva", "Xalidə Baycan", "Xəyyam Həsənov", "Ülkər Rəşidova"]   # yalnız əl sıxma/ikitərəfli sınaq keçənlər
    assert rd["Nilufər Mehdiyeva"]["mode"] == "default" and rd["Nilufər Mehdiyeva"]["link_status"].startswith("UNVERIFIED")
    assert rd["Company Brand"]["session_id"] is None and "UNVERIFIED" in rd["Company Brand"]["link_status"]


def test_route_flags_unverified_link():
    automation.ingest(rows("Nilufər Mehdiyeva", [F1]), "2026-12-02")
    m = automation.route(automation.next_tasks("Nilufər Mehdiyeva")[0])
    assert m["needs_user_approval"] is True and m["link_status"].startswith("UNVERIFIED")


def test_unconfirmed_service_and_scope_block_routing():
    r = automation.ingest(rows("Ülkər Rəşidova", [F1]), "2026-12-02")
    assert len(r["blocked"]) == 1
    t = workspace.load("Ülkər Rəşidova", "queue.json", [])[0]
    assert "təsdiqlənməyib" in t["blocked_reason"]
    ok = taskmodel.make(task_id="CP-x", client="Nilufər Mehdiyeva", source_file_id=F2, task_type="MONTAJ")
    assert ok["status"] == "PENDING"
    caption = taskmodel.make(task_id="CP-y", client="Nilufər Mehdiyeva", source_file_id=F2, task_type="CAPTION")
    assert caption["status"] == "BLOCKED" and "çəkiliş/montaj" in caption["blocked_reason"]
    assert taskmodel.make(task_id="CP-z", client="Səidə Əliyeva", source_file_id=F2)["status"] == "PENDING"   # reyestrdə olmaq icazə deyil, amma xidmət təsdiqlidir


def test_instagram_registry_comparison():
    c = workspace.compare()
    assert set(c["unconfirmed_service"]) == {"Ülkər Rəşid", "Rəşad Rəşidov", "Kənan Zərbiyev", "Psixosən", "Sevinc Məhsimova"}
    assert "Company Brand" in c["workspace_not_in_instagram"]
    assert len(workspace.instagram()["profiles"]) == 21


def test_report_rows_one_per_task_and_delivery_plan(monkeypatch):
    from montaj.agency import gdrive_auth, reports

    for k in ("GDRIVE_CLIENT_ID", "GDRIVE_CLIENT_SECRET", "GDRIVE_REFRESH_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    automation.ingest(rows("Aytən Cəlilova", [F3]), "2026-12-02")
    automation.ingest(rows("Aytən Cəlilova", [F3]), "2026-12-02")      # dublikat
    r = automation.report_rows(__import__("time").strftime("%Y-%m-%d"))
    assert len(r) == 1 and r[0]["status"] == "PENDING" and reports.validate(r) == []
    big = automation.delivery_plan(44_633_670)
    assert big["method"] == "connector_parts" and big["single_file_link"] is False and big["parts"] == 9
    assert automation.delivery_plan(3_000_000)["method"] == "connector_single"
    monkeypatch.setattr(gdrive_auth.TokenManager, "configured", lambda self: True)
    assert automation.delivery_plan(44_633_670)["method"] == "drive_api_resumable"


def test_execution_enabled_flag_enforced_false_missing_invalid():
    """İstifadəçi qaydası (2026-12-03): bayraq false / yoxdur / etibarsız olduqda heç bir tapşırıq icazəli sayılmır; yalnız açıq JSON true."""
    import json

    from montaj.agency import mgmt

    ok = {"task_id": "CP-1", "client_id": "CL-x", "client_name": "Xəyyam Həsənov", "source_file_ids": [F1], "upload_verified": True,
          "prior_edit_checked": True, "authorization": "APPROVED", "priority": "P1", "editing_instructions": "x", "status": "PENDING", "output_url": ""}
    items = json.dumps([ok]).replace("[", "\\[").replace("]", "\\]")
    title = "2026-12-02 — Management"
    assert mgmt.assignments(_doc(items), title)[0]["approved"] is True
    for bad in ("false", '"true"', "1", "null", '"yes"'):                       # false və etibarsız tiplər (sətir/ədəd/null)
        r = mgmt.assignments(_doc(items, enabled=bad), title)
        assert r and r[0]["approved"] is False and "execution_enabled" in r[0]["why_not"], bad
    missing = _doc(items).replace('"execution\\_enabled":true,', "")           # bayraq tamamilə yoxdur
    r = mgmt.assignments(missing, title)
    assert r and r[0]["approved"] is False
    # bayraq bağlı hesabatla scan/queue heç nə icra olunacaq kimi qaytarmır
    from montaj.agency import queue, tasks

    files = [{"id": F1, "parentId": "P", "createdTime": "2026-12-01T18:42:35Z", "modifiedTime": "2026-12-01T18:42:35Z", "fileSize": "44633670", "mimeType": "video/mp4"}]
    folders = {"P": {"title": "Xəyyam 26.11.26", "parent": None}}
    closed = tasks.scan(files, folders, list(tasks.dna.PROFILE_OF), None, mgmt.assignments(_doc(items, enabled="false"), title))
    assert queue.plan(closed)["tasks"] == []
