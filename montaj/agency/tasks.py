"""Montaj tapşırıqlarının aşkarı, səlahiyyət yoxlaması və təkrarın qarşısı (mərhələ 2).

Səlahiyyət (kim montaj tapşıra bilər):
  * Management departamenti (Daily Reports-da hesabat) — montaj tapşırıqlarını TƏYİN edir;
  * Strategy departamenti — yalnız kontent İSTİQAMƏTİNİ verir (tapşırıq təyin etmir);
  * istifadəçinin BİRBAŞA montaj tapşırığı — etibarlı göstəriş (Management təyinatı tələb olunmur; avtomatik növbə qaydalarını keçir).
  Təyinat və göstəriş yoxdursa namizəd icra olunmur → BLOCKED (səbəb: təyinat yoxdur).
İşlənmiş sayılma: yalnız son statusu COMPLETED / WAITING APPROVAL olan mənbə. BLOCKED / FAILED / PENDING / REVISION — işlənməmişdir,
maneə aradan qalxdıqda yenidən icra olunur. IN PROGRESS — aktivdir (təkrar başlamır; köhnələrsə insan qərarı).
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from montaj.agency import dna
from montaj.master.errorlib import slug

DONE_MARK = "✅"
DONE = {"COMPLETED", "WAITING APPROVAL"}
ACTIVE = {"IN PROGRESS"}
RETRY = {"BLOCKED", "FAILED", "PENDING", "REVISION"}
HERE = Path(__file__).resolve().parent
_ID = re.compile(r"[A-Za-z0-9_-]{25,}")
_STATUS = re.compile(r"\b(PENDING|IN PROGRESS|COMPLETED|WAITING APPROVAL|REVISION|BLOCKED|FAILED)\b")


def task_id(date: str, client: str, source_ids: list[str]) -> str:
    h = hashlib.sha1("|".join(sorted(source_ids)).encode()).hexdigest()[:6]
    return f"CP-{date.replace('-', '')}-{slug(client)[:18]}-{h}"


def _rows(text: str) -> list[str]:
    """Markdown cədvəl sətirləri (Drive-dan oxunan) və ya HTML <tr> blokları."""
    if "<tr" in text:
        return re.findall(r"<tr.*?</tr>", text, re.DOTALL)
    return [ln for ln in text.splitlines() if ln.count("|") >= 3]


def parse_rows(text: str) -> list[dict[str, Any]]:
    out = []
    for ln in _rows(text.replace("\\", "")):
        st = _STATUS.findall(ln)
        if not st:
            continue
        ids = {t for t in _ID.findall(ln) if not t.startswith("CP-") and not t.startswith("http")}
        out.append({"status": st[-1], "ids": ids, "line": ln})
    return out


def id_states(reports: list[tuple[str, str]]) -> dict[str, str]:
    """reports = [(tarix, mətn)…]; mənbə kodu → SON status (sonrakı tarix/sətir əvvəlkini əvəz edir)."""
    state: dict[str, str] = {}
    for _, text in sorted(reports, key=lambda x: x[0]):
        for r in parse_rows(text):
            for i in r["ids"]:
                state[i] = r["status"]
    return state


def file_state(fid: str, states: dict[str, str]) -> str:
    s = states.get(fid)
    if s in DONE:
        return "done"
    if s in ACTIVE:
        return "active"
    return "retry" if s in RETRY else "new"


def parse_assignments(text: str) -> list[dict[str, Any]]:
    """Management hesabatından Creative Production/Montaj tapşırıqları (icra olunmamış sətirlər).
    DİQQƏT: real Management hesabatı hələ yoxdur — format fərziyyədir, ilk real hesabatda yoxlanmalıdır."""
    names = list(dna.PROFILE_OF)
    out = []
    for r in parse_rows(text):
        if re.search(r"creative production|montaj", r["line"], re.IGNORECASE) and r["status"] not in DONE:
            who = [n for n in names if n.split(" — ")[0] in r["line"]]
            out.append({"client": who[0] if who else None, "ids": sorted(r["ids"]), "status": r["status"]})
    return out


def client_status() -> dict[str, dict[str, Any]]:
    return json.loads((HERE / "client_status.json").read_text(encoding="utf-8"))["clients"]


def folder_map() -> dict[str, dict[str, Any]]:
    d = json.loads((HERE / "folder_map.json").read_text(encoding="utf-8"))
    return {f["folder_id"]: f for f in d["folders"]}


def resolve_folder(fid: str, folders: dict[str, dict[str, Any]], names: list[str]) -> dict[str, Any]:
    """Qovluqdan yuxarı gedərək müştərini tapır: əvvəl TƏSDİQLƏNMİŞ xəritə (daimi), sonra ad uyğunluğu.
    ✅ işarəli hər hansı üst qovluq istifadəçinin 'tamamlandı' qeydidir (köçürmə icra EDİLMİR — yalnız oxunur)."""
    confirmed = folder_map()
    chain, cur, done = [], fid, False
    while cur in folders:
        chain.append(cur)
        done = done or DONE_MARK in folders[cur]["title"]
        cur = folders[cur].get("parent")
    for c in chain:  # alt qovluqdan yuxarı
        if c in confirmed:
            return {"client": confirmed[c]["client"], "how": "confirmed_map", "folder": folders[fid]["title"],
                    "user_marked_done": done, "candidates": [confirmed[c]["client"]]}
        cands = dna.find_clients(folders[c]["title"].replace(DONE_MARK, ""), names)
        if cands:
            return {"client": cands[0] if len(cands) == 1 else None, "how": "name_guess", "folder": folders[fid]["title"],
                    "user_marked_done": done, "candidates": cands}
    return {"client": None, "how": "none", "folder": folders.get(fid, {}).get("title", fid), "user_marked_done": done, "candidates": []}


def scan(files: list[dict[str, Any]], folders: dict[str, dict[str, Any]], names: list[str],
         reports: list[tuple[str, str]] | None = None, assignments: list[dict[str, Any]] | None = None,
         direct: list[str] | None = None) -> list[dict[str, Any]]:
    """files: Drive videoları (id, parentId, createdTime); folders: id → {title, parent}.
    direct: istifadəçinin birbaşa tapşırıq verdiyi müştəri adları. Qaytarır: qovluq üzrə namizədlər."""
    states = id_states(reports or [])
    cst = client_status()
    names = list(dict.fromkeys([*names, *cst]))  # registry-də olmayan köhnə müştərilər də tanınır (HOLD ilə)
    asg_clients = {a["client"] for a in (assignments or []) if a["client"]}
    asg_ids = {i for a in (assignments or []) for i in a["ids"]}
    by: dict[str, list[dict[str, Any]]] = {}
    for f in files:
        by.setdefault(f["parentId"], []).append(f)
    out = []
    for pid, fs in by.items():
        r = resolve_folder(pid, folders, names)
        c = r["client"]
        kinds = {f["id"]: file_state(f["id"], states) for f in fs}
        todo = [i for i, k in kinds.items() if k in ("new", "retry")]
        retry = [i for i, k in kinds.items() if k == "retry"]
        authority = ("user" if c and c in (direct or []) else
                     "management" if (c and c in asg_clients) or asg_ids & {f["id"] for f in fs} else "none")
        queue_ok = authority == "user" or (c is not None and cst.get(c, {}).get("auto_queue", True))
        if r["user_marked_done"]:
            st, why = "MARKED_DONE", "qovluq istifadəçi tərəfindən ✅ işarələnib (tamamlanma təsdiqi deyil)"
        elif not todo:
            st, why = "DUPLICATE", "bütün fayllar COMPLETED/WAITING APPROVAL/IN PROGRESS"
        elif c is None:
            st, why = "BLOCKED", "müştəri qeyri-müəyyən/tapılmadı: " + (", ".join(r["candidates"]) or "registry-də yoxdur")
        elif not queue_ok:
            st, why = "HOLD", cst[c]["reason"]
        elif authority == "none":
            st, why = "BLOCKED", "Management təyinatı və istifadəçi göstərişi yoxdur"
        else:
            st, why = "PENDING", f"icra olunabilər (səlahiyyət: {authority})" + ("; əvvəlki BLOCKED/FAILED yenidən icra" if retry else "")
        out.append({"folder_id": pid, "folder": r["folder"], "client": c, "client_candidates": r["candidates"], "how": r["how"],
                    "authority": authority, "status": st, "reason": why, "total": len(fs), "todo": len(todo), "retry": len(retry),
                    "todo_ids": todo, "newest": max(f["createdTime"] for f in fs)})
    return sorted(out, key=lambda x: x["newest"], reverse=True)
