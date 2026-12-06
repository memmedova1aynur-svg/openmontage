"""Dispetçerin minimum icazə sahəsi. İcazəli əməliyyatlar və qovluqlar sabitdir; qadağan olunmuşlar heç vaxt icra olunmur.

İcazəli: təsdiqlənmiş müştərinin mənbə fayllarını oxumaq, müvafiq montaj nəticələrini yaratmaq (yalnız bu müştərinin qeydiyyatlı qovluqlarında),
icazəli tapşırığı yazmaq/iddia etmək/nəticə qeyd etmək, reyestr sənədlərini OXUMAQ.
Qadağan: fayl silmə, xarici paylaşım, sosial paylaşım, müştəriyə göndərmə, istifadəçi adından təsdiq, reyestr yazma, bütün Drive-a nəzarətsiz yazma.
OAuth: drive.readonly + drive.file (drive.file yalnız tətbiqin özü yaratdığı fayl/qovluqlara yazır — bütün Drive-a yazma YOXDUR).
"""

from __future__ import annotations

from typing import Any

from montaj.agency import drive_flow as df
from montaj.agency import intake, workspace

ALLOWED = {"read_source", "read_registry", "create_montage_folder", "upload_montage_version", "publish_task", "claim_task", "post_result"}
FORBIDDEN = {"delete_file", "share_external", "social_publish", "send_to_client", "approve_as_user", "write_registry", "write_unscoped"}
WRITE_OPS = {"create_montage_folder", "upload_montage_version", "publish_task", "claim_task", "post_result"}
OAUTH_SCOPES = ("drive.readonly", "drive.file")


class ScopeError(df.FlowError):
    pass


def _client_folders(client: str) -> set[str]:
    c = workspace.canonical(client) or client
    fl = workspace.load(c, df.FOLDERS, {})
    ids = {fl.get("delivery"), fl.get("exchange")}
    mf = workspace.load(c, "montage_folders.json", {})
    for m in mf.values():
        ids |= {v for k, v in m.items() if k in ("folder_id", "pending", "revising", "approved", "behind")}
    return {i for i in ids if i}


def check(op: str, client: str | None = None, folder_id: str | None = None) -> dict[str, Any]:
    if op in FORBIDDEN:
        raise ScopeError(f"«{op}» dispetçer üçün qadağandır")
    if op not in ALLOWED:
        raise ScopeError(f"naməlum əməliyyat «{op}» — icazə yoxdur")
    if op in WRITE_OPS:
        if not client or not folder_id:
            raise ScopeError("yazma əməliyyatı müştəri və hədəf qovluq göstərməlidir")
        if folder_id == intake.folder_id():
            raise ScopeError("«Yeni çəkilişlər» giriş qovluğu OXUNUR, ora yazılmır")
        if folder_id not in _client_folders(client):
            raise ScopeError("hədəf qovluq bu müştərinin qeydiyyatlı qovluqlarından biri deyil")
    return {"ok": True, "op": op}
