"""session_audit.json — 18 sessiyanın faktiki auditi yalnız SÜBUTdur: link_status-u dəyişmir, heç nəyi avtomatik VERIFIED etmir."""

import json

from montaj.agency import workspace

AUDIT = workspace.ROOT / "session_audit.json"


def test_audit_covers_registry_and_never_auto_verifies():
    a = json.loads(AUDIT.read_text(encoding="utf-8"))["clients"]
    reg = workspace.registry()
    unaudited = {"Kənan Zərbiyev", "Rəşad Rəşidov"}                                                          # 2026-12-03 reyestrə əlavə olunub, sessiya auditi hələ yoxdur
    assert set(a) | unaudited == set(reg) and not set(a) & unaudited
    for c, e in a.items():
        assert e["auto_verified"] is False
        assert e["session_id"] == reg[c].get("session_id")
        assert (e["registry_link_status"] == "VERIFIED") == (reg[c].get("link_status") == "VERIFIED")        # audit registry-ni dəyişməyib
    assert a["Murad Elxan"]["audit_status"] == "NAME_MISMATCH"                                              # ad uyğunsuzluğu gizlədilmir
    assert a["Company Brand"]["audit_status"] == "NO_SESSION"
    assert all(a[c]["audit_status"] == "EMPTY_SHELL" for c in ("Səidə Əliyeva", "Lamiyə İsmayılova", "Nilufər Mehdiyeva"))
