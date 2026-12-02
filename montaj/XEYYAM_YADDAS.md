# Xəyyam Həsənov — yaddaş (2026-11-29)

Növbəti sessiyada video/karusel işinə başlamazdan əvvəl bu faylı, `montaj/MONTAJ_QAYDALARI.md`-ni və
`montaj/recipes/xeyyam_carousel/voice_profile.md`-ni oxu. Skriptlər: `montaj/recipes/xeyyam_pipeline/`.

## 1. Müştəri və sahə
- **Xəyyam Həsənov**, @xeyyam.hasan, «Təhsil mentoru». Təlim: «Öyrənməyi öyrən». Bio linki: WhatsApp (caption-a link yazılmır).
- Auditoriya: abituriyentlər, şagird/tələbələr, valideynlər, öyrənmək istəyən böyüklər. Dil: Azərbaycan, «siz» (şagirdə «sən»).
- Ton: sakit, izah edən mentor; araşdırmaya istinad edir; «Baxın», «Yəni», «Məsələn», «Unutmayın ki».
- Mövqelər: çətin öyrənmək təmbəllik deyil, üsul səhvdir; unutmaq normaldır; hər kəs fərqli öyrənir; diqqəti zorla toplamaq olmaz; multitasking illüziyadır.
- Qadağalar: nəticə vədi, uydurma rəqəm/statistika, satış məlumatı (qiymət/format) yoxdur; real nəticələri yalnız Xəyyam göndərir.
- Mövzu xəritəsi (paylaşılıb): yaddaş və unutma (Ebbinghaus, söz dilin ucunda, ad yaddaşı, qapı effekti), təkrar (1-3-7-30, aktiv xatırlama, təxmin etmək, self-explanation), diqqət (stres/yuxu/cihazlar, telefon, musiqi, multitasking), yuxu, planlama (2007 araşdırması, plan müddətini qısalt), dərs vaxtı və nəticə (U-əyri, optimal nöqtə), öyrənmə üsulu, valideyn və ev tapşırığı.

## 2. Çəkiliş setləri (geyim qrupları — paylaşım planında yan-yana qoyulmur)
A qara pərdə + boz pencək; B qara pərdə + mavi köynək; C ağ divar + qara pencək + stolüstü mikrofon; D ağ köynək + işıqlı otaq (yaxa mikrofonu cızırtı verir!).

## 3. Üç video tipi
- **Reklam:** animasiyalı, kodla yazılmış tam ekran səhnələr, SFX, musiqi; şüşə/kölgə zolağı yox; mavi/bənövşəyi yox; başqa ekspertlərə bənzəməsin.
- **Maarifləndirici (əsas):** yuxarı solda 2–3 ağ açar söz (Work Sans, hook-u təkrarlamır) + bir kiçik kodla animasiya (öz rəngi, mövzuya uyğun), animasiyaya yüngül SFX (pop 0,12 / ding 0,14). Alternativ (video 6 bəyənildi): animasiya yox, sözlərə uyğun rəngli emoji-stikerlər (ağ kontur, yumşaq kölgə, yüngül yellənmə), sual cümlələrində başın üstündə sarı «?», hook-da kamera vizörü (REC), yavaş punch-in zoom.
- **Söhbət/podcast:** yalnız ağ altyazı, hook = ən maraqlı cümlə əvvəldə; musiqi/animasiya yox.

## 4. Təsdiqlənmiş montaj metodu (hər videoda soruşmadan)
1. Xam faylı mövzulara böl, təkrarları/rejissor sözlərini/çaşmaları («aka… akademik») çıxar; video tam cümlə ilə başlayır və bitir.
2. Kəsim: cümlə sərhədində, səsin ən sakit yerində; xfade 0,1 s; söz sonundan sonra 0,22 s, sözdən əvvəl 0,14 s saxla; yalnız 0,55 s-dən uzun fasilələr kəsilir; sözün ilk/son hərfi kəsilməsin (enerji ilə yoxla).
3. Kadr: güzgü; `frame.s≈0.82`, masa bir az görünür (çox yaxın KƏSMƏ); obyekt ortada (üz+gövdə).
4. Rəng (variant «yumşaq»): shadows 0.1, contrast 1.05, depth 0.4, highlights 1.0, sharpen 0.4, brightness −0.04, saturation 0.97.
5. Arxa pərdə işığı: insan maskası ilə yalnız fona firuzə #1EBED7, 18% (bənövşəyi yox).
6. Altyazı: Montserrat 700, ağ, `#1B1B1F@0.85` kart, mikrofonun üstündə (y≈0.665 ağ otaqda, 0.80 pərdəli kadrda); cümlə-cümlə, blokda ≤3 söz; ASR səhvləri düzəlir, əmin olunmayan söz istifadəçiyə deyilir; animasiya vaxtı gizli.
7. Animasiya: cümlədən ~0,5 s gec başlayır, nitqlə sinxron, nitq bitəndən sonra donub qalmır (zərrəcik, pulsasiya).
8. Səs: DeepFilterNet `voice-clean --atten 100` + highpass; D setində əlavə `declick3.py` (klik cızırtısı) + `rustle_fix.py`; zoom varsa səsi zoomsuz renderdən götür (`fix6_audio.sh`). Söz sonları yeyilirsə `postclean.py`.
9. Musiqi: hər videoda fərqli Mixkit; nitq zolağında (300–3400 Hz) enerjisi az olsun, «sözlü» kimi səslənməsin; nitqdən 16–19 LU aşağı.
10. Təhvil: H.264 High@4.1, CRF 23, maxrate 8M, `+faststart`, ≤40 MB (100 MB-lıq fayl telefona yüklənmir).
11. İş axını: storyboard → təsdiq → montaj; videoları ardıcıl bitir, hər birini göndər, sonra növbətiyə keç.

## 5. Caption
Hook sətri + 2–3 abzas videodan + bir çağırış («Daha ətraflı üçün Direct-ə yazın» — maarifləndirici; «Bizə yazın» — reklam; karuseldə şərh sualı) + 3 heşteq (#…, #…, #təhsilmentoru). Emoji yox. Araşdırma «videoda qeyd olunan» kimi.

## 6. Karusellər (ümumi çərçivə və ideya bankı)
- Çərçivə (şablon: `montaj/recipes/xeyyam_carousel/carousel_frame_template.py`): 1080x1350, «• Xəyyam Həsənov» pill, ikon, monoşrift kicker, qalın başlıq + vurğu qutusu + italik serif, kart, «SƏNİN NÖVBƏN» (yalnız 1-ci slaydda bir sual), «Sürüşdür →», sayğac, xətt. 6 slayd: hook → niyə → 3 addım → xülasə.
- Hər karuselin fonu və metaforası fərqli (qəbz, işıqfor, yoxlama vərəqi, brauzer tabları, gecə saatı, mesajlaşma, təqvim…). Mavi/bənövşəyi yox; rəqəm/vəd yox; cümlələr məntiqli.
- Hazırlanmış mövzular (təkrarlama): təkrar 1-3-7-30, öyrənmə resepti, ev tapşırığı işıqforu, oxudum≠öyrəndim, beynində 20 tab, imtahan gecəsi, «Necə keçdi?» yerinə 3 sual, Yeni il kiçik vərdiş.
- Yeni ideya bankı: Pomodoro və fasilə; feynman üsulu (5 yaşlıya izah); flash-kart; imtahan stresi; səhv dəftəri; motivasiya vs intizam; səhər/axşam öyrənmə; qeyd tutma üsulları; oxuduğunu xülasə etmək; sosial şəbəkə və diqqət; valideyn: tərif necə edilir, müqayisə etməmək, ekran vaxtı.

## 7. Paylaşım planı qaydası
Həftədə 5 paylaşım: B.e., Ç.a., Çər., Cümə, Şənbə (Cümə axşamı və bazar boş); hər iki videodan sonra bir karusel; eyni geyim (A/B/C/D) və eyni mövzu yan-yana düşməsin. Instagram 30 gündən irəli planlaşdırmağa icazə vermir. Mövcud plan 30 Noy – 1 Yan 2027-dək hazırdır.

## 8. Növbəti sessiyada xatırlat
- 28 Dek və 1 Yan karuselləri planlanmalı (istifadəçi özü edəcək); 29–30 Dek videoları bir neçə gün sonra yeri dəyişdiriləcək.
- Real nəticə/rəy materialları Xəyyamdan gəlməlidir.
- Yeni plan 1 yanvardan sonra lazımdır.
- **Görüləcək işlər (istifadəçi, 2026-11-29):** (1) Xəyyam üçün yeni karusellər hazırlamaq (ideya bankından, §6); (2) dekabr ayında 1–2 dəfə kreativ çəkiliş — ssenari/çəkiliş planı təklif et (yeni set, mövzular, hook-lar; geyim qruplarından fərqli görüntü).
