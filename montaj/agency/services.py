"""AGENCY 2027 — dinamik xidmət idarəetməsi: Master Client Registry, paket qaydaları, əlavə xidmətlər, dəyişiklik tarixçəsi.

Vahid məlumat mənbəyi: `service_registry.json` (repo, kanonik) → Drive-da AGENCY 2027 qovluğuna 4 sənəd kimi dərc olunur (`registry_drive.py`).
Prinsiplər (kodla):
  * paket və qiymət AYRI parametrlərdir (qiymət = fərdi qiymət varsa o, yoxsa paketin qiyməti);
  * hər dəyişiklik `history`-yə YALNIZ ƏLAVƏ olunur; müştərinin ayı üzrə şərtləri `terms_for(client, "YYYY-MM")` tarixçəni təkrar oxuyub hesablayır —
    keçmiş aylara təsir edən dəyişiklik (effective_month < cari ay) rədd olunur, yəni əvvəlki ayların məlumatı dəyişmir;
  * müştəri öhdəlikləri (`commitments`) paket dəyişikliyi/dayandırma ilə AVTOMATİK ləğv olunmur;
  * paketdən kənar xidmət yalnız istifadəçinin açıq təsdiqi ilə (əlavə xidmət) aktivləşir;
  * mövcud client_id və Drive qovluq xəritəsi dəyişmir; yeni məlumat təxmin edilmir (bilinməyən = null);
  * heç nə silinmir.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path
from typing import Any

from montaj.agency import workspace
from montaj.master.errorlib import slug

STORE = Path(__file__).resolve().parent / "service_registry.json"
NON_USER = {"auto", "agent", "system", "automation", "dispatcher", "claude"}
ACTIVE, PAUSED, INACTIVE = "ACTIVE", "PAUSED", "INACTIVE"
SEGMENTS = ("CONTENT_PRODUCTION", "INDIVIDUAL", "INTERNAL", "INACTIVE")
KINDS = ("CLIENT_ADDED", "PACKAGE_CHANGED", "PRICE_SET", "ADDON_ON", "ADDON_OFF", "PAUSED", "RESUMED", "COMMITMENT_ADDED", "COMMITMENT_ENDED")


class ServiceError(Exception):
    pass


def store_path() -> Path:
    import os
    return Path(os.environ.get("MONTAJ_SERVICE_REGISTRY") or STORE)


def load() -> dict[str, Any]:
    return json.loads(store_path().read_text(encoding="utf-8"))


def save(d: dict[str, Any]) -> None:
    p = store_path()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(p)


def current_month(today: dt.date | None = None) -> str:
    return (today or dt.datetime.now(dt.timezone.utc).date()).strftime("%Y-%m")


def _month(m: str) -> str:
    try:
        dt.datetime.strptime(m, "%Y-%m").replace(tzinfo=dt.timezone.utc)
    except ValueError as e:
        raise ServiceError("ay YYYY-MM formatında olmalıdır") from e
    return m


def _user(by: str, confirmation: str | None = None) -> None:
    if not by.strip() or by.strip().casefold() in NON_USER:
        raise ServiceError("bu dəyişiklik yalnız istifadəçinin açıq təsdiqi ilə (by = istifadəçi)")
    if confirmation is not None and not confirmation.strip():
        raise ServiceError("istifadəçinin təsdiq sözləri (confirmation) məcburidir")


# ---------------------------------------------------------------- paketlər və şərtlər
def package_chain(d: dict[str, Any], code: str) -> list[str]:
    """Paketin özü və daxil etdiyi bütün alt paketlər (məs. BRAND → INSTAGRAM → CONTENT)."""
    out, todo = [], [code]
    while todo:
        c = todo.pop(0)
        if c in out:
            continue
        out.append(c)
        todo += d["packages"][c].get("includes_packages", [])
    return out


def package_services(d: dict[str, Any], code: str) -> list[str]:
    return [s for c in reversed(package_chain(d, code)) for s in d["packages"][c]["services"]]


def package_quota(d: dict[str, Any], code: str) -> dict[str, int]:
    q: dict[str, int] = {}
    for c in reversed(package_chain(d, code)):
        q.update(d["packages"][c].get("monthly_quota", {}))
    return q


def _apply(state: dict[str, Any], ev: dict[str, Any]) -> None:
    k, x = ev["kind"], ev["data"]
    if k == "CLIENT_ADDED":
        state.update(package=x.get("package"), price_override_azn=x.get("price_override_azn"), status=x.get("status", ACTIVE), segment=x["segment"])
    elif k == "PACKAGE_CHANGED":
        state["package"] = x["package"]
    elif k == "PRICE_SET":
        state["price_override_azn"] = x["price_override_azn"]
    elif k == "ADDON_ON":
        state["addons"] = sorted(set(state["addons"]) | {x["addon"]})
    elif k == "ADDON_OFF":
        state["addons"] = sorted(set(state["addons"]) - {x["addon"]})
    elif k == "PAUSED":
        state["status"] = PAUSED
    elif k == "RESUMED":
        state["status"] = ACTIVE
    elif k == "COMMITMENT_ADDED":
        state["commitments"] = [*state["commitments"], x["text"]]
    elif k == "COMMITMENT_ENDED":
        state["commitments"] = [c for c in state["commitments"] if c != x["text"]]


def terms_for(client: str, month: str, d: dict[str, Any] | None = None) -> dict[str, Any]:
    """Müştərinin verilmiş ay üzrə şərtləri — YALNIZ tarixçənin təkrar oxunması (effective_month ≤ ay). Keçmiş ay sonradan dəyişmir."""
    d = d or load()
    _month(month)
    if client not in d["clients"]:
        raise ServiceError(f"müştəri reyestrdə yoxdur: {client}")
    st: dict[str, Any] = {"package": None, "price_override_azn": None, "status": INACTIVE, "segment": None, "addons": [], "commitments": []}
    for ev in d["history"]:
        if ev["client"] == client and ev["effective_month"] <= month:
            _apply(st, ev)
    if st["segment"] is None:
        return {**st, "client": client, "month": month, "price_azn": None, "services": [], "quota": {}}
    pkg = d["packages"].get(st["package"]) if st["package"] else None
    price = st["price_override_azn"] if st["price_override_azn"] is not None else (pkg["price_azn"] if pkg else None)
    return {**st, "client": client, "month": month, "price_azn": price, "price_source": "custom" if st["price_override_azn"] is not None else ("package" if pkg else None),
            "services": package_services(d, st["package"]) if pkg else [], "quota": package_quota(d, st["package"]) if pkg else {}}


def is_service_allowed(client: str, service: str, month: str | None = None, d: dict[str, Any] | None = None) -> tuple[bool, str]:
    """Xidmət paketə daxildirmi və ya təsdiqlənmiş əlavə xidmətdirmi? Paketdən kənar xidmət icazəsiz verilmir."""
    d = d or load()
    t = terms_for(client, month or current_month(), d)
    service = next((k for k, a in d["addons"].items() if service in (k, a["name"])), service)        # ad və ya id ilə
    if t["status"] != ACTIVE:
        return False, f"müştəri statusu {t['status']}"
    if service in t["addons"]:
        return True, "təsdiqlənmiş əlavə xidmət"
    if service in t["services"]:
        return True, "paketə daxildir"
    if service in d["addons"]:
        return False, "paketə daxil deyil — əlavə xidmət kimi istifadəçi təsdiqi lazımdır"
    if any(service in pk["services"] for pk in d["packages"].values()):
        return False, "bu xidmət müştərinin paketinə daxil deyil (yüksək paketin xidmətidir) — paket dəyişikliyi istifadəçi təsdiqi ilə"
    return False, "naməlum xidmət"


# ---------------------------------------------------------------- dinamik idarəetmə (hamısı tarixçəyə əlavə olunur)
def _event(d: dict[str, Any], client: str, kind: str, data: dict[str, Any], *, by: str, effective_month: str | None, note: str = "") -> dict[str, Any]:
    if kind not in KINDS:
        raise ServiceError("naməlum dəyişiklik növü")
    em = _month(effective_month or current_month())
    if em < current_month():
        raise ServiceError("keçmiş ayların məlumatı dəyişdirilmir (effective_month ≥ cari ay olmalıdır)")
    ev = {"seq": len(d["history"]) + 1, "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "actor": by, "client": client, "kind": kind, "effective_month": em,
          "data": data, "note": note, "before": {k: v for k, v in terms_for(client, em, d).items() if k in ("package", "price_azn", "status", "addons")} if client in d["clients"] and kind != "CLIENT_ADDED" else None}
    d["history"].append(ev)
    if client in d["clients"]:
        d["clients"][client]["current"] = {k: v for k, v in terms_for(client, "9999-12", d).items() if k in ("package", "price_override_azn", "status", "addons", "commitments", "segment")}
    return ev


def add_client(name: str, *, segment: str, package: str | None, by: str, client_id: str | None = None, price_override_azn: int | None = None,
               effective_month: str | None = None, note: str = "", links: dict[str, Any] | None = None) -> dict[str, Any]:
    d = load()
    _user(by)
    if name in d["clients"]:
        raise ServiceError("bu müştəri artıq reyestrdədir")
    if segment not in SEGMENTS:
        raise ServiceError("segment: " + ", ".join(SEGMENTS))
    if package is not None and package not in d["packages"]:
        raise ServiceError("naməlum paket")
    d["clients"][name] = {"client_id": client_id, "links": links or {}, "note": note}
    ev = _event(d, name, "CLIENT_ADDED", {"segment": segment, "package": package, "price_override_azn": price_override_azn,
                                          "status": ACTIVE if segment != "INACTIVE" else INACTIVE}, by=by, effective_month=effective_month, note=note)
    save(d)
    return ev


def change_package(client: str, package: str, *, by: str, confirmation: str, effective_month: str | None = None, note: str = "") -> dict[str, Any]:
    d = load()
    _user(by, confirmation)
    if package not in d["packages"]:
        raise ServiceError("naməlum paket")
    ev = _event(d, client, "PACKAGE_CHANGED", {"package": package, "confirmation": confirmation}, by=by, effective_month=effective_month, note=note)
    save(d)
    return {**ev, "commitments_kept": terms_for(client, "9999-12", d)["commitments"]}


def set_price(client: str, amount_azn: int | None, *, by: str, confirmation: str, effective_month: str | None = None, note: str = "") -> dict[str, Any]:
    """Fərdi qiymət (paketdən AYRI). None = fərdi qiyməti götür, paket qiymətinə qayıt."""
    d = load()
    _user(by, confirmation)
    if amount_azn is not None and (not isinstance(amount_azn, int) or amount_azn < 0):
        raise ServiceError("qiymət müsbət tam AZN olmalıdır")
    ev = _event(d, client, "PRICE_SET", {"price_override_azn": amount_azn, "confirmation": confirmation}, by=by, effective_month=effective_month, note=note)
    save(d)
    return ev


def set_addon(client: str, addon: str, on: bool, *, by: str, confirmation: str, effective_month: str | None = None, note: str = "") -> dict[str, Any]:
    d = load()
    _user(by, confirmation)
    if addon not in d["addons"]:
        raise ServiceError("naməlum əlavə xidmət")
    t = terms_for(client, effective_month or current_month(), d)
    if on and t["status"] != ACTIVE:
        raise ServiceError("əlavə xidmət yalnız aktiv müştəri üçün")
    if on and addon in t["addons"]:
        raise ServiceError("bu əlavə xidmət artıq aktivdir")
    ev = _event(d, client, "ADDON_ON" if on else "ADDON_OFF", {"addon": addon, "confirmation": confirmation}, by=by, effective_month=effective_month, note=note)
    save(d)
    return ev


def pause(client: str, *, by: str, confirmation: str, effective_month: str | None = None, note: str = "") -> dict[str, Any]:
    d = load()
    _user(by, confirmation)
    if terms_for(client, effective_month or current_month(), d)["status"] != ACTIVE:
        raise ServiceError("yalnız ACTIVE müştəri dayandırıla bilər")
    ev = _event(d, client, "PAUSED", {"confirmation": confirmation}, by=by, effective_month=effective_month, note=note)
    save(d)
    return {**ev, "commitments_kept": terms_for(client, "9999-12", d)["commitments"]}


def resume(client: str, *, by: str, confirmation: str, effective_month: str | None = None, note: str = "") -> dict[str, Any]:
    d = load()
    _user(by, confirmation)
    if terms_for(client, effective_month or current_month(), d)["status"] != PAUSED:
        raise ServiceError("yalnız PAUSED müştəri yenidən aktivləşdirilir")
    ev = _event(d, client, "RESUMED", {"confirmation": confirmation}, by=by, effective_month=effective_month, note=note)
    save(d)
    return ev


def add_commitment(client: str, text: str, *, by: str, note: str = "") -> dict[str, Any]:
    d = load()
    _user(by)
    ev = _event(d, client, "COMMITMENT_ADDED", {"text": text}, by=by, effective_month=None, note=note)
    save(d)
    return ev


def end_commitment(client: str, text: str, *, by: str, confirmation: str) -> dict[str, Any]:
    """Öhdəlik YALNIZ istifadəçinin açıq sözləri ilə bitir; paket/dayandırma əməliyyatları onu ləğv etmir."""
    d = load()
    _user(by, confirmation)
    if text not in terms_for(client, "9999-12", d)["commitments"]:
        raise ServiceError("belə aktiv öhdəlik yoxdur")
    ev = _event(d, client, "COMMITMENT_ENDED", {"text": text, "confirmation": confirmation}, by=by, effective_month=None)
    save(d)
    return ev


# ---------------------------------------------------------------- iş sahəsi (workspace) ilə bağlılıq — mövcud client_id/slug dəyişmir
def provision_workspace(client: str, *, session: dict[str, Any] | None = None) -> dict[str, Any]:
    """Müştəri `clients.json`-da yoxdursa MİNİMAL qeyd əlavə edir (append-only); mövcud client_id/xəritələrə toxunmur. Sessiya yalnız verilərsə, UNVERIFIED kimi."""
    reg_path = workspace.ROOT / "clients.json"
    raw = json.loads(reg_path.read_text(encoding="utf-8"))
    d = load()
    if client in raw["clients"]:
        return {"added": False, "client_id": raw["clients"][client]["client_id"]}
    cid = d["clients"].get(client, {}).get("client_id")
    if not cid:
        raise ServiceError("bu müştərinin client_id-si reyestrdə yoxdur")
    s = slug(client)
    raw["clients"][client] = {"client_id": cid, "slug": s, "profile": s, "memory": f"montaj/client_memory/{s}.json",
                              "session_id": (session or {}).get("session_id"), "session_title": (session or {}).get("session_title"),
                              "link_status": "UNVERIFIED — TƏSDİQ GÖZLƏNİLİR" if session else None,
                              "link_note": (session or {}).get("note", "")}
    reg_path.write_text(json.dumps(raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"added": True, "client_id": cid}


def verify_integrity(d: dict[str, Any] | None = None) -> list[str]:
    """Tarixçə ardıcıllığı, cache == təkrar oxuma, paket zənciri, unikal client_id. Pozuntuların siyahısı (boş = sağlam)."""
    d = d or load()
    bad = []
    if [e["seq"] for e in d["history"]] != list(range(1, len(d["history"]) + 1)):
        bad.append("history seq pozulub")
    ids = [c["client_id"] for c in d["clients"].values() if c.get("client_id")]
    if len(ids) != len(set(ids)):
        bad.append("client_id təkrarlanır")
    for name, c in d["clients"].items():
        t = terms_for(name, "9999-12", d)
        if c.get("current") != {k: t[k] for k in ("package", "price_override_azn", "status", "addons", "commitments", "segment")}:
            bad.append(f"{name}: cache tarixçə ilə uyğun deyil")
    for code in d["packages"]:
        package_chain(d, code)
    return bad
