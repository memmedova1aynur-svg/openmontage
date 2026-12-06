"""Management → müştəri sessiyası yönləndirməsi (SİMULYASİYA: sintetik hesabat mətni; heç nə göndərilmir)."""

import datetime as dt
import json

from montaj.agency import readiness, routing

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


def test_unverified_or_ambiguous_clients_are_blocked_not_misrouted(monkeypatch):
    real = readiness._ws
    pending = {"Nilufər Mehdiyeva", "Rəşad Rəşidov"}                                   # vəziyyətdən asılı olmayaraq: əl sıxması gözləyənlər
    monkeypatch.setattr(readiness, "_ws", lambda c: {**real(c), "link_status": "UNVERIFIED — TƏSDİQ GÖZLƏNİLİR"} if c in pending else real(c))
    rs = routing.route_assignments(report([item("Nilufər Mehdiyeva", tid="M2"), item("Rəşad Rəşidov", tid="M4"), item("Kənan Zərbiyev", tid="M3")]), "2026-12-05 — Management", NOW)
    assert [r["action"] for r in rs] == ["BLOCKED"] * 3
    assert all(any("link_status" in b for b in rs[i]["blockers"]) and not any("identifikasiyası" in b for b in rs[i]["blockers"]) for i in (0, 1))      # kimlik təsdiqlənib; texniki blok yalnız link
    assert not any("link_status" in b for b in rs[2]["blockers"]) and "Brand DNA" in rs[2]["blockers"][0]                                             # Kənan: link VERIFIED, lakin DNA yoxdur → istehsalat bloklanıb


def test_murad_and_ulker_route_to_own_session_after_handshake_and_name_map_has_no_duplicates():
    rs = routing.route_assignments(report([item("Murad Elxan", tid="M5"), item("Ülkər Rəşid", tid="M6")]), "2026-12-05 — Management", NOW)
    assert rs[0]["action"] == "WAKE_ONE_SHOT" and rs[0]["session_id"].endswith("4wLqFFeWtofXEiF72")
    assert rs[1]["client"] == "Ülkər Rəşidova" and rs[1]["session_id"].endswith("5XpkLFSE9SzFp4J9z")          # alias «Ülkər Rəşid» → eyni client_id
    assert rs[1]["action"] == "BLOCKED" and "Brand DNA" in rs[1]["blockers"][0] and rs[1]["technical_link"] == "VERIFIED"   # DNA yoxdur: texniki link hazırdır, istehsalat bloklanıb
    from montaj.agency import dna
    names = dna.known_names()
    assert len(names) == len(set(names)) and {"Kənan Zərbiyev", "Rəşad Rəşidov", "Ülkər Rəşidova"} <= set(names)
    assert dna.profile_stem("Kənan Zərbiyev") == "kenan-zarbiyev" and dna.profile_stem("Ülkər Rəşidova") == "ulker-rashidova"


def test_unapproved_assignments_and_unknown_clients_are_skipped():
    rs = routing.route_assignments(report([item("Xalidə Baycan", status="BLOCKED"), item("Heç Kim", tid="M9")]), "2026-12-05 — Management", NOW)
    assert all(r["action"] == "SKIPPED" for r in rs)


def test_each_registry_session_is_unique_and_internal_archived_blocked():
    ids = [r["session_id"] for r in routing.session_map() if r["session_id"]]
    assert len(ids) == len(set(ids))
    pb = next(r for r in routing.session_map() if "Personal Brand" in r["client"])
    assert pb["action"] == "BLOCKED" and any("ARXİV" in b for b in pb["blockers"])
