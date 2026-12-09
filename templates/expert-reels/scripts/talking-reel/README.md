# talking-reel — danışan ekspert reeli (Aynur Həkimova üslubu)

Uzun müsahibədən 60–70 s-lik Instagram reeli: güclü hissələr birləşdirilir, fasilə və "ə/ı" kimi
doldurucular çıxarılır, söz kəsilmir. Müştəri materialı, transkript və musiqi faylı repoda saxlanmır.

## Üslub (style.json → `reel_cfg`)
- Güzgü (hflip) həmişə açıq, kadr pəncərəsi `s=0.72`, dinamik (dynamic) kadraj, hissələr arasında eyni kadr.
- Rəng: sharpen .14, temperature 7600, tint -0.03, shadows .25, saturation 1.05, contrast 1.03.
- `rotate`: narıncı divan/üçbucaq fonu 3.4, qara pərdə fonu 2.2.
- Altyazı: ağ Montserrat, `cap_size 0.034`, sətirdə ≤18 simvol, `cap_hold`; aşağıda bulanıq,
  tünd-yaşıl (#0A2A23, 0.78) "şüşə zolaq" (`cap_band`, yuxarı sərhəddə 2 px ağ xətt; `montaj/render.py`).
- Musiqi: Mixkit "Close Up" (mixkit-1167), yumşaq, ducking ilə (plan.json). mp3 `~/montaj-data/assets/music/mixkit-1167.mp3`
  və ya `REEL_MUSIC` mühit dəyişəni; yoxdursa mixkit.co-dan yenidən yüklə.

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
4. `python3 reel.py rNN/cfg.json build` → `render` → `send_reels/<out>.mp4`.

Qeyd: verify-in "kəsim sözün içinə düşür" xəbərdarlığı köhnə transkriptdən gəlir, tez-tez yanlışdır — dB ilə yoxla.
Bitişik bloklarda mk ehtiyatı üst-üstə düşə bilər → `pieces` ilə əl ilə düzəlt.

## Mühit dəyişənləri
`REEL_SRC_PROJECT` (default `aynur-hekimova`), `REEL_OUT` (default `./send_reels`), `REEL_PLAN`, `REEL_MUSIC`, `MONTAJ_DATA_DIR`.
