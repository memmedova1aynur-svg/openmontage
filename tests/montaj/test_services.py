"""services: AGENCY 2027 paketlər, qiymət, dinamik idarəetmə, tarixçə (keçmiş aylar dəyişmir), öhdəliklər, əlavə xidmət icazəsi, Drive dərci, agent reyestri."""

import json
import shutil

import pytest

from montaj.agency import registry_drive as R
from montaj.agency import services as S
from montaj.agency import workspace

USER = {"by": "Aynur", "confirmation": "təsdiq edirəm"}
CP16 = ["Sura Malik", "Rəhimə Niyazlı", "Aynur Həkimova", "Nərgiz Məmmədova", "Səidə Əliyeva", "Lamiyə İsmayılova", "Xəyyam Həsənov", "Aygün Süleymanova", "Murad Elxan",
        "Günel Dəmirova", "Kənan Zərbiyev", "Xalidə Baycan", "Aytən Cəlilova", "DataClone", "Ülkər Rəşidova", "Rəşad Rəşidov"]


@pytest.fixture()
def reg(monkeypatch, tmp_path):
    p = tmp_path / "service_registry.json"
    shutil.copy(S.STORE, p)
    monkeypatch.setenv("MONTAJ_SERVICE_REGISTRY", str(p))
    return p


def test_seed_matches_user_spec():
    d = S.load()
    assert [n for n, c in d["clients"].items() if S.terms_for(n, "2026-12", d)["segment"] == "CONTENT_PRODUCTION"] == CP16
    assert {k: d["packages"][k]["price_azn"] for k in ("CONTENT_PRODUCTION", "INSTAGRAM_MANAGEMENT", "BRAND_MANAGEMENT")} == {"CONTENT_PRODUCTION": 300, "INSTAGRAM_MANAGEMENT": 500, "BRAND_MANAGEMENT": 750}
    assert S.package_quota(d, "BRAND_MANAGEMENT") == {"shoots": 2, "shoot_hours_each": 2, "reels": 20, "carousels": 4, "posters": 2}          # miras
    assert "Fərdi Editing DNA" in S.package_services(d, "BRAND_MANAGEMENT") and "Fərdi Brand DNA" not in S.package_services(d, "INSTAGRAM_MANAGEMENT")
    assert not any(S.terms_for(n, "2026-12", d)["package"] in ("INSTAGRAM_MANAGEMENT", "BRAND_MANAGEMENT") for n in d["clients"])                # 500/750-də aktiv müştəri yoxdur
    assert S.terms_for("Validə", "2026-12", d)["status"] == "INACTIVE" and S.terms_for("Validə", "2026-12", d)["segment"] == "INACTIVE"
    assert S.terms_for("Pikment", "2026-12", d)["package"] == "INDIVIDUAL" and S.terms_for("Pikment", "2026-12", d)["services"] == []   # qaydalar ayrıca; təxmin yox
    nt = S.terms_for("Nilufər Mehdiyeva", "2026-12", d)                                                                          # istifadəçi qaydası 2026-12-03
    assert nt["package"] == "INDIVIDUAL_NILUFER" and nt["services"] == ["Ayda 2 çəkiliş", "Montaj"] and nt["price_azn"] is None and nt["quota"] == {"shoots": 2}
    assert "Montaj" in nt["services"] and not any("strategiya" in s.lower() for s in nt["services"]) and nt["commitments"]
    for n in ("Aynur Məmmədova — Personal Brand", "Marketinq agentliyi (gələcək)"):
        assert S.terms_for(n, "2026-12", d)["segment"] == "INTERNAL"
    assert S.verify_integrity(d) == []


def test_existing_client_ids_and_workspace_mapping_preserved():
    d, ws = S.load(), workspace.registry()
    for n, c in d["clients"].items():
        if n in ws and c["client_id"]:
            assert ws[n]["client_id"] == c["client_id"]
    assert ws["Kənan Zərbiyev"]["client_id"] == "CL-kenan-zerbiyev" and ws["Pikment"]["link_status"].startswith("UNVERIFIED")      # əl sıxması olmayan sessiya avtomatik VERIFIED olmur
    assert ws["Aynur Həkimova"]["session_id"] and "Validə" not in ws


def test_inclusions_excluded_from_standard_packages():
    d = S.load()
    for a in d["addons"].values():
        assert a["standard_included"] is False and a["price_azn"] is None
    ok, why = S.is_service_allowed("Sura Malik", "Gündəlik story", "2026-12")
    assert not ok and "əlavə xidmət" in why
    assert S.is_service_allowed("Sura Malik", "Montaj", "2026-12")[0]
    ok, why = S.is_service_allowed("Sura Malik", "Instagram auditi", "2026-12")
    assert not ok and "yüksək paket" in why
    assert not S.is_service_allowed("Validə", "Montaj", "2026-12")[0]


def test_package_and_price_are_separate_and_history_preserved(reg, monkeypatch):
    monkeypatch.setattr(S, "current_month", lambda today=None: "2026-12")
    S.set_price("Sura Malik", 250, **USER)                                         # fərdi qiymət, paket eyni
    t = S.terms_for("Sura Malik", "2026-12")
    assert t["package"] == "CONTENT_PRODUCTION" and t["price_azn"] == 250 and t["price_source"] == "custom"
    before_dec = S.terms_for("Sura Malik", "2026-12")
    S.change_package("Sura Malik", "INSTAGRAM_MANAGEMENT", effective_month="2027-01", **USER)
    assert S.terms_for("Sura Malik", "2026-12") == before_dec                      # əvvəlki ay dəyişmir
    j = S.terms_for("Sura Malik", "2027-01")
    assert j["package"] == "INSTAGRAM_MANAGEMENT" and j["price_azn"] == 250         # fərdi qiymət paket dəyişəndə qalır
    S.set_price("Sura Malik", None, effective_month="2027-02", **USER)
    assert S.terms_for("Sura Malik", "2027-02")["price_azn"] == 500 and S.terms_for("Sura Malik", "2027-01")["price_azn"] == 250
    assert [e["kind"] for e in S.load()["history"][-3:]] == ["PRICE_SET", "PACKAGE_CHANGED", "PRICE_SET"] and S.verify_integrity() == []


def test_cannot_change_past_months_or_without_user_confirmation(reg, monkeypatch):
    monkeypatch.setattr(S, "current_month", lambda today=None: "2026-12")
    with pytest.raises(S.ServiceError, match="keçmiş"):
        S.set_price("Sura Malik", 100, effective_month="2026-11", **USER)
    for bad in ({"by": "auto", "confirmation": "ok"}, {"by": "dispatcher", "confirmation": "ok"}, {"by": "Aynur", "confirmation": " "}):
        with pytest.raises(S.ServiceError):
            S.change_package("Sura Malik", "BRAND_MANAGEMENT", **bad)
    assert len(S.load()["history"]) == 23


def test_addon_needs_user_and_pause_resume_keep_commitments(reg, monkeypatch):
    monkeypatch.setattr(S, "current_month", lambda today=None: "2026-12")
    with pytest.raises(S.ServiceError):
        S.set_addon("Sura Malik", "daily_story", True, by="agent", confirmation="x")
    S.set_addon("Sura Malik", "daily_story", True, **USER)
    assert S.is_service_allowed("Sura Malik", "daily_story", "2026-12")[0]
    with pytest.raises(S.ServiceError, match="artıq aktiv"):
        S.set_addon("Sura Malik", "daily_story", True, **USER)
    S.add_commitment("Sura Malik", "bağça həyatı seriyası", by="Aynur")
    r = S.pause("Sura Malik", **USER)
    assert r["commitments_kept"] == ["bağça həyatı seriyası"] and S.terms_for("Sura Malik", "2026-12")["status"] == "PAUSED"
    assert not S.is_service_allowed("Sura Malik", "Montaj", "2026-12")[0]
    S.change_package("Sura Malik", "BRAND_MANAGEMENT", **USER)
    S.resume("Sura Malik", **USER)
    t = S.terms_for("Sura Malik", "2026-12")
    assert t["status"] == "ACTIVE" and t["commitments"] == ["bağça həyatı seriyası"] and t["addons"] == ["daily_story"]       # heç nə avtomatik ləğv olmadı
    with pytest.raises(S.ServiceError):
        S.end_commitment("Sura Malik", "bağça həyatı seriyası", by="auto", confirmation="x")
    S.end_commitment("Sura Malik", "bağça həyatı seriyası", **USER)


def test_add_new_client_and_inactive_reactivation(reg, monkeypatch):
    monkeypatch.setattr(S, "current_month", lambda today=None: "2026-12")
    S.add_client("Yeni Müştəri", segment="CONTENT_PRODUCTION", package="CONTENT_PRODUCTION", by="Aynur", client_id=None)
    assert S.terms_for("Yeni Müştəri", "2026-12")["price_azn"] == 300
    with pytest.raises(S.ServiceError, match="artıq"):
        S.add_client("Yeni Müştəri", segment="CONTENT_PRODUCTION", package="CONTENT_PRODUCTION", by="Aynur")
    with pytest.raises(S.ServiceError, match="client_id"):
        S.provision_workspace("Yeni Müştəri")                                      # client_id təxmin edilmir


# ---------------------------------------------------------------- Drive dərci
class FakeSheets:
    def __init__(self):
        self.files = {}
        self.n = 0

    def find(self, name, parent):
        return [{"id": k, "name": v["name"]} for k, v in self.files.items() if v["name"] == name and v["parent"] == parent]

    def create(self, name, parent, csv_text):
        self.n += 1
        self.files[f"S{self.n}"] = {"name": name, "parent": parent, "csv": csv_text}
        return {"id": f"S{self.n}"}

    def update(self, fid, csv_text):
        self.files[fid]["csv"] = csv_text

    def export_csv(self, fid):
        return self.files[fid]["csv"]


def test_publish_creates_once_updates_in_place_and_history_is_append_only(reg, monkeypatch):
    monkeypatch.setattr(S, "current_month", lambda today=None: "2026-12")
    sh = FakeSheets()
    d = S.load()
    assert all(x["action"] == "WOULD_CREATE" for x in R.publish(sh, d, "2026-12", dry=True)) and not sh.files
    first = R.publish(sh, d, "2026-12")
    assert [x["action"] for x in first] == ["CREATED"] * 4 and all(x["verified"] for x in first) and len(sh.files) == 4
    assert [x["action"] for x in R.publish(sh, S.load(), "2026-12")] == ["UNCHANGED"] * 4          # dublikat yoxdur
    S.set_price("Sura Malik", 250, **USER)
    second = R.publish(sh, S.load(), "2026-12")
    assert [x["action"] for x in second if x["action"] == "UPDATED"] and len(sh.files) == 4
    hid = next(k for k, v in sh.files.items() if v["name"].endswith("Change History"))
    rows = R.parse_csv(sh.files[hid]["csv"])
    assert len(rows) == 1 + 24 and rows[-1][4] == "PRICE_SET"
    sh.files[hid]["csv"] = sh.files[hid]["csv"].replace("PRICE_SET", "TAMPERED")             # tarixçə kənardan dəyişdirilib
    S.set_price("Sura Malik", 260, **USER)
    out = {x["name"].split("— ")[1]: x for x in R.publish(sh, S.load(), "2026-12")}
    assert out["Change History"]["action"] == "BLOCKED"


def test_publish_blocks_on_duplicate_docs():
    sh = FakeSheets()
    for _ in range(2):
        sh.create(R.PREFIX + "Add-on Services", R.AGENCY_FOLDER, "x")
    out = {x["name"].split("— ")[1]: x for x in R.publish(sh, S.load(), "2026-12")}
    assert out["Add-on Services"]["action"] == "BLOCKED"


def test_master_sheet_has_folder_mapping_without_guessing():
    rows = R.master_rows(S.load(), "2026-12")
    head = rows[0]
    aynur = dict(zip(head, next(r for r in rows if r[1] == "Aynur Həkimova"), strict=True))
    assert aynur["client_id"] == "CL-aynur-hekimova" and aynur["təsdiqli_mənbə_qovluq_ID"] and aynur["təhvil_qovluq_ID"]
    kenan = dict(zip(head, next(r for r in rows if r[1] == "Kənan Zərbiyev"), strict=True))
    assert kenan["təsdiqli_mənbə_qovluq_ID"] == "" and kenan["təhvil_qovluq_ID"] == "13DZeHCDKXt5VRKsJSImVn3tBCK_6WlHy"     # mənbə uydurulmur; təhvil qovluğu 2026-12-03 yaradılıb


def test_agent_registry_structure():
    a = json.loads((S.STORE.parent / "agent_registry.json").read_text(encoding="utf-8"))
    assert len(a["agents"]) == 5 and all(x["can_write_registry"] is False and x["confirmed"] is True and x["name"] and x["integration_verified"] is False for x in a["agents"])
    assert a["single_source_of_truth"]["drive_folder_id"] == R.AGENCY_FOLDER
    assert {d.replace("AGENCY 2027 — ", "") for d in a["single_source_of_truth"]["documents"]} == set(R.DOCS)
