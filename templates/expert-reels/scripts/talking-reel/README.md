# talking-reel — danışan ekspert reeli (Aynur Həkimova üslubu)

Uzun müsahibədən 60–70 s-lik Instagram reeli: güclü hissələr birləşdirilir, fasilə və "ə/ı" kimi
doldurucular çıxarılır, söz kəsilmir. Müştəri materialı, transkript və musiqi faylı repoda saxlanmır.

## Üslub (style.json → `reel_cfg`, son təsdiq 2026-12)
- Güzgü (hflip) həmişə açıq. Söhbət videosu: sadə ağ altyazı, çox editlənmiş görünmür.
- Kadraj: `frame_mode: "seat"`, `s 0.61`, `face_y 0.41` — oturduğu yerdən, ortada; döşəmə görünmür, çox yaxın deyil.
- Rəng: orijinal tonlar + soyuq (`temperature 8400`, `wbPreserve`) + `sharpen 0.35`. İsti/sarı ton yox.
- Alt zolaq (`cap_band`, top 0.86) — hər videoda fərqli rəng; `cap_style.base` (outline/soft/box/active/left) hər videoda fərqli;
  istəyə görə `hook` (ilk 3 s sual), `label`, `frame`. Variantlar style.json-dadır.
- `rotate`: narıncı divan/üçbucaq fonu 3.4, qara pərdə fonu 2.2.
- Musiqi: Mixkit "Close Up" (mixkit-1167), yumşaq, ducking ilə (plan.json). mp3 `~/montaj-data/assets/music/mixkit-1167.mp3`
  və ya `REEL_MUSIC` mühit dəyişəni; yoxdursa mixkit.co-dan yenidən yüklə.
- Post caption: qısa — 1 cümlə, 1 sual, 3 heşteq.

## Axın
1. Mövzu blokları seç (söz vaxtları ilə): `mk.mk("rNN", "w2.json", mid, pid, out, [((s,e),"altyazı"), ...], rotate=2.2)`.
2. `python3 reel.py rNN/cfg.json prep` → `build`.
3. Doldurucuları yoxla:
   - `fill_tx.py <src> <a> <b> <out.json>` — faster-whisper large-v3-turbo, doldurucu promptu ilə (ə/ı görünür).
   - `an.py <r> <pid> <mid>` — hissələr, üst-üstə düşmə, uzun sözlər (>0.3 s, sim. başına >0.14 s) + spektrogram vərəqləri.
     Düz, uzanan harmonika = "ə/ı".
   - `pr.py <r> a:b ...` — dB profili; yalnız ≈ -20 dB (nisbi) və aşağı çuxurda kəs.
   - `chk.py <r> <pid>` — hissə kənarlarında səs səviyyəsi (> -18 dB xəbərdarlıq).
   - `setp.py <r> P.json` — təsdiqlənmiş hissələri (pieces) cfg-yə yaz.
   - `fixp.py <r>` (bir dəfə) — söz içindəki mikro-boşluqları birləşdir; sonra `ext.py <r>` — söz sonları səs sönənə qədər.
4. `python3 reel.py rNN/cfg.json build` → `render` → `send_reels/<out>.mp4`.
5. Giriş sualı yavaşdırsa: `speedin.sh in.mp4 out.mp4 <T> 1.2` (T = ilk sual hissələrinin cəmi).

Qeyd: verify-in "kəsim sözün içinə düşür" xəbərdarlığı köhnə transkriptdən gəlir, tez-tez yanlışdır — dB ilə yoxla.
Bitişik bloklarda mk ehtiyatı üst-üstə düşə bilər → `pieces` ilə əl ilə düzəlt.

## Mühit dəyişənləri
`REEL_SRC_PROJECT` (default `aynur-hekimova`), `REEL_OUT` (default `./send_reels`), `REEL_PLAN`, `REEL_MUSIC`, `MONTAJ_DATA_DIR`.
