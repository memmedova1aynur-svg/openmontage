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
_STATUS = re.compile(r"(ARCHIVE — UNVERIFIED|\bPENDING\b|\bIN PROGRESS\b|\bCOMPLETED\b|\bWAITING APPROVAL\b|\bREVISION\b|\bBLOCKED\b|\bFAILED\b)")


def task_id(date: str, client: str, source_ids: list[str]) -> str:
    from montaj.agency.names import canonical

    client = canonical(client) or client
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
            approved = bool(re.search(r"\bAPPROVED\b|təsdiqlənmiş|təsdiqli", r["line"], re.IGNORECASE))
            out.append({"client": who[0] if who else None, "ids": sorted(r["ids"]), "status": r["status"], "approved": approved})
    return out


def default_evidence_texts() -> dict[str, str]:
    """Əvvəl montaj izi axtarılan mənbələr: müştəri yaddaşı, profil history, montaj qeydləri (pilot hazırlıq faylları istisna)."""
    from montaj.agency import clientmem, records

    out: dict[str, str] = {}
    for f in sorted(clientmem.root().glob("*.json")):
        if not f.name.startswith("_"):
            out[f"client_memory/{f.name}"] = f.read_text(encoding="utf-8")
    for f in sorted(dna.EXPERTS.glob("*.json")):
        out[f"profil/{f.name}"] = json.dumps(json.loads(f.read_text(encoding="utf-8")).get("history") or [], ensure_ascii=False)
    out["montage_records"] = json.dumps(records.load(), ensure_ascii=False)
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
         direct_ids: list[str] | None = None, now: Any = None, memory_edited: set[str] | None = None,
         evidence_texts: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Qovluq üzrə təsnifat (arxiv siyasəti — archive.py). İCAZƏ yalnız KONKRET FAYL ID-ləri ilə verilir:
    direct_ids (istifadəçinin birbaşa tapşırığı) və ya Management-in TƏSDİQLƏNMİŞ növbəsindəki ID-lər. Qovluq/müştəri adı icazə deyil.
    Qaytarır: qovluq üzrə say + icra oluna bilən fayllar (yalnız icazəli)."""
    from montaj.agency import archive

    states = id_states(reports or [])
    cst = client_status()
    names = list(dict.fromkeys([*names, *cst]))
    direct = set(direct_ids or [])
    managed = {i for a in (assignments or []) if a.get("approved") for i in a["ids"]}
    by: dict[str, list[dict[str, Any]]] = {}
    index: dict[tuple[str, str], list[str]] = {}
    for f in files:
        by.setdefault(f["parentId"], []).append(f)
        index.setdefault((f.get("title", ""), str(f.get("fileSize", ""))), []).append(f["id"])
    texts = evidence_texts if evidence_texts is not None else default_evidence_texts()
    out = []
    for pid, fs in by.items():
        r = resolve_folder(pid, folders, names)
        c = r["client"]
        confirmed = r["how"] == "confirmed_map"
        counts: dict[str, int] = {}
        exe: list[str] = []
        retry = 0
        auth: dict[str, str] = {}
        for f in fs:
            fid = f["id"]
            a = "user" if fid in direct else ("management" if fid in managed else None)
            cl = archive.classify(f, authorized=a is not None, state=file_state(fid, states), client_confirmed=confirmed,
                                  in_memory_edited=fid in (memory_edited or set()), now=now,
                                  evidence=archive.prior_evidence(f, index, texts) if f["createdTime"][:10] >= archive.CYCLE_START else None)
            if cl["cls"] == "AUTHORIZED":
                if c is None:
                    cl = {**cl, "cls": "BLOCKED", "executable": False, "why": "müştəri qeyri-müəyyən"}
                elif a != "user" and not cst.get(c, {}).get("auto_queue", True):
                    cl = {**cl, "cls": "HOLD", "executable": False, "why": cst[c]["reason"]}
            counts[cl["cls"]] = counts.get(cl["cls"], 0) + 1
            if cl["executable"]:
                exe.append(fid)
                auth[fid] = a or ""
                retry += 1 if cl.get("retry") else 0
        if exe:
            st = "PENDING"
        elif counts.get("NEW_VERIFIED"):
            st = archive.NEW_VERIFIED
        elif counts.get("NEW_UNVERIFIED"):
            st = archive.NEW_UNVERIFIED
        elif counts.get("BLOCKED"):
            st = "BLOCKED"
        elif counts.get("HOLD"):
            st = "HOLD"
        elif counts.get("ALREADY_PROCESSED") or counts.get("IN_PROGRESS"):
            st = "ALREADY_PROCESSED"
        else:
            st = archive.ARCHIVE
        out.append({"folder_id": pid, "folder": r["folder"], "client": c, "client_candidates": r["candidates"], "how": r["how"],
                    "user_marked_done": r["user_marked_done"], "status": st, "counts": counts, "total": len(fs), "executable_ids": exe,
                    "authority": auth, "retry": retry, "newest": max(f["createdTime"] for f in fs)})
    return sorted(out, key=lambda x: x["newest"], reverse=True)
