"""AGENCY 2027 inteqrasiyası (sintetik; şəbəkəsiz)."""

import pytest

from montaj.agency import dna, reports, tasks

REG = """# AGENCY 2027 — Brand & Editing DNA Registry
## başlıq
# Nərgiz Məmmədova
Brand DNA — İngilis dili mentoru.
Editing DNA — Açıq krem və qırmızı, premium cover.
# Aygün Süleymanova
Brand DNA — Psixologiya tələbəsi.
Editing DNA — Səmimi refleksiya.
# Aynur Həkimova
Brand DNA — Bağça rəhbərliyi.
Editing DNA — Rəhbər portreti.
# Aynur Məmmədova — Personal Brand
Brand DNA — Brend menecer.
Editing DNA — BTS, gülməli kadrlar orijinal səslə.
"""


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("MONTAJ_DATA_DIR", str(tmp_path))


def test_parse_and_brief():
    reg = dna.parse_registry(REG)
    assert set(reg) == {"Nərgiz Məmmədova", "Aygün Süleymanova", "Aynur Həkimova", "Aynur Məmmədova — Personal Brand"}
    p = dna.registry_path()
    p.parent.mkdir(parents=True)
    p.write_text(REG, encoding="utf-8")
    b = dna.brief("Nərgiz Məmmədova")
    assert b["profile_file"] == "nargiz-mammadova" and b["conflicts"]          # registry rəngi ↔ təsdiqli profil
    assert "profil yoxdur" in " ".join(dna.brief("Aygün Süleymanova")["warnings"]).lower() or dna.brief("Aygün Süleymanova")["warnings"]


def test_find_clients_ambiguous_and_diacritics():
    names = list(dna.PROFILE_OF)
    assert dna.find_clients("Seide 29.11.26", names) == ["Səidə Əliyeva"]
    assert dna.find_clients("Xalidə 26.11.26", names) == ["Xalidə Baycan"]
    assert len(dna.find_clients("Aynur x 24.11.26", names)) == 2              # Həkimova / Məmmədova — qeyri-müəyyən
    assert dna.find_clients("Ülkər", names) == []                             # registry-də yoxdur


def test_scan_dedup():
    files = [{"id": "A" * 28, "title": "1.mp4", "parentId": "f1", "createdTime": "2026-12-01"},
             {"id": "B" * 28, "title": "2.mp4", "parentId": "f1", "createdTime": "2026-12-01"},
             {"id": "C" * 28, "title": "3.mp4", "parentId": "f2", "createdTime": "2026-11-01"}]
    folders = {"f1": "Seide 29.11.26", "f2": "Sura ✅"}
    r = tasks.scan(files, folders, list(dna.PROFILE_OF), None, "əvvəlki hesabat " + "A" * 28)
    assert r[0]["folder"] == "Seide 29.11.26" and r[0]["new"] == 1 and r[0]["status"] == "PENDING"
    assert r[1]["status"] == "MARKED_DONE"
    r2 = tasks.scan(files, folders, list(dna.PROFILE_OF), None, "A" * 28 + " " + "B" * 28)
    assert r2[0]["status"] == "DUPLICATE"
    assert tasks.task_id("2026-12-02", "Səidə Əliyeva", ["x", "y"]) == tasks.task_id("2026-12-02", "Səidə Əliyeva", ["y", "x"])


def test_report_validate_and_readback():
    row = {"client": "X", "task_id": "CP-1", "source": "Drive", "result": "r", "file_link": "", "status": "COMPLETED", "next_step": "n"}
    assert any("link" in b for b in reports.validate([row]))                    # linksiz COMPLETED olmaz
    row["status"] = "PENDING"
    assert reports.validate([row]) == []
    assert "CP-1" in reports.build_html("2026-12-02", [row]) and reports.title("2026-12-02") == "2026-12-02 — Creative Production"
    assert reports.verify_readback([row], "CP-1 PENDING") == []
    assert reports.verify_readback([row], "boş")


def test_readback_unescapes_underscores():
    row = {"client": "X", "task_id": "CP-1", "source": "s", "result": "r", "file_link": "https://d/a_b_c", "status": "PENDING", "next_step": "n"}
    assert reports.verify_readback([row], "CP-1 PENDING https://d/a\\_b\\_c") == []
