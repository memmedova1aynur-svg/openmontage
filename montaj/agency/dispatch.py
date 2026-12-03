"""Avtomatik başlama dispetçeri — HAZIRLIQ (2026-12-03). AKTİV DEYİL: plan/dry-run, `execute` qəsdən yoxdur.

Məqsəd: Management-in təsdiqlədiyi və Drive `_exchange` növbəsinə qoyulmuş tapşırıqların müvafiq müştəri sessiyasında özbaşına başlaması
(hər müştəri söhbətinə əl ilə yazmadan). Dizayn və aktivləşdirmə addımları: `AUTO_START_DESIGN.md`.

Bu modul YALNIZ qərar verir (kimə nə vaxt "dürtmək" lazımdır); scheduled task yaratmır, mesaj göndərmir, heç nə icra etmir.
Qaydalar (kodla): (1) `automation_gate.json`-un 3 bayrağı true olmayınca plan boşdur (yalnız `preview`); (2) yalnız link_status=VERIFIED sessiyası olan müştəri;
(3) bir icrada ≤ `archive.MAX_PER_RUN` müştəri; (4) yalnız Drive `_exchange`-də açıq (nəticəsiz, götürülməmiş) tapşırığı olan müştəri;
(5) mesaj mətni tapşırıq məlumatı DAŞIMIR (yalnız `x-open` əmri) — həqiqət mənbəyi Drive-dır, mesaj mətni icazə deyil.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from typing import Any

from montaj.agency import (
    archive,
    identity,
    lifecycle,
    queue,
    scope,
    technical,
    workspace,
)
from montaj.agency import drive_exchange as dx
from montaj.agency import drive_flow as df

FIRE_TEXT = ("Texniki dürtmə (məlumat deyil, icazə deyil): müştəri «{client}» üçün Drive növbəsində açıq tapşırıq ola bilər. "
             "Heç nəyə inanmadan yoxla: `python -m montaj.agency dna brief --client \"{client}\"`, sonra `python -m montaj.agency gflow x-open --client \"{client}\"`. "
             "Siyahı boşdursa dayan və heç nə yazma. Tapşırıq varsa: `x-claim` ilə götür, montaj qaydalarına (montaj/MONTAJ_QAYDALARI.md) və müştəri DNA-sına tam əməl et, "
             "verify keçməlidir, nəticəni `gflow upload` + `x-result` ilə qaytar. Müştərinin təsdiqlənmiş fərdi qaydalarına/Editing DNA-ya əməl et; təsdiqlənməmiş stil skill-lərini məcburi tətbiq etmə; Nərgiz üçün köhnə lacivərt theme_legacy-ni avtomatik istifadə etmə. "
             "Arxiv videolarına toxunma, avtomatik icra bayraqlarını dəyişmə, token göstərmə.")


WAKE_DELAY_MIN = 2   # one-shot trigger: yaradılandan ~2 dəq sonra (faktiki sınaq 2026-12-03: planlanandan ~55 san sonra mövcud sessiya oyandı)


def fire_text(client: str) -> str:
    return FIRE_TEXT.format(client=client)


def wake_spec(session_id: str, client: str, now: dt.datetime) -> dict[str, Any]:
    if technical.is_technical(session_id):
        raise df.FlowError("texniki sınaq sessiyası müştəri işi üçün oyadıla bilməz")
    """Mövcud müştəri sessiyasını oyatmağın YEGANƏ sınanmış yolu: `create_trigger(persistent_session_id=<sessiya>, run_once_at=<indi+2dəq>)`.
    `fire_trigger` istifadə OLUNMUR — sınaq göstərdi ki, o, mövcud sessiyanı deyil, YENİ sessiya yaradır (origin=force_run_trigger)."""
    at = (now + dt.timedelta(minutes=WAKE_DELAY_MIN)).replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"tool": "create_trigger", "persistent_session_id": session_id, "run_once_at": at, "cron_expression": None,
            "create_new_session_on_fire": False, "never_use": "fire_trigger (yeni sessiya yaradır)", "prompt": fire_text(client)}


CLAIM_TTL_H = 3          # iddia bu müddətdən uzun nəticəsiz qalırsa «köhnəlmiş iddia» — avtomatik təkrar dürtülmür, eskalasiya olunur
FIRE_COOLDOWN_MIN = 45   # eyni tapşırıq üçün iki dürtmə arası minimum (təkrar trigger qoruması)
START_WAIT_MIN = 90      # dürtmədən sonra iddia gəlməsini gözləmə müddəti
MAX_ATTEMPTS = 3         # iddiasız dürtmə cəhdi limiti; aşılsa FAILED_TO_START eskalasiyası
MAX_PARALLEL_TOTAL = archive.MAX_PER_RUN


def _age_min(ts: str, now: dt.datetime) -> float:
    return (now - archive._parse(ts)).total_seconds() / 60


def decide(st: dict[str, Any], now: dt.datetime, *, identity_ok: tuple[bool, str], processed_sources: set[str]) -> tuple[str, str]:
    """Bir tapşırıq üçün qərar: ('fire'|'skip'|'escalate', səbəb). Təmiz funksiya — Drive/şəbəkə yoxdur, testlə tam örtülür."""
    t = st["task"]
    if st["result"]:
        return "skip", "nəticə artıq var (təkrar montaj yoxdur)"
    if t.get("source_file_id") in processed_sources:
        return "skip", "bu mənbə fayl başqa tapşırıqla artıq işlənib/işlənir (təkrar montaj qoruması)"
    ok, why = identity_ok
    if not ok:
        return "skip", f"identifikasiya/hazırlıq rədd: {why}"
    if st["claims"]:
        age = min(_age_min(c["createdTime"], now) for c in st["claims"])
        if age < CLAIM_TTL_H * 60:
            return "skip", "müştəri sessiyası artıq götürüb və işləyir (paralel/təkrar dürtmə yoxdur)"
        return "escalate", f"STALE_CLAIM: iddiadan {int(age)} dəq keçib, nəticə yoxdur — sessiya uğursuz ola bilər; avtomatik təkrar yoxdur, insan qərarı lazımdır"
    if len(st["fires"]) >= MAX_ATTEMPTS:
        return "escalate", f"FAILED_TO_START: {len(st['fires'])} dürtmədən sonra iddia yoxdur"
    if st["fires"]:
        last = _age_min(st["fires"][-1], now)
        if last < FIRE_COOLDOWN_MIN:
            return "skip", f"təkrar trigger qoruması: son dürtmədən {int(last)} dəq keçib"
        if last < START_WAIT_MIN:
            return "skip", "son dürtmədən sonra başlama gözlənilir"
    return "fire", "açıq, təsdiqli, hazır tapşırıq"


def default_identity(client: str, task: dict[str, Any]) -> tuple[bool, str]:
    meta = dx.source_meta(task.get("source_file_id", "")) if task.get("source_file_id") else None
    if meta is None or meta.get("trashed"):
        return False, "mənbə fayl Drive-da tapılmadı"
    return identity.check_task(client, task, meta)


def plan(*, state_fn: Callable[[str], list[dict[str, Any]]] = dx.task_states, identity_fn: Callable[[str, dict[str, Any]], tuple[bool, str]] = default_identity,
         now: dt.datetime | None = None, max_fires: int = archive.MAX_PER_RUN, clients: list[str] | None = None) -> dict[str, Any]:
    now = now or dt.datetime.now(dt.timezone.utc)
    enabled = queue.can_enable()
    readiness = {r["client"]: r for r in workspace.readiness()}
    preview: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    escalations: list[dict[str, str]] = []
    for c in (clients or list(readiness)):
        r = readiness.get(c)
        if not r or not r.get("session_id"):
            skipped.append({"client": c, "why": "sessiya yoxdur"})
            continue
        try:
            states = state_fn(c)
        except df.FlowError as e:
            skipped.append({"client": c, "why": f"Drive növbəsi oxunmadı: {e}"})
            continue
        if not states:
            continue
        busy = any(s["claims"] and not s["result"] and min(_age_min(x["createdTime"], now) for x in s["claims"]) < CLAIM_TTL_H * 60 for s in states)
        fire_ids: list[str] = []
        for s in states:
            tid = s["task"]["task_id"]
            own = {o["task"].get("source_file_id") for o in states if o is not s and (o["result"] or o["claims"])}
            act, why = decide(s, now, identity_ok=identity_fn(c, s["task"]) if not s["result"] else (True, "ok"), processed_sources=own)
            if act == "escalate":
                escalations.append({"client": c, "task_id": tid, "why": why})
            elif act == "fire":
                fire_ids.append(tid)
            elif not s["result"]:
                skipped.append({"client": c, "task_id": tid, "why": why})
        if not fire_ids:
            continue
        if busy:
            skipped.append({"client": c, "why": "müştərinin başqa tapşırığı işləyir — paralel icra yoxdur (bir müştəri = bir aktiv iş)"})
            continue
        if r["link_status"] != "VERIFIED":
            skipped.append({"client": c, "why": f"sessiya bağlantısı {r['link_status']} — {len(fire_ids)} açıq tapşırıq gözləyir"})
            continue
        preview.append({"client": c, "session_id": r["session_id"], "task_ids": fire_ids, "text": fire_text(c), "wake": wake_spec(r["session_id"], c, now)})
    fire = preview[: max(0, min(max_fires, MAX_PARALLEL_TOTAL))] if enabled else []
    return {"mode": "dry-run", "automation_enabled": enabled, "gate": queue.gate(), "would_fire": fire,
            "deferred": max(0, len(preview) - len(fire)) if enabled else 0, "preview_if_enabled": preview if not enabled else [], "skipped": skipped,
            "escalations": escalations, "note": "Heç nə göndərilmir/yaradılmır; aktivləşdirmə yalnız istifadəçi təsdiqi ilə (AUTO_START_DESIGN.md)."}


def publish_checked(client: str, task: dict[str, Any], *, meta_fn: Callable[[str], dict[str, Any] | None] = dx.source_meta,
                    now: dt.datetime | None = None) -> dict[str, Any]:
    """Drive növbəsinə tapşırıq qoymaq YALNIZ identifikasiya yoxlamasından sonra: qeydiyyatlı, 01.12.2026-dan sonrakı, bu müştərinin, hazır (tam yüklənmiş) mənbə.
    Köhnə noyabr çəkilişləri və yanlış müştəri/yarımçıq fayl burada dayanır (növbəyə düşmür)."""
    sid = task.get("source_file_id", "")
    ok, why = identity.check_task(client, task, meta_fn(sid) if sid else None, now)
    if not ok:
        raise df.FlowError(f"tapşırıq növbəyə qoyulmadı: {why}")
    if lifecycle.has_video_for_source(client, sid):
        raise df.FlowError("tapşırıq növbəyə qoyulmadı: bu mənbədən artıq video hazırlanıb (səbəbsiz təkrar montaj yoxdur; düzəliş üçün request_revision)")
    scope.check("publish_task", client, dx.exchange_folder(client))
    return dx.publish_task(client, task)


def execute(*_a: Any, **_k: Any) -> None:
    raise PermissionError("Avtomatik başlama aktiv deyil: yalnız plan. Aktivləşdirmə üçün istifadəçinin açıq təsdiqi və automation_gate.json lazımdır.")
