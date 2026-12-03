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
    assert ex.poll("F")[0]["status"] == "NEEDS_OPERATOR"
    assert not any(f["name"].startswith("claim_") for f in d.files.values())      # iddia/icra yoxdur


def test_invalid_and_secret_tasks_rejected(monkeypatch):
    d = fake(monkeypatch)
    d.create("F", "task_BAD-1.json", {"task_id": "BAD-1", "client": "x"})
    d.create("F", "task_TECH-0009.json", {**T, "task_id": "TECH-0009", "note": "Bearer abcdefghijklmnopqrstuvwxyz0123"})
    assert [r["status"] for r in ex.poll("F")] == ["REJECTED", "REJECTED"]


def test_missing_source_fails_check(monkeypatch):
    d = fake(monkeypatch)
    d.create("F", "task_TECH-0008.json", {**T, "task_id": "TECH-0008", "source_file_id": "missing"})
    assert ex.poll("F")[0]["status"] == "FAILED"
