"""100 ballıq keyfiyyət qiymətləndirməsi: Brand 15, Editing 15, Hook 10, Cover 15, Caption 10, Feed 10, Content Purpose 15, Technical 10.

Hər komponent yoxlamalardan ibarətdir: `auto` (ölçülür) və `human` (insan baxışı lazımdır). İnsan yoxlaması `ctx["human"]` ilə
verilmədikcə BİLİNMİR sayılır (0 bal + `needs_human`) — yəni avtomatik sistem insan baxışı olmadan 90+ verə bilməz.
Qərar: 90–100 TƏSDİQƏ TƏQDİM; 80–89 DÜZƏLİŞ + YENİDƏN YOXLAMA; <80 YENİDƏN HAZIRLA.
Avtomatik BLOK (bal nə olursa olsun): fakt səhvi, məxfilik pozuntusu, yanlış müştəri identifikasiyası.
"""

from __future__ import annotations

from typing import Any

MAX = {"brand": 15, "editing": 15, "hook": 10, "cover": 15, "caption": 10, "feed": 10, "content_purpose": 15, "technical": 10}
assert sum(MAX.values()) == 100
PRESENT, REVISE, REDO, BLOCKED = "PRESENT_FOR_APPROVAL", "REVISE_AND_RECHECK", "REDO", "BLOCKED"
AWAITING = "AWAITING_HUMAN_REVIEW"


def band(total: float) -> str:
    return PRESENT if total >= 90 else REVISE if total >= 80 else REDO


def _chk(cid: str, pts: int, kind: str, result: bool | None, note: str = "") -> dict[str, Any]:
    return {"id": cid, "points": pts, "kind": kind, "result": result, "note": note}


def _h(ctx: dict[str, Any], cid: str) -> bool | None:
    return (ctx.get("human") or {}).get(cid)


def components(ctx: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    g = ctx.get("gate") or {}
    tok = ctx.get("tokens") or {}
    v = ctx.get("video") or {}
    cov = ctx.get("cover") or {}
    cap = ctx.get("caption") or ""
    feed = ctx.get("feed") or {}
    pur = ctx.get("purpose") or {}
    pr = v.get("probe") or {}
    first_cap = v.get("first_caption_start")
    hook = ctx.get("hook_text") or ""
    c: dict[str, list[dict[str, Any]]] = {}
    c["brand"] = [
        _chk("brand_dna_present", 3, "auto", "brand" not in (g.get("missing") or []) and bool(g)),
        _chk("visual_tokens_approved", 5, "auto", tok.get("provisional") is False, "təsdiqli vizual DNA yoxdur → provisional" if tok.get("provisional") else ""),
        _chk("tone_matches_brand", 4, "human", _h(ctx, "tone_matches_brand")),
        _chk("no_rejected_patterns", 3, "human", _h(ctx, "no_rejected_patterns")),
    ]
    c["editing"] = [
        _chk("editing_dna_present", 3, "auto", "editing" not in (g.get("missing") or []) and bool(g)),
        _chk("confirmed_rules_applied", 4, "auto", set(ctx.get("confirmed_rules") or []) <= set(v.get("applied_rules") or [])),
        _chk("pacing_ok", 4, "auto", v.get("long_pauses", 99) == 0 and 0.8 <= v.get("avg_shot_s", 0) <= 12),
        _chk("subtitles_az_ok", 4, "auto", bool(v.get("subtitles_ok"))),
    ]
    c["hook"] = [
        _chk("hook_in_first_3s", 5, "auto", first_cap is not None and first_cap <= 3.0 and bool(hook)),
        _chk("hook_clarity", 5, "human", _h(ctx, "hook_clarity")),
    ]
    c["cover"] = [
        _chk("cover_exists_dims", 4, "auto", bool(cov.get("ok")) and not any("ölçü" in p for p in cov.get("problems", []))),
        _chk("cover_contrast", 4, "auto", (cov.get("contrast") or 0) >= 4.5),
        _chk("cover_title_az_legible", 4, "auto", bool(cov.get("ok")) and bool(cov.get("glyphs_ok", True))),
        _chk("cover_matches_brand", 3, "human", _h(ctx, "cover_matches_brand")),
    ]
    c["caption"] = [
        _chk("caption_length", 3, "auto", 50 <= len(cap) <= 2200 and len(cap.split("\n")[0]) <= 125),
        _chk("caption_no_mojibake", 2, "auto", not any(ch in cap for ch in ("Ã", "Ä±", "ÅŸ", "�"))),
        _chk("caption_purpose_line", 2, "auto", bool(pur.get("cta_in_caption"))),
        _chk("caption_tone", 3, "human", _h(ctx, "caption_tone")),
    ]
    fit, harm = feed.get("fit_with_existing"), feed.get("internal_harmony")
    c["feed"] = [
        _chk("fit_with_existing_posts", 5, "auto", None if fit is None else fit >= 70, "mövcud paylaşım təqdim olunmayıb" if fit is None else f"{fit}"),
        _chk("internal_harmony", 5, "auto", None if harm is None else harm >= 70, "kifayət qədər real dizayn yoxdur" if harm is None else f"{harm}"),
    ]
    c["content_purpose"] = [
        _chk("purpose_declared", 5, "auto", bool(pur.get("declared"))),
        _chk("matches_task_brief", 5, "human", _h(ctx, "matches_task_brief")),
        _chk("within_package", 5, "auto", pur.get("package_ok") is True, "" if pur.get("package_ok") is not None else "paket yoxlanmayıb"),
    ]
    c["technical"] = [
        _chk("format_1080x1920_h264_aac", 3, "auto", pr.get("width") == 1080 and pr.get("height") == 1920 and pr.get("vcodec") == "h264" and bool(pr.get("acodec"))),
        _chk("loudness_target", 3, "auto", v.get("lufs") is not None and abs(v["lufs"] + 14) <= 1.5 and (v.get("true_peak") is None or v["true_peak"] <= -1.0)),
        _chk("no_black_or_frozen", 2, "auto", not v.get("black") and not v.get("frozen")),
        _chk("duration_range", 2, "auto", 5 <= (pr.get("duration") or 0) <= 90),
    ]
    return c


def blockers(ctx: dict[str, Any]) -> list[str]:
    out = []
    if (ctx.get("facts") or {}).get("fact_errors"):
        out.append("FAKT SƏHVİ: " + "; ".join(ctx["facts"]["fact_errors"]))
    if (ctx.get("privacy") or {}).get("violations"):
        out.append("MƏXFİLİK POZUNTUSU: " + "; ".join(ctx["privacy"]["violations"]))
    cc = ctx.get("client_check") or {}
    if cc and cc.get("match") is not True:
        out.append(f"YANLIŞ MÜŞTƏRİ İDENTİFİKASİYASI: gözlənilən {cc.get('declared')}, aşkarlanan {cc.get('detected')}")
    return out


def score(ctx: dict[str, Any]) -> dict[str, Any]:
    comps = components(ctx)
    result: dict[str, Any] = {"components": {}, "needs_human": [], "unknown_auto": []}
    total = 0.0
    for name, checks in comps.items():
        got = sum(k["points"] for k in checks if k["result"] is True)
        assert sum(k["points"] for k in checks) == MAX[name], name
        result["components"][name] = {"score": got, "max": MAX[name], "checks": checks}
        total += got
        for k in checks:
            if k["result"] is None:
                (result["needs_human"] if k["kind"] == "human" else result["unknown_auto"]).append(f"{name}.{k['id']}")
    bl = blockers(ctx)
    auto = [k for ch in comps.values() for k in ch if k["kind"] == "auto"]
    auto_max = sum(k["points"] for k in auto)
    auto_got = sum(k["points"] for k in auto if k["result"] is True)
    result.update({"total": round(total, 1), "band": band(total), "blockers": bl, "decision": BLOCKED if bl else band(total),
                   "confidence": "auto_only" if result["needs_human"] else "reviewed", "simulated_review": bool(ctx.get("human_is_simulated")),
                   "auto_total_pct": round(auto_got / auto_max * 100, 1), "auto_band_pct": band(auto_got / auto_max * 100)})
    if result["needs_human"] and not bl:                           # insan baxışı olmadan yekun qərar yoxdur; avtomatik hissənin faizi göstərilir
        result["decision"] = AWAITING
        result["note"] = "insan yoxlamaları bilinmir: yekun bal/qərar insan baxışından sonra; avtomatik hissə faizlə göstərilir"
    return result
