"""Hazır montaj reseptləri: yeni müştəri və ya yeni video üçün sıfırdan düşünmədən başlamaq.

Resept = videonun məqsədi + forması üçün hazır qərarlar: quruluş (anlar), kəsim, üslub dəsti, altyazı, hərəkət, musiqi, SFX, çəkiliş
tələbi və xüsusi yoxlama. `types.py` material növünü, `kits.py` görünüşü təsvir edir; resept ikisini bir işə bağlayır.

  python -m montaj.playbook list [--group reklam]
  python -m montaj.playbook show R1
  python -m montaj.playbook suggest --goal satış --have danışıq          # uyğun reseptlər, səbəblə
  python -m montaj.playbook starter --goal güvən --have danışıq,rəy      # yeni müştəri üçün 5 videoluq başlanğıc paketi
  python -m montaj.playbook plan R1 --duration 45                        # plan skeleti (mətnlər boş: yalnız danışıqdan doldurulur)

Resept başlanğıc nöqtəsidir: istifadəçinin sözü, müştəri DNA-sı və MONTAJ_QAYDALARI üstündür.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BOOK = Path(__file__).resolve().parent / "playbook.json"
STATUS = {"ready": "hazır", "partial": "qismən hazır", "planned": "üslub təsdiqi gözləyir"}


def load() -> dict[str, Any]:
    return json.loads(BOOK.read_text(encoding="utf-8"))


def recipes() -> dict[str, dict[str, Any]]:
    return load()["recipes"]


def get(rid: str) -> dict[str, Any]:
    r = recipes().get(rid.upper())
    if not r:
        raise KeyError(f"naməlum resept: {rid} (siyahı: python -m montaj.playbook list)")
    return r


def _score(r: dict[str, Any], goal: str, have: list[str]) -> int:
    if r["status"] == "planned" or (have and not set(r["needs"]) <= set(have)):
        return -1
    return (4 if goal in r["goals"] else 0) + 2 * len(set(r["needs"]) & set(have)) + (1 if r["status"] == "ready" else 0)


def suggest(goal: str, have: list[str], limit: int = 3) -> list[tuple[str, dict[str, Any]]]:
    """Materialı çatan reseptlər; məqsədə uyğunluq, sonra hazırlıq sırası ilə. Materialı çatmayan təklif olunmur."""
    sc = [(k, r, _score(r, goal, have)) for k, r in recipes().items()]
    return [(k, r) for k, r, s in sorted(sc, key=lambda x: -x[2]) if s >= 4][:limit]


def starter(goal: str, have: list[str], n: int = 5) -> list[tuple[str, dict[str, Any]]]:
    """Yeni müştəri paketi: məqsədə uyğun başlayır, qruplar növbələşir ki, videolar bir-birinə oxşamasın."""
    ranked = [(k, r) for k, r, s in sorted(((k, r, _score(r, goal, have)) for k, r in recipes().items()), key=lambda x: -x[2]) if s >= 0]
    out: list[tuple[str, dict[str, Any]]] = []
    while ranked and len(out) < n:
        seen = [r["group"] for _, r in out]
        ranked.sort(key=lambda x: seen.count(x[1]["group"]))  # sabit sıralama: eyni sayda uyğunluq sırası qalır
        out.append(ranked.pop(0))
    return out


def plan(rid: str, duration: float) -> dict[str, Any]:
    """Plan skeleti. Mətn YAZILMIR: `_beats` anları göstərir, yazılar və musiqi faylı transkriptdən sonra doldurulur."""
    r = get(rid)
    t, beats = 0.0, []
    for b in r["beats"]:
        d = duration * b["share"] / 100
        beats.append({"start": round(t, 1), "end": round(t + d, 1), "what": b["what"]})
        t += d
    out: dict[str, Any] = {"approach": r["approach"], "kit": r["kits"][0], "look": "auto", "captions": {"enabled": not r["captions"].startswith("yoxdur")},
                           "dissolve": {"auto": "all", "dur": 0.3}, "graphics": [], "sfx": [],
                           "_recipe": rid.upper(), "_beats": beats, "_fill": "mətn, rəqəm və çağırış yalnız danışıqdan"}
    if r["music"]["use"]:
        out["_music"] = {"query": r["music"]["query"], "under": r["music"]["under"]}
    return out


def validate() -> list[str]:
    """Kitab mühərriklə uyğundurmu: növlər, yanaşmalar, dəstlər mövcuddur və rədd edilmiş dəst yoxdur."""
    from montaj import kits, types

    rejected = set(json.loads((BOOK.parent / "kit_decisions.json").read_text(encoding="utf-8"))["rejected"])
    book, bad = load(), []
    for k, r in book["recipes"].items():
        if r["group"] not in book["groups"]:
            bad.append(f"{k}: naməlum qrup {r['group']}")
        if r["type"] not in types.TYPES:
            bad.append(f"{k}: naməlum növ {r['type']}")
        bad += [f"{k}: naməlum yanaşma {a}" for a in r["approach"].split("+") if a not in types.APPROACHES]
        bad += [f"{k}: dəst yoxdur {x}" for x in r["kits"] if x not in kits.KITS]
        bad += [f"{k}: rədd edilmiş dəst {x}" for x in r["kits"] if x in rejected]
        bad += [f"{k}: naməlum material {x}" for x in r["needs"] if x not in book["materials"]]
        bad += [f"{k}: naməlum məqsəd {x}" for x in r["goals"] if x not in book["goals"]]
        if sum(b["share"] for b in r["beats"]) != 100:
            bad.append(f"{k}: anların cəmi 100% deyil")
        if r["status"] != "ready" and not r.get("gap"):
            bad.append(f"{k}: çatışmayan hissə yazılmayıb")
    return bad


def describe(rid: str) -> str:
    r = get(rid)
    m = r["music"]
    lines = [f"{rid.upper()} · {r['name']} ({STATUS[r['status']]})", r["about"], "",
             f"Nə vaxt: {r['when']}", f"Müddət: {r['length']}", f"Çəkiliş: {r['shoot']}", "Quruluş:"]
    lines += [f"  {b['share']:>3}%  {b['what']}" for b in r["beats"]]
    lines += [f"Kəsim: {r['cut']}", f"Üslub: {', '.join(r['kits'])}", f"Altyazı: {r['captions']}", f"Hərəkət: {r['motion']}",
              f"Musiqi: {m['query'] + ', danışıqdan ' + str(m['under']) + ' LU aşağı' if m['use'] else 'yoxdur'}", f"SFX: {r['sfx']}",
              f"Ayrıca yoxla: {r['check']}"]
    if r.get("gap"):
        lines.append(f"Hələ çatmır: {r['gap']}")
    return "\n".join(lines)


def _line(k: str, r: dict[str, Any]) -> str:
    return f"{k:<3} {r['name']} — {r['when']}" + ("" if r["status"] == "ready" else f" [{STATUS[r['status']]}]")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="montaj.playbook")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").add_argument("--group")
    sub.add_parser("show").add_argument("id")
    for n in ("suggest", "starter"):
        s = sub.add_parser(n)
        s.add_argument("--goal", required=True)
        s.add_argument("--have", default="danışıq", help="vergüllə: danışıq, b-roll, rəy…")
    p = sub.add_parser("plan")
    p.add_argument("id")
    p.add_argument("--duration", type=float, default=45)
    sub.add_parser("check")
    a = ap.parse_args(argv)
    book = load()
    if a.cmd == "list":
        for g, name in book["groups"].items():
            if a.group and a.group != g:
                continue
            print(f"\n{name}")
            for k, r in book["recipes"].items():
                if r["group"] == g:
                    print(" ", _line(k, r))
    elif a.cmd == "show":
        print(describe(a.id))
    elif a.cmd in ("suggest", "starter"):
        have = [x.strip() for x in a.have.split(",") if x.strip()]
        if a.goal not in book["goals"] or not set(have) <= set(book["materials"]):
            print(f"məqsəd: {', '.join(book['goals'])}\nmaterial: {', '.join(book['materials'])}")
            return 2
        for k, r in (suggest if a.cmd == "suggest" else starter)(a.goal, have):
            print(_line(k, r))
    elif a.cmd == "plan":
        print(json.dumps(plan(a.id, a.duration), ensure_ascii=False, indent=1))
    else:
        bad = validate()
        print("\n".join(bad) or f"{len(book['recipes'])} resept uyğundur")
        return int(bool(bad))
    return 0


if __name__ == "__main__":
    sys.exit(main())
