"""Management → müştəri sessiyası yönləndirməsi (SİMULYASİYA: sintetik hesabat mətni; heç nə göndərilmir)."""

import datetime as dt
import json

from montaj.agency import routing

NOW = dt.datetime(2026, 12, 5, 6, 0, tzinfo=dt.timezone.utc)
FID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"


def report(assignments):
    body = json.dumps({"schema_version": "1.0", "date": "2026-12-05", "execution_enabled": True, "assignments": assignments})
    return f"2026-12-05 — Management\nASSIGNMENTS_JSON\n{body}\nEND_ASSIGNMENTS_JSON\n"


def item(client, status="PENDING", tid="MGT-1205-01"):
    return {"task_id": tid, "client_id": "x", "client_name": client, "source_file_ids": [FID], "upload_verified": True, "prior_edit_checked": True,
            "authorization": "APPROVED", "priority": "P2", "editing_instructions": "-", "status": status, "output_url": ""}


def test_verified_client_routes_to_its_own_session_only():
    r = routing.route_assignments(report([item("Xalidə Baycan")]), "2026-12-05 — Management", NOW)[0]
    assert r["action"] == "WAKE_ONE_SHOT" and r["session_id"] == "session_01QtEJT4g5KAwvW1fg6B5zpG" and r["session_url"].endswith(r["session_id"])
    assert r["wake"]["tool"] == "create_trigger" and r["wake"]["create_new_session_on_fire"] is False and r["wake"]["persistent_session_id"] == r["session_id"]
    assert "fire_trigger" in r["wake"]["never_use"]


def test_unverified_or_ambiguous_clients_are_blocked_not_misrouted():
    rs = routing.route_assignments(report([item("Lamiyə İsmayılova"), item("Murad Elxan", tid="M2"), item("Kənan Zərbiyev", tid="M3")]), "2026-12-05 — Management", NOW)
    assert [r["action"] for r in rs] == ["BLOCKED", "BLOCKED", "SKIPPED"]
    assert not any("identifikasiyası" in b for b in rs[1]["blockers"]) and any("VERIFIED" in b or "link" in b.lower() for b in rs[1]["blockers"])      # Murad təsdiqləndi; link hələ yox
    assert rs[2]["why"] == "müştəri tanınmadı"                                           # Kənan Management/DNA adlar siyahısında yoxdur — səhv yönləndirilmir, atlanır


def test_unapproved_assignments_and_unknown_clients_are_skipped():
    rs = routing.route_assignments(report([item("Xalidə Baycan", status="BLOCKED"), item("Heç Kim", tid="M9")]), "2026-12-05 — Management", NOW)
    assert all(r["action"] == "SKIPPED" for r in rs)


def test_each_registry_session_is_unique_and_internal_archived_blocked():
    ids = [r["session_id"] for r in routing.session_map() if r["session_id"]]
    assert len(ids) == len(set(ids))
    pb = next(r for r in routing.session_map() if "Personal Brand" in r["client"])
    assert pb["action"] == "BLOCKED" and any("ARXİV" in b for b in pb["blockers"])
