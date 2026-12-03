"""dispatch: avtomatik başlama PLANI (aktiv deyil) — qapı, VERIFIED sessiya, limit, təkrar/paralel/uğursuz/yanlış müştəri qorumaları."""

import datetime as dt
import json

import pytest

from montaj.agency import dispatch, queue
from montaj.agency import drive_flow as df

VERIFIED = ["Xalidə Baycan", "Xəyyam Həsənov"]
NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone.utc)
OK = (True, "ok")


def _ago(minutes: int) -> str:
    return (NOW - dt.timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def st(tid, src=None, *, claims=(), result=False, fires=()):
    return {"task": {"task_id": tid, "source_file_id": src or f"F-{tid}"}, "claims": [{"agent": "a", "createdTime": _ago(m)} for m in claims], "result": result,
            "fires": sorted(_ago(m) for m in fires)}


STATES = {"Xalidə Baycan": [st("T-1")], "Xəyyam Həsənov": [st("T-2"), st("T-3")], "Səidə Əliyeva": [st("T-4")]}


def _states(c):
    return STATES.get(c, [])


def _plan(**kw):
    kw.setdefault("state_fn", _states)
    kw.setdefault("identity_fn", lambda c, t: OK)
    kw.setdefault("now", NOW)
    return dispatch.plan(**kw)


def test_gate_closed_means_nothing_would_fire_but_preview_visible():
    p = _plan()
    assert p["automation_enabled"] is False and p["would_fire"] == []
    assert {x["client"] for x in p["preview_if_enabled"]} == set(VERIFIED)                  # yalnız VERIFIED sessiya
    assert any(s["client"] == "Səidə Əliyeva" and "UNVERIFIED" in s["why"] for s in p["skipped"])   # təsdiqsiz sessiyaya dürtmə yoxdur


def test_gate_open_limits_and_message_carries_no_task_data(monkeypatch):
    monkeypatch.setattr(queue, "can_enable", lambda: True)
    p = _plan(max_fires=1)
    assert len(p["would_fire"]) == 1 and p["deferred"] == 1 and p["mode"] == "dry-run"
    txt = p["would_fire"][0]["text"]
    assert "x-open" in txt and "T-1" not in txt and "T-2" not in txt and "icazə deyil" in txt


def test_message_preserves_dna_and_does_not_force_style_or_legacy_theme():
    txt = dispatch.fire_text("Nərgiz Məmmədova")
    assert "dna brief" in txt and "fərdi qaydalarına" in txt
    assert "məcburi tətbiq etmə" in txt and "theme_legacy" in txt and "avtomatik istifadə etmə" in txt


def test_drive_read_error_is_reported_not_fatal():
    def boom(c):
        raise df.FlowError("yoxdur")
    p = _plan(state_fn=boom, clients=["Xalidə Baycan"])
    assert p["would_fire"] == [] and "oxunmadı" in p["skipped"][0]["why"]


def test_execute_is_disabled_and_gate_flags_unchanged():
    with pytest.raises(PermissionError):
        dispatch.execute()
    g = json.loads(queue.GATE.read_text(encoding="utf-8"))
    assert not any(g[k] for k in ("real_pilot_performed", "management_format_verified_on_real_report", "user_enabled_automation"))
    assert g["real_pilot_waived_by_user"] is True


def test_gate_waiver_and_permission_are_separate(monkeypatch):
    base = {"real_pilot_performed": False, "real_pilot_waived_by_user": True, "management_format_verified_on_real_report": True, "user_enabled_automation": False}
    for g, want in ((base, False),                                                      # waiver tək kifayət deyil
                    ({**base, "user_enabled_automation": True}, True),
                    ({**base, "user_enabled_automation": True, "management_format_verified_on_real_report": False}, False),
                    ({**base, "real_pilot_waived_by_user": False, "user_enabled_automation": True}, False)):
        monkeypatch.setattr(queue, "gate", lambda g=g: g)
        assert queue.can_enable() is want


# ---- decide(): təkrar montaj / paralel / uğursuz sessiya / təkrar trigger ----
def dec(state, ident=OK, processed=frozenset()):
    return dispatch.decide(state, NOW, identity_ok=ident, processed_sources=set(processed))


def test_decide_fires_only_clean_open_task():
    assert dec(st("T"))[0] == "fire"


def test_duplicate_montage_blocked_by_result_and_by_same_source():
    assert dec(st("T", result=True))[0] == "skip"
    a, why = dec(st("T2", src="SRC"), processed={"SRC"})
    assert a == "skip" and "təkrar montaj" in why


def test_wrong_client_or_partial_upload_rejected_by_identity():
    assert dec(st("T"), ident=(False, "mənbə fayl «Aynur Həkimova» müştərisinə aiddir — yanlış müştəri"))[0] == "skip"
    assert dec(st("T"), ident=(False, "son dəyişiklikdən 15 dəq keçməyib"))[0] == "skip"


def test_parallel_and_duplicate_trigger_protection():
    assert dec(st("T", claims=[20]))[0] == "skip"                          # sessiya artıq işləyir
    a, why = dec(st("T", fires=[10]))
    assert a == "skip" and "təkrar trigger" in why                         # 45 dəq cooldown
    assert dec(st("T", fires=[60]))[0] == "skip"                            # başlama gözlənilir (<90)
    assert dec(st("T", fires=[100]))[0] == "fire"                           # iddia gəlmədi → növbəti cəhd


def test_failed_session_escalated_not_refired():
    a, why = dec(st("T", fires=[400, 300, 200]))
    assert a == "escalate" and "FAILED_TO_START" in why
    a, why = dec(st("T", claims=[200]))                                     # iddia var, nəticə yoxdur, 3 saatdan çox
    assert a == "escalate" and "STALE_CLAIM" in why


def test_plan_one_active_job_per_client_and_escalations_reported(monkeypatch):
    monkeypatch.setattr(queue, "can_enable", lambda: True)
    states = {"Xalidə Baycan": [st("A", claims=[30]), st("B")],             # biri işləyir → ikincini dürtmə yoxdur
              "Xəyyam Həsənov": [st("C", fires=[400, 300, 200]), st("D", claims=[300])]}
    p = _plan(state_fn=lambda c: states.get(c, []), clients=VERIFIED)
    assert p["would_fire"] == []
    assert {e["task_id"] for e in p["escalations"]} == {"C", "D"}
    assert any("paralel icra yoxdur" in s["why"] for s in p["skipped"])


def test_plan_total_parallel_cap(monkeypatch):
    monkeypatch.setattr(queue, "can_enable", lambda: True)
    p = _plan(max_fires=99)
    assert len(p["would_fire"]) <= dispatch.MAX_PARALLEL_TOTAL


def test_wake_uses_one_shot_persistent_trigger_never_fire_trigger(monkeypatch):
    monkeypatch.setattr(queue, "can_enable", lambda: True)
    w = _plan()["would_fire"][0]["wake"]
    assert w["tool"] == "create_trigger" and w["persistent_session_id"].startswith("session_") and w["create_new_session_on_fire"] is False
    assert w["cron_expression"] is None and w["run_once_at"].endswith("Z") and "fire_trigger" in w["never_use"]
    assert "T-1" not in w["prompt"]
