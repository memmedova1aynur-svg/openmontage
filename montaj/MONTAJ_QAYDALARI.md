# Montaj qaydaları — TƏK MƏNBƏ (hər videoda məcburi)

Drive linki + montaj sorğusu gələndə **yalnız bu fayl** oxunur. Başqa qayda faylına baxmaq lazım deyil (köhnə qayda faylları silinib). `IS_AXINI.md` yalnız
**əmr istinadıdır** (fx, bg, karusel, seminar, kurs, tədbir və s. necə işlədilir); ziddiyyətdə bu fayl keçərlidir.
Müştəri profilindən (`templates/expert-reels/experts/<ad>.json`) yalnız **müştəriyə aid** olanlar götürülür: rəng ailəsi, şrift,
ad/titul, lüğət və müştərinin istifadəçi tərəfindən təsdiqlənmiş öz məhdudiyyətləri. "Araya kadr/B-roll yoxdur" kimi qadağa profilə yazılmır: B-roll və animasiya hər videoda storyboardda təklif olunur, lazımdırsa qoyulur, lazım deyilsə qoyulmur — qərarı istifadəçi verir. Ümumi qayda profilə yazılmır.

## 1. İş axını
1. Link gələndə ilkin sorğu yoxdur. Yalnız müştəri adı bilinmirsə onu soruş. Qovluqda bir neçə video varsa — **ardıcıl**, hər biri ayrı.
2. `new --title "<ad>" --link "<link>" --client "<Profil adı>" --type <N>` → `storyboard <pid> --quick` → `framefix` → `voice-clean`
   → transkripti oxu (`retakes` köməkçidir) → `music`.
3. **Hər video üçün 3 storyboard variantı (məcburi; mövzu imkan verirsə 5-ə qədər).** Variantlar bir-birindən tamamilə fərqli montaj üslubu olmalıdır
   (montaj növü, animasiya ilə cümləyə bağlı və ya birbaşa kadr dəyişmə, hook üsulu, ritm, tipoqrafiya, musiqi) — yalnız rəng/mətn fərqi yox.
   **Üslub dəstləri:** hər variant FƏRQLİ dəstdən qurulur (`python -m montaj.kits list`: classic, editorial, colorblock, handnote, kinetic).
   `storyboard` çıxışı müştərinin son/rədd edilmiş dəstləri xaric 3 dəst təklif edir. Plan parçası:
   `python -m montaj.kits build <dəst> content.json --theme theme.json` (məzmun YALNIZ danışıqdan; dəst qrafika, altyazı, SFX və hamar zoomu verir).
   `variants` fərqi yoxlayır (`montaj/difference.py`: fərqli dəst + 7 oxdan ≥4-də fərq) və müştəri yaddaşına baxır (`montaj/memory.py`); uyğunsuzluqda
   dayanır (`--force` yalnız istifadəçi bilərəkdən istəyəndə). Rəngdən başqa hər şey fərqli olmalıdır.
   **Hero videolar (reklam, brend, vacib bir video):** variantlardan ən azı biri bəzək rejimində olur — həmin videoya xas, sıfırdan yazılmış səhnə
   (`montaj/atelier.py`, `skills/creative/atelier-scenes.md`); hazır `scenes` şablonundan kopyalama yoxdur. Müddəti storyboardda yazılır.
   **Referans:** istifadəçi nümunə video verəndə `python -m montaj.refstyle analyze <video> --name <ad> --sheet-dir <qovluq>` → kontakt şəklinə bax,
   `decide` ilə qərarları yaz (hook, tipoqrafiya, keçid, B-roll, səs, retention). Qərarlar istifadəçi təsdiq edənə qədər (`approve`) fərziyyədir;
   yalnız təsdiqlənənlər planlaşdırmada istifadə olunur. Referans kopyalanmır, video/kadr/transkript repoya yüklənmir (`skills/creative/reference-learning.md`).
   Variantı ən keyfiyyətli, ən maraqlı və izləyicini sona qədər saxlayan formada qur — **render vaxtına görə sadələşdirmə**. Hər variantın yanında:
   **təxmini montaj müddəti** və bu video üçün **niyə** seçilib (reklamda — hansı daha çox geri dönüş gətirər). Qərar istifadəçinindir.
   `variants <pid> A.json B.json C.json` → `storyboard_variantlari.jpg` (360p proksidən, saniyələr; video önizləmə üçün `--mp4`).
   **Hər təklif həm yazılı, həm şəkilli göndərilir** (heç vaxt yalnız mətn). `fx` (arxada yazı, sticker və s.) olan variantda onun şəkli ayrıca: `fx <pid> --preview --spec '{...}'` → `effektler.jpg` (~7 s); `variants` önizləməsi `fx`-i göstərmir.
   Göndər: storyboard şəkli + variant izahları + 2–3 musiqi nümunəsi + `kadraj.jpg` + material qeydləri. İstifadəçi ilə birlikdə seçilir.
4. Seçimdən sonra: `choose <pid> <plan.json>` → `render <pid>` (preflight daxildir) → `verify <pid>` → yekun `_ig.mp4` + 2–4 sətir.
5. İstifadəçi təsdiq edəndən sonra: `choose <pid> --remember [--rejected kit1,kit2]` (profilin `history`, `approved`, `rejected` sahələrinə yazır; təsdiqsiz və fərziyyə heç nə yazılmır). Son 2 videoda işlənmiş və rədd edilmiş dəst təklif olunmur.
5a. **Preflight 4 avtomatik yoxlama edir (`montaj/checks.py`, əl ilə yoxlama lazım deyil):** (1) kəsim sərhədləri — söz yarımçıq kəsilirsə/son hecası riskdədirsə xəbərdarlıq; (2) danışıq səsi — `voice-clean` səsi boğursa (2–8 kHz −3.5 dB-dən çox azalıb) avtomatik orijinal səsə qayıdır; (3) kadraj — üz mərkəzdən ±4%-dən çox sapırsa avtomatik mərkəzləşdirir; baş üstü boşluq/üz ölçüsü rəqəmlə yoxlanır; (4) rəng — dəri tonunda qırmızılıq/sarılıq/solğunluq, klipler arası işıq fərqi və `look` hədləri. "bad" qalanı render-dən əvvəl düzəlt, "warn" olanı nəzərdən keç.
6. **Tam render bir dəfə.** Səhvlər renderdən əvvəl (variants, preflight) tutulur. `verify` yalnız yekun faylda, bir dəfə.

## 2. Hər videoda məcburi
**Kadr.** `framefix`: əyrilik düzəlir, obyekt ortalanır, baş üstü, aşağı və yan boşluq ayarlanır; uzaqdan çəkilibsə düzgün yaxınlaşdırılır
(≤1.12x, çoxu lazımdırsa bunu yaz). Yazı və kartlar bədənin böyük hissələrini örtmür; yer lazımdırsa kadr 2 hissəyə bölünür
(danışan bir hissədə, element digərində). Üz heç vaxt örtülmür.

**Element növbəsi (B-roll, animasiya, kart, birbaşa kadr dəyişmə).** Element girəndə ya tam kadr dəyişir (ekspert görünmür —
ya B-roll, ya animasiya), ya kadr bölünür; yarıörtmə yoxdur. Dəyişiklik **fikir bitəndən sonra** olur. 0.1–1 s göstərilən
element və ya ekspert olmaz: element ən azı ~2 s, elementlər arasında ekspert ən azı ~2 s. Bəzi videoda animasiya danışıqdakı
cümlələrə bağlı ekranda gəlir, bəzisində birbaşa kadr dəyişir — **videoya və mövzuya görə sən seç**. "Hər videoda B-roll/animasiya
olmalıdır" və ya "hamısı dümdüz olmalıdır" kimi qayda yoxdur.

**Hook və axıcılıq.** İlk saniyələr `skills/creative/hook-design.md` ilə seçilir (üsul + səbəb 1 cümlə); danışığın sırası dəyişmir.
Video başdan sona izləyicini saxlamalı, dinamik olmalıdır — mexaniki "hər N saniyə effekt" yoxdur, dinamika məzmundan gəlir.
`skills/creative/broll-function.md`: hər elementin funksiyası və izah etdiyi fikir var; yoxdursa qoyulmur.

**Kəsim və pauza.** Yalnız təkrar, alınmayan cəhd və kənar söhbət çıxır. Söz və heca kəsilmir. Vurğu yaradan və ya fikri anlamağa vaxt
verən pauza qalır; saniyə həddi ilə mexaniki kəsim yoxdur. Arxa səs kəsiləndə/təmizlənəndə ekspertin səsi dəyişmir (`voice-clean`).

**Zoom və keçidlər (MƏCBURİ — icra statusu §4; icra olunana qədər də qayda qüvvədədir, §4-dəki əvəzi tətbiq olunur).** Zoom yalnız hamar və yumşaq olur: planda `zooms` standart olaraq hamardır (smoothstep yaxınlaşma + qısa hamar geri çəkilmə, `scale` ≤1.12), `multicam` calm da hamardır. `smooth:false` (sıçrayış) işlədilmir.
Kəsimdə keçid hiss edilməməlidir: kəsim cümlə sərhədində, səsin ən sakit yerində, 12 ms səs keçidi, lazım olsa J/L-cut. Sərt sıçrayış yoxdur.

**Altyazı.** `skills/creative/caption-typography.md`: 4 rol ayrıdır (altyazı, hook, vurğu, CTA); Azərbaycan hərfləri düzgün; ≤2 sətir;
safe zone; mətn bloku enin ≤86%-i; kontrast kifayət qədər. ASR səhvləri `corrections` ilə düzəlir; mənanı dəyişən təxmin yoxdur — şübhəli sözlər siyahıda.

**Musiqi.** Standart olaraq VAR (yalnız istifadəçi bu müştəri/video üçün "yox" deyibsə istisna). Dinamik və sahəyə uyğun (uşaq/ana → şən kids;
təhsil/reklam → educational/corporate; hekayə/psixologiya → mövzuya uyğun, amma yavaş piano və kədərli yox). Yalnız CC0 və Mixkit; CC-BY və
qeyri-kommersiya yox. Planda `volume`/`vol` yazma — `"auto"` (danışıqdan ≈16 LU aşağı).

**SFX.** Videoya və vizual elementə uyğun seçilir; hər SFX bir elementə bağlıdır; element silinirsə SFX də silinir; köhnə versiyadan qalan SFX olmur.

**Rəng.** `look: auto`. Şablon, müştəriyə bağlı sabit filtr, saturation artımı, üz/dəri emalı yoxdur. Brend rəngi yalnız altyazı və qrafikaya aiddir.

**Çıxış.** Instagram üçün 1080x1920 (4K göndərilmir), H.264, −14 LUFS, pik ≤−1.5 dBTP. Zəmanət ("sıfır keyfiyyət itkisi", ölçülməmiş vaxt) verilmir.

**Dürüstlük.** Qiymət, tarix, əlaqə, rəqəm, çağırış, titul yalnız danışıqdan/profildən/istifadəçidən. Real olmayan məkan həqiqi kimi göstərilmir.
Müştəri mediası, transkript və şəxsi məlumat GitHub-a yüklənmir.

**Davamlılıq.** Müştərinin rəng ailəsi sabit; hook, altyazı üslubu və kart ardıcıllığı son 3 videodan (`history`) fərqli (`variation`).

## 3. YALNIZ istifadəçi deyəndə
Güzgü çevirmə (`hflip`), arxa fonu bulanıqlaşdırma/dəyişmə, ödənişli xidmət və API, hazır rəng şablonu.

## 4. Hazırda sistemdə YOXDUR (əvəzi)
- **Dəstlər çatmır:** istifadəçi `colorblock`, `kinetic`, `handnote`, `intertitle`-i rədd edib (`montaj/kit_decisions.json`); `editorial`, `frame` seçilib/təsdiqlənib. İcazə verilən dəstlər: `editorial`, `frame` (Çərçivə) və Apple üslublu şüşə dəstləri `milkglass` (süd şüşəsi kartı), `notification` (iOS bildiriş bannerı), `glasscaps` (şüşə kapsullar), `pblur` (mütərəqqi bulanıqlıq + keynote yazı) — hamısını istifadəçi seçdi — və təhlükəsiz baza `classic`. **Kamera vizörü** (`hook.viewfinder=true`: ● REC + taymkod, yalnız yuxarı künclər) HƏR dəstdə mümkündür; mövzuya uyğundursa (kamera arxası, etiraf, sirr) agent seçir, hər videoda deyil. Şüşə dəstləri üçün `content.brand_name` (profil adı) verilir. `intertitle` də rədd edildi (qeyri-peşəkar, premium deyil). 3 fərqli variant üçün çatışmayan variantlar YENİ üslub dəsti (fərqli dizayn dili, ≥4 oxda fərq) və ya bəzək rejimində (atelier) yazılmış variant kimi təklif olunur; rədd edilmiş dəst təklif olunmur. Yeni dəst təklifi əvvəl şəkil (eskiz) kimi göstərilir, istifadəçi bəyənəndən sonra qurulur.
Bunlar qaydadan azad etmir: §2-dəki qaydalar məcburidir, kod isə ayrıca işdir. İcra olunana qədər aşağıdakı əvəzi tətbiq olunur və təhvildə bunun hələ tam hamar olmadığı açıq yazılır.
- **Hiss edilməyən video keçidi (MƏCBURİ qayda, icra olunub):** danışıq kəsimində dissolve yoxdur → cümlə sərhədində, səsin ən sakit yerində kəsim + 12 ms səs keçidi + J/L-cut; yumşaq video keçidi (dissolve) İCRA OLUNUB: planda `"dissolve": {"auto": "broll", "dur": 0.2}` (B-roll giriş/çıxışı) və ya `"at": {"<növbəti klip id>": 0.3}` (konkret sərhəd). Ümumi müddət və səs dəyişmir; mənbədə ehtiyat yoxdursa və ya klip 4×yarım-keçiddən qısadırsa kəsim qalır. Danışıq kəsimlərində (eyni plan daxilində) dissolve işlətmə — onlar hiss edilməməlidir. (Hamar zoom da var.)
- **Dəstlərin məhdudiyyəti:** `colorblock` paneli kadrın yuxarı ~30%-ni, `kinetic` zolaqları isə yuxarı 5% və aşağı 24%-i örtür (video miqyaslanmır, üz yoxlanmır, əllər zolağın altında qala bilər); `handnote`/`editorial` yazıları başın üstündə yer tutur. Kadrda baxıb yoxla; bədən örtülürsə yer/ölçünü dəyiş və ya kadrı böl.
- **Bədən örtülməsi yoxlaması:** `verify`/preflight yalnız üzü yoxlayır → vizual kadrda özün yoxla, kart bədəni örtərsə kadrı böl.
- **Element ≥2 s qaydası:** preflight xəbərdarlıq edir, avtomatik düzəltmir → planda vaxtları özün düzəlt.

## 5. Plan faylı (şablon — mətnləri danışıqdan yaz)
```json
{
  "approach": "M01+M02", "title": "<qısa ad>",
  "variation": {"tone": "...", "primary": "#...", "primaryDeep": "#...", "captions": "box", "anim": "pop"},
  "corrections": [{"from": "<ASR səhvi>", "to": "<düzgün>"}],
  "captions": {"enabled": true},
  "graphics": [{"type": "title", "text": "<hook sualı>", "start": 0.15, "dur": 4.5, "y": 0.19}],
  "sfx": [{"kind": "pop", "t": 0.2}],
  "music": [{"start": 0.0, "volume": "auto", "fadeIn": 1.2, "fadeOut": 2.0, "duck": true, "file": "<music çıxışındakı fayl>"}],
  "look": "auto"
}
```
`variation` `storyboard` çıxışındakı təklifdən götürülür. Qrafika `y`-ləri preflight-da interfeys zonasına görə avtomatik düzəlir.
Azərbaycan dili: `ə ğ ı İ ö ü ş ç` şriftdə olmalıdır; `i→İ`, `ı→I` (`lib/az_text`); rəqəmlər `1 200`, `4,5`.

## Sonluq effekti: «Qaralma» (Fade to black)
- Müştərinin bəyəndiyi effekt: video bitəndə ekran yumşaq qaralıb yox olur (səs də eyni vaxtda sönür). Adı: **Qaralma / Fade to black**.
- Planda: layihə səviyyəsində `"endFade": {"dur": 0.45}` (render.py: son `dur` saniyədə `fade=out` + `afade`). Hər videoya avtomatik qoyulmur — istifadəçi «qaralma qoy» deyəndə və ya lazım olanda işlədilir.


## Üç səviyyəli üslub sistemi və təhvildən əvvəl yoxlama siyahısı (2026-11, təcrübədən)

**Üç səviyyə (hər müştəri üçün):**
- **Reklam:** animasiyalı, dinamik. Arxada yazı, fokus/qaralma, tam ekran kodla yazılmış animasiya səhnələri (kitabxana, taymer, batareya və s.), SFX hər animasiyaya bağlı, musiqi. Şüşə (glass) effekti və kölgə kimi bulanıq zolaq QADAĞANDIR. Hər reklamın animasiya dili və rəng ailəsi fərqli olmalıdır (başqa ekspertin editinə oxşamasın; mavi/bənövşəyi yox).
- **Maarifləndirici:** reklam ilə söhbət arasında. Sadə, səmimi, «məsləhət verirəm» hissi. Yuxarı solda 2-3 açar söz yazısı + videoya bir kiçik animasiya (hər video üçün öz mövzusuna uyğun, öz rəngi). SFX yoxdur, B-roll yoxdur.
- **Söhbət / sual-cavab / podcast:** yalnız sadə ağ altyazı. Animasiya, B-roll, ikon, rol, banner, musiqi yoxdur. Hook = ən maraqlı cümlə əvvələ çıxarılır (sonra sual-cavab bütöv).

**Hər videoda mütləq:** güzgü çevirmə, üzü ortalama (kadraj), əyriliyin ölçülməsi və düzəldilməsi, rəng korreksiyasının ÖLÇÜLƏREK yoxlanması (avtomatik korreksiya çox zaman yalnız kəskinlik 0.14 qoyur: kontrast/dərinlik/kölgə açma/parlaq nəzarət/canlılıq/kəskinlik əl ilə gücləndirilir, orijinalla parlaqlıq-kontrast-doyma müqayisə olunur).

**Təhvildən əvvəl yoxlama (istifadəçi hər videonu 50 dəfə gözləməsin; bir dəfəyə hazır göndər):**
1. Altyazı: hər cümlə öz bloklarında bitir, yeni cümlə yeni blokda; blokda ≤3 söz; tire sözləri ("bol-bol", "söz-bə-söz", "5–10") bir blokda; yazılış və durğu işarələri (transkriptdəki səhvlər audioya baxılıb düzəldilir, əmin olmadıqlar istifadəçiyə deyilir); cümlə əvvəlində böyük hərf; hook cümləsi təkrarlanmasın.
2. Hook: ilk kadrın səsi ölçülür (söz yarımçıq başlamasın), sonluğun tam olması yoxlanır.
3. Qaralma (focus dim): gücü ~35% (reklamda 20% də ola bilər), `fadeIn: 0, fadeOut: 0`, müddət video + 0.4 s (başdan sona), aşağı hissə (hər əl/stol) orijinaldan geniş yumşaq keçidlə qarışdırılır (`(Y/H-0.5)/0.35`); divar parlaqlığı ilk və son kadrda ölçülür. Güclü qaralma «süni» görünür.
4. Keçidlər: animasiyaya giriş 0.8 s, çıxış 1.0-1.5 s; animasiya özü çıxışdan əvvəl öz fonuna yox olur; mənbə kəsimi (jump cut) olan yerdə kadr-kadr üst-üstə solma.
5. Animasiya səhnələrində altyazı yoxdur (gizlədilir). Altyazı yeri: mikrofon/yaxa mikrofonu görünən kadrda altyazı mikrofon səviyyəsinə (~62-67%) qaldırılır, arxasına `#1B1B1F@0.85` kart.
6. Animasiya mətnləri bir-birinə/xəttə düşməməlidir (kadrları gözlə yoxla). Başlıq yazısı ekranın 84%-ni keçməsin.
7. Musiqi: hər videoya fərqli (digər videolarla eyni olmasın).
8. İş sırası: əvvəl 540p önizləmə (50-90 s), təsdiqdən sonra 1080p. Render zamanı paralel iş yaddaşı aşır.
9. Təsdiqlənmiş videolara DƏYMƏ. İstifadəçi «yalnız bunu et» deyəndə başqa heç nəyi dəyişmə.

**Karusel:** səhifənin çərçivəsi eyni (etiket, ikon, monoşrift mövzu etiketi, qalın başlıq + yaşıl vurğu qutusu + italik serif, «Sənin növbən» qutusu, «Sürüşdür →», sayğac, xətt), amma hər karuselin fonu (tünd / orta yaşıl / ağ) və interfeys metaforası (qəbz, uçuş bileti, işıqfor, batareya...) fərqli olmalıdır; iki karusel eyni şablonun kopyası olmamalıdır. Cümlələr məntiqli olmalıdır (məs. işıqforda qırmızı = dayan), uydurma rəqəm və statistika yoxdur.

## Xəyyam və bütün müştərilər: HƏR videoda məcburi qaydalar (istifadəçi tələbi, 2026-11-28 — soruşmadan tətbiq et)
İstifadəçi bunları hər dəfə təkrar demək istəmir. Hər videoda, demədən, təhvildən əvvəl yoxla:
1. **Rakurs (kadraj):** üz ortada (±4%), baş yuxarı üçdə birdə, aşağıda stol/boş sahə kəsilir (kadr alt hissəsi stolun üst kənarına qədər, əllər qismən qala bilər). Kameranın əyriliyi ölçülür və düzəldilir. Zoom 1,35x-dən çox yox (yumşalma). Açar söz yazıları baş/üzü örtmür (≤2–3 sətir).
2. **Güzgü effekti:** hər videoda `adjust.mirror=true`.
3. **Rəng korreksiyası:** ölçülərək (parlaqlıq, kontrast, doyma, kəskinlik orijinalla müqayisə) tətbiq olunur; həddindən artıq doyma/kəskinlik yox.
4. **Doğru altyazılar:** audioya baxılıb səhvlər düzəldilir (ASR səhvləri, durğu işarələri, tire sözləri), cümlə-cümlə blok, blokda ≤3 söz, hook təkrarlanmır; altyazı mikrofon səviyyəsində kart ilə. Əmin olunmayan sözlər istifadəçiyə deyilir.
5. **Axıcı kəsimlər:** təkrar/boş hissələr kəsiləndə sərt jump-cut yox: cümlə sərhədində, səsin ən sakit yerində kəsim + 0,2 s kadr-kadr üst-üstə solma (video xfade; səs sakit nöqtədə + 12 ms keçid, uzunluq dəyişmir). Sonluğa ~0,35 s nəfəs payı + səs sönməsi.
6. **Yarımçıq cümlə yox:** video tam fikir/cümlə ilə başlayır və bitir; kəsim cümlənin ortasına düşmür; animasiya pəncərəsi cümlə sərhədlərinə uyğunlaşdırılır (altyazı yetim parçası qalmır); son söz tam eşidilir.
Bu 6 maddə `montaj/MONTAJ_QAYDALARI.md` və təhvil yoxlama siyahısının ayrılmaz hissəsidir; yeni sessiyada ilk iş bunları oxu.

## Xəyyam — təsdiqlənmiş video 1 metodu (2026-11-29, istifadəçi: «mükəmməl, bütün videolara eyni metod»)
Bütün Xəyyam videolarında soruşmadan tətbiq et (skriptlər: `montaj/recipes/xeyyam_pipeline/`):
1. **Kəsim:** cümlə sərhədində, ən sakit nöqtədə; təkrar/rejissor hissələri kəsilir; sərhədlərdə 0,2 s xfade (video), səs sərt+12 ms; sonda +0,35 s nəfəs və 0,3 s səs sönməsi.
2. **Kadr:** `frame.s=0.82`, `cy=0.5`, `cx` = üz (MediaPipe) ilə köynək mərkəzinin arası (~0.585); masa qismən görünür (çox yaxın KƏSMƏ; max ~1,25x); güzgü `mirror=true`.
3. **Rəng (variant 3 «yumşaq», istifadəçi seçdi):** `shadows 0.1, contrast 1.05, depth 0.4, highlights 1.0, vibrance 0, sharpen 0.4, brightness -0.04, saturation 0.97`. Mənbə işıqlı olduğundan parlaqlıq artırılmır; masa ~166/255.
4. **Arxa pərdə işığı (istifadəçi: mavi-firuzə, bənövşəyi yox):** insan seqmentasiyası (`mask.py`) ilə YALNIZ fona, kənarlarda güclü/ortada zəif firuzə `#1EBED7`, screen 18% (30% süni idi). Kadr/rəngdən ƏVVƏL baza video üzərində tətbiq olunur.
5. **Altyazı:** Montserrat 700, ağ, ölçü 0,042, y 0,80 (mikrofon səviyyəsi), `#1B1B1F@0.85` kart; animasiya pəncərəsində gizli; pəncərə cümlə sərhədinə uyğunlaşdırılır.
6. **Maarifləndirici:** yuxarı solda 2–3 ağ açar söz (Work Sans), bir kiçik animasiya (kodla, öz rəngi, cover B-roll, dissolve 0,8 / fadeOut 1,0); animasiyaya səs effekti: sətir/element açılanda `pop` (vol 0,12), nəticədə `ding` (vol 0,14); musiqi hər videoda fərqli.
7. **Təhvil:** əvvəl storyboard göstər → təsdiq → montaj; bir dəfəyə mükəmməl (kadr/rəng/altyazı/kəsim/cümlə yoxlanıb).
8. **Animasiya başlanğıcı (istifadəçi qeydi, video 1-dən; video 1 dəyişməyib):** animasiya cümlə başlayan kimi yox, ~0,5 s gec başlayır (səhnənin içində `setTime(t-0.5)` gecikməsi; dissolve 0,8 s onsuz da qarışdırır). SFX vaxtı da gecikməyə görə hesablanır. Animasiya elementləri danışıqdakı sözlə eyni anda və ya bir az sonra çıxmalıdır, əvvəl yox.
9. **Kəsim ətrafında fasilə və söz sonu (istifadəçi düzəlişi, video 2):** təsdiqdən əvvəl hər kəsim yerində ölü fasilə yoxlanır: son nitqdən sonra ən çox ~0,2 s və növbəti nitqdən əvvəl ~0,15 s sakitlik qalır (cəmi ≤0,5 s); nəticə videoda 0,4 s-dən uzun fasilə olmamalıdır (səs enerjisi ilə yoxla). Eyni zamanda sözün sonu KƏSİLMƏSİN: cümlənin son hecasının sönməsi üçün söz bitəndən sonra +0,2 s saxla və səsi 60 ms yumşaq söndür (12 ms yox). Vaxt dəyişəndə sonrakı açar söz/animasiya/SFX vaxtları sürüşdürülür.
10. **Animasiya və uzun cümlə:** animasiya cümlə sərhədinə uyğun yerləşir, ~0,5 s gec başlayır; elementlər danışıqdakı sözlə sinxron çıxır (lazım olsa səhnə vaxtları nitqə görə əl ilə qurulur).
11. **Altyazı mikrofonun üstündə (istifadəçi, video 4):** mikrofon görünən kadrda altyazı mikrofon səviyyəsində (parlaq otaq kadrında y=0,665) durur ki, mikrofon görünməsin; üslub dəyişmir.
12. **Arxa səs xışıltısı (parlaq otaq/ağ köynək videolarında güclü):** `voice-clean --mode on --atten 100` (standart 20 dB azdır, qalıq xışıltı eşidilir) + təmizlənmiş wav-a `highpass 75 Hz`; yoxlama: təmiz nitqdə pauza səviyyəsi ≤ −55 dB (nitqə nisbətən). Əvvəlki qayda: hər videoda `voice-clean --mode on` (DeepFilterNet) tətbiq olunur (xışıltı/tıqqıltı azalır, danışıq səviyyəsi bərpa olunur); nəticə səs enerjisi ilə yoxlanır (arxa fon ~2x azalmalıdır).
13. **Animasiya dinamikası (istifadəçi, video 3-dən):** danışıq bitəndən sonra animasiya 1–2 s donub qalmasın: animasiya nitq bitəndən ən çox ~0,4 s sonra bitir, iş vaxtı daim hərəkət var (yüksələn zərrəciklər, pulsasiya edən halqa/nöqtə, sayğac, keçid), uzun boş dayanma yoxdur. Rəng tonları dəyişmir. Çox uzun cümlədə elementlər nitqin sözləri ilə sinxron çıxır.
14. **Cümlələr arası fasilələr (istifadəçi, videolar 4–7):** təmizlənmiş nitq üzərində (DeepFilterNet çıxışı) 0,31 s-dən uzun hər boşluq ~0,2 s-ə qədər sıxılır (hər tərəfdən 0,10 s saxla), kəsimlər 0,2 s xfade ilə yumşaqdır. Boşluq aşkarı XAM səsdə yox, təmizlənmiş səsdə aparılır (xam səsdə nəfəs/xışıltı boşluğu gizlədir, təmizləmədən sonra isə ölü fasilə qalır). Sonrakı bütün vaxtlar (animasiya, açar söz, SFX) `pausemap` ilə yenidən hesablanır, animasiya içi vaxtlar warp ilə nitqə uyğun saxlanır. Skript: `montaj/recipes/xeyyam_pipeline/tighten.py`.
15. **Kamera effekti (viewfinder):** hook cümləsi "kamera arxasından" effekti üçün uyğundursa planda `{"type":"viewfinder","corners":true,"m":0.04,"start":0,"dur":<hook sonu>}` (REC + taymkod + künc xətləri) qoyulur və növbəti cümlədə yox olur (istifadəçi video 6 üçün istədi).
16. **Söz sonu bərpası və post-təmizləmə (video 4, istifadəçi):** DeepFilterNet atten 100 yumşaq söz sonlarını (son heca) yeyə bilir; ona görə təmizlənmiş wav-a `postclean.py` tətbiq olunur: hər cümlə sonundan -0,05…+0,14 s pəncərədə orijinalın (highpass 75 Hz) 55%-i geri qarışdırılır.
17. **Dinamik montaj (video 6, istifadəçi):** başın üstündə sual işarəsi (`type` "?" pop animasiyası, sarı, 3 ədəd) sual cümlələrində; punch-in zoomlar (`zooms`, 1,07–1,10x, hamar) əsas fikirlərdə; viewfinder hook-da. Zoom klipləri bölür, ona görə kadr/rəng/güzgü bütün `v1` klip parçalarına tətbiq olunur və altyazı yenidən qurulması voice-clean-dən SONRA edilir (voice-clean altyazını avtomatik bərpa edir).
18. **Musiqi seçimi (video 5, istifadəçi):** musiqi «sözlü kimi» səslənib danışığı basdırmasın: ölçülür — 300–3400 Hz (nitq zolağı) enerji payı ≤0,3, impulslu səs yoxdur (4–5 kHz yuxarı keçiddən sonra kurtozis ≤12). Nitq zolağında dolu pad/sintezator treklər (məs. Mixkit #900) yasaqdır. Musiqi nitqdən 16–19 LU aşağı (`under`).
19. **Mikrofon sürtünmə/cızırtı səsi (video 6):** DeepFilterNet-dən sonra `rustle_fix.py`: səssiz (pitch yox), aşağı-orta tezlikli (150–3000 Hz > 4–8 kHz-in 3 qatı), qısa partlayış (qonşu orta səviyyənin 2,2 qatından çox), spektri düz (flatness>0,03) kadrlar −12 dB azaldılır (15 ms yumşaq keçid) + highpass 90 Hz. Çoxlu əl hərəkəti olan çəkilişlərdə (köynəyə sürtünən yaxa mikrofonu) tətbiq et; nitq səviyyəsi dəyişmir (p90 ±2%).
20. **Zoom və səs (video 6):** `zooms` videoda klipləri (və səs klipini) bölür; bölünmə nöqtələrində səsdə mikro-kəsilmə/cızırtı yarana bilər (çoxlu zoomlu videoda cızırtı şikayəti bu dövrdə başladı). Çarə: zoomsuz plan ilə ikinci render (yalnız səs üçün), zoomlu videonun görüntüsü + zoomsuz renderin səsi `ffmpeg -map 0:v -map 1:a -c copy` ilə birləşdirilir (skript: `fix6_audio.sh`, mkplans-da `ZOOMS=0`).
21. **Mikrofon klik cızırtısı (videolar 6, 7):** bəzi çəkilişlərdə yaxa mikrofonu saniyədə ~20 çox qısa (0,15 ms) klik verir; DeepFilterNet nitq içində onları silmir. `declick3.py`: 3 kHz-dən yuxarı zolaqda pikləri yerli medianın 3,5 qatında yumşaq kəsir (nitq səviyyəsi dəyişmir, HF enerjinin ~0,3%-i). Yoxlama: `imp.py` impuls sayı ≤5/s (təmiz videolarda 4–6/s).
22. **Keçidlər (video 7, istifadəçi):** xfade 0,1 s (0,2 s kölgə yaradır), yalnız 0,55 s-dən uzun fasilələr kəsilir, söz sonundan sonra 0,22 s, sözdən əvvəl 0,14 s saxlanılır; seqment sərhədləri enerji ilə yoxlanır (növbəti sözün başlanğıcını götürməsin, söz sonunu kəsməsin).
23. **Təhvil faylı:** telefona yükləmək/Instagram üçün H.264 High@4.1, CRF 23, maxrate 8M, `+faststart`, ~40 MB; 100 MB-dan böyük fayl tətbiqdə yüklənmir.
