"""Layihə məlumatından FFmpeg ilə MP4 render (həmişə ORİJİNAL fayllardan).

Önizləmə ilə eyni layihə JSON-u istifadə olunur. Video kliplər kadr sərhədinə
yuvarlaqlaşdırılır, bağlı səs həmin başlanğıcı götürür — sürüşmə yığılmır.

Klip parametrləri (hamısı istəyə bağlı, yalnız istifadəçi seçəndə):
  frame  — kadraj (reframe.py), rotate — dərəcə
  adjust — {mirror, brightness, contrast, saturation, vibrance, depth, temperature, tint, soften, sharpen, denoise, shadows,
           gamma, highlights}; "look": "auto" — quality.enhance_params-ın adaptiv dəyərləri
Layihə parametrləri:
  aspect, mix {speech, music, sfx, voice, duck}, branding {logo, end}, mirrorAll
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from montaj.model import AUDIO_KINDS, clip_dur, layout, media_map, track_kinds, validate, video_clips

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/arial.ttf",
]
HDR_TRC = {"smpte2084", "arib-std-b67"}
DEFAULT_MIX = {"speech": 1.0, "music": 1.0, "sfx": 1.0, "voice": 1.0, "duck": False}
LOGO_POS = {
    "top-left": ("W*0.04", "H*0.03"), "top-right": ("W-w-W*0.04", "H*0.03"),
    "bottom-left": ("W*0.04", "H-h-H*0.03"), "bottom-right": ("W-w-W*0.04", "H-h-H*0.03"),
    "center": ("(W-w)/2", "(H-h)/2"),
}




def retime(m, fps_str):
    """Kadr axını: mənbə layihə ilə eyni fps-dədirsə, kadrları N/fps şəbəkəsinə yenidən nömrələ.
    fps filtri -ss/trim sonrası kəsr vaxt nişanlarında kadr təkrarlayıb atırdı (ilişmə)."""
    try:
        src = float(m.get("fps") or 0)
        n, d = (fps_str.split("/") + ["1"])[:2]
        dst = float(n) / float(d)
    except (ValueError, ZeroDivisionError, AttributeError):
        src, dst = 0, 0
    # ortaq vaxt bazası: müxtəlif timebase-li axınlar overlay-də hər 3-cü kadrı təkrarlayırdı
    if src and abs(src - dst) < 0.05:
        return f"settb=1/90000,setpts=N/({fps_str})/TB"
    return f"fps={fps_str},settb=1/90000,setpts=PTS-STARTPTS"

def zoom_filter(k):
    """Subpiksel virtual kamera: k(n_) — böyütmə əmsalı (n_ = kadr nömrəsi). scale+crop tam piksel addımları ilə
    "pilləli" hərəkət verirdi; perspective filtri koordinatları kəsr dəqiqliyi ilə interpolyasiya edir."""
    k = k.replace("n_", "in")
    hw, hh = f"W/(2*{k})", f"H/(2*{k})"
    return (f"perspective=x0='W/2-{hw}':y0='H/2-{hh}':x1='W/2+{hw}':y1='H/2-{hh}':"
            f"x2='W/2-{hw}':y2='H/2+{hh}':x3='W/2+{hw}':y3='H/2+{hh}':interpolation=cubic:eval=frame")

def _font() -> str | None:
    for f in FONT_CANDIDATES:
        if Path(f).is_file():
            return f
    return None


def _even(x: float) -> int:
    return max(2, int(x) // 2 * 2)


def fps_of(project: dict[str, Any]) -> tuple[float, str]:
    rate = project.get("fpsRate")
    if isinstance(rate, str) and "/" in rate:
        n, d = rate.split("/")
        try:
            v = float(n) / float(d)
            if 1 <= v <= 120:
                return v, rate
        except (ValueError, ZeroDivisionError):
            pass
    f = float(project.get("fps") or 30)
    return f, str(int(f)) if f == int(f) else f"{f:.3f}"


def end_card(project: dict[str, Any]) -> dict[str, Any] | None:
    e = ((project.get("branding") or {}).get("end") or {})
    if not e.get("enabled"):
        return None
    return {**e, "duration": max(1.0, min(10.0, float(e.get("duration") or 3)))}


def render_plan(project: dict[str, Any]) -> dict[str, Any]:
    validate(project)
    fps, _ = fps_of(project)
    kinds = track_kinds(project)
    lay = layout(project)
    vplan, vstart, frames = [], {}, 0
    for c in video_clips(project):
        n = max(1, round(clip_dur(c) * fps))
        vstart[c["id"]] = frames / fps
        vplan.append({"clip": c, "start": frames / fps, "frames": n, "dur": n / fps})
        frames += n
    video_end = frames / fps
    aplan, tplan, oplan = [], [], []
    for c in project["clips"]:
        k = kinds[c["track"]]
        if k in AUDIO_KINDS:
            link = c.get("linkedTo")
            if link and link in vstart:
                start, dur = vstart[link], max(1, round(clip_dur(c) * fps)) / fps
            else:
                start, dur = lay[c["id"]][0], clip_dur(c)
            aplan.append({"clip": c, "kind": k, "start": start, "dur": dur})
        elif k == "text":
            if c.get("hidden"):
                continue
            s, e = lay[c["id"]]
            tplan.append({"clip": c, "start": s, "end": e})
        elif k == "overlay":
            s, e = lay[c["id"]]
            oplan.append({"clip": c, "start": s, "dur": e - s, "frames": max(1, round((e - s) * fps))})
    _speech_edges(project, vplan, aplan)
    _jl_cuts(project, vplan, fps)
    main = max([video_end] + [a["start"] + a["dur"] for a in aplan] + [t["end"] for t in tplan] + [0.0])
    ec = end_card(project)
    total = main + (ec["duration"] if ec else 0)
    return {"fps": fps, "video": vplan, "overlay": oplan, "audio": aplan, "text": tplan, "videoEnd": video_end,
            "main": round(main, 3), "endCard": ec, "total": round(total, 3)}


EDGE_FADE = 0.012  # danışıq kəsimində səs keçidi (klik və fon qırılması olmasın; söz səsi hiss olunmur)


DISSOLVE_DEFAULT = 0.20  # yumşaq video keçidi (saniyə); kəsim nöqtəsi dissolve-un ortasındadır, ümumi müddət dəyişmir


def dissolve_plan(project: dict[str, Any], vplan: list[dict[str, Any]], media: dict[str, Any], fps: float) -> dict[int, int]:
    """Video sərhədlərində dissolve: {i: yarım_kadr} (i-ci və i+1-ci klip arası). Mənbədə kifayət qədər ehtiyat yoxdursa və ya
    klip çox qısadırsa keçid kəsim olaraq qalır. project["dissolve"] = {"dur": 0.2, "auto": "broll"|"all"|None, "at": {"<növbəti klip id>": 0.3}}."""
    if project.get("_dissolveFrames") is not None:  # hissəli render: keçidlər bütün video üçün əvvəlcədən hesablanıb
        return {int(k): int(v) for k, v in project["_dissolveFrames"].items()}
    cfg = project.get("dissolve") or {}
    if not cfg:
        return {}
    base = float(cfg.get("dur") or DISSOLVE_DEFAULT)
    out: dict[int, int] = {}
    for i in range(len(vplan) - 1):
        a, b = vplan[i]["clip"], vplan[i + 1]["clip"]
        if _continuous(a, b):
            continue
        d = (cfg.get("at") or {}).get(b["id"])
        if d is None and (cfg.get("auto") == "all" or (cfg.get("auto") == "broll" and (a.get("broll") or b.get("broll")))):
            d = base
        if not d or float(d) <= 0:
            continue
        nh = max(1, round(float(d) * fps / 2))
        h = nh / fps
        ma, mb = media.get(a["media"]) or {}, media.get(b["media"]) or {}
        ok_a = ma.get("isImage") or not ma.get("duration") or float(a["srcOut"]) + h <= float(ma["duration"]) - 0.05
        ok_b = mb.get("isImage") or float(b["srcIn"]) - h >= 0.0
        if ok_a and ok_b and vplan[i]["frames"] >= 4 * nh and vplan[i + 1]["frames"] >= 4 * nh:
            out[i] = nh
    return out


def _continuous(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """İki ardıcıl klip mənbədə davamlıdır (plan ölçüsü, danışana keçid bölünməsi) — kəsim deyil."""
    return a.get("media") == b.get("media") and abs(float(a["srcOut"]) - float(b["srcIn"])) < 0.02


def _speech_edges(project: dict[str, Any], vplan: list[dict[str, Any]], aplan: list[dict[str, Any]]) -> None:
    """Real kəsim olan sərhədlərdə bağlı danışıq səsinə qısa giriş/çıxış (əl ilə fade varsa toxunulmur)."""
    if project.get("speechEdgeFade") is False:
        return
    idx = {it["clip"]["id"]: i for i, it in enumerate(vplan)}
    for a in aplan:
        c = a["clip"]
        i = idx.get(c.get("linkedTo"))
        if i is None or a["kind"] != "speech":
            continue
        prev_cut = i > 0 and not _continuous(vplan[i - 1]["clip"], vplan[i]["clip"])
        next_cut = i + 1 < len(vplan) and not _continuous(vplan[i]["clip"], vplan[i + 1]["clip"])
        a["edgeIn"] = EDGE_FADE if prev_cut and not c.get("fadeIn") else 0.0
        a["edgeOut"] = EDGE_FADE if next_cut and not c.get("fadeOut") else 0.0


def _jl_cuts(project: dict[str, Any], vplan: list[dict[str, Any]], fps: float) -> None:
    """J/L-cut: görüntü kəsimi səs kəsimindən ayrıca sürüşür (səs yerində qalır).
    project["jl"] = {"lead": 0.25, "auto": true, "cuts": {"<növbəti video klip id>": +0.3 (J) | -0.3 (L)}}.
    auto — yalnız FƏRQLİ kameralar (media) arasında J-cut: növbəti kadr səsdən `lead` əvvəl görünür. Eyni kamerada
    tətbiq olunmur (dodaq sinxronu pozular). Əlavə kadrlar mənbədə olmalıdır (srcIn-dən əvvəl / srcOut-dan sonra)."""
    jl = project.get("jl") or {}
    if not jl:
        return
    media = {m["id"]: m for m in project.get("media", [])}
    cuts = dict(jl.get("cuts") or {})
    if jl.get("auto"):
        for a, b in zip(vplan, vplan[1:]):
            ca, cb = a["clip"], b["clip"]
            if ca.get("media") != cb.get("media") and not cb.get("broll") and not ca.get("broll"):
                cuts.setdefault(cb["id"], float(jl.get("lead", 0.25)))
    if not cuts:
        return
    for i in range(1, len(vplan)):
        sh = cuts.get(vplan[i]["clip"]["id"])
        if not sh:
            continue
        n = int(round(abs(float(sh)) * fps))
        a, b = vplan[i - 1], vplan[i]
        ca, cb = dict(a["clip"]), dict(b["clip"])
        if n < 1 or a["frames"] - n < fps * 0.5 or b["frames"] - n < fps * 0.5:
            continue
        for it, c in ((a, ca), (b, cb)):  # səs/kəsim yoxlaması üçün orijinal sərhədlər
            it.setdefault("aSrcIn", float(c["srcIn"]))
            it.setdefault("aSrcOut", float(c["srcOut"]))
            it.setdefault("aStart", it["start"])
            it.setdefault("aDur", it["dur"])
        d = n / fps
        if sh > 0:  # J: əvvəlki görüntü qısalır, növbəti srcIn-dən əvvəlki kadrlarla başlayır
            if float(cb["srcIn"]) - d < 0:
                continue
            ca["srcOut"] = round(float(ca["srcOut"]) - d, 4)
            cb["srcIn"] = round(float(cb["srcIn"]) - d, 4)
            a["frames"] -= n
            b["frames"] += n
        else:  # L: əvvəlki görüntü davam edir (srcOut-dan sonrakı kadrlar), növbəti gec başlayır
            dur_a = float(media.get(ca.get("media"), {}).get("duration") or 0)
            if float(ca["srcOut"]) + d > dur_a:
                continue
            ca["srcOut"] = round(float(ca["srcOut"]) + d, 4)
            cb["srcIn"] = round(float(cb["srcIn"]) + d, 4)
            a["frames"] += n
            b["frames"] -= n
        a["clip"], b["clip"] = ca, cb
    t = 0
    for it in vplan:
        it["start"], it["dur"] = t / fps, it["frames"] / fps
        t += it["frames"]


def _afades(c: dict[str, Any], dur: float, edge_in: float = 0.0, edge_out: float = 0.0) -> str:
    """Yumşaq səs giriş-çıxışı (klipin fadeIn/fadeOut saniyələri; danışıq kəsimində qısa keçid)."""
    out = ""
    fi = float(c.get("fadeIn") or 0) or edge_in
    fo = float(c.get("fadeOut") or 0) or edge_out
    if fi > 0:
        out += f",afade=t=in:st=0:d={min(fi, dur):.3f}"
    if fo > 0:
        out += f",afade=t=out:st={max(0.0, dur - fo):.3f}:d={min(fo, dur):.3f}"
    return out


def output_dims(project: dict[str, Any]) -> tuple[int, int]:
    return _even(project.get("width") or 1280), _even(project.get("height") or 720)


def _lerp_expr(keys: list[dict[str, float]], field: str, t0: float) -> str:
    """Açar kadrlar arasında xətti interpolyasiya (t — klipin daxili vaxtı)."""
    ks = sorted(keys, key=lambda k: k["t"])
    if len(ks) == 1:
        return f"{ks[0][field]:.5f}"
    expr = f"{ks[-1][field]:.5f}"
    for a, b in reversed(list(zip(ks, ks[1:]))):
        ta, tb = a["t"] - t0, b["t"] - t0
        span = max(1e-3, tb - ta)
        seg = f"({a[field]:.5f}+({b[field]:.5f}-{a[field]:.5f})*(t-{ta:.3f})/{span:.3f})"
        expr = f"if(lt(t,{tb:.3f}),{seg},{expr})"
    return f"if(lt(t,{ks[0]['t'] - t0:.3f}),{ks[0][field]:.5f},{expr})"


HDR_TO_SDR = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
              "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def color_filters(adj: dict[str, Any]) -> list[str]:
    """Rəng düzəlişi (ölçüdən əvvəl). Render və `session looks` eyni funksiyanı işlədir."""
    f: list[str] = []
    dn = float(adj.get("denoise") or 0)
    if dn > 0.01:  # ştativ çəkilişi: güclü zaman (kadrlar arası), yüngül məkan təmizləməsi — detal qorunur
        f.append(f"hqdn3d=luma_spatial={2.2 * dn:.2f}:chroma_spatial={3.5 * dn:.2f}:luma_tmp={13 * dn:.2f}:chroma_tmp={15 * dn:.2f}")
    sh = float(adj.get("shadows") or 0)
    if sh > 0.01:  # qaranlıq hissələri yumşaq açır, işıqlı yerlər yanmır
        f.append(f"curves=master='0/0 0.12/{0.12 + 0.07 * sh:.4f} 0.35/{0.35 + 0.08 * sh:.4f} 0.7/{0.7 + 0.03 * sh:.4f} 1/1'")
    b, ct, sat = float(adj.get("brightness") or 0), float(adj.get("contrast") or 1), float(adj.get("saturation") or 1)
    gm = float(adj.get("gamma") or 1)
    if abs(b) > 1e-3 or abs(ct - 1) > 1e-3 or abs(sat - 1) > 1e-3 or abs(gm - 1) > 1e-3:
        f.append(f"eq=brightness={b:.3f}:contrast={ct:.3f}:saturation={sat:.3f}" + (f":gamma={gm:.3f}" if abs(gm - 1) > 1e-3 else ""))
    depth = float(adj.get("depth") or 0)
    if depth > 0.01:  # qaranlıq və işıqlı hissələrə yüngül dərinlik (S-əyri)
        lo, hi = 0.05 - 0.015 * min(depth, 2), 0.95 + 0.015 * min(depth, 2)
        f.append(f"curves=master='0/0 0.05/{lo:.4f} 0.95/{hi:.4f} 1/1'")
    hl = float(adj.get("highlights") or 0)
    if hl > 0.01:  # parlaq hissələrə nəzarət (ağ köynək yanmasın): yalnız yuxarı tonlar yumşaq sıxılır
        f.append(f"curves=master='0/0 0.6/0.6 0.85/{0.85 - 0.03 * hl:.4f} 1/{1 - 0.07 * hl:.4f}'")
    vib = float(adj.get("vibrance") or 0)
    if vib > 0.005:  # solğun rəngləri canlandırır, onsuz da doymuş rənglərə (dəriyə) az təsir edir
        f.append(f"vibrance=intensity={min(vib, 1):.3f}")
    soft = float(adj.get("soften") or 0)
    if soft > 0.01:
        # yüngül yumşaltma: kənarları qoruyur, bütün kadra tətbiq olunur (üz seçilmir)
        f.append(f"smartblur=lr=2.0:ls={min(1.0, 0.2 + 0.6 * soft):.2f}:lt=8")
    temp = float(adj.get("temperature") or 6500)
    if abs(temp - 6500) > 50:
        # wbPreserve: ağ balansı düzəlişi parlaqlığı dəyişmədən (pl=1) — isti/qırmızımtıl çəkilişi neytrallaşdırmaq üçün
        f.append(f"colortemperature=temperature={temp:.0f}" + (":pl=1" if adj.get("wbPreserve") else ""))
    tint = float(adj.get("tint") or 0)
    if abs(tint) > 0.002:  # yaşıl (+) / bənövşəyi (−) çaların yüngül düzəlişi (adaptiv ağ balansı)
        f.append(f"colorchannelmixer=gg={1 - max(-0.05, min(0.05, tint)):.4f}")
    return f


def sharpen_filter(adj: dict[str, Any]) -> list[str]:
    """Yüngül kəskinlik (yalnız parlaqlıq), çıxış ölçüsündə tətbiq olunur."""
    sharp = float(adj.get("sharpen") or 0)
    return [f"unsharp=5:5:{min(1.0, sharp):.2f}:5:5:0"] if sharp > 0.01 else []


def split_graph(sp: dict[str, Any], W: int, H: int, tag: str) -> str:
    """Bölünmüş ekran (növ 11): mənbədən iki pəncərə → yuxarı/aşağı yarı, aralarında nazik xətt. Filtr qrafı parçası."""
    h1 = _even(H / 2)
    h2 = H - h1
    parts = []
    for key, hh, lab in (("top", h1, "t"), ("bottom", h2, "u")):
        r = sp[key]
        parts.append(f"[{tag}{lab}0]crop=iw*{r['w']:.4f}:ih*{r['h']:.4f}:iw*{r['x']:.4f}:ih*{r['y']:.4f},"
                     f"scale={W}:{hh}:flags=lanczos,setsar=1[{tag}{lab}]")
    return (f"split=2[{tag}t0][{tag}u0];" + ";".join(parts) + f";[{tag}t][{tag}u]vstack,"
            f"drawbox=y={h1 - 2}:w=iw:h=4:color=white@0.85:t=fill")


LAYOUT_DEFAULT = {"speaker": "left", "width": 0.42, "bg": "#EFEAE4", "zoom": 1.0, "margin": 0.03}  # bg: rəng (standart, sakit) və ya "blur"


def layout_geometry(lay: dict[str, Any], W: int, H: int) -> dict[str, int]:
    """Dərs kadrı: danışanın paneli (PW x H) və onun x mövqeyi; qalan sahə — qrafika/animasiya üçün."""
    L = {**LAYOUT_DEFAULT, **(lay or {})}
    pw = _even(W * min(0.8, max(0.25, float(L["width"]))))
    mg = int(round(W * float(L["margin"])))
    x = {"left": mg, "right": W - pw - mg, "center": (W - pw) // 2}.get(L["speaker"], mg)
    return {"pw": pw, "x": max(0, min(W - pw, x))}


def layout_side_center(lay: dict[str, Any]) -> float:
    """Qrafika üçün boş tərəfin mərkəzi (kadr eninin payı) — plan qrafikaları üçün x."""
    L = {**LAYOUT_DEFAULT, **(lay or {})}
    w, mg = float(L["width"]), float(L["margin"])
    if L["speaker"] == "right":
        return round((1 - w - mg) / 2, 3)
    if L["speaker"] == "center":
        return 0.5
    return round(mg + w + (1 - mg - w) / 2, 3)


def _layout_chain(c: dict[str, Any], m: dict[str, Any], W: int, H: int, mirror: bool, adj: dict[str, Any], tag: str) -> str:
    """Şaquli (və ya istənilən) çəkilişi dərs kadrına yerləşdirir: danışan paneldə, arxada bulanıq kadr və ya rəng."""
    L = {**LAYOUT_DEFAULT, **(c.get("layout") or {})}
    g = layout_geometry(L, W, H)
    pw, x = g["pw"], g["x"]
    a = pw / H
    sw, sh = float(m.get("width") or W), float(m.get("height") or H)
    fr = c.get("frame") or {}
    k0 = (fr.get("keys") or [{}])[0] if fr.get("mode") in ("auto", "manual") else {}
    cx, cy = float(k0.get("cx", 0.5)), float(k0.get("cy", 0.42))
    z = max(1.0, float(L.get("zoom") or 1))
    if sw / sh > a:
        ch, cw = sh / z, sh / z * a
    else:
        cw, ch = sw / z, sw / z / a
    cw, ch = _even(cw), _even(ch)
    crop = (f"crop={cw}:{ch}:{max(0, min(sw - cw, sw * cx - cw / 2)):.0f}:{max(0, min(sh - ch, sh * cy - ch / 2)):.0f}")
    fg = [crop] + (["hflip"] if mirror else []) + color_filters(adj) + [f"scale={pw}:{H}:flags=lanczos"] + sharpen_filter(adj)
    bg = L.get("bg") or "blur"
    if isinstance(bg, str) and bg.startswith("#"):
        return ",".join(fg) + f",pad={W}:{H}:{x}:0:color=0x{bg.lstrip('#')}"
    sig = max(8.0, 40.0 * W / 1920)
    return (f"split=2[{tag}fa][{tag}ba];[{tag}ba]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"gblur=sigma={sig:.1f},eq=brightness=-0.07:saturation=0.8[{tag}bg];[{tag}fa]{','.join(fg)}[{tag}fg];"
            f"[{tag}bg][{tag}fg]overlay={x}:0")


def video_chain(c: dict[str, Any], m: dict[str, Any], W: int, H: int, fps_str: str,
                mirror_all: bool, frames: int, tag: str = "x") -> str:
    """Bir video klip üçün filtr zənciri (input → [W x H], yuv420p)."""
    f: list[str] = []
    if m.get("hdr"):
        # böyük HDR mənbə (məs. 4K → 1080p): eyni nisbətdə, kadraj açarı yoxdursa əvvəl kiçilt, sonra tonemap — ~4x sürətli
        mw, mh = int(m.get("width") or 0), int(m.get("height") or 0)
        if (mw > W and mh > H and abs(mw / mh - W / H) < 0.01 and not c.get("layout") and not c.get("split")
                and not ((c.get("frame") or {}).get("mode") in ("auto", "manual") and (c.get("frame") or {}).get("keys"))
                and abs(float((c.get("frame") or {}).get("rotate") or 0)) <= 0.05):
            f.append(f"scale={W}:{H}:flags=lanczos")
        f.append(HDR_TO_SDR)
    if c.get("layout"):  # dərs kadrı: danışan paneldə (kadraj yerinə)
        adj = c.get("adjust") or {}
        f.append(_layout_chain(c, m, W, H, bool(adj.get("mirror")) ^ bool(mirror_all), adj, tag))
        f.append(f"setsar=1,{retime(m, fps_str)},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames},"
                 f"setpts=PTS-STARTPTS,format=yuv420p")
        return ",".join(f)
    if c.get("split"):  # iki nəfər: kadraj əvəzinə iki pəncərə
        f.append(split_graph(c["split"], W, H, tag))
        c = {**c, "frame": None}
    fr = c.get("frame") or {}
    rot = float(fr.get("rotate") or 0)
    if abs(rot) > 0.05:
        # içəri doğru böyütmə: qara künc uydurulmur, kənar kəsilir
        f.append(f"rotate={rot}*PI/180:ow=iw:oh=ih:c=black")
        import math

        r = math.radians(abs(rot))
        sw, sh = float(m["width"]), float(m["height"])
        z = math.cos(r) + max(sw / sh, sh / sw) * math.sin(r)
        f.append(f"scale=iw*{z:.4f}:ih*{z:.4f},crop=iw/{z:.4f}:ih/{z:.4f}")
    if fr.get("mode") in ("auto", "manual") and fr.get("keys"):
        s = float(fr.get("s") or 1)
        bw, bh = float(fr.get("baseW") or 1), float(fr.get("baseH") or 1)
        cw = f"iw*{bw * s:.5f}"
        ch = f"ih*{bh * s:.5f}"
        cx = _lerp_expr(fr["keys"], "cx", float(c["srcIn"]))
        cy = _lerp_expr(fr["keys"], "cy", float(c["srcIn"]))
        f.append(f"crop=w='{cw}':h='{ch}':x='max(0,min(iw-ow,iw*({cx})-ow/2))':"
                 f"y='max(0,min(ih-oh,ih*({cy})-oh/2))'")
        push = float(fr.get("push") or 1)
        pull = float(fr.get("pull") or 1)
        if fr.get("z0") is not None and fr.get("z1") is not None:
            # davamlı kamera: z0 → z1 xətti (bütün video boyu bir istiqamət, kəsimlərdə miqyas eyni)
            d = max(0.1, float(c["srcOut"]) - float(c["srcIn"]))
            z0, z1 = float(fr["z0"]), float(fr["z1"])
            f.append(zoom_filter(f"({z0:.5f}+{z1 - z0:.5f}*min(n_/30,{d:.3f})/{d:.3f})"))
        elif (push > 1.005 or pull > 1.005) and m.get("width") and m.get("height"):
            # virtual kamera: push — klip boyu 1 → push (yaxınlaşma), pull — pull → 1 (uzaqlaşma); hamar (smoothstep)
            cwp, chp = _even(float(m["width"]) * bw * s), _even(float(m["height"]) * bh * s)
            d = max(0.1, float(c["srcOut"]) - float(c["srcIn"]))
            u = f"min(t,{d:.3f})/{d:.3f}"
            e = f"(3*pow({u},2)-2*pow({u},3))" if fr.get("ease") else u
            k = f"(1+{push - 1:.4f}*{e})" if push > 1.005 else f"({pull:.4f}-{pull - 1:.4f}*{e})"
            f.append(zoom_filter(k.replace("t", "(n_/30)")))
    adj = c.get("adjust") or {}
    if bool(adj.get("mirror")) ^ bool(mirror_all):
        f.append("hflip")
    fit = f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos"
    # böyük mənbə (4K): nöqtəvi rəng düzəlişi kiçildilmiş kadrda hesablanır — gözlə fərqlənmir (std < 1,5/255), xeyli sürətli.
    # denoise/soften piksel qonşuluğuna baxır, ona görə onlarda köhnə sıra (mənbə ölçüsündə) qalır
    spatial = float(adj.get("denoise") or 0) > 0.01 or float(adj.get("soften") or 0) > 0.01
    if int(m.get("width") or 0) > W and int(m.get("height") or 0) > H and not spatial:
        f += [fit, *color_filters(adj)]
    else:
        f += [*color_filters(adj), fit]
    f += sharpen_filter(adj)
    f.append(f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,{retime(m, fps_str)}")
    f.append(f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames},"
             f"setpts=PTS-STARTPTS,format=yuv420p")
    return ",".join(f)


def _audio_filters(project: dict[str, Any], plan: dict[str, Any], media: dict[str, Any], media_root: Path,
                   add_input: Callable[[dict[str, Any], float, float], int]) -> list[str]:
    """Səs qrafı: danışıq, səsləndirmə, musiqi, SFX → [aout]."""
    filters: list[str] = []
    mix = {**DEFAULT_MIX, **(project.get("mix") or {})}
    total = plan["total"]
    ef = _end_fade(project, total)
    buses: dict[str, list[str]] = {}
    clean = project.get("voiceClean") or {}
    for i, a in enumerate(plan["audio"]):
        c = a["clip"]
        m = media[c["media"]]
        vc = clean.get(m["id"]) if a["kind"] == "speech" else None
        if vc and vc.get("file") and (media_root / vc["file"]).is_file():
            m = {**m, "file": vc["file"], "isImage": False}  # arxa səsi təmizlənmiş danışıq (orijinal dəyişmir)
        k = add_input(m, float(c["srcIn"]), a["dur"])
        ms = int(round(a["start"] * 1000))
        bus = "voice" if c.get("role") == "voiceover" else a["kind"]
        vol = float(c.get("volume", 1) if c.get("volume") is not None else 1) * float(mix.get(bus, 1))
        filters.append(f"[{k}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                       f"asetpts=PTS-STARTPTS,atrim=0:{a['dur']:.4f},volume={vol:.3f}{_afades(c, a['dur'], a.get('edgeIn', 0.0), a.get('edgeOut', 0.0))},adelay=delays={ms}:all=1[a{i}]")
        buses.setdefault(bus, []).append(f"[a{i}]")
    bus_out = []
    for bus, labs in buses.items():
        if len(labs) == 1:
            filters.append(f"{labs[0]}apad,atrim=0:{total:.4f}[bus_{bus}]")
        else:
            filters.append(f"{''.join(labs)}amix=inputs={len(labs)}:normalize=0:duration=longest,apad,atrim=0:{total:.4f}[bus_{bus}]")
        bus_out.append(bus)
    if project.get("speechChain") and "speech" in buses:  # danışıq səviyyəsinin bərabərləşdirilməsi (zəif hecalar eşidilsin)
        filters.append(f"[bus_speech]{project['speechChain']},apad,atrim=0:{total:.4f}[bus_speechL]")
        bus_out = [b if b != "speech" else "speechL" for b in bus_out]
        buses["speechL"] = buses.pop("speech")
    if mix.get("duck") and "music" in buses and ("speech" in buses or "voice" in buses):
        key = "speech" if "speech" in buses else "voice"
        filters.append(f"[bus_{key}]asplit=2[bk_main][bk_side]")
        filters.append("[bus_music][bk_side]sidechaincompress=threshold=0.02:ratio=8:attack=30:release=500:makeup=1[bus_music_d]")
        labels = [("bk_main" if b == key else "bus_music_d" if b == "music" else f"bus_{b}") for b in bus_out]
    else:
        labels = [f"bus_{b}" for b in bus_out]
    aend = f"afade=t=out:st={total - ef:.4f}:d={ef:.4f}" if ef > 0 else "anull"
    if labels:
        filters.append(f"{''.join(f'[{l}]' for l in labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,"
                       f"atrim=0:{total:.4f},{aend}[aout]" if len(labels) > 1 else f"[{labels[0]}]{aend}[aout]")
    else:
        filters.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{total:.4f},{aend}[aout]")
    return filters


def build_audio_command(project: dict[str, Any], media_root: Path, out: Path, workdir: Path) -> list[str]:
    """Yalnız səs (itkisiz WAV): hissəli render səsi görüntüdən ayrı yığır."""
    plan = render_plan(project)
    _, fps_str = fps_of(project)
    args: list[str] = ["ffmpeg", "-y", "-v", "error"]
    n = 0

    def add_input(m: dict[str, Any], ss: float, t: float) -> int:
        nonlocal n
        args.extend(_input_args(m, media_root, fps_str, ss, t))
        n += 1
        return n - 1

    fg = workdir / "audio_filter.txt"
    fg.write_text(";\n".join(_audio_filters(project, plan, media_map(project), media_root, add_input)), encoding="utf-8")
    return args + ["-filter_complex_script", str(fg), "-map", "[aout]", "-c:a", "pcm_f32le", "-ar", "48000", "-t", f"{plan['total']:.4f}", str(out)]


def with_background(project: dict[str, Any], media_root: Path, m: dict[str, Any]) -> dict[str, Any]:
    """Medianın görüntü üçün faktiki faylı: fonu dəyişdirilmiş və ya dərinlik effektli törəmə (orijinal dəyişmir, səs orijinaldan)."""
    b = (project.get("background") or {}).get(m["id"])
    base = b["file"] if b and b.get("file") and (media_root / b["file"]).is_file() else m["file"]
    x = (project.get("fxRender") or {}).get(m["id"])  # dərinlik effektləri (depthfx) — yalnız indiki mənbə üzərində hazırlanıbsa
    if x and x.get("base") == base and (media_root / x["file"]).is_file():
        return {**m, "file": x["file"], "hdr": False, "isImage": False}
    if base != m["file"]:
        return {**m, "file": base, "hdr": False, "isImage": False}
    return m


FRAME_EPS = 0.002  # vaxt 4 rəqəmə yuvarlananda (6.86667 → 6.8667) kadr ötürülməsin: axtarış və keçid kadrdan 2 ms əvvəl başlayır


def frame_ss(t: float) -> float:
    return max(0.0, t - FRAME_EPS)


def _input_args(m: dict[str, Any], media_root: Path, fps_str: str, ss: float, t: float) -> list[str]:
    if m.get("isImage"):
        return ["-loop", "1", "-framerate", fps_str, "-t", f"{t + 0.1:.4f}", "-i", str(media_root / m["file"])]
    return ["-ss", f"{max(0.0, ss):.4f}", "-t", f"{t + 0.1:.4f}", "-i", str(media_root / m["file"])]


def _end_fade(project: dict[str, Any], total: float) -> float:
    return min(max(0.0, float((project.get("endFade") or {}).get("dur") or 0)), total / 2)


def build_command(project: dict[str, Any], media_root: Path, out: Path, workdir: Path,
                  logo_path: Path | None = None, video_only: bool = False) -> list[str]:
    plan = render_plan(project)
    if plan["total"] <= 0:
        raise ValueError("Zaman xətti boşdur")
    fps, fps_str = fps_of(project)
    W, H = output_dims(project)
    media = media_map(project)
    mirror_all = bool(project.get("mirrorAll"))
    args: list[str] = ["ffmpeg", "-y", "-v", "error", "-progress", "pipe:1", "-nostats"]
    filters: list[str] = []
    idx = 0

    def add_input(m: dict[str, Any], ss: float, t: float) -> int:
        nonlocal idx
        args.extend(_input_args(m, media_root, fps_str, ss, t))
        idx += 1
        return idx - 1

    vlabels = []
    dis = dissolve_plan(project, plan["video"], media, plan["fps"])
    run_label, run_frames = None, 0  # davam edən dissolve zənciri: etiket və kadr sayı
    for i, v in enumerate(plan["video"]):
        c = v["clip"]
        m = with_background(project, media_root, media[c["media"]])
        e_in, e_out = dis.get(i - 1, 0), dis.get(i, 0)
        k = add_input(m, frame_ss(float(c["srcIn"]) - e_in / plan["fps"]), v["dur"] + (e_in + e_out) / plan["fps"])
        v = {**v, "frames": v["frames"] + e_in + e_out}
        if project.get("layout") and not c.get("broll") and not c.get("split") and m.get("hasVideo") and not m.get("isImage"):
            c = {**c, "layout": project["layout"]}  # dərs kadrı (B-roll tam ekran qalır)
        filters.append(f"[{k}:v]{video_chain(c, m, W, H, fps_str, mirror_all, v['frames'], tag=f'sp{i}')}[v{i}]")
        if e_in and run_label:
            ov = 2 * e_in
            filters.append(f"[{run_label}][v{i}]xfade=transition=fade:duration={ov / plan['fps']:.4f}:offset={(run_frames - ov) / plan['fps'] - FRAME_EPS:.4f}[x{i}]")
            run_label, run_frames = f"x{i}", run_frames + v["frames"] - ov
        else:
            if run_label:
                vlabels.append(f"[{run_label}]")
            run_label, run_frames = f"v{i}", v["frames"]
        if i + 1 >= len(plan["video"]) or not e_out:
            vlabels.append(f"[{run_label}]")
            run_label = None
    main = plan["main"]
    if vlabels:
        filters.append(f"{''.join(vlabels)}concat=n={len(vlabels)}:v=1:a=0[vcat]")
        pad = main - plan["videoEnd"]
        filters.append(f"[vcat]tpad=stop_mode=add:stop_duration={pad:.4f}:color=black[vbase]" if pad > 1e-3
                       else "[vcat]null[vbase]")
    else:
        filters.append(f"color=c=black:s={W}x{H}:r={fps_str}:d={main:.4f},format=yuv420p[vbase]")

    font = _font()
    cur = "vbase"
    # B-roll / PIP: əsas videonun üstündə, yazı və altyazının altında; səsi əsas danışığı əvəz etmir.
    # cover_pip: səhnə bütün kadrı tutur, danışan isə küncdə dairədə qalır (motion graphics videoları)
    cpips = [o for o in plan["overlay"] if o["clip"].get("mode") == "cover_pip"]
    spk_labels: list[str] = []
    if cpips:
        from PIL import Image, ImageDraw

        D = _even(W * float(cpips[0]["clip"].get("pip", {}).get("size", 0.3)))
        mask = Image.new("L", (D, D), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, D - 1, D - 1), fill=255)
        mask.save(workdir / "pip_mask.png")
        ring = Image.new("RGBA", (D + 12, D + 12), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((2, 2, D + 9, D + 9), outline=(255, 255, 255, 235), width=6)
        ring.save(workdir / "pip_ring.png")
        n = len(cpips)
        filters.append(f"[{cur}]split=2[vb_main][vb_spk]")
        filters.append(f"[vb_spk]split={n}" + "".join(f"[spk{i}]" for i in range(n)) if n > 1 else "[vb_spk]null[spk0]")
        cur = "vb_main"
        args.extend(["-loop", "1", "-i", str(workdir / "pip_mask.png")])
        mi = idx
        idx += 1
        filters.append(f"[{mi}:v]format=gray,split={n}" + "".join(f"[pm{i}]" for i in range(n)) if n > 1 else f"[{mi}:v]format=gray[pm0]")
        args.extend(["-loop", "1", "-i", str(workdir / "pip_ring.png")])
        ri = idx
        idx += 1
        filters.append(f"[{ri}:v]format=rgba,split={n}" + "".join(f"[pr{i}]" for i in range(n)) if n > 1 else f"[{ri}:v]format=rgba[pr0]")
        spk_labels = [f"spk{i}" for i in range(n)]
    cp_i = 0
    for i, o in enumerate(plan["overlay"]):
        c = o["clip"]
        m = media[c["media"]]
        k = add_input(m, frame_ss(float(c["srcIn"])), o["dur"])
        pip = c.get("pip") if c.get("mode") == "pip" else None
        if c.get("mode") == "sticker":  # şəffaf obraz (ProRes 4444 alfa) — tam kadr ölçüsündə, alfa qorunur
            chain = (f"scale={W}:{H}:flags=lanczos,{retime(m, fps_str)},"
                     f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={o['frames']},setpts=PTS-STARTPTS,format=yuva420p")
            x = y = "0"
        elif pip:  # PIP mənbənin öz nisbətində (qara zolaqsız), nazik ağ çərçivə ilə
            sc = min(0.9, max(0.15, float(pip.get("scale", 0.42))))
            bw = max(2, int(W * 0.006))
            adj = c.get("adjust") or {}
            parts = ([HDR_TO_SDR] if m.get("hdr") else []) + color_filters(adj) + [
                f"scale={_even(W * sc) - 2 * bw}:-2:flags=lanczos"] + sharpen_filter(adj) + [
                f"pad=iw+{2 * bw}:ih+{2 * bw}:{bw}:{bw}:color=white", retime(m, fps_str),
                f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={o['frames']}", "setpts=PTS-STARTPTS", "format=yuv420p"]
            chain = ",".join(parts)
            x = f"'max(0,min(W-w,W*{float(pip.get('x', 0.5)):.4f}-w/2))'"
            y = f"'max(0,min(H-h,H*{float(pip.get('y', 0.13)):.4f}-h/2))'"
        else:
            chain = video_chain(c, m, W, H, fps_str, False, o["frames"])
            x = y = "0"
        dcfg = project.get("dissolve") or {}
        if c.get("mode") == "cover" and dcfg.get("auto") in ("broll", "all"):  # üstə qoyulan tam kadr B-roll: giriş/çıxışda yumşaq solma (crossfade), sərt kəsim yox
            fd = min(float(dcfg.get("dur") or DISSOLVE_DEFAULT), o["dur"] / 3)
            fdo = min(float(c.get("fadeOut") or fd), o["dur"] / 2)  # klipdə fadeOut varsa çıxış solması daha uzun (hamar keçid)
            chain += f",format=yuva420p,fade=t=in:st=0:d={fd:.3f}:alpha=1,fade=t=out:st={o['dur'] - fdo:.3f}:d={fdo:.3f}:alpha=1"
        filters.append(f"[{k}:v]{chain},setpts=PTS+{o['start']:.4f}/TB[ov{i}]")
        a_t, b_t = o["start"], o["start"] + o["dur"] - 0.5 / fps
        filters.append(f"[{cur}][ov{i}]overlay=x={x}:y={y}:eof_action=pass:ts_sync_mode=nearest:enable='between(t,{a_t:.4f},{b_t:.4f})'[vo{i}]")
        cur = f"vo{i}"
        if c.get("mode") == "cover_pip":  # danışan: kadrın üz hissəsi dairədə, sol-aşağıda (sağda Reels düymələri var)
            pp = c.get("pip") or {}
            D = _even(W * float(pp.get("size", 0.3)))
            px = int(W * float(pp.get("x", 0.07)))
            py = int(H * float(pp.get("y", 0.6)) - D / 2)
            j = cp_i
            cp_i += 1
            filters.append(f"[{spk_labels[j]}]crop=iw*0.62:iw*0.62:iw*0.19:max(0\\,ih*0.36-iw*0.31),scale={D}:{D},format=rgba[sq{j}];"
                           f"[sq{j}][pm{j}]alphamerge[pc{j}]")
            filters.append(f"[{cur}][pc{j}]overlay=x={px}:y={py}:ts_sync_mode=nearest:enable='between(t,{a_t:.4f},{b_t:.4f})'[vp{j}];"
                           f"[vp{j}][pr{j}]overlay=x={px - 6}:y={py - 6}:ts_sync_mode=nearest:enable='between(t,{a_t:.4f},{b_t:.4f})'[vr{j}]")
            cur = f"vr{j}"
    from montaj import graphics as G

    gfx = [t for t in plan["text"] if G.is_graphic(t["clip"])]
    for i, t in enumerate(plan["text"]):
        c = t["clip"]
        if G.is_graphic(c):
            continue
        text = (c.get("text") or "").strip()
        from montaj import fonts as _fonts
        cfont = _fonts.ttf_path(c.get("font"), c.get("weight")) if c.get("font") else font
        if not text or not cfont:
            continue
        tf = workdir / f"text_{i}.txt"
        tf.write_text(text, encoding="utf-8")
        size = max(12, int(H * float(c.get("size") or 0.06)))
        pos = c.get("position") or "bottom"
        y = {"top": "h*0.08", "center": "(h-text_h)/2"}.get(pos, "h*0.88-text_h")
        xexpr = "(w-text_w)/2"
        if c.get("x") is not None and c.get("y") is not None:
            # telefonda sürüşdürülmüş yer: mərkəz nöqtəsi (0..1), kadrdan çıxmasın
            xexpr = f"max(0\\,min(w-text_w\\,w*{float(c['x']):.4f}-text_w/2))"
            if c.get("align") == "left":  # sola düzlənmiş Reels yazısı: x — sol kənar
                xexpr = f"w*{float(c['x']):.4f}"
            y = f"max(0\\,min(h-text_h\\,h*{float(c['y']):.4f}-text_h/2))"
        color = (c.get("color") or "white").replace("#", "0x")
        bg = c.get("bg") or "black@0.55"
        boxopt = ("box=0:shadowcolor=black@0.7:shadowx=2:shadowy=2" if bg == "none"
                  else f"box=1:boxcolor={bg.replace('#', '0x')}:boxborderw={max(6, size // 4)}")
        filters.append(
            f"[{cur}]drawtext=fontfile='{cfont}':textfile='{tf}':fontsize={size}:fontcolor={color}:"
            f"{boxopt}:line_spacing={size // 5}:"
            f"x={xexpr}:y={y}:enable='between(t,{t['start']:.3f},{t['end']:.3f})'[vt{i}]")
        cur = f"vt{i}"
        if c.get("underline") and c.get("x") is not None and c.get("y") is not None:  # altında qısa vurğu xətti
            ux = int(W * float(c["x"])) if c.get("align") == "left" else int(W * float(c["x"]) - size * 0.65)
            uy = int(H * float(c["y"]) + size * 0.78)
            ucol = (c.get("activeColor") or "#6CC57E").replace("#", "0x")
            filters.append(f"[{cur}]drawbox=x={ux}:y={uy}:w={int(size * 1.3)}:h={max(3, int(size * 0.1))}:color={ucol}:t=fill:"
                           f"enable='between(t,{t['start']:.3f},{t['end']:.3f})'[vu{i}]")
            cur = f"vu{i}"

    if gfx:
        theme = (project.get("brand") or {}).get("theme") or {}
        items, caps, others = [], [], []
        for t in gfx:
            c = dict(t["clip"], _start=t["start"])
            for k, ptime in enumerate(G.state_points(c)):
                items.append((f"{c['id']}__{k}", c, ptime))
                if c["type"] in G.GLASS_TYPES:  # şüşə: eyni düzülüşdə yalnız siluet (maska) — arxanı bulanıqlaşdırmaq üçün
                    items.append((f"{c['id']}__{k}__m", {**c, "_mask": True}, ptime))
            (caps if c["type"] == "caption" else others).append(c)
        rast = G.rasterize(items, W, H, theme, workdir)
        slates = [c for c in others if c["type"] == "slate"]  # intertitle: altyazıdan SONRA çəkilir (altyazını örtür, özünün `line` mətni var)
        others = [c for c in others if c["type"] != "slate"]

        def emit(group):
            nonlocal idx, cur
            for c in group:  # kartlar, başlıqlar, vurğular — animasiya ilə
                pts = G.state_points(c)
                dur = float(c["srcOut"]) - float(c["srcIn"])
                for k, ptime in enumerate(pts):
                    a = c["_start"] + ptime
                    b = c["_start"] + (pts[k + 1] if k + 1 < len(pts) else dur)
                    info = rast[f"{c['id']}__{k}"]
                    if c["type"] in G.GLASS_TYPES:  # backdrop: kadrın həmin bölgəsi bulanıqlaşdırılıb panelin altına qoyulur
                        g = G.glass_prepare(c, info, rast[f"{c['id']}__{k}__m"], W, H, workdir, f"{c['id']}_{k}")
                        args.extend(["-loop", "1", "-framerate", fps_str, "-t", f"{b - a + 0.2:.4f}", "-i", g["mask"]])
                        gout = f"vgl{idx}"
                        filters.append(G.glass_chain(c, k, len(pts), a, b, g, fps_str, idx, cur, gout))
                        idx += 1
                        cur = gout
                    args.extend(["-loop", "1", "-framerate", fps_str, "-t", f"{b - a + 0.1:.4f}", "-i", info["file"]])
                    nxt = f"vg{idx}"
                    filters.append(G.overlay_chain(c, k, len(pts), a, b, W, H, fps_str, idx, cur, nxt))
                    idx += 1
                    cur = nxt

        emit(others)
        track = G.caption_track(caps, W, H, fps, main, rast, workdir)
        if track:
            args.extend(["-i", str(track)])
            filters.append(f"[{idx}:v]format=rgba[capt];[{cur}][capt]overlay=0:0:eof_action=pass:ts_sync_mode=nearest[vcap]")
            idx += 1
            cur = "vcap"
        emit(slates)

    logo = ((project.get("branding") or {}).get("logo") or {})
    if logo.get("enabled") and logo_path and logo_path.is_file():
        args.extend(["-loop", "1", "-t", f"{main:.4f}", "-i", str(logo_path)])
        li = idx
        idx += 1
        lw = max(16, int(W * float(logo.get("size") or 0.18)))
        x, y = LOGO_POS.get(logo.get("position") or "top-right", LOGO_POS["top-right"])
        op = float(logo.get("opacity") or 1)
        filters.append(f"[{li}:v]scale={lw}:-1,format=rgba,colorchannelmixer=aa={op:.2f}[lg]")
        filters.append(f"[{cur}][lg]overlay=x={x}:y={y}:shortest=1[vlogo]")
        cur = "vlogo"

    ec = plan["endCard"]
    if ec:
        d = ec["duration"]
        bg = (ec.get("bg") or "#000000").replace("#", "0x")
        filters.append(f"color=c={bg}:s={W}x{H}:r={fps_str}:d={d:.4f},format=yuv420p[ecb]")
        ecur = "ecb"
        if ec.get("showLogo") and logo_path and logo_path.is_file():
            args.extend(["-loop", "1", "-t", f"{d:.4f}", "-i", str(logo_path)])
            li = idx
            idx += 1
            filters.append(f"[{li}:v]scale={int(W * 0.45)}:-1,format=rgba,fade=t=in:st=0:d=0.6:alpha=1[ecl]")
            filters.append(f"[{ecur}][ecl]overlay=x=(W-w)/2:y=H*0.30-h/2:shortest=1[ec1]")
            ecur = "ec1"
        lines = [(ec.get("cta") or "").strip(), (ec.get("contact") or "").strip()]
        for j, (txt, ypos, scale) in enumerate(zip(lines, ("h*0.58", "h*0.70"), (0.055, 0.035))):
            if not txt or not font:
                continue
            tf = workdir / f"end_{j}.txt"
            tf.write_text(txt, encoding="utf-8")
            col = (ec.get("color") or "#FFFFFF").replace("#", "0x")
            filters.append(f"[{ecur}]drawtext=fontfile='{font}':textfile='{tf}':fontsize={int(H * scale)}:"
                           f"fontcolor={col}:x=(w-text_w)/2:y={ypos}:alpha='min(1,max(0,(t-{0.3 + 0.3 * j:.1f})/0.5))'[ec{j + 2}]")
            ecur = f"ec{j + 2}"
        filters.append(f"[{ecur}]fade=t=in:st=0:d=0.4[ecf]")
        filters.append(f"[{cur}][ecf]concat=n=2:v=1:a=0[vfinal]")
        cur = "vfinal"
    total = plan["total"]
    ef = _end_fade(project, total)  # sonda ekran qaralıb sönür (video qaralma + səs azalması)
    if ef > 0:
        filters.append(f"[{cur}]fade=t=out:st={total - ef:.4f}:d={ef:.4f}:color=black[vout]")
    else:
        filters.append(f"[{cur}]null[vout]")
    if not video_only:
        filters += _audio_filters(project, plan, media, media_root, add_input)

    fg = workdir / "filter.txt"
    fg.write_text(";\n".join(filters), encoding="utf-8")
    args += [
        "-filter_complex_script", str(fg), "-map", "[vout]", *([] if video_only else ["-map", "[aout]"]),
        "-c:v", "libx264", "-preset", project.get("exportPreset") or "medium", "-crf", str(project.get("exportCrf") or 18),
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-r", fps_str, *(["-an"] if video_only else ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]),
        "-t", f"{total:.4f}", "-movflags", "+faststart", str(out),
    ]
    return args


def conversions(project: dict[str, Any]) -> list[str]:
    """İxracda hansı çevrilmələrin olacağını açıq izah edir."""
    out = []
    W, H = output_dims(project)
    fps, fps_str = fps_of(project)
    used = {c["media"] for c in project["clips"] if c.get("media")}
    for m in project["media"]:
        if m["id"] not in used:
            continue
        n = m["name"]
        if m.get("isImage"):
            out.append(f"{n}: şəkil → {W}×{H} hərəkətsiz video kadrları.")
            continue
        if not m.get("hasVideo"):
            continue
        if m.get("videoCodec") and m["videoCodec"] != "h264":
            out.append(f"{n}: {m['videoCodec'].upper()} → H.264 (telefon və sosial şəbəkə uyğunluğu üçün).")
        if m.get("hdr"):
            out.append(f"{n}: HDR ({m.get('colorTransfer')}) → SDR BT.709 tonemap (Instagram/TikTok-da rəng pozulmasın).")
        if (m.get("bitDepth") or 8) > 8:
            out.append(f"{n}: {m['bitDepth']}-bit → 8-bit.")
        if m.get("fps") and abs(float(m["fps"]) - fps) > 0.05:
            out.append(f"{n}: {m['fps']} fps → {fps_str} fps (layihə tezliyi).")
        clips = [c for c in project["clips"] if c.get("media") == m["id"] and (c.get("frame") or {}).get("mode") in ("auto", "manual")]
        if clips:
            fr = clips[0]["frame"]
            ch = float(m["height"]) * float(fr.get("baseH") or 1) * float(fr.get("s") or 1)
            ratio = H / max(1, ch)
            out.append(f"{n}: {fr.get('aspect')} kəsim; kəsilmiş hissə {int(ch)} px → {H} px "
                       f"({'böyütmə ' + format(ratio, '.2f') + 'x — bir az yumşalma ola bilər' if ratio > 1.05 else 'böyütmə yoxdur'}).")
        elif m.get("width") and (int(m["width"]) != W or int(m["height"]) != H):
            out.append(f"{n}: {m['width']}×{m['height']} → {W}×{H} (qara zolaqlarla sığdırılır, kəsilmir).")
    out.append("Effektlərlə montaj yenidən kodlaşdırma tələb edir: H.264 CRF 18 (yüksək keyfiyyət), AAC 192 kbit/s. "
               "Hər ixrac orijinal fayllardan yenidən hazırlanır, əvvəlki MP4 təkrar sıxılmır.")
    return out


LOUDNESS_TARGET = -14.0   # LUFS (Instagram/Reels üçün geniş yayılmış hədəf); layihədə "loudnessTarget": null — söndürür
TRUE_PEAK = -1.5


def measure_loudness(path: Path, target: float = LOUDNESS_TARGET) -> dict[str, float] | None:
    """EBU R128 ölçmə (loudnorm birinci keçid). Səs yoxdursa None."""
    import json as _json

    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
                        f"loudnorm=I={target}:TP={TRUE_PEAK}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    txt = r.stderr
    i, j = txt.rfind("{"), txt.rfind("}")
    if r.returncode != 0 or i < 0 or j < i:
        return None
    try:
        d = _json.loads(txt[i:j + 1])
        return {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
    except (KeyError, ValueError):
        return None


def loudness_filter(m: dict[str, float], target: float = LOUDNESS_TARGET) -> str:
    return (f"loudnorm=I={target}:TP={TRUE_PEAK}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
            # yumşaq limiter: AAC-dən sonra da pik −1.5 dBTP-dən aşağı qalsın (telefonda təhrif olmasın)
            f"aresample=192000,alimiter=limit=0.78:attack=3:release=60:level=false,aresample=48000")


def normalize_loudness(src: Path, dst: Path, target: float = LOUDNESS_TARGET) -> dict[str, Any]:
    """Səsi hədəf səviyyəyə gətirir (xətti düzəliş, ikinci keçid). Video axını KOPYALANIR — təkrar kodlama yoxdur."""
    m = measure_loudness(src, target)
    if not m or m["input_i"] < -70:  # səssiz və ya ölçülmədi
        shutil.copyfile(src, dst)
        return {"applied": False}
    af = loudness_filter(m, target)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(dst)], check=True)
    return {"applied": True, "before": round(m["input_i"], 1), "target": target}


DELIVERY_CAP_MB = 40.0   # telefondan söhbətdən rahat endirilən ölçü


def delivery_kbps(src: Path, cap_mb: float = DELIVERY_CAP_MB) -> int:
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                               capture_output=True, text=True, check=True).stdout.strip())
    kbps = int(cap_mb * 0.94 * 8000 / max(dur, 1) - 200)  # 6% ehtiyat, səs ~192k
    return max(1500, min(kbps, 16000))


def delivery_video_args(kbps: int) -> list[str]:
    return ["-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.25)}k", "-bufsize", f"{kbps * 2}k",
            "-profile:v", "high", "-pix_fmt", "yuv420p"]


def delivery_copy(src: Path, dst: Path, cap_mb: float = DELIVERY_CAP_MB) -> Path | None:
    """Fayl həddən böyükdürsə, eyni ölçü/kadr tezliyində yüngül H.264 nüsxə (səs kopyalanır). Kiçikdirsə None."""
    size_mb = src.stat().st_size / 1e6
    if size_mb <= cap_mb:
        return None
    kbps = delivery_kbps(src, cap_mb)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0?", *delivery_video_args(kbps), "-c:a", "copy", "-movflags", "+faststart", str(dst)], check=True)
    return dst


def render(project: dict[str, Any], media_root: Path, out: Path,
           on_progress: Callable[[float], None] | None = None, logo_path: Path | None = None) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out.with_suffix(".part.mp4")
    from montaj import incremental

    if incremental.enabled() and video_clips(project):
        try:
            st = incremental.render(project, media_root, out, on_progress, logo_path)
            print(f"hissəli render: {st['total_s']} s — yenidən hazırlanan: klip {st['clips_new']}/{st['clips']}, "
                  f"hissə {st['chunks_new']}/{st['chunks']}, səs {'bəli' if st['audio_new'] else 'yox (keş)'}")
            if on_progress:
                on_progress(1.0)
            return out
        except (RuntimeError, OSError, KeyError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"hissəli render alınmadı, tam render işləyir: {str(exc)[-300:]}")
    workdir = Path(tempfile.mkdtemp(prefix="montaj_render_"))
    try:
        cmd = build_command(project, media_root, tmp_out, workdir, logo_path)
        total = render_plan(project)["total"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert proc.stdout is not None
        for line in proc.stdout:
            if line.startswith("out_time_us=") and on_progress and total > 0:
                try:
                    on_progress(min(0.99, int(line.split("=", 1)[1]) / 1e6 / total))
                except ValueError:
                    pass
        err = proc.stderr.read() if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg render xətası: {err.strip()[-1200:]}")
        target = project.get("loudnessTarget", LOUDNESS_TARGET)
        if target is not None:
            norm = tmp_out.with_suffix(".norm.mp4")
            normalize_loudness(tmp_out, norm, float(target))
            norm.replace(tmp_out)
        tmp_out.replace(out)
        if on_progress:
            on_progress(1.0)
        return out
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
        if tmp_out.exists():
            tmp_out.unlink()
