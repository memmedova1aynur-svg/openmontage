"""ChatGPT↔Claude mübadilə poller: Drive əvəzinə yaddaşda saxta qovluq (real Drive/registry toxunulmur)."""

from __future__ import annotations

import itertools

from montaj.studio import exchange as ex


class FakeDrive:
    def __init__(self):
        self.files, self.n = {}, itertools.count(1)

    def q(self, folder, extra=""):
        return {"files": [{"id": i, "name": f["name"], "createdTime": f"2026-12-03T10:00:{i[1:]:0>2}Z"} for i, f in self.files.items()]}

    def create(self, folder, name, obj):
        i = f"f{next(self.n)}"
        self.files[i] = {"name": name, "obj": obj}
        return {"id": i}

    def read(self, fid):
        return self.files[fid]["obj"]

    def result(self, tid):
        return next((f["obj"] for f in self.files.values() if f["name"] == f"result_{tid}.json"), None)


def fake(monkeypatch):
    d = FakeDrive()
    monkeypatch.setattr(ex.dx, "_q", d.q)
    monkeypatch.setattr(ex.dx, "_create_json", d.create)
    monkeypatch.setattr(ex.dx, "_read", d.read)
    monkeypatch.setattr(ex.dx, "_file_meta", lambda f: {"id": f})
    monkeypatch.setattr(ex.dx, "source_meta", lambda f: {"id": f, "mimeType": "x", "size": "1", "md5Checksum": "m"} if f != "missing" else None)
    return d


T = {"task_id": "TECH-0007", "client": "TEXNİKİ", "task_type": "TECH_CHECK", "priority": "P3", "status": "QUEUED", "source_file_id": "abc"}


def test_tech_check_done_and_idempotent(monkeypatch):
    d = fake(monkeypatch)
    d.create("F", "task_TECH-0007.json", T)
    assert ex.poll("F") == [{"task_id": "TECH-0007", "status": "DONE"}]
    r = d.result("TECH-0007")
    assert r["agent"] == "claude-exchange" and r["all_ok"] and any(c["check"] == "production_gate_closed" and c["ok"] for c in r["checks"])
    assert ex.poll("F") == []                                    # təkrar icra yoxdur
    assert sum(1 for f in d.files.values() if f["name"].startswith("claim_")) == 1


def test_montage_task_is_never_auto_executed(monkeypatch):
    d = fake(monkeypatch)
    d.create("F", "task_MONT-0001.json", {**T, "task_id": "MONT-0001", "task_type": "MONTAGE"})
    assert ex.poll("F")[0]["status"] == "REJECTED"                                   # istehsalat sahələri yoxdur
    assert not any(f["name"].startswith("claim_") for f in d.files.values())      # iddia/icra yoxdur
    d.create("F", "task_PUB-0001.json", {**T, "task_id": "PUB-0001", "task_type": "PUBLISH"})
    assert ex.poll("F")[0]["status"] == "NEEDS_OPERATOR"                             # PUBLISH heç vaxt icra olunmur


PT = {"task_id": "MONT-0001", "client": "Günel Dəmirova", "task_type": "MONTAGE", "priority": "P2", "status": "QUEUED", "source_file_ids": ["1uYI0jUAQZi70ocpNvyxg3Q8xqM0OMT1N"],
      "authorization": "APPROVED", "upload_verified": True, "prior_edit_checked": True}


def test_production_task_validation():
    assert ex.validate_production(PT) == []
    assert any("icazəsi yoxdur" in e for e in ex.validate_production({**PT, "client": "Kənan Zərbiyev"}))      # toxunulmaz
    assert any("icazəsi yoxdur" in e for e in ex.validate_production({**PT, "client": "Pikment"}))
    assert any("icazəsi yoxdur" in e for e in ex.validate_production({**PT, "task_type": "PUBLISH"}))
    assert ex.validate_production({**PT, "authorization": "PENDING"})
    assert ex.validate_production({**PT, "source_file_ids": []})
    assert ex.validate_production({**PT, "source_file_ids": ["x" * 20] * 4})                     # kütləvi qadağan
    assert ex.validate_production({**PT, "task_type": "REVISION"})                               # prior_edit_file_id yoxdur


def test_production_scope_and_global_gate():
    from montaj.agency import queue
    assert queue.can_enable() is False                                                           # qlobal qapı bağlı
    assert queue.production_allowed("Günel Dəmirova", "MONTAGE")[0] is True
    assert queue.production_allowed("Günel Dəmirova", "PUBLISH")[0] is False
    for c in ("Rəhimə Niyazlı", "Xəyyam Həsənov", "Lamiyə İsmayılova", "Kənan Zərbiyev", "Murad Elxan", "Ülkər Rəşidova", "Rəşad Rəşidov", "DataClone", "Pikment", "Nilufər Mehdiyeva",
              "Aynur Məmmədova — Personal Brand", "Company Brand"):
        assert queue.production_allowed(c, "MONTAGE")[0] is False, c


def test_invalid_and_secret_tasks_rejected(monkeypatch):
    d = fake(monkeypatch)
    d.create("F", "task_BAD-1.json", {"task_id": "BAD-1", "client": "x"})
    d.create("F", "task_TECH-0009.json", {**T, "task_id": "TECH-0009", "note": "Bearer abcdefghijklmnopqrstuvwxyz0123"})
    assert [r["status"] for r in ex.poll("F")] == ["REJECTED", "REJECTED"]


def test_missing_source_fails_check(monkeypatch):
    d = fake(monkeypatch)
    d.create("F", "task_TECH-0008.json", {**T, "task_id": "TECH-0008", "source_file_id": "missing"})
    assert ex.poll("F")[0]["status"] == "FAILED"
