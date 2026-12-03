"""lifecycle: çəkiliş qovluğunun avtomatik aşkarlanması, tarixli montaj qovluğu, versiya/düzəliş/təsdiq axını (Drive əvəzinə yaddaşdaxili Ops)."""

import datetime as dt
import itertools

import pytest

from montaj.agency import drive_flow as df
from montaj.agency import identity, lifecycle, taskmodel, workspace
from montaj.agency import precedence as pr

C, C2 = "Rəhimə Niyazlı", "Sura Malik"
NOW = dt.datetime(2026, 12, 3, 15, 0, tzinfo=dt.timezone.utc)
OLD = "2026-12-03T10:00:00Z"
FOLD = "application/vnd.google-apps.folder"


class FakeOps:
    def __init__(self):
        self.items = {"CLIENTDIR": {"name": "x", "parents": ["OUT"]}, "DELIV": {"name": "Edited Reels", "parents": ["CLIENTDIR"], "mime": FOLD}}
        self.seq = itertools.count(1)
        self.shoots = []
        self.kids = {}
        self.moves = []

    def search_shoot_folders(self):
        return self.shoots

    def children(self, fid):
        return self.kids.get(fid, [])

    def ensure_folder(self, parent, name):
        for k, v in self.items.items():
            if v["parents"] == [parent] and v["name"] == name:
                return {"id": k, "created": False, "duplicates": 0}
        k = f"F{next(self.seq)}"
        self.items[k] = {"name": name, "parents": [parent], "mime": FOLD}
        return {"id": k, "created": True, "duplicates": 0}

    def parent_of(self, fid):
        return self.items[fid]["parents"][0]

    def file_meta(self, fid):
        v = self.items.get(fid)
        return {"id": fid, "md5Checksum": v.get("md5"), "parents": v["parents"], "trashed": False} if v else None

    def move(self, fid, to, frm):
        assert frm in self.items[fid]["parents"]
        self.items[fid]["parents"] = [to]
        self.moves.append((fid, to))

    def upload(self, client, folder, src, name, task_id):
        k = f"V{next(self.seq)}"
        md5 = f"md5-{name}"
        self.items[k] = {"name": name, "parents": [folder], "md5": md5}
        return {"id": k, "md5": md5, "link": f"https://drive/{k}"}


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp_path))
    ops = FakeOps()
    workspace.save(C, df.FOLDERS, {"delivery": "DELIV"})
    return ops, tmp_path


def vid(i, *, mod=OLD, mime="video/mp4", md5="m"):
    return {"id": i, "name": f"{i}.mp4", "mimeType": mime, "size": "1000", "md5Checksum": md5, "modifiedTime": mod, "createdTime": mod}


def folder(name, fid="SF1", owned=True):
    return {"id": fid, "name": name, "ownedByMe": owned}


def test_name_parsing_and_formats():
    assert lifecycle.parse_shoot_folder("Rəhimə Niyazlı – Çəkiliş 03.12.26") == (C, "2026-12-03")
    assert lifecycle.parse_shoot_folder("Sura Malik - çəkiliş 05.12.26") == ("Sura Malik", "2026-12-05")        # defis/kiçik hərf də olar
    assert lifecycle.parse_shoot_folder("Aynur x 24.11.26") is None
    assert lifecycle.parse_shoot_folder("Sura Malik – Çəkiliş 31.02.26") is None                                # mövcud olmayan tarix
    assert lifecycle.montage_folder_name(C, "2026-12-03") == "Rəhimə Niyazlı – Montaj 03.12.26"
    assert lifecycle.shoot_folder_name(C2, "2026-12-03") == "Sura Malik – Çəkiliş 03.12.26"


def test_scan_registers_ready_shoot_automatically_no_manual_folder_id(env):
    ops, _ = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a"), vid("b")]
    r = lifecycle.scan(ops, now=NOW)[0]
    assert r["status"] == "READY" and r["client"] == C and r["client_id"] == "CL-rehime-niyazli" and r["registration"]["registered"]
    s = identity.owner_of("a")
    assert s["client"] == C and s["folder_id"] == "SF1" and s["auto_eligible"] and s["registered_by"].startswith("auto:")
    ops.kids["SF1"].append(vid("c"))                                                    # sonradan əlavə olunan fayl eyni çəkilişə əlavə edilir
    r2 = lifecycle.scan(ops, now=NOW)[0]
    assert r2["registration"]["shoot_id"] == r["registration"]["shoot_id"] and r2["registration"]["added_files"] == 1


def test_scan_rejections(env):
    ops, _ = env
    cases = [(folder("Naməlum Adam – Çəkiliş 03.12.26"), "NO_CLIENT_MATCH"), (folder("Rəhimə Niyazlı – Çəkiliş 03.12.26", owned=False), "NOT_OWNED"),
             (folder("Rəhimə Niyazlı – Çəkiliş 29.11.26"), "ARCHIVE_IGNORED"), (folder("Rəhimə Niyazlı – Çəkiliş 20.12.26"), "BAD_DATE"),
             (folder("Rehime Niyazli – Çəkiliş 03.12.26"), "NO_CLIENT_MATCH")]                                          # oxşarlıq qəbul edilmir
    for f, want in cases:
        ops.shoots = [f]
        ops.kids["SF1"] = [vid("a")]
        assert lifecycle.scan(ops, now=NOW)[0]["status"] == want
    assert identity.owner_of("a") is None                                               # heç biri qeydiyyata düşmədi


def test_partial_upload_and_non_raw_items(env):
    ops, _ = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a"), vid("b", mod="2026-12-03T14:55:00Z")]                   # biri 5 dəq əvvəl dəyişib
    assert lifecycle.scan(ops, now=NOW)[0]["status"] == "UPLOADING" and identity.owner_of("a") is None
    ops.kids["SF1"] = [vid("a"), vid("b", md5="")]
    assert lifecycle.scan(ops, now=NOW)[0]["status"] == "UPLOADING"
    ops.kids["SF1"] = [vid("a"), {"id": "d", "name": "notes.pdf", "mimeType": "application/pdf"}]
    r = lifecycle.scan(ops, now=NOW)[0]
    assert r["status"] == "READY" and r["warnings"] and identity.owner_of("d") is None  # video olmayan fayl çəkilişə qatılmır, xəbərdarlıq verilir
    ops.kids["SF1"] = []
    assert lifecycle.scan(ops, now=NOW)[0]["status"] == "UPLOADING"


def test_folder_cannot_be_claimed_by_two_clients(env):
    ops, _ = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a")]
    lifecycle.scan(ops, now=NOW)
    ops.shoots = [folder("Sura Malik – Çəkiliş 03.12.26")]                              # eyni qovluq ID başqa adla
    assert lifecycle.scan(ops, now=NOW)[0]["status"] == "CONFLICT"


def test_montage_folder_has_four_sections_and_is_idempotent(env):
    ops, _ = env
    a = lifecycle.provision_montage(ops, C, "2026-12-03")
    assert a["created"] and ops.items[a["folder"]]["name"] == "Rəhimə Niyazlı – Montaj 03.12.26" and ops.items[a["folder"]]["parents"] == ["CLIENTDIR"]
    assert [ops.items[a[k]]["name"] for k in ("pending", "revising", "approved", "behind")] == ["Təsdiq gözləyən", "Düzəliş edilən", "Təsdiqlənmiş videolar", "Kamera arxası"]
    n = len(ops.items)
    assert not lifecycle.provision_montage(ops, C, "2026-12-03")["created"] and len(ops.items) == n


def test_full_flow_submit_revise_approve_with_history(env, monkeypatch):
    ops, tmp = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a" * 25)]
    lifecycle.scan(ops, now=NOW)
    df.enqueue(C, taskmodel.make(task_id="T-1", client=C, source_file_id="a" * 25, origin="direct", by="user"))
    src = tmp / "final.mp4"
    src.write_bytes(b"x")
    with pytest.raises(df.FlowError, match="QC"):
        lifecycle.submit_version(ops, C, "T-1", src, {"passed": False})                  # verify keçməyib → baxışa verilmir
    r = lifecycle.submit_version(ops, C, "T-1", src, {"passed": True})
    assert r["status"] == "PENDING_REVIEW" and r["version"] == 1 and lifecycle.review_list(C)[0]["video_id"] == "T-1"
    with pytest.raises(df.FlowError, match="təkrar montaj"):
        lifecycle.submit_version(ops, C, "T-1", src, {"passed": True})                   # səbəbsiz təkrar montaj yoxdur
    lifecycle.request_revision(ops, C, "T-1", "son söz kəsilir", "user")
    m = workspace.load(C, lifecycle.MONTAGE_FOLDERS, {})["2026-12-03"]
    v1 = workspace.load(C, lifecycle.APPROVALS, {})["videos"]["T-1"]["versions"][0]["file_id"]
    assert ops.items[v1]["parents"] == [m["revising"]]                                   # köhnə versiya «Düzəliş edilən»-də tarixçə kimi qalır
    r2 = lifecycle.submit_version(ops, C, "T-1", src, {"passed": True})
    assert r2["version"] == 2 and ops.items[v1]["name"].endswith("_v1.mp4")
    for bad in ({"approved_by": "auto", "confirmation": "ok"}, {"approved_by": "user", "confirmation": " "}, {"approved_by": "dispatcher", "confirmation": "ok"}):
        with pytest.raises(df.FlowError, match="istifadəçinin"):
            lifecycle.approve(ops, C, "all", **bad)
    res = lifecycle.approve(ops, C, "all", approved_by="Aynur", confirmation="hamısını təsdiqləyirəm")
    assert res == {"approved": ["T-1"], "sent_to_client": False, "published": False}
    v2 = workspace.load(C, lifecycle.APPROVALS, {})["videos"]["T-1"]
    assert v2["status"] == "APPROVED" and len(v2["versions"]) == 2 and v2["feedback"][0]["note"] == "son söz kəsilir"
    assert ops.items[v2["versions"][1]["file_id"]]["parents"] == [m["approved"]] and ops.items[v1]["parents"] == [m["revising"]]
    with pytest.raises(df.FlowError):
        lifecycle.approve(ops, C, ["T-1"], approved_by="Aynur", confirmation="yenə")     # artıq təsdiqlənib


def test_approval_blocked_if_drive_state_changed_and_is_all_or_nothing(env):
    ops, tmp = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a" * 25), vid("b" * 25)]
    lifecycle.scan(ops, now=NOW)
    src = tmp / "f.mp4"
    src.write_bytes(b"x")
    for t, s in (("T-1", "a"), ("T-2", "b")):
        df.enqueue(C, taskmodel.make(task_id=t, client=C, source_file_id=s * 25, origin="direct", by="user"))
        lifecycle.submit_version(ops, C, t, src, {"passed": True})
    led = workspace.load(C, lifecycle.APPROVALS, {})["videos"]
    ops.items[led["T-2"]["versions"][0]["file_id"]]["md5"] = "changed"                   # Drive-da fayl dəyişib
    with pytest.raises(df.FlowError, match="MD5"):
        lifecycle.approve(ops, C, "all", approved_by="Aynur", confirmation="hamısı")
    assert ops.moves == [] and workspace.load(C, lifecycle.APPROVALS, {})["videos"]["T-1"]["status"] == "PENDING_REVIEW"     # heç biri köçmədi
    assert lifecycle.approve(ops, C, ["T-1"], approved_by="Aynur", confirmation="yalnız birincisi")["approved"] == ["T-1"]     # tək-tək təsdiq


def test_wrong_source_and_behind_the_scenes(env):
    ops, tmp = env
    src = tmp / "f.mp4"
    src.write_bytes(b"x")
    df.enqueue(C, taskmodel.make(task_id="T-9", client=C, source_file_id="z" * 25, origin="direct", by="user"))
    with pytest.raises(df.FlowError, match="qeydiyyatlı"):
        lifecycle.submit_version(ops, C, "T-9", src, {"passed": True})
    r = lifecycle.behind_the_scenes(ops, C, "2026-12-03", src)
    m = workspace.load(C, lifecycle.MONTAGE_FOLDERS, {})["2026-12-03"]
    assert ops.items[r["id"]]["parents"] == [m["behind"]]


def test_safety_floor_blocks_send_publish_and_unapproved_move():
    for k in ("send_to_client", "social_publish", "approve_without_user"):
        assert k in pr.SAFETY_FLOOR
    import inspect

    from montaj.agency import dispatch
    assert "approve" not in inspect.getsource(dispatch) and "send_to_client" not in inspect.getsource(lifecycle).replace("sent_to_client", "")


def test_publish_checked_refuses_second_montage_of_same_source(env):
    from montaj.agency import dispatch
    ops, tmp = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a" * 25)]
    lifecycle.scan(ops, now=NOW)
    df.enqueue(C, taskmodel.make(task_id="T-1", client=C, source_file_id="a" * 25, origin="direct", by="user"))
    src = tmp / "f.mp4"
    src.write_bytes(b"x")
    lifecycle.submit_version(ops, C, "T-1", src, {"passed": True})
    meta = {"parents": ["SF1"], "size": "1", "md5Checksum": "m", "mimeType": "video/mp4", "modifiedTime": OLD, "createdTime": OLD}
    with pytest.raises(df.FlowError, match="artıq video hazırlanıb"):
        dispatch.publish_checked(C, {"task_id": "T-2", "client": C, "source_file_id": "a" * 25}, meta_fn=lambda i: meta, now=NOW)


def test_reopen_approved_video_keeps_history_and_requires_user(env):
    ops, tmp = env
    ops.shoots = [folder("Rəhimə Niyazlı – Çəkiliş 03.12.26")]
    ops.kids["SF1"] = [vid("a" * 25)]
    lifecycle.scan(ops, now=NOW)
    df.enqueue(C, taskmodel.make(task_id="T-1", client=C, source_file_id="a" * 25, origin="direct", by="user"))
    src = tmp / "f.mp4"
    src.write_bytes(b"x")
    lifecycle.submit_version(ops, C, "T-1", src, {"passed": True})
    with pytest.raises(df.FlowError, match="Təsdiqlənmiş"):
        lifecycle.reopen(ops, C, "T-1", "yenidən", "Aynur")                                  # hələ təsdiqlənməyib
    lifecycle.approve(ops, C, ["T-1"], approved_by="Aynur", confirmation="təsdiq")
    with pytest.raises(df.FlowError, match="istifadəçinin"):
        lifecycle.reopen(ops, C, "T-1", "yenidən", "auto")
    lifecycle.reopen(ops, C, "T-1", "musiqi dəyişsin", "Aynur", "CLIENT RULE")
    m = workspace.load(C, lifecycle.MONTAGE_FOLDERS, {})["2026-12-03"]
    v = workspace.load(C, lifecycle.APPROVALS, {})["videos"]["T-1"]
    assert v["status"] == "REVISING" and ops.items[v["versions"][0]["file_id"]]["parents"] == [m["revising"]]
    assert v["approvals"][0]["reopened_at"] and v["feedback"][-1]["reopened_from_approved"] and v["feedback"][-1]["category"] == "CLIENT RULE"
    assert lifecycle.submit_version(ops, C, "T-1", src, {"passed": True})["version"] == 2            # yeni versiya, köhnə qalır
    b = lifecycle.behind_the_scenes(ops, C, "2026-12-03", src, source_file_id="a" * 25, note="gülməli kadr")
    rec = workspace.load(C, lifecycle.APPROVALS, {})["behind"][0]
    assert b["original_audio"] and rec["original_audio"] and rec["source_file_id"] == "a" * 25 and ops.items[b["id"]]["parents"] == [m["behind"]]
