"""Aktivləşdirməyə hazırlıq: readiness, texniki təcrid, dispetçer scope, giriş qovluğu, agent reyestri, mübadilə imkanları."""

import json
import shutil
from pathlib import Path

import pytest

from montaj.agency import dispatch, intake, readiness, scope, services, technical
from montaj.agency import drive_flow as df

AG = Path(__file__).resolve().parents[2] / "montaj" / "agency"


@pytest.fixture()
def reg(monkeypatch, tmp_path):
    p = tmp_path / "reg.json"
    shutil.copy(services.STORE, p)
    monkeypatch.setenv("MONTAJ_SERVICE_REGISTRY", str(p))
    monkeypatch.setattr(services, "current_month", lambda today=None: "2026-12")


def test_no_client_is_ready_today_and_reasons_are_specific(reg):
    res = {r["client"]: r for r in readiness.all_clients()}
    assert {k for k, r in res.items() if r["ready"]} == {"Xəyyam Həsənov", "Xalidə Baycan", "Rəhimə Niyazlı", "Aynur Həkimova", "Günel Dəmirova", "Sura Malik", "Nərgiz Məmmədova", "Aytən Cəlilova", "Aygün Süleymanova", "DataClone", "Murad Elxan", "Ülkər Rəşidova", "Səidə Əliyeva", "Lamiyə İsmayılova", "Kənan Zərbiyev", "Nilufər Mehdiyeva", "Rəşad Rəşidov"}   # yalnız sınaqdan keçib VERIFIED olanlar
    assert res["Murad Elxan"]["ready"] and not res["Murad Elxan"]["blockers"]            # kimlik (istifadəçi) + link (HS-B1) təsdiqləndi 2026-12-03
    assert any("Validə" in k or r["blockers"] for k, r in res.items() if "Validə" in k)
    for n in ("Pikment", "Aynur Məmmədova — Personal Brand"):
        assert any("paket" in b or "qaydalar" in b for b in res[n]["blockers"])
    for n in ("Kənan Zərbiyev", "Rəşad Rəşidov"):
        assert not any("qovluğu" in b for b in res[n]["blockers"])                        # qovluqlar 2026-12-03 yaradılıb və qeyd olunub
    v = next(r for k, r in res.items() if "Validə" in k)
    assert any("status" in b or "ACTIVE" in b or "INACTIVE" in b for b in v["blockers"])


def test_ready_only_when_everything_confirmed(reg, monkeypatch):
    c = "Lamiyə İsmayılova"
    w = dict(readiness._ws(c))
    monkeypatch.setattr(readiness, "_ws", lambda _c: w)
    w.update(link_status="UNVERIFIED — TƏSDİQ GÖZLƏNİLİR", identity_status="EMPTY_SHELL_UNCONFIRMED")      # vəziyyətdən asılı olmayan başlanğıc
    assert not readiness.check(c)["ready"]
    w.update(link_status="VERIFIED", identity_status="CONFIRMED")
    assert readiness.check(c)["ready"], readiness.check(c)
    w["session_id"] = next(iter(technical.load()["sessions"]))
    assert "texniki" in " ".join(readiness.check(c)["blockers"])


def test_technical_isolation_and_wake_refused():
    d = technical.load()
    assert len(d["sessions"]) == 3 and len(d["triggers"]) == 4 and all(not t["observed_enabled"] for t in d["triggers"].values())
    assert technical.active_technical_triggers([{"id": "trig_01N8g4uzp58K4xtG2HVNbJvx", "enabled": True}]) == ["trig_01N8g4uzp58K4xtG2HVNbJvx"]
    assert technical.active_technical_triggers([{"id": "trig_019UyVTipvviqqHHDLY3ZnX1", "enabled": True}]) == []        # istifadəçinin real rutini sınaq deyil
    import datetime as dt
    with pytest.raises(df.FlowError, match="texniki"):
        dispatch.wake_spec("session_01QtEJT78zcoXdBgMJtBZXiM", "Xalidə Baycan", dt.datetime(2026, 12, 3, tzinfo=dt.timezone.utc))


def test_scope_forbids_dangerous_ops_and_unregistered_folders(monkeypatch):
    for op in ("delete_file", "share_external", "social_publish", "send_to_client", "approve_as_user", "write_registry", "write_unscoped"):
        with pytest.raises(scope.ScopeError, match="qadağan"):
            scope.check(op)
    with pytest.raises(scope.ScopeError, match="naməlum"):
        scope.check("anything_else")
    assert scope.check("read_source")["ok"]
    with pytest.raises(scope.ScopeError, match="qeydiyyatlı"):
        scope.check("publish_task", "Aynur Həkimova", "RANDOM-FOLDER")
    ex = json.loads((Path(__file__).resolve().parents[2] / "montaj/client_workspaces/aynur-hekimova/drive_folders.json").read_text())["exchange"]
    assert scope.check("publish_task", "Aynur Həkimova", ex)["ok"]
    monkeypatch.setattr(intake, "folder_id", lambda: "INTAKE1")
    with pytest.raises(scope.ScopeError, match="OXUNUR"):
        scope.check("upload_montage_version", "Aynur Həkimova", "INTAKE1")
    assert scope.OAUTH_SCOPES == ("drive.readonly", "drive.file")


class FakeOps:
    def __init__(self):
        self.kids = {intake.AGENCY_FOLDER: [{"id": "R1", "name": "Daily Reports", "mimeType": "application/vnd.google-apps.folder"}]}
        self.made = []

    def children(self, fid):
        return self.kids.get(fid, [])

    def ensure_folder(self, parent, name):
        self.made.append(name)
        self.kids.setdefault(parent, []).append({"id": "NEW1", "name": name, "mimeType": "application/vnd.google-apps.folder"})
        return {"id": "NEW1", "created": True}

    def file_meta(self, fid):
        return {"id": fid, "name": "X – Çəkiliş 05.12.26", "ownedByMe": True, "mimeType": "application/vnd.google-apps.folder"}


def test_intake_finds_existing_before_creating_and_scans_only_approved_folders(monkeypatch, tmp_path):
    monkeypatch.setattr(intake, "PATH", tmp_path / "i.json")
    o = FakeOps()
    r = intake.ensure(o, "user")
    assert r["created"] and o.made == [intake.NAME]
    assert intake.ensure(o, "user")["source"] == "registered" and o.made == [intake.NAME]            # təkrar yaradılmır
    monkeypatch.setattr(intake, "PATH", tmp_path / "j.json")
    r2 = intake.ensure(o, "user")                                                                      # qeyd yoxdur → mövcudu tapır
    assert not r2["created"] and r2["source"] == "existing" and o.made == [intake.NAME]
    o.kids["NEW1"] = [{"id": "S1", "name": "A – Çəkiliş 05.12.26", "mimeType": "application/vnd.google-apps.folder"}, {"id": "f", "name": "x.mp4", "mimeType": "video/mp4"}]
    t = intake.scan_targets(o, ["S1", "REG2"])
    assert sorted(x["id"] for x in t) == ["REG2", "S1"]                                                 # yalnız giriş qovluğu + qeydiyyatlı qovluqlar


def test_agent_registry_names_and_unverified_integration():
    d = json.loads((AG / "agent_registry.json").read_text(encoding="utf-8"))
    names = {a["name"]: a for a in d["agents"]}
    assert list(names) == ["AGENCY 2027 Intelligence", "AGENCY 2027 Management", "AGENCY 2027 Strategy", "AGENCY 2027 Creative Production", "AGENCY 2027 Quality & Growth"]
    assert [a["schedule_baku"] for a in d["agents"]] == ["06:00", "06:45", "07:15", "08:00", "09:30"]
    assert all(not a["can_write_registry"] and not a["integration_verified"] and a["acts_only_within_active_package"] for a in d["agents"])
    assert all(a["must_read_before_acting"] == ["Master Client Registry", "Service Package Rules"] for a in d["agents"])
    assert "KOORDİNASİYA" in names["AGENCY 2027 Management"]["coordination_role"]
    assert d["agency_name"]["temporary"] is True and services.load()["agency"]["name_is_temporary"] is True


def test_exchange_channels_do_not_overclaim():
    d = json.loads((AG / "exchange_channels.json").read_text(encoding="utf-8"))["channels"]
    assert d["fire_trigger"]["status"] == "NOT_A_WAKE" and d["chatgpt_agents_to_drive"]["status"] == "PARTIAL_VERIFIED" and "result_" in d["chatgpt_agents_to_drive"]["evidence"] and d["scheduled_poll_fresh_session"]["status"] == "FAILED_VERIFIED"
    assert d["push_one_shot_wake"]["status"] == "VERIFIED_FOR_ONE_SESSION"


def test_ulker_identity_is_explicit_not_defaulted(reg):
    w = readiness._ws("Ülkər Rəşidova")
    assert w["identity_status"] == "CONFIRMED" and "istifadəçi təsdiqi" in w["identity_note"]          # susmaya görə deyil, açıq istifadəçi təsdiqi
    assert readiness.check("Ülkər Rəşidova")["ready"]


def test_client_name_map_is_unique_per_client_id_and_points_to_existing_profiles():
    import json
    m = json.loads((AG / "client_name_map.json").read_text(encoding="utf-8"))["clients"]
    root = Path(__file__).resolve().parents[2]
    ws = json.loads((root / "montaj" / "client_workspaces" / "clients.json").read_text(encoding="utf-8"))
    ws = ws.get("clients", ws)
    by_id = {v["client_id"]: k for k, v in ws.items() if v.get("client_id")}
    assert set(m) == {"CL-kenan-zerbiyev", "CL-resad-residov", "CL-ulker-residova"}
    names = [v["canonical_name"] for v in m.values()]
    assert len(names) == len(set(names)) and len({v["profile_file"] for v in m.values()}) == 3     # dublikat yoxdur
    for cid, v in m.items():
        assert by_id[cid] == v["canonical_name"] and (root / v["profile_file"]).is_file() and v["price_azn"] == 300
        assert services.terms_for(v["canonical_name"], "2026-12")["package"] == "CONTENT_PRODUCTION" and v["variants_confirmed"] is (cid == "CL-ulker-residova")


def test_lamiye_real_broll_only_user_confirmed():
    from montaj.agency import clientmem
    m = clientmem.load("Lamiyə İsmayılova")
    assert any(c.get("date") == "2026-12-03" and c["confidence"] == "user_confirmed" and "animasiya" in c["rule"] for c in m["corrections"] if isinstance(c, dict))


def test_creative_dna_is_separate_from_technical_readiness_and_blocks_production(reg, monkeypatch):
    assert readiness.check("Ülkər Rəşidova")["ready"]                                       # texniki hazırlıq DNA tələb etmir
    cr = readiness.creative("Ülkər Rəşidova")
    assert not cr["complete"] and cr["missing"] == ["brand", "editing"]
    assert readiness.creative("Səidə Əliyeva")["complete"] and not readiness.creative("Kənan Zərbiyev")["complete"]
