"""identity: çəkiliş identifikasiyası — client_id + tarix + qovluq ID + fayl ID-ləri; ad oxşarlığı yox; köhnə çəkilişlər avtomatik yola düşmür."""

import datetime as dt

import pytest

from montaj.agency import identity, workspace

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.timezone.utc)
SEIDE_FOLDER = "1P8DegbANhE7eY5uO12gft-odd7F8FWFk"      # folder_map: Səidə Əliyeva
AYNUR_FOLDER = "1S-CnA8fCuct8EeqAUK2wHFKgPBAOyos8"      # folder_map: Aynur Həkimova


@pytest.fixture(autouse=True)
def ws(monkeypatch, tmp_path):
    monkeypatch.setenv("MONTAJ_WORKSPACES_DIR", str(tmp_path))


def files(*ids):
    return [{"id": i, "name": f"clip_{i}.mp4"} for i in ids]


def meta(folder, *, size="1000", md5="abc", modified="2026-12-10T10:00:00Z"):
    return {"parents": [folder], "size": size, "md5Checksum": md5, "mimeType": "video/mp4", "modifiedTime": modified, "createdTime": modified}


def test_shoot_id_is_built_from_ids_not_names():
    r = identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("f1", "f2"), "user")
    assert r["registered"] and r["shoot_id"].startswith("SH-CL-aynur-hekimova-20261205-") and r["auto_eligible"] is True
    again = identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("f2", "f1"), "user")
    assert again["registered"] is False and again["shoot_id"] == r["shoot_id"]       # sıra/təkrar qeydiyyat eyni ID


def test_old_november_shoot_is_never_auto_eligible_even_if_uploaded_later():
    r = identity.register("Səidə Əliyeva", "2026-11-29", SEIDE_FOLDER, files("s1"), "user")
    assert r["auto_eligible"] is False
    ok, why = identity.check_task("Səidə Əliyeva", {"client": "Səidə Əliyeva", "source_file_id": "s1"}, meta(SEIDE_FOLDER), NOW)
    assert not ok and "ARCHIVE" in why


def test_folder_confirmed_for_another_client_rejected():
    with pytest.raises(identity.IdentityError, match="təsdiqlənib"):
        identity.register("Aynur Həkimova", "2026-12-05", SEIDE_FOLDER, files("x1"), "user")


def test_same_file_cannot_belong_to_two_clients_or_shoots():
    identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("dup"), "user")
    with pytest.raises(identity.IdentityError, match="artıq başqa çəkilişə"):
        identity.register("Xalidə Baycan", "2026-12-05", "XF", files("dup"), "user")
    with pytest.raises(identity.IdentityError, match="artıq başqa çəkilişə"):
        identity.register("Aynur Həkimova", "2026-12-06", AYNUR_FOLDER, files("dup"), "user")


def test_unknown_client_missing_approver_bad_date_rejected():
    with pytest.raises(identity.IdentityError):
        identity.register("Yoxdur Adam", "2026-12-05", "F", files("a"), "user")
    with pytest.raises(identity.IdentityError, match="təsdiqlədiyi"):
        identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("a"), " ")
    with pytest.raises(identity.IdentityError, match="YYYY-MM-DD"):
        identity.register("Aynur Həkimova", "05.12.2026", AYNUR_FOLDER, files("a"), "user")


def test_wrong_client_and_name_lookalike_rejected():
    identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("a1"), "user")
    ok, why = identity.check_task("Xalidə Baycan", {"client": "Xalidə Baycan", "source_file_id": "a1"}, meta(AYNUR_FOLDER), NOW)
    assert not ok and "yanlış müştəri" in why
    ok, why = identity.check_task("Aynur Həkimova", {"client": "Aynur Həkimova", "source_file_id": "clip_a1_COPY"}, meta(AYNUR_FOLDER), NOW)
    assert not ok and "qeydiyyatlı" in why                                             # ad/ID oxşarlığı sayılmır
    ok, why = identity.check_task("Aynur Həkimova", {"client": "Xalidə Baycan", "source_file_id": "a1"}, meta(AYNUR_FOLDER), NOW)
    assert not ok and "müştərisi uyğun gəlmir" in why


def test_partial_upload_missing_md5_and_wrong_parent_rejected():
    identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("a1"), "user")
    t = {"client": "Aynur Həkimova", "source_file_id": "a1"}
    assert identity.check_task("Aynur Həkimova", t, meta(AYNUR_FOLDER), NOW) == (True, "ok")
    assert not identity.check_task("Aynur Həkimova", t, meta(AYNUR_FOLDER, modified="2026-12-10T11:50:00Z"), NOW)[0]     # 10 dəq əvvəl dəyişib
    assert not identity.check_task("Aynur Həkimova", t, meta(AYNUR_FOLDER, md5=""), NOW)[0]
    assert not identity.check_task("Aynur Həkimova", t, meta(AYNUR_FOLDER, size="0"), NOW)[0]
    ok, why = identity.check_task("Aynur Həkimova", t, meta("OTHER-FOLDER"), NOW)
    assert not ok and "yanlış mənbə" in why
    assert not identity.check_task("Aynur Həkimova", t, None, NOW)[0]


def test_publish_checked_blocks_old_wrong_client_and_partial_before_drive(monkeypatch):
    from montaj.agency import dispatch
    from montaj.agency import drive_exchange as dx
    from montaj.agency import drive_flow as df

    published = []
    monkeypatch.setattr(dx, "publish_task", lambda c, t: published.append(t) or {"published": True})
    for cl in ("Aynur Həkimova", "Səidə Əliyeva", "Xalidə Baycan"):
        workspace.save(cl, df.FOLDERS, {"delivery": "D-" + cl, "exchange": "EX-" + cl})              # scope: hədəf qeydiyyatlı _exchange olmalıdır
    identity.register("Aynur Həkimova", "2026-12-05", AYNUR_FOLDER, files("new1"), "user")
    identity.register("Səidə Əliyeva", "2026-11-29", SEIDE_FOLDER, files("old1"), "user")
    good = {"task_id": "T1", "client": "Aynur Həkimova", "source_file_id": "new1"}
    assert dispatch.publish_checked("Aynur Həkimova", good, meta_fn=lambda i: meta(AYNUR_FOLDER), now=NOW)["published"]
    for client, task, m in (("Səidə Əliyeva", {"task_id": "T2", "client": "Səidə Əliyeva", "source_file_id": "old1"}, meta(SEIDE_FOLDER)),         # noyabr çəkilişi
                            ("Xalidə Baycan", {"task_id": "T3", "client": "Xalidə Baycan", "source_file_id": "new1"}, meta(AYNUR_FOLDER)),      # yanlış müştəri
                            ("Aynur Həkimova", {"task_id": "T4", "client": "Aynur Həkimova", "source_file_id": "new1"}, meta(AYNUR_FOLDER, modified="2026-12-10T11:55:00Z")),  # yarımçıq
                            ("Aynur Həkimova", {"task_id": "T5", "client": "Aynur Həkimova", "source_file_id": "unknown"}, meta(AYNUR_FOLDER))):  # qeydiyyatsız
        with pytest.raises(df.FlowError, match="növbəyə qoyulmadı"):
            dispatch.publish_checked(client, task, meta_fn=lambda i, m=m: m, now=NOW)
    assert [t["task_id"] for t in published] == ["T1"]
