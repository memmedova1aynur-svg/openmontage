"""SİNTETİK texniki yoxlama: dolu tapşırıqlı Management formatı (Drive mətn qaçışları ilə). Real istehsal yoxlaması DEYİL —
`management_format_verified_on_real_report` bu testlə true OLMUR. Heç bir tapşırıq icra olunmur."""

from pathlib import Path

import pytest

from montaj.agency import automation, mgmt

TITLE = "2099-01-01 — Management"
RAW = (Path(__file__).parent / "fixtures" / "management_doc_synthetic_filled.md").read_text(encoding="utf-8")


def test_filled_format_parses_with_drive_escapes_when_execution_enabled():
    text = RAW.replace("EXEC", "true")
    rep = mgmt.parse_report(text, TITLE)
    assert rep["format"] == "json" and rep["errors"] == [] and len(rep["items"]) == 2
    a = mgmt.assignments(text, TITLE)
    assert [x["task_id"] for x in a] == ["SYNTH-TECH-001", "SYNTH-TECH-002"]
    assert a[0]["approved"] and a[0]["client"] == "Səidə Əliyeva" and a[0]["ids"] == ["SYNTHETICFILEID0000000000000001"]
    assert not a[1]["approved"] and "upload_verified" in a[1]["why_not"]          # yükləmə təsdiqlənməyib → icazəsiz


def test_execution_enabled_flag_is_exposed_but_not_enforced_by_parser():
    """AÇIQ MƏSƏLƏ (istifadəçi qərarı lazımdır): parser `execution_enabled`-ı oxuyur (meta), amma `assignments()` onu tətbiq etmir.
    Real hesabatlar tapşırıqsızdır, ona görə təsiri yoxdur; avtomatik icra qapısı (automation_gate.json) ayrıca bağlıdır."""
    rep = mgmt.parse_report(RAW.replace("EXEC", "false"), TITLE)
    assert rep["meta"]["execution_enabled"] is False
    assert automation.queue.can_enable() is False


def test_wrong_date_or_title_rejected():
    assert mgmt.assignments(RAW.replace("EXEC", "true"), "2099-01-02 — Management") == []   # tarix uyğunsuzluğu → səhv format
    assert mgmt.assignments(RAW.replace("EXEC", "true"), "2099-01-01 — Strategy") == []


def test_nothing_is_executed_and_gate_closed():
    assert automation.queue.can_enable() is False
    with pytest.raises(PermissionError):
        automation.queue.execute()
