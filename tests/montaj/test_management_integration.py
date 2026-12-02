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
    automation.ingest(rows("Nərgiz Məmmədova", [F1]), "2026-12-02")
    m = automation.route(automation.next_tasks("Nərgiz Məmmədova")[0])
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
