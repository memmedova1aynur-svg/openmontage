"""package_tasks: READY çəkilişlər üçün paketə uyğun tapşırıq planı — qapı bağlıykən heç nə yaranmır; kvota, status, paket qaydaları."""

import shutil

import pytest

from montaj.agency import (
    dispatch,
    identity,
    package_tasks,
    queue,
    readiness,
    services,
    workspace,
)
from montaj.agency import drive_flow as df

C = "Rəhimə Niyazlı"
OLD = "2026-12-03T10:00:00Z"
META = {"parents": ["SF1"], "size": "10", "md5Checksum": "m", "mimeType": "video/mp4", "modifiedTime": OLD, "createdTime": OLD}


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp_path))
    p = tmp_path / "reg.json"
    shutil.copy(services.STORE, p)
    monkeypatch.setenv("MONTAJ_SERVICE_REGISTRY", str(p))
    monkeypatch.setattr(services, "current_month", lambda today=None: "2026-12")


@pytest.fixture()
def verified(monkeypatch):
    monkeypatch.setattr(readiness, "check", lambda c, m=None: {"client": c, "ready": True, "blockers": []})          # identifikasiya/bağlantı təsdiqlənmiş sayılır (yalnız sınaqda)


def ready(client, n, folder="SF1", date="2026-12-03"):
    files = [{"id": f"{client[0].lower()}{'x' * 24}{i:02d}", "name": f"{i}.mp4"} for i in range(n)]
    r = identity.sync(client, date, folder, files, "auto:test")
    return {"status": "READY", "client": client, "client_id": workspace.registry()[client]["client_id"], "shoot_date": date, "folder_id": folder, "registration": r}


def test_plan_active_content_client_gate_closed_creates_nothing(env, verified):
    scan = [ready(C, 3)]
    p = package_tasks.plan(scan)
    assert p["mode"] == "dry-run" and len(p["would_create"]) == 3 and not p["blocked"]
    assert all(t["task_type"] == "MONTAJ" and "dna brief" in t["requires"] and t["package"] == "CONTENT_PRODUCTION" for t in p["would_create"])
    out = package_tasks.create(scan)
    assert out["created"] == [] and "aktiv deyil" in out["note"] and df._queue(C) == []


def test_blocked_for_individual_paused_and_inactive_and_quota(env, verified):
    assert "kvota" in package_tasks.plan([ready("Nilufər Mehdiyeva", 1, "SF2")])["blocked"][0]["why"]            # Nilufər: 2 çəkiliş+montaj var, Reels sayı verilməyib — təxmin yox
    services.pause(C, by="Aynur", confirmation="dayandır")
    assert "PAUSED" in package_tasks.plan([ready(C, 1)])["blocked"][0]["why"]
    services.resume(C, by="Aynur", confirmation="davam")
    p = package_tasks.plan([ready("Sura Malik", 22, "SF3")])
    assert len(p["would_create"]) == 20 and len(p["blocked"]) == 2 and "kvota" in p["blocked"][0]["why"]            # 21-ci, 22-ci Reels paketdən kənar


def test_gate_open_creates_checked_tasks_once_and_never_duplicates(env, verified, monkeypatch):
    monkeypatch.setattr(queue, "can_enable", lambda: True)
    workspace.save(C, df.FOLDERS, {"delivery": "D1", "exchange": "EX1"})                               # scope: yalnız qeydiyyatlı _exchange-ə yazılır
    monkeypatch.setattr(dispatch.dx, "publish_task", lambda c, t: {"published": True})            # Drive yazısı sınaqda yoxdur
    scan = [ready(C, 2)]
    out = package_tasks.create(scan, meta_fn=lambda i: META)
    assert len(out["created"]) == 2 and len(df._queue(C)) == 2
    again = package_tasks.plan(scan)
    assert again["would_create"] == []                                          # növbədə olan mənbədən təkrar tapşırıq yoxdur


def test_unverified_identity_blocks_automation_with_reasons(env, monkeypatch):
    real = readiness._ws
    monkeypatch.setattr(readiness, "_ws", lambda c: {**real(c), "link_status": "UNVERIFIED — TƏSDİQ GÖZLƏNİLİR"})   # vəziyyətdən asılı olmayaraq: link təsdiqlənməyib
    p = package_tasks.plan([ready("Lamiyə İsmayılova", 2, "SF9")])
    assert p["would_create"] == [] and "link_status" in p["blocked"][0]["why"] and "avtomatik icra bloklanıb" in p["blocked"][0]["why"]
