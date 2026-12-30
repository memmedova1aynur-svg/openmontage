---
name: suretli-montaj
description: "Bütün müştərilər üçün güclü və sürətli montaj + analiz aləti. Xam videonu montajdan əvvəl analiz edir, hazır videoda səhvi saniyəsi və düzəlişi ilə göstərir (müştərinin bəyəndiyi videolardan öyrənir), sıfırdan yığır, kiçik düzəlişi yalnız dəyişən hissəni yenidən yığmaqla edir, Premiere tərzli keçid və motion design yazıları qoyur. Reels, reklam videosu, montaj, düzəliş, 'bu videonu yoxla/analiz et' istənəndə HƏMİŞƏ işlət."
---

# Sürətli montaj və analiz

Qayda mənbəyi: `montaj/MONTAJ_QAYDALARI.md` (§16 bu alət). Müştəri işindən əvvəl: `python -m montaj.agency dna brief --client "<ad>"`. Orijinal dəyişdirilmir, müştərilər qarışdırılmır, media/mətn Git-ə yazılmır.

## Axın
1. **Xam analiz**: `python -m montaj.agency ekspert xam <video> --client "<ad>"` — kadr ölçüsü, işıq/rəng fərqi, səs gücü, pauzalar.
2. **İlk plan**: `python -m montaj.agency tez hazirla <xam> --out projects/<müştəri>/analysis/<iş> --client "<ad>" [--start s --end s] [--sozler "terminlər"]`
   → `plan.json`: kəsim, altyazı, yüngül zoom, kadr, səs hazırdır. `_subheli` sözləri və bütün altyazını OXU, düzəlt; `_kesimler` məntiqlidirmi bax.
3. **Yaradıcı qat** (plan.json-da): başlıqlar `ust`, keçidlər `kecid`, musiqi `musiqi`, effektlər `effekt`, son kart `kart`. Sonra `tez ses plan.json`.
4. **Əvvəl kadra bax**: `tez kadr plan.json --t 0.5,3,8 --out <prefiks>` (özül yığılandan sonra). Tam yığımdan əvvəl düzəlt.
5. **Yığ**: `tez yig plan.json --out <mp4>` (arxa planda işlət).
6. **Yoxla (məcburi qapı)**: `ekspert yoxla <mp4> --client "<ad>" --sekil <jpg>` — `✗` varsa düzəlt, yenidən yığ, sonra göndər. Şəklə bax; «gözlə/qulaqla bax» siyahısı alətlə ölçülmür, özün yoxla.
7. **Düzəliş**: plan.json-da yalnız deyilən yeri dəyiş, `tez yig` — yalnız dəyişən hissələr yığılır. Hazır mp4-ün üstünə yığma.
8. İstifadəçi videonu təsdiqləyəndə/qaytaranda: `ekspert oyret <bəyənilənlər…> --pis <qaytarılanlar…> --client "<ad>"` (ən az 3 bəyənilən). Nəticədə «tutulmayan» varsa bunu açıq de. Düzəlişi `feedback add` ilə yaz.

## Plan sahələri
- `hisseler` [[başla, bit]] mənbə saniyələri · `vf` (məs. `hflip`) · `lut` [.cube] · `sac` saçdakı ağ ləkə · `maska_y` maska pəncərəsinin yuxarısı (0–840) — bunlar dəyişsə özül yenidən yığılır.
- `kadr` [böyütmə, x, y] (≤1.4) · `merkez` zoom mərkəzi · `zoom` [[a, b, z1, z2, növ]]: `s` sabit, `p` sürətli dayanan, `e` yumşaq (Premiere «ease»). Adi video ≤1.10, reklam ≤1.15.
- `kecid`: `{"t": s, "nov": "zoom|sol|sag|yuxari|asagi|firlanma"}` — yalnız fikir dəyişən kəsimdə; reklamda 4–8, adi videoda 0–2.
- `ust` elementləri (danışanın ARXASINDA qalır): `soz` {m, a, b, x, y, olcu, ceki, reng, bucaq, qovs, anker, giris}, `xett`, `daire`, `eyri`, `kesisme`.
  - `giris`: `h` hərf-hərf qalxır, `m` xəttin altından açılır, `p` vuruşla gəlir, `s` yandan, `q` aşağıdan; `qat: 1–3` arxada gecikən kontur qatları (`qat_dy`, `qat_dx`) — motion design, reklam üçün.
  - Hərəkətdə bulanıqlıq avtomatikdir.
- `alt` altyazı {a, b, setir[1–2], xett} · `alt_yer`, `alt_olcu`, `alt_reng` · `kart`, `kart_s` son kart.
- `musiqi`: `{"fayl": …}` və ya `{"hisse": [[vuruş, "a|b|c|d"]], "b": .5, "seed": n, "tr": ton, "var": 0|1, "db": -13}` — hər videoda başqa seed/tr. `effekt`: [[t, wav, dB]] (earshot skill-i ilə yarat).

## Təcrübədən (bütün müştərilər)
Rəng düzəlişi BİR dəfə, orijinaldan. Zoom az. Baş üstü boşluq çox olmasın. Yazı əlin, üzün, rəfin üstünə düşməsin. Musiqi son sözləri örtməsin. Videolar bir-birinin kopyası olmasın. İlk kadr hərəkətli. Uydurma səhnə/insan yoxdur. Maks. 90 s.

## Vaxt (4 nüvə, ölçülüb)
38 s video: ağır mərhələ ≈100 s (bir dəfə), qrafika ≈90 s, bir yazının düzəlişi ≈15 s. İlk plan: 60 s xam material ≈55 s. İstifadəçiyə yalnız ölçülmüş vaxtı de.
