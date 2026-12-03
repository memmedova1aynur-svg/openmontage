"""dispatch: avtomatik başlama PLANI (aktiv deyil) — qapı, VERIFIED sessiya, limit, mesajda icazə/məlumat yoxdur."""

import json

import pytest

from montaj.agency import dispatch, queue
from montaj.agency import drive_flow as df

VERIFIED = ["Xalidə Baycan", "Xəyyam Həsənov"]


def _tasks(c):
    return {"Xalidə Baycan": [{"task_id": "T-1"}], "Xəyyam Həsənov": [{"task_id": "T-2"}, {"task_id": "T-3"}], "Səidə Əliyeva": [{"task_id": "T-4"}]}.get(c, [])


def test_gate_closed_means_nothing_would_fire_but_preview_visible():
    p = dispatch.plan(open_tasks_fn=_tasks)
    assert p["automation_enabled"] is False and p["would_fire"] == []
    assert {x["client"] for x in p["preview_if_enabled"]} == set(VERIFIED)                  # yalnız VERIFIED sessiya
    assert any(s["client"] == "Səidə Əliyeva" and "UNVERIFIED" in s["why"] for s in p["skipped"])   # təsdiqsiz sessiyaya dürtmə yoxdur


def test_gate_open_limits_and_message_carries_no_task_data(monkeypatch):
    monkeypatch.setattr(queue, "can_enable", lambda: True)
    p = dispatch.plan(open_tasks_fn=_tasks, max_fires=1)
    assert len(p["would_fire"]) == 1 and p["deferred"] == 1 and p["mode"] == "dry-run"
    txt = p["would_fire"][0]["text"]
    assert "x-open" in txt and "T-1" not in txt and "T-2" not in txt and "icazə deyil" in txt


def test_drive_read_error_is_reported_not_fatal():
    def boom(c):
        raise df.FlowError("yoxdur")
    p = dispatch.plan(open_tasks_fn=boom, clients=["Xalidə Baycan"])
    assert p["would_fire"] == [] and "oxunmadı" in p["skipped"][0]["why"]


def test_execute_is_disabled_and_gate_flags_unchanged():
    with pytest.raises(PermissionError):
        dispatch.execute()
    assert not any(json.loads(queue.GATE.read_text(encoding="utf-8"))[k] for k in ("pilot_approved_by_user", "management_format_verified_on_real_report", "user_enabled_automation"))
