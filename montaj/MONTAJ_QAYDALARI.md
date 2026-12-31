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
**Səs–görüntü sinxronu:** hissələri `-f concat -c copy` ilə birləşdirəndə hər hissədə video və səs uzunluğu kadra qədər EYNİ olmalıdır (`-frames:v N` + səsi `N/30` s-ə `atrim/apad`); əks halda fərq toplanır (Həll 1 v11: sonda 0.23 s). Ən etibarlısı `concat` filtri (v=1:a=1). Təhvildən əvvəl bir neçə nöqtədə kadrı mənbə ilə müqayisə et.
Kəsimdə keçid hiss edilməməlidir: kəsim cümlə sərhədində, səsin ən sakit yerində, 12 ms səs keçidi, lazım olsa J/L-cut. Sərt sıçrayış yoxdur.

**Altyazı.** `skills/creative/caption-typography.md`: 4 rol ayrıdır (altyazı, hook, vurğu, CTA); Azərbaycan hərfləri düzgün; ≤2 sətir;
safe zone; mətn bloku enin ≤86%-i; kontrast kifayət qədər. ASR səhvləri `corrections` ilə düzəlir; mənanı dəyişən təxmin yoxdur — şübhəli sözlər siyahıda.

**Musiqi.** Standart olaraq VAR (yalnız istifadəçi bu müştəri/video üçün "yox" deyibsə istisna). Dinamik və sahəyə uyğun (uşaq/ana → şən kids;
təhsil/reklam → educational/corporate; hekayə/psixologiya → mövzuya uyğun, amma yavaş piano və kədərli yox). Yalnız CC0 və Mixkit; CC-BY və
qeyri-kommersiya yox. Planda `volume`/`vol` yazma — `"auto"` (danışıqdan ≈16 LU aşağı).

**SFX.** Videoya və vizual elementə uyğun seçilir; hər SFX bir elementə bağlıdır; element silinirsə SFX də silinir; köhnə versiyadan qalan SFX olmur.

**Rəng.** `look: auto`. Şablon, müştəriyə bağlı sabit filtr, saturation artımı, üz/dəri emalı yoxdur. Brend rəngi yalnız altyazı və qrafikaya aiddir.
**Rəng — sarılıq/narıncılıq YOX (istifadəçi təsdiqi, 2026-12-01).** Korreksiyadan sonra üz sarı-narıncı olmamalıdır ("sarı işıqda çəkilmiş kimi" — dəfələrlə rədd edilib); ton neytral, azca soyuq, ağ paltar təmiz ağ. Hər korreksiyanın sonunda `montaj/coolskin.py` filtri tətbiq olunur və üz ölçülür: hue ≈ 18–20°, doyma ≤ 0.40 (0.45+ = sarı/narıncı — düzəlt). Kölgə göyərməsin (qara fon neytral qalsın).

**Çıxış.** Instagram üçün 1080x1920 (4K göndərilmir), H.264, −14 LUFS, pik ≤−1.5 dBTP. Zəmanət ("sıfır keyfiyyət itkisi", ölçülməmiş vaxt) verilmir.

**Dürüstlük.** Qiymət, tarix, əlaqə, rəqəm, çağırış, titul yalnız danışıqdan/profildən/istifadəçidən. Real olmayan məkan həqiqi kimi göstərilmir.
Müştəri mediası, transkript və şəxsi məlumat GitHub-a yüklənmir.

**Davamlılıq.** Müştərinin rəng ailəsi sabit; hook, altyazı üslubu və kart ardıcıllığı son 3 videodan (`history`) fərqli (`variation`).

## 2a. İstifadəçi düzəlişlərindən öyrənilmiş qaydalar (MƏCBURİ — hər videoda ilk render-dən ƏVVƏL yoxla)
Bunlar real videolarda istifadəçinin dəfələrlə düzəltdiyi səhvlərdir; yeni videoda təkrar olunmamalıdır. Agent qulaqla dinləyə bilmir — ona görə
aşağıdakı yoxlamalar ölçü ilədir və şübhəli yerlər istifadəçiyə saniyə ilə bildirilir ("səs qulaqla yoxlanmayıb").

**Kəsim seçimi.**
1. Hər cümlə üçün SON təkrar götürülür (istifadəçi sonuncunu ən yaxşı sayır). Yalnız sonuncuda büdrəmə/yarımçıq varsa əvvəlki tam çəkiliş götürülür və bu təhvildə açıq yazılır.
2. Vahid = tam cümlə (və ya tam fikir). Cümlənin ortasından başlamaq/bitmək, birinci cəhdin qalığı, "əh", "yox, nəsə…" olmaz.
3. Whisper söz vaxtlarına GÜVƏNMƏ (0.5 s-ə qədər sürüşür, uzun sözləri uzadır). Sərhədi ölçülmüş enerjiyə görə qoy: başlanğıc sözün başlamasından ~0.1–0.15 s əvvəl, sakitlikdə (<−48 dB); son səs sönəndən sonra, sakitlikdə. Sözün sonu (məs. "-dir", "-ır") kəsilməməli: son hecanın enerji quyruğu bitənə qədər saxla.
4. Hər kəsimin başında/sonunda 0.3 s-dən qısa təcrid olunmuş səs parçası (arxasında ≥0.25 s sakitlik) kənar səs və ya yarımçıq başlanğıcdır ("Da", "Əm", nəfəs, düşünmə səsi) — sərhədi onun o tayına çək. Preflight `kəsim səsi` yoxlaması (checks.cut_audio_scan) bunu avtomatik tapır; xəbərdarlıq qalırsa render etmə.
5. Cümlənin içindəki pauza təbii nitqin hissəsidir, kəsmə. Yalnız cümlələr ARASINDAKI uzun sakitlik qısaldıla bilər — və ancaq sakitlikdə kəsim + yumşaq keçidlə.
6. Müddət: reklam ≤60 s (istifadəçi başqa demirsə). Sığmırsa tam cümləni çıxar, yarım cümlə saxlama.

**Keçidlər.** Hər real kəsimdə (başqa mənbə yeri) hamar keçid məcburidir: planda `"dissolve": {"auto": "all", "dur": 0.3}` və həmin kəsimlərə bağlı danışıq səsi klipinə
`fadeIn`/`fadeOut` ≈ 0.08 s (12 ms klik qorumasıdır, keçid deyil). Kəsimin özü sakitlikdə olmalıdır. İstifadəçi sərt/ani keçidləri qəbul etmir.

**Kadr.** Sabit kamera: `frames` bir açar (cx, cy), hərəkət/izləmə/zoom sıçrayışı yox. Əyrilik: fonda şaquli xətlər (pərdə, divar küncü) varsa `checks.measure_tilt(video, times)` ilə ölç və
`rotate`-i (saat əqrəbi +) həmin qədər qoy; yekun videoda yenidən ölç (≈0° olmalıdır). Fonda xətt yoxdursa istifadəçiyə "əyrilik ölçülmədi" yaz, təxmini çevirmə. Üz kadrın hündürlüyündən ~41–45%-də;
yuxarı kartlar üçün baş üstü boşluq lazımdır: kartın alt kənarı ilə başın ən yüksək nöqtəsi arası ≥3% (yoxsa kadrı aşağı sal, kartı kiçilt, 3 sətirdən çox yazma).

**Üst yazı/kartlar.** Montserrat. Yazı başa/üzə/bədənin böyük hissəsinə düşmür; kart vaxtı altyazı qoyulmur (kart aşağıdadırsa) və ya kart yuxarıda qalır. Elementlər üst-üstə düşmür (bitmə ilə növbəti başlama arası ≥0.1 s) və hər biri ≥1.3 s görünür.
Ayırıcı nöqtə (•/·) HEÇ VAXT sətrin sonunda qalmır — həmişə növbəti elementin əvvəlində ("Montessori\n• oyun əsaslı məşğələlər"; `type` inline siyahısında kod bunu avtomatik edir). Mətn danışıqla uyğundur (qrafikanın vaxtı sözün deyilmə anına görə, mənbə vaxtından çevrilir).
**Altyazı mətninin düzgünlüyü (ASR səhvləri).** Səbəblər: müştəri profilində `glossary` boş idi (Whisper-ə terminlər verilmirdi), uzun kontekstli tanıma səhv sözü təkrar edirdi, ə/e, ğ/x/q kimi hərflər qarışırdı.
Qayda: (1) hər yeni müştəridə İLK videodan əvvəl profilin `glossary.terms` (işlədilən terminlər, düzgün yazılışla) və `glossary.fixes` (tez-tez rast gəlinən ASR səhvi → düzgün) doldurulur; `new --client` terminləri hotwords kimi Whisper-ə verir.
(2) Tanıma `beam_size=5`, `condition_on_previous_text=False`, VAD ilə işləyir; ə/e, ğ/x/q fərqli yazılışlar lüğətə `transcribe.snap_glossary` ilə avtomatik düzəlir. (3) Təhvildən əvvəl `python -m montaj.captionqa <pid> <yekun.mp4>`: yekun səs iki modellə (turbo + large-v3) oxunur, hər iki model başqa eşitdiyi altyazı sözləri
siyahı ilə təhvildə istifadəçiyə yazılır ("bu sözləri təsdiq edin"). (4) Şübhəli sözü (ASR "dəst", mənaca "dərs" kimi) təxmin edib yazmaq olar, amma təxmin edildiyi açıq deyilir; mənanı dəyişən təxmin yoxdur.
Sınaq nəticəsi (Rəhimə, 4 video): söz xəta dərəcəsi lüğətsiz/əvvəlki ayarla ≈0.47 (small) və ≈0.15 (turbo) → turbo + lüğət + yeni ayarla ≈0.10; large-v3 yalnız ≈0.09 (3× yavaş) — turbo saxlanılır.
Altyazı sözləri `candidates` sözlərindən qurulur — ASR səhvləri (məs. "baxçıb əlum") həm `analysis`, həm `candidates`-də düzəldilməlidir, yoxsa altyazıda səhv çıxır.

**Fon.** Standart olaraq təbii. Fon bulanıqlaşdırma/qaraltma (`fx focus`) YALNIZ istifadəçi istəyəndə; bulanıqlıq əl/qol ətrafında maska kənarı verir və "peşəkar görünmür" sayılır. Qaraltma (`dim`) kənarı daha az göstərir.

**Rəng.** `look: auto` + yalnız `sharpen 0.65` (+ avtomatik ton). Əlavə gamma/kontrast/denoise/şablon yoxdur (istifadəçi bunu rədd edib; saf auto təsdiqlənib).

**Musiqi.** Standart VAR. Seçərkən trekin ilk 8 s-nin səviyyəsinə bax (`ebur128`): başlanğıcı sakit olan trek ilk saniyələrdə eşidilmir. Planda `"under": 12` (danışıqdan 12 LU aşağı; standart 16 çox sakit sayılır), `fadeIn ≤0.5`, `fadeOut ≈2.5`. Eyni müştərinin ardıcıl videolarında fərqli trek.

**Yekun fayl (finalize).** İki keçidli `loudnorm=I=-14.5:TP=-2.2:LRA=11`, `-c:v copy -c:a aac -b:a 192k -ar 48000 -t <VİDEO müddəti>`. Danışıq səsinə `afade`/söndürmə QOYMA (sonuncu sözləri öldürür; yalnız musiqi sönür).
Audio və video müddəti eyni olmalı (`verify` fərqi göstərir; `-t` ilə video müddətinə kəs).

**Təhvil yoxlaması (hər videoda).** (1) tam səsi ASR et — təkrar/yarımçıq cümlə yoxdur; (2) preflight-da `kəsim səsi` və `kəsim sərhədləri` təmizdir; (3) yekun videoda əyrilik ölçüsü ≈0; (4) 8–10 kadr kontakt şəkli: kartlar başı örtmür, altyazı/kart toqquşmur, nöqtələr sətir əvvəlindədir; (5) müddət ≤60 s; (6) təhvil mətnində qulaqla yoxlanmadığı, çıxarılan hissələr, seçilən musiqi və qalan xəbərdarlıqlar yazılır.

## 3. YALNIZ istifadəçi deyəndə
Güzgü çevirmə (`hflip`), arxa fonu bulanıqlaşdırma/dəyişmə, ödənişli xidmət və API, hazır rəng şablonu.

## 4. Hazırda sistemdə YOXDUR (əvəzi)
- **Dəstlər çatmır:** istifadəçi `colorblock`, `kinetic`, `handnote`, `intertitle`-i rədd edib (`montaj/kit_decisions.json`); `editorial`, `frame` seçilib/təsdiqlənib. İcazə verilən dəstlər: `editorial`, `frame` (Çərçivə) və Apple üslublu şüşə dəstləri `milkglass` (süd şüşəsi kartı), `notification` (iOS bildiriş bannerı), `glasscaps` (şüşə kapsullar), `pblur` (mütərəqqi bulanıqlıq + keynote yazı) — hamısını istifadəçi seçdi — və təhlükəsiz baza `classic`. **Kamera vizörü** (`hook.viewfinder=true`: ● REC + taymkod, yalnız yuxarı künclər) HƏR dəstdə mümkündür; mövzuya uyğundursa (kamera arxası, etiraf, sirr) agent seçir, hər videoda deyil. Şüşə dəstləri üçün `content.brand_name` (profil adı) verilir. `intertitle` də rədd edildi (qeyri-peşəkar, premium deyil). 3 fərqli variant üçün çatışmayan variantlar YENİ üslub dəsti (fərqli dizayn dili, ≥4 oxda fərq) və ya bəzək rejimində (atelier) yazılmış variant kimi təklif olunur; rədd edilmiş dəst təklif olunmur. Yeni dəst təklifi əvvəl şəkil (eskiz) kimi göstərilir, istifadəçi bəyənəndən sonra qurulur.
Bunlar qaydadan azad etmir: §2-dəki qaydalar məcburidir, kod isə ayrıca işdir. İcra olunana qədər aşağıdakı əvəzi tətbiq olunur və təhvildə bunun hələ tam hamar olmadığı açıq yazılır.
- **Hiss edilməyən video keçidi (MƏCBURİ qayda, icra olunub):** danışıq kəsimində dissolve yoxdur → cümlə sərhədində, səsin ən sakit yerində kəsim + 12 ms səs keçidi + J/L-cut; yumşaq video keçidi (dissolve) İCRA OLUNUB: planda `"dissolve": {"auto": "broll", "dur": 0.2}` (B-roll giriş/çıxışı) və ya `"at": {"<növbəti klip id>": 0.3}` (konkret sərhəd). Ümumi müddət və səs dəyişmir; mənbədə ehtiyat yoxdursa və ya klip 4×yarım-keçiddən qısadırsa kəsim qalır. Danışıq kəsimləri də (başqa mənbə yeri) §2a-ya görə `"dissolve": {"auto": "all", "dur": 0.3}` ilə yumşaldılır (istifadəçi təsdiqləyib: sərt kəsim 'ani' sayıldı). Eyni mənbədə davamlı sərhədlərdə keçid qoyulmur. (Hamar zoom da var.)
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

## 6. Master Editing & Production System (inteqrasiya; 2026-12-02, istifadəçi tapşırığı)
Bu bölmə əvvəlki §1–§5-i **əvəz etmir**, üstünə əlavə olunur. Ziddiyyətdə aşağıdakı həllər keçərlidir. Əmrlər: `python -m montaj.master …`
(mövcud `montaj.session`-a toxunmur). Rolu: montaj mütəxəssisi + post-production direktoru + QC; məqsəd — minimum müdaxilə, premium, təbii, müştərinin brendinə uyğun Reels.

### 6.1 Ziddiyyətlər və həlləri
| # | Master tələbi | Mövcud qayda | Həll |
|---|---|---|---|
| 1 | "Minimum insan müdaxiləsi, müstəqil qərar" | Hər video üçün 3 storyboard variantı, qərar istifadəçinindir (§1.3) | Variantlar qalır (istifadəçi qərarı). **Avto rejim:** istifadəçi "özün seç/avtomatik" desə, agent tövsiyə etdiyi variantı seçir, səbəbini 1 cümlə yazır, QC-dən keçirib təhvil verir. Başqa suallar verilmir. |
| 2 | "Uzun pauzaları çıxart" | Mexaniki saniyə həddi ilə kəsim yoxdur (§2) | §2 keçərlidir: boş gözləmə/alınmayan cəhd/təkrar çıxır, vurğu və nəfəs qalır, ≥1,2 s yalnız namizəd (0,25 s payla). |
| 3 | "Düzəlt və yenidən yoxla" | "Tam render bir dəfə, verify bir dəfə" (§1.6) | Qayda xərc üçündür, düzgünlük üstündür: `verify` "bad" tapsa yalnız həmin səhv düzəlir, yenidən render + `verify`; **ən çoxu 2 dövr**, qalan səhv hesabata yazılır, video "keyfiyyətdən keçməyib" kimi təhvil verilir. |
| 4 | "Lazımsız zoom/animasiya/keçid yoxdur" | Hamar zoom, dissolve, B-roll/animasiya məzmuna görə | Uyğundur: yalnız məzmundan gələn, hamar. Mexaniki "hər N saniyə effekt" yoxdur. |
| 5 | "Mövzuya uyğun real ara kadrlar, müəllif hüququ" | Claude səhnələri (`scenes`), stock (Mixkit/Pixabay/Wikimedia CC0) | Real kadr = müştəri materialı və ya lisenziyası yoxlanmış stock. `scenes` qrafika/animasiyadır, real görüntü kimi təqdim olunmur. |
| 6 | "Instagram üçün 9:16 1080×1920" | Kurs dərsi (növ 15) 16:9, karusel 4:5 | 9:16 standartdır; növ 15 və karusel öz formatını saxlayır. |
| 7 | "Editing DNA" sənədi | Müştəri profili (`templates/expert-reels/experts/<ad>.json`) + `history/approved/rejected` + `kit_decisions.json` | **Editing DNA = profil + müştərinin təsdiqlənmiş Error Library qaydaları.** Ayrıca DNA faylı yaradılmır. |
| 8 | "Editing Error Library" | Yoxdur (`fix-word` lüğəti və `kit_decisions` qismən) | Yeni: `montaj/editing_errors/`. Kit/üslub yaddaşı (`memory.py`) və lüğət (`fix-word`) qalır; Error Library düzəliş qaydalarını saxlayır. |
| 9 | "Hazır materialları Drive nəticə qovluqlarına yerləşdir" | Drive yalnız linkdən YÜKLƏMƏ (`drive.py`), təhvil `SendUserFile` ilə | Yerli 01–10 struktur + manifest + `drive-plan` qurulur. Drive-a yazma Drive konnektoru ilə əl ilə/yarımavtomatik (6.4). Yazıldığı yoxlanmayınca "Drive-dadır" yazılmır. |
| 10 | "Eyni faylı təkrar emal etmə" | Yalnız transkript keşi | Yeni: işlənmiş fayl reyestri (`ledger`). Konteyner müvəqqətidir → reyestrin qalıcılığı 6.4-də. |
| 11 | `AGENT_GUIDE.md` "Rule Zero: hər video pipeline-dan keçir" | Montaj paneli ayrıca giriş nöqtəsidir | Drive linki + montaj sorğusu → montaj paneli (Rule Zero tətbiq olunmur). Link olmadan sıfırdan/AI video → pipeline. |
| 12 | `CLAUDE.md`: "təlimat yoxdur" | — | CLAUDE.md-yə daimi qısa Master bölməsi əlavə edildi; təfərrüat bu faylda. |

### 6.2 Hər paketdə əlavə addımlar (mövcud §1 axınının ətrafında)
1. **Başlamazdan əvvəl:** `errors rules --client "<ad>"` — təsdiqlənmiş ümumi + müştəri qaydalarını oxu və tətbiq et. `ledger check <drive-kodu> --client "<ad>"`: `processed` → təkrar emal etmə; `other_client` → DAYAN (müştərilər qarışdırılmır). `handoff init --client --batch` + hər mənbə üçün `handoff source`.
2. **Montaj:** §1–§5 olduğu kimi.
3. **Səhv/düzəliş qeydi:** istifadəçi düzəliş verəndə dərhal `errors add --type … --cause … --fix … --rule … --scope client|general --client "<ad>"`. Müştəri düzəlişi dərhal qüvvədədir; ümumi (`general`) qayda yalnız istifadəçi təsdiqləyəndən sonra (`errors approve <id>`); özünün QC-də tapdığı (`--source qc`) də təsdiqsiz `pending` qalır. Tapılan və düzəldilən səhvlər `place --qc '{"found":[…],"fixed":[…],"unverified":[…]}'` ilə manifestə yazılır.
4. **Əlavə kontent (Content Repurposing):** əsas videolardan sonra `repurpose <pid> --sheet <qovluq>` → `repurpose.json` + kontakt şəkli. Agent kontakt şəklinə baxıb 11 kateqoriyanı (Funny Moments, Bloopers, BTS, Creative Director at Work, Expert Conversations, Cinematic B-roll, Client Experience, Before & After, Day in My Life, Agency Showreel, Personal Brand) təyin edir; `decision` sahəsini doldurur. Heuristika (söz işarələri, səs-küy namizədi) **təklifdir** — dinlə/bax, sonra seç. `private_flag` olan və ya paylaşım icazəsi bilinməyən hissə ictimai kontentə qoyulmur.
   - **Funny/Bloopers:** orijinal səslə, musiqisiz, altyazısız, effektsiz — yalnız kəsim (söz yarımçıq kəsilmir), `04 — Funny Moments`. İstifadəçi CapCut-da özü montaj edir.
   - Digər kateqoriyalar: seçilmiş kadrlar + uyğun olduqda hazır montaj (adi `session` axını); `05/06/07/08`-ə qoyulur, hamısı `pending_approval`.
5. **Metadata:** hər hazır video üçün `montaj.master.metadata.prefill` → agent 11 sahəni yalnız danışıq/profil əsasında doldurur (hook, CTA, cover başlığı, caption, satış potensialı + səbəb, paylaşım ardıcıllığı, Instagram səhifəsi) → `meta export --dir <09 qovluğu>` → `content_planner.json/.csv`. Fakt (qiymət, tarix, əlaqə) uydurulmur; çatışan sahə `null` qalır və `validate` göstərir.
6. **Təhvil:** `handoff place` (02 Edited, 03 Quality Checked = `verify` keçib, 04–08), `handoff errorlib` (10), `meta export` (09), `handoff drive-plan`, `handoff report` → yekun hesabat (§10 sahələri).

### 6.3 Qovluq xəritəsi
`01 Raw Footage` (yalnız mənbə qeydləri) · `02 Edited Reels` · `03 Quality Checked` · `04 Funny Moments` · `05 Personal Brand Content` · `06 Agency Content` · `07 Cinematic B-roll` · `08 Before & After` · `09 Content Metadata` · `10 Editing Error Library`. Yerli kök: `$MONTAJ_OUT_DIR/master/<müştəri>/<paket>/`.

### 6.4 Məhdudiyyətlər (dürüst)
- **Drive-a yazma `montaj.master`-da avtomatik deyil.** `drive.py` yalnız endirir. Drive konnektoru (MCP) bu sessiyada oxuma üçün yoxlanıb (qovluq siyahısı alındı); `create_file` qovluq yarada və fayl yükləyə bilir (fayl istinadı ilə), lakin **yükləmə və böyük video ölçüsü yoxlanmayıb**, konnektorun yaratmadığı fayllara `update/move/trash` Drive tərəfindən rədd oluna bilər. Agent `drive_upload_plan.json` əsasında yalnız **müştərinin öz qovluğuna** yükləyir (mənbə qovluğu dəyişmir, orijinal silinmir); link alınmayınca "Drive-a yükləndi" yazılmır, hesabatda "yüklənməyib".
- **Reyestr qalıcılığı:** `master_ledger.json` `MONTAJ_DATA_DIR`-dədir (konteyner müvəqqətidir). Sessiyalararası təkrarın qarşısı üçün reyestri `09 — Content Metadata`-ya (Drive) yüklə və növbəti sessiyada geri qoy; yoxdursa Drive-da `02`-də eyni mənbənin nəticəsini axtar.
- **Gülüş/reaksiya** avtomatik tanınmır, yalnız səs-küy namizədi çıxarılır; vizual kateqoriyalar (Before & After, Day in My Life, Showreel) agentin kadrlara baxışı ilə təyin olunur.
- Ödənişli xidmət/API istifadəçi açıq deyəndə; orijinal fayllar silinmir (kod `place`-də yalnız kopyalayır, testlə yoxlanıb).

## 7. AGENCY 2027 inteqrasiyası (Control Center v1.0; hesab: mediaaynur@gmail.com)
Departament: **Creative Production** (Bakı 08:00). Əmrlər: `python -m montaj.agency …`; Drive oxuma/yazma — Drive konnektoru (MCP), kod şəbəkəyə çıxmır.
Drive kodları: AGENCY 2027 `1P_90c2rXLnUSFp0boNQMZwUYDbvawREV` · Control Center `1UpI2SBW7yhPrRi3yvBlnraiL-5dksDBjQuMF5kNyRuk` · Brand & Editing DNA `1uKR2eliJzUzFfR2FUFam70QAnL_mE4ZiJ8B6cAam5Ko` · Daily Reports `1MmAJw740tQmXUBq7kaaP5QuKrds1yhX_` · Creative Production Output `1FN8Fyrv2mkO5GvnHRUYkwYAco_C2OyHj`.

### 7.1 Hər icra (sıra)
1. Control Center-i oxu (protokol dəyişə bilər). Daily Reports-da **eyni tarixli Management/Strategy** sənədini yoxla: yoxdursa asılı montaj işi `BLOCKED`, müstəqil iş davam edir.
2. Tapşırıq mənbəyi (§10 — arxiv siyasəti üstündür): yalnız (a) istifadəçinin BİRBAŞA tapşırığı və ya (b) Management-in TƏSDİQLƏNMİŞ növbəsi, hər ikisi KONKRET fayl ID-ləri ilə. Drive skanı (`tasks scan`) yalnız təsnif edir (`ARCHIVE — UNVERIFIED` / `NEW — …`), özü heç nə təyin etmir. Dublikat: `tasks scan --report` əvvəlki hesabatlardakı fayl kodlarını və `master ledger`-i yoxlayır; tapşırıq ID `CP-YYYYMMDD-<müştəri>-<mənbə hash>`.
3. Müştəri tapşırığından əvvəl DNA: Drive-dakı Registry-ni oxu → `dna sync --file` → `dna brief --client "<ad>"` (registry + profil + təsdiqlənmiş Error Library qaydaları + ziddiyyət/xəbərdarlıq). **Üstünlük: təsdiqli profil və qaydalar > registry v1 (ilkin standart).** Registry-nin yeni rəng/şrift/rebrend təklifi istifadəçi təsdiqləmədən tətbiq olunmur.
4. Montaj: §1–§6. Orijinal video heç vaxt köçürülmür/silinmir/dəyişdirilmir (yerli yükləmə surətdir, Drive-dakı fayla toxunulmur). Köhnə "✅ qovluğa köçürmə" adəti **tətbiq olunmur** — tamamlanma yalnız Daily Report-da qeyd olunur.
5. Hazır video və əlavə kontent: `Creative Production Output/<müştəri>/<paket>/NN — …` (konnektor `create_file`, `base64Content` fayl istinadı ilə). Link alınandan sonra `handoff place --drive-link`. Funny/BTS xam (04), yalnız Drive qovluq izni olan müştəri qovluğuna.
6. **Daily Report:** `YYYY-MM-DD — Creative Production`, sütunlar: müştəri, tapşırıq ID, giriş mənbəyi, nəticə, fayl linki, status, növbəti addım (`report build`; status yalnız PENDING / IN PROGRESS / COMPLETED / WAITING APPROVAL / REVISION / BLOCKED; linksiz COMPLETED rədd olunur). Eyni tarix+departament sənədi varsa **yeni yaratma**. Yazandan sonra `read_file_content` ilə oxu və `report verify` ilə təsdiqlə. Yazma/icazə xətası hesabatda açıq yazılır.
7. Montajı icra olunmuş kimi göstərmə: `COMPLETED` yalnız `verify` keçib və Drive linki alınıbsa. Müştəri əlaqəsi, ödəniş, icazəsiz paylaşım yoxdur.

### 7.2 Ziddiyyətlər və həlləri (AGENCY 2027 ↔ mövcud sistem)
- Registry Nərgiz üçün "açıq krem və qırmızı" deyir, təsdiqli profil "tünd lacivərt, açıq mavi, krem, məhdud qızılı" → **profil üstündür**, `dna brief` bunu `conflicts` kimi göstərir.
- Registry-də olub profili olmayan: Aygün Süleymanova, Aynur Məmmədova (Personal Brand), Company Brand → yeni rəng/şrift uydurulmur, brif istənir. Profili olub registry-də olmayan: Kənan Zərbiyev, Psixosən, Rəşad Rəşidov, Sevinc Məhsimova, Ülkər Rəşidova → mövcud profillə işlənir, DNA bölməsi yoxdur.
- «Aynur …» qovluğu iki müştəriyə uyğun gəlir (Həkimova / Məmmədova) → avtomatik seçilmir, `QEYRİ-MÜƏYYƏN`.
- Mövcud 3-variant tələbi ↔ "minimum müdaxilə": §6.1 (avto rejim) qüvvədədir.
- **Konnektor məhdudiyyəti:** mövcud Google Doc-un məzmunu yenilənmir (yalnız yeni fayl yaradılır) → gün üçün hesabat **bir dəfə, icranın sonunda** yazılır; sonradan status dəyişməsi üçün ya yeni gün sənədi, ya Docs API inteqrasiyası lazımdır.

## 8. AGENCY 2027 — mərhələ 2 (2026-12-02, istifadəçi qərarları)
**Səlahiyyət.** Montaj tapşırıqlarını **Management** təyin edir; **Strategy** yalnız kontent istiqamətini verir (tapşırıq təyin etmir); **istifadəçinin birbaşa montaj tapşırığı** etibarlı göstərişdir (Management təyinatı və avtomatik növbə qaydalarını keçir). Təyinat və göstəriş yoxdursa namizəd `BLOCKED` (səbəb yazılır). `tasks scan --assignments <Management mətni> --direct "<müştəri>"`. *Management hesabatının real formatı hələ yoxdur — `parse_assignments` fərziyyədir, ilk real hesabatda yoxlanmalıdır.*
**Status və təkrar.** İşlənmiş sayılan yalnız son statusu `COMPLETED` / `WAITING APPROVAL` olan mənbədir. `BLOCKED`, `FAILED` (yeni status), `PENDING`, `REVISION` işlənmiş **sayılmır** — maneə aradan qalxanda `tasks scan` onları `retry` kimi yenidən təklif edir. `IN PROGRESS` aktivdir (təkrar başlamır). Icra icazəsi gözləyən (hələ başlamamış) tapşırıq `PENDING` yazılır, `WAITING APPROVAL` yox (o, hazır nəticənin təsdiqini bildirir və dublikat sayılır). Mənbə kodları hesabat sətrində yazılmalıdır: `[folder:<id>]`, `[file:<id>]`.
**Səhifələmə.** Drive axtarışı `pageToken` ilə `nextPageToken` bitənə qədər təkrarlanır, səhifələr `python -m montaj.agency drive merge --pages … --folders … --out …` ilə birləşdirilir; `tam=False` olarsa siyahı tam sayılmır. (298 video / 3 səhifə.)
**Qovluq → müştəri.** Daimi, təsdiqlənmiş xəritə `montaj/agency/folder_map.json` (+ profil `drive_folders`): `Aynur x 24.11.26` (`1S-CnA8…`) = **Aynur Həkimova** (Control Center 02.12.2026; Personal Brand-a aid deyil; icra icazəsi deyil). Qalan qovluqlar ad uyğunluğu ilə (təxmin); alt qovluq üst qovluğun müştərisini alır; üst qovluqda ✅ varsa `MARKED_DONE` (oxunur, heç nə köçürülmür).
**Köhnə profillər və növbə.** Registry-də olmayan profillər (Kənan Zərbiyev, Psixosən, Rəşad Rəşidov, Sevinc Məhsimova, Ülkər Rəşidova) **silinmir**; `montaj/agency/client_status.json`-da `auto_queue=false` → namizəd `HOLD`. Aktiv statusu təsdiqlənənə qədər avtomatik növbəyə düşmürlər (istifadəçinin birbaşa tapşırığı keçir). Yeni ilkin profillər (Aygün Süleymanova, Aynur Məmmədova — Personal Brand, Company Brand) də rəng/şrift təsdiqlənənədək `auto_queue=false`; onlarda rəng, şrift, rebrend UYDURULMUR.
**Nərgiz.** İki standart AYRI saxlanır (`montaj/agency/standards/nargiz-mammadova.json`): registry vizual kimliyi (açıq krem + qırmızı, `proposed`) və mövcud montaj profili (lacivərt/mavi/krem/qızılı vurğu, `in_use`; profil faylı dəyişməyib). `active_standard=null`; ziddiyyətli parametrlərdə (rəng, cover) avtomatik seçim yoxdur — istifadəçi seçir.
**Hesabat versiyası.** Konnektor mövcud Doc-u yeniləyə bilmir → dəyişiklik `YYYY-MM-DD — Creative Production v2` (v3…) kimi AYRI sənəd; əvvəlki versiya qorunur və v2-də linki göstərilir (`report title/build --existing …`).
**Real montaj sınağı.** Yalnız istifadəçinin AYRICA icazəsi ilə. Hazırlıq: namizəd seçilir, mühit və Drive girişi yoxlanır; orijinal endirilmir/dəyişdirilmir.
**Drive məhdudiyyətləri (ölçülüb).** (1) Konnektorla bir fayl yükləmə ≈ **7,5 MB**-dan çox ola bilmir (10 MB sorğu limiti) → tam ölçülü Reels bu yolla Drive-a yüklənmir; (2) özəl (PRIVATE) fayllar `montaj/drive.py`-də giriş səhifəsinə yönlənir → endirmə üçün fayl "Linki olan hər kəs — Baxan" olmalı (paylaşım qərarı istifadəçinindir) və ya Drive API OAuth lazımdır; (3) konnektorla kiçik fayl endirmə işləyir (sha256 eyni), böyük fayl yoxlanmayıb.
**Avtomatik trigger.** Planlaşdırılmış tapşırıq mexanizmi mövcuddur (mövcud "Səhər cədvəli" tapşırığı hər gün işləyir; birdəfəlik montaj tapşırığı da əvvəl işləyib). Yeni trigger yalnız istifadəçi icazəsi ilə yaradılır; təzə sessiyada Drive konnektoru `connectors` ilə açıq verilməlidir (mövcud tapşırıqlarda `mcp_connections` boşdur).

## 9. Müştəri montaj yaddaşı (2026-12-02; əvvəlki sessiyaların birləşdirilməsi)
Hər müştərinin əvvəlki montaj təcrübəsi `montaj/client_memory/<müştəri>.json`-da daimi yaddaşdır (README orada). **Hər müştəri tapşırığından əvvəl:** `python -m montaj.agency dna brief --client "<ad>"` (registry + profil + Error Library + yaddaşın təsdiqli qaydaları və açıq ziddiyyətləri). Mənbələr: Claude Code müştəri sessiyaları, profil `history`, main-də OLMAYAN branch-lar (qaydalar, stil skill-ləri, Xəyyam yaddaşı), Registry. **Yeni düzəliş gələndə** `clientmem.merge` ilə əlavə et (yalnız əlavə; heç nə silinmir; etibar: `user_confirmed` > `reported` > `inferred`).
**Prioritet:** istifadəçinin sonrakı təsdiqli sözü > təsdiqli profil/yaddaş > Registry v1 (ilkin). Ziddiyyət avtomatik həll olunmur: `python -m montaj.agency memory conflicts`; müştəri-səviyyəli təsdiqli metodlar (məs. Xəyyam: güzgü, 0,55 s pauza həddi, "yumşaq" rəng) ümumi qaydadan istisna kimi SAXLANIR, ümumi qaydaya çevrilmir.
**Məhdudiyyət:** sessiyaların çoxu qismən oxunub (`access`); oxunmayan hissələrdə düzəliş ola bilər. Qaydaların bir hissəsi yalnız git branch-larındadır (main-də yox) — merge qərarı istifadəçinindir.


## 10. Arxiv siyasəti — DAİMİ (istifadəçi qaydası, 2026-12-02; §7.1(2), §8 və əvvəlki «namizəd/BLOCKED» məntiqini əvəz edir)
- Drive-dakı mövcud 298 videonun böyük əksəriyyəti artıq montaj edilmiş videoların xam materialıdır; orijinallar **arxiv**dir. Montaj vəziyyəti bilinməyən hər şey **`ARCHIVE — UNVERIFIED`**: avtomatik montaj tapşırığı sayılmır, növbəyə düşmür, təkrar montaj olunmur, olduğu kimi qorunur.
- «Montaj ✅» işarəsinin **olmaması** montaj edilmədiyini göstərmir; olması da tamamlanma sübutu deyil. Sessiya/transkriptdən çıxarılan «montaj edilməyib» iddiası təsdiq DEYİL (yaddaşda `archive_unverified`).
- AGENCY 2027 avtomatik dövrü **01.12.2026**-dan başlayır; amma bu tarixdən sonra yüklənmiş fayl da avtomatik «montaj edilməmiş» sayılmır. Yeni material `NEW — VERIFIED` olması üçün 3 yoxlama: (1) yükləmə tamamlanıb (ölçü>0, video, son dəyişiklikdən ≥15 dəq), (2) müştəriyə uyğunluq təsdiqlənib (təsdiqli `folder_map.json`; ad təxmini kifayət deyil), (3) əvvəl montaj edilməyib (hesabat/yaddaş/reyestr izi yoxdur). Hətta `NEW — VERIFIED` də icazəsiz icra olunmur.
- **İcra icazəsi yalnız:** istifadəçinin birbaşa tapşırığı və ya Management-in təsdiqlənmiş növbəsi — hər ikisi **konkret fayl ID-ləri** ilə. Qovluq ID-si, müştəri adı, «hamısını et» icazə deyil. Management sətri `APPROVED/təsdiqlənmiş` işarəsi daşımalıdır (format fərziyyədir).
- **Kütləvi montaj yoxdur:** növbə yalnız dry-run (`queue.plan`), icrada ən çoxu 3 tapşırıq, `queue.execute` deaktivdir. Real montaj hər tapşırıq üçün ayrıca icazə ilə.
- **Hər yeni montajın qeydi** (`montaj.agency.records`): mənbə fayl ID, müştəri, montaj tarixi, status, hazır video linki; Daily Report-da `Mənbə fayl ID` və `Montaj tarixi` sütunları; link olmadan `COMPLETED` yazılmır.
- Daily Report-da arxiv fayllar tək xülasə sətri ilə (`ARCHIVE — UNVERIFIED`, N video, toxunulmayıb) göstərilir, hər qovluq ayrıca `BLOCKED/PENDING` kimi yox.

---
<!-- aşağıdakı bölmələr branch claude/xeyyam-hasanov-video-wcis97-dən gətirilib (tarix: 2026-11-28/29); üstünlük sırası §11-ə tabedir -->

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

## 11. Qaydaların üstünlük sırası və yeni standartlar (2026-12-02, Phase 3; §1.3 «3 variant», §6.1 cədvəli, Xəyyam/Rəhimə bölmələrindəki «bütün müştərilər» ifadələrini məhdudlaşdırır)
**Sıra (1 = ən güclü):** 1) istifadəçinin ən son, konkret, təsdiqlənmiş göstərişi → 2) müştəriyə xas təsdiqlənmiş Editing DNA → 3) təsdiqlənmiş Error Library → 4) ümumi Master Editing System → 5) ilkin/təsdiqlənməmiş təkliflər (Registry v1, stil skill-ləri). Kod: `montaj/agency/precedence.py`; qaydalar `montaj/agency/rules/*.json`; `python -m montaj.agency dna brief` effektiv qaydaları göstərir.
Eyni mövzuda ən aşağı səviyyə qalib, eyni səviyyədə ən son tarix; eyni səviyyə+tarix+fərqli dəyər = toqquşma (istifadəçi həll edir). **Birdəfəlik video düzəlişi (`scope=video`) avtomatik daimi qayda olmur** (`promote` açıq təsdiqsiz rədd edir; heç vaxt avtomatik «bütün müştərilər»).
**Yeni standartlar (istifadəçi, 2026-12-02):** Nərgiz — vizual kimlik açıq krem + qırmızı, montaj profilinin digər parametrləri qalır (`theme` çalarları ailədən türədilib, köhnəsi `theme_legacy`); Lamiyə — real B-roll, animasiya yox; Sura — bağça həyatı, 0–6 yaş, mütəxəssis hazırlığı (laktasiya bilikləri silinmir); Aynur Həkimova — dinamik, sıx montaj; Aygün — krem+zeytun profili qalır, əyrilik lazım olduqda təbii düzəlir; **bütün müştərilər** — üz sarı/narıncı olmasın (təbii dəri), pauza məna/ritmə görə, son söz kəsilməsin, A/V sinxron yoxlanır, **standart: bir keyfiyyətli yekun montaj** (alternativ yalnız ehtiyac olduqda), 4–5 dəq = optimallaşdırma hədəfi (məcburi deyil).
**Həll olunmuş ziddiyyətlər:** 16 açıq ziddiyyət üstünlük sırası ilə `resolved` edildi (`client_memory/*.json → conflicts[].resolution`, `veto` sahəsi: istifadəçi geri qaytara bilər). Müştəri-səviyyəli təsdiqli istisnalar qalır: Xəyyam/Aygün/Günel güzgü, Rəhimə hamar keçid, Xəyyam rəng variantı; Xəyyam-ın 0,55 s pauza həddi artıq yalnız NAMİZƏD tapır (u007 üstündür).
**Error Prevention:** `montaj/editing_errors/prevention.json` — hər səhv: səbəb, düzəliş, müştəri/sahə, yoxlama funksiyası, test (11 avtomatik, 2 əl ilə — dinləmə/baxış). `session new --client` müştəri qaydalarını, Error Library-ni və yoxlamaları avtomatik oxuyur/çap edir.
**Integration branch:** `claude/integration-unified-editing` — branch-lar seçici birləşdirilib (aynur-hakimova render, sura HDR sürəti, rehime captionqa/checks/lüğət, nice-heisenberg coolskin+final_qa, xeyyam yaddaşı/recipes, 13 stil skill-i, ayguen profili (superset), az-reels-ssenari/freellmapi, reference stil qərarları, reels_engine). Birləşdirilməyənlər: `youthful-meitner` (köhnə UMUMI_QAYDALAR/MUSTERI_* sənədləri — §1–§5 ilə əvəzlənib), `magical-planck`/`new-session-2e75k3` (Instagram-ops), `montaj-sistem-v2`-nin qalan 90+ faylı (assets/ayra-library, remotion qaydaları), `youthful-johnson`. **Əsas branch-a (main) birləşdirmə yoxdur.**

## 12. Drive ötürməsi, avtomatlaşdırma, pilot (Phase 3)
- **Ötürmə (`montaj/agency/gdrive_transfer.py`):** (A) Drive API v3 streaming endirmə (Range+davam, `.part`, MD5) və resumable yükləmə (256 KiB-misli parça, davam, MD5) — OAuth token `GDRIVE_ACCESS_TOKEN`/proxy-inject, Git-ə YAZILMIR; `permissions` heç vaxt çağırılmır (PUBLIC yoxdur). Sintetik 44 633 670 bayt: saxta Drive serverində kəsilmə+davam testi PASS. (B) Konnektor üçün ≤5,5 MB parçalama + sha256 manifest: real Drive-da 42 MB sintetik fayl 8 parça ilə yükləndi/endirildi/birləşdi, sha256 eyni.
- **Ölçülmüş məhdudiyyətlər:** konnektor yükləmə ≈7,5 MB/fayl, endirmə ≤10 MB/fayl (44,6 MB orijinal endirilmədi); mühitdə Drive API tokeni yoxdur (`CLOUDSDK_AUTH_ACCESS_TOKEN` 14 simvolluq saxta dəyər, API 401). Mövcud Drive faylını (44,6 MB) çəkmək üçün Drive API oxu tokeni (`drive.readonly`) lazımdır.
- **Növbə:** `python -m montaj.agency tasks queue` — yalnız dry-run (§10). Trigger planı: `montaj/agency/pilots/TRIGGER_BLUEPRINT.md` (yaradılmayıb).
- **Pilot (Səidə, F4AAC616…mp4, 44 633 670 B):** `montaj/agency/pilots/saide-F4AAC616.json` — sinif `NEW_VERIFIED` (3 yoxlama keçdi; qovluq xəritəsi istifadəçi sözü ilə təsdiqli), texniki hazır deyil: icazə yoxdur + fayla giriş yolu (token). Real montaj ayrıca icazə ilə.


## 13. Phase 4 (2026-12-02): adlar, OAuth, pilot vəziyyəti
- **Düzgün adlar:** Aygün Süleymanova, Xəyyam Həsənov (`montaj/agency/aliases.json`, `names.canonical`); köhnə yazılışlar (Aygün İsmayılova, Xəyyam Hüseynov…) yalnız tarixi tanıma üçün alias. Profil faylı `xeyyam-hasanov.json`.
- **Drive OAuth:** `montaj/agency/gdrive_auth.py` + `OAUTH_QURULUM.md` — refresh token mühit parametrlərində (GDRIVE_CLIENT_ID/SECRET/REFRESH_TOKEN), access token yalnız yaddaşda, avtomatik yenilənir; Git/hesabat/söhbətdə token yoxdur. Rəsmi icazə linki istifadəçinin öz OAuth client ID-si olmadan qurula bilməz.
- **Pilot (Səidə):** real fayl çəkilməyib (giriş yoxdur). Mühit sınağı sintetik klipdə keçdi. `final_qa` pilotda `--model large-v3-turbo` ilə (standart `medium` CPU-da >200 s).
- **Management:** real hesabat yoxdur → parser «format_verified=false» (`automation_gate.json`); yalnız Drive roundtrip fixture-i ilə sınanıb.
- **Yeni yükləmə yoxlaması:** 3 yoxlamaya əvvəlki-montaj sübutu (eyni ad+ölçülü fayl, yaddaş/profil/qeyd izləri) əlavə edildi.
- **Avtomatlaşdırma qapısı:** pilot təsdiqi + real Management formatı + istifadəçi açarı olmadan trigger yoxdur.

## 14. SÜRƏT STANDARTI — DAİMİ (istifadəçi, 2026-12-02): sürət keyfiyyət qədər vacibdir
- **Vaxt standartı** (faylın endirilməsindən hazır, keyfiyyət yoxlamasından keçmiş MP4-ə qədər): standart Reels **4–5 dəq**, mürəkkəb **6–7 dəq**, maksimum hədəf **10 dəq**. Yeni sistem əvvəlkindən (4 / 6–7 dəq) yavaş olmamalıdır. Növbə/icazə gözləməsi büdcəyə DAXİL DEYİL və ayrıca göstərilir; şəbəkə (endirmə/yükləmə/model yükləmə) ayrıca göstərilir. Kod: `montaj/agency/perf.py`.
- **Hər montajın avtomatik qeydi** (`perf.Run`): endirmə, transkripsiya, analiz, montaj+render, keyfiyyət yoxlaması, yükləmə, ümumi müddət (+ queue_wait, network). Hesabatda göstərilir.
- **10 dəq aşıldıqda:** səbəb = ən böyük mərhələ + tədbir (`CAUSE_FIX`); büdcənin 80 %-i (8 dəq) keçibsə lazımsız əməliyyatlar (əlavə variantlar, accurate QC, əlavə yükləmə) DAYANDIRILIR, görülmüş iş qorunur, problem hesabatda yazılır. Yarımçıq/yoxlanılmamış video **heç vaxt** COMPLETED olmur (`Run.final_status`: yoxlanmayan məqam → WAITING APPROVAL; QC keçməyib → BLOCKED).
- **Performans qaydaları:** (1) Whisper YALNIZ `large-v3-turbo` (ölçülüb: sintetik Azərbaycan nitqi 39 s, 4 nüvə CPU — small WER 0,49/11 s; medium 0,43/26 s; turbo 0,275/13 s; əvvəlki real Rəhimə ölçməsi: small 0,47, turbo 0,15→0,10 lüğətlə); medium transkripsiya üçün istifadə olunmur. (2) Model prosesdə BİR dəfə yüklənir (`transcribe.get_model`). (3) Eyni fayl başqa layihədə təkrar analiz/transkripsiya olunmur (qlobal analiz keşi: fayl barmaq izi + model + dil + lüğət). (4) `final_qa` standart rejimi `retake` (pauza-pauza `small`, 31 s/39 s nitq, təkrar cümləni TAPIR); medium (124 s) və turbo-pauza-pauza (77 s) standart deyil; `fast` (15 s) təkrarı qaçıra bilər — yalnız ikinci yoxlama kimi. (5) Keyfiyyət yoxlamaları PARALEL (`qc_suite`): ASR/təkrar, A/V sinxron, qara/donmuş kadr, üz rəngi, əyrilik. (6) Yenidən render yalnız dəyişən layihə üçün; standart olaraq BİR keyfiyyətli final variant (alternativ yalnız istifadəçi istəyəndə). (7) Müştəri profilləri/skill-lər hər dəfə yenidən yaradılmır (fayllardan oxunur).
- **İki iş rejimi** (`montaj/agency/mode.py`, `MONTAJ_MODE`): *DEVELOPMENT* — sistem qurulması, kod dəyişikliyi, geniş testlər; *PRODUCTION* — gündəlik sürətli montaj: hər yeni video üçün tam test dəsti (188+ test) İŞLƏMİR; tam test yalnız icra kodu dəyişəndə (`test_stamp.json` barmaq izi fərqli olanda) və ya texniki ehtiyac olanda. Production-da konkret videoya aid məcburi yoxlamalar HƏR ZAMAN aparılır (`mode plan`, `qc_suite`, `prevention.json`). Kod dəyişəndən sonra tam test keçəndə `python -m montaj.agency mode stamp --passed N --js 13` ilə stamp yenilənir.
- **Telefonla idarəetmə:** istifadəçi YALNIZ videoları Drive-a yükləyir, lazım olduqda yaradıcı istiqamət verir, hazır nəticəni izləyib təsdiqləyir. Sistem ondan kompüter açmağı, terminal əmri yazmağı, təkrarlanan texniki əməliyyat etməyi TƏLƏB ETMİR (bütün əmrləri agent icra edir). Yeganə istisna: bir dəfəlik hesab girişi (Google OAuth quraşdırması) — bu da mümkün qədər telefondan.
- **Keyfiyyət sürət naminə aşağı salınmır:** üz rəngi, səs/görüntü sinxronu, altyazı, təkrar cümlə, son söz, kadr əyriliyi, musiqi və müştəri üslubu hər videoda yoxlanır; ölçülə bilməyən (üz/xətt tapılmadı, səs qulaqla dinlənməyib) açıq «unverified» yazılır.

## 15. PHASE 6 — MANAGEMENT ↔ MÜŞTƏRİ İŞ MÜHİTLƏRİ (daimi, 2026-12-02)
- **Rol bölgüsü:** bu «Master Editing & Production System» söhbəti YALNIZ sistemin qurulması/inkişafı/ümumi qaydalar/skills/avtomatlaşdırma üçündür. Müştəri montajları burada İCRA OLUNMUR (istisna: istifadəçinin açıq göstərişi). Hər müştərinin MÖVCUD Claude Code söhbəti/tarixçəsi qorunur, söhbətlər birləşdirilmir; materiallar (montaj, düzəliş, transkript, ideya, caption/post/karusel) qarışmır.
- **Müştəri iş mühiti** (`montaj/agency/workspace.py`, `montaj/client_workspaces/`): `clients.json` — müştəri → `client_id` (CL-…), montaj profili, yaddaş faylı (`client_memory/`), mövcud söhbətin `session_id`-si; müştərinin öz `queue.json` (tapşırıqlar+tarixçə) və `video_rules.json` faylı. Hamısı gitdə saxlanır (konteyner silinəndə itmir). Daimi məlumat söhbət yaddaşından asılı deyil: profil + client_memory + qaydalar + növbə fayllardadır; ümumi mühərrik və skills hər söhbətdə repo ilə əlçatandır.
- **Tapşırıq modeli** (`taskmodel.py`): task_id, client_id, müştəri, mənbə fayl ID, növ (MONTAJ/KORREKSIYA/BTS_FUNNY/CAPTION/POST/KARUSEL/IDEYA), prioritet (P1/P2/P3), profil, status (Control Center statusları), nəticə linki, QC, müddət, düzəliş tarixçəsi. Müştəri/profil tanınmırsa tapşırıq BLOCKED (səbəblə). COMPLETED yalnız link + QC keçib + yoxlanılmamış məqam yoxdur.
- **Vahid mexanizm** (`automation.py`, `python -m montaj.agency automation ingest|board|next|route|complete|revision`): Management/birbaşa icazəli konkret fayl ID → müştərinin növbəsi (dublikat və arxiv buraxılmır) → icra (agent) → `complete` nəticəni tapşırığa, `records`-a və Control Center hesabat sətrinə qaytarır. İcra qapısı (`automation_gate.json`) BAĞLIDIR: modul yalnız növbə qurur/qeyd edir; avtomatik icra/trigger yoxdur.
- **Claude Code söhbətlərinə yönləndirmənin FAKTİKİ yoxlanışı (2026-12-02):** (1) `list_sessions` ilə müştəri söhbətləri görünür (id/başlıq/status) və `send_message` mesajı ÇATDIRIR (status: delivered). (2) Lakin qəbul edən müştəri söhbəti mesajı «başqa sessiyadan gələn məlumat» sayır və təhlükəsizlik təsnifatçısı (auto mode) cavab/icranı İCAZƏSİZ rədd etdi («Unsanctioned Communication») — yəni mesaj çatır, amma söhbət özü işə başlamır; istifadəçi həmin söhbətdə `send_message` üçün icazə qaydası əlavə etməli və ya göstərişi özü verməlidir. (3) Zamanlanmış tapşırıq (trigger) mövcud söhbətə yazıla bilər, lakin avtomatik icra qapısı bağlıdır. **Nəticə:** tam avtomatik «Management → müştəri söhbəti» icrası bu platformada etibarlı deyil. **Alternativ (qurulub):** fayl əsaslı növbə — hər müştəri söhbəti açılanda (və ya istifadəçi «tapşırıq var?» yazanda) `automation next --client "<ad>"` ilə öz növbəsini oxuyur; mesaj (`route`) yalnız xəbərdarlıqdır.
- **Feedback** (`feedback.py`, `python -m montaj.agency feedback add|rules|promote`): GLOBAL RULE (ümumi; istifadəçi «ümumi olsun» deməyincə `pending`), CLIENT RULE (müştəriyə daimi; dərhal `approved`), VIDEO RULE (yalnız həmin mənbə fayl ID; heç vaxt avtomatik daimi olmur; `promote` yalnız istifadəçi qərarı ilə). Defolt: VIDEO RULE. Montajdan əvvəl `feedback rules --client … --file-id …` (VIDEO > CLIENT > GLOBAL).
- **Telefon rejimi:** istifadəçi yalnız Drive-a yükləyir / istiqamət yazır / baxıb təsdiqləyir; bütün əmrləri agent icra edir. Uzun prompt tələb olunmur: müştəri söhbətində «tapşırıq var?» və ya «düzəliş: …» kifayətdir.
- **Faktiki Management formatı (2026-12-02, sənəd `2026-12-02 — Management` v1)** — `mgmt.parse_report` / `mgmt.assignments` (= `parse_assignments`): `ASSIGNMENTS_JSON … END_ASSIGNMENTS_JSON` arasında JSON `{schema_version:"1.0", date, execution_enabled, assignments:[…]}`; Drive mətn çıxışının Markdown qaçışları (`\_`, `\[`, `\]`) JSON-dan əvvəl təmizlənir. Tapşırıq sahələri: task_id, client_id, client_name, source_file_ids, upload_verified, prior_edit_checked, authorization, priority, editing_instructions, status, output_url. İcazə YALNIZ: müştəri tanınır + konkret fayl ID + status ∈ {PENDING, IN PROGRESS, REVISION} + authorization APPROVED + upload_verified=true + prior_edit_checked=true. Boş siyahı = sıfır tapşırıq. Səhv schema_version/tarix/JSON → heç nə icazəli sayılmır. JSON yoxdursa köhnə cədvəl formatı. `execution_enabled:false` = avtomatik icra bağlıdır (növbə qurula bilər, montaj başlamır). Yoxlanış: real v1 (boş növbə) uğurla oxundu; DOLU tapşırıqlı real hesabat hələ yoxdur → gate-də «format real hesabatda təsdiqlənib» bayrağı false qalır.
- **Müştəri–sessiya reyestri (2026-12-02, yalnız oxuma ilə yoxlanıb):** `montaj/client_workspaces/clients.json` hər müştəri üçün session_id, sessiyanın icazə rejimi, bağlantı vəziyyəti, branch və `link_status` saxlayır (`python -m montaj.agency automation sessions`). `VERIFIED` yalnız ikitərəfli sınaqdan keçən Xəyyam Həsənovdur; qalanlar `UNVERIFIED` (rejim default → telefonda təsdiq pəncərəsi gözlənilir; Auto → rədd gözlənilir) və hər biri ayrıca sınaq olmadan «hazır» sayılmır. `route()` bunu `needs_user_approval` kimi qaytarır; etibarlı yol həmişə fayl növbəsidir. Reyestrdə olmayan sessiyalar (Kənan, Rəşad, Psixosən, köhnə Nərgiz, Sura Malik Təlim, arxivdəki Aynur Məmmədova) `other_sessions`-dadır, tapşırıq yönləndirilmir.
- **Instagram müştəri reyestri (Drive sənədi, 21 profil, 2026-12-02)** — `montaj/client_workspaces/instagram_registry.json`, `workspace.compare()` / `automation compare`: reyestrdə olmaq montaj icazəsi DEYİL. `service_scope`: `confirmed` | `unconfirmed` (Ülkər Rəşid, Rəşad Rəşidov, Kənan Zərbiyev, Psixosən, Sevinc Məhsimova — fəaliyyət istiqaməti təsdiqlənməyib → `taskmodel.make` tapşırığı BLOCKED edir) | `shoot_montage_only` (Nilufər: yalnız MONTAJ/KORREKSIYA/BTS_FUNNY). Validə daimi müştəri deyil; yeni layihələrin xidmət həcmi təxmin edilmir. Ad fərqləri (açıq qalır, avtomatik dəyişdirilmir): «Şəxsi brend» ↔ «Aynur Məmmədova — Personal Brand»; «Ülkər Rəşid» ↔ «Ülkər Rəşidova». Workspace-də olub IG reyestrində olmayan: Company Brand (daxili, tapşırıq BLOCKED). Sessiyası/workspace-i olmayan IG müştərilər: Rəşad, Kənan, Psixosən (köhnə sessiyalar `other_sessions`-da), Sevinc (sessiya yoxdur).
- **Dayanmış sessiyalar (FAKTİKİ yoxlanış 2026-12-02 22:16, Xalidə Baycan, «disconnected»):** mesaj çatdıqdan ~8 san sonra sessiya AVTOMATİK oyandı (connected, yeni worker), mesajı oxudu və cavab üçün telefonda təsdiq pəncərəsi göstərdi. Yəni dayanmış sessiya mesajla özü işə düşür (Accept edits rejimində `send_message` təsdiqi istifadəçidən gözlənilir); arxivlənmiş sessiyalar bu yoxlamaya daxil deyil (unarchive qadağandır). Təhlükəsizlik: oyanan sessiya mesajı məlumat sayır; iş mesajı göndərilsə də icra edilməsi həmin sessiyanın öz icazə rejimindən asılıdır.
- **Nəticə qaytarma:** `automation report --date … --existing <başlıqlar> --out f.html` bütün müştərilərin tapşırıqlarından (hər tapşırıq 1 sətir) `YYYY-MM-DD — Creative Production [vN]` hesabatı qurur (validate: COMPLETED üçün link+QC); agent Drive-a yazıb geri oxuyur. Video qaytarma yolu `automation delivery --size N`: OAuth varsa Drive API resumable; yoxdursa konnektor (≤7 MB tək fayl; böyük video parçalı, tək link yoxdur → COMPLETED yazılmır). Telefon OAuth bələdçisi: `montaj/agency/OAUTH_TELEFON.md`.

## 16. SÜRƏTLİ MÜHƏRRİK VƏ RESEPTLƏR (istifadəçi tapşırığı, 2026-12-31)
- **Hissəli render** (`montaj/incremental.py`, standart olaraq açıqdır): `render <pid>` əvvəlki renderdən dəyişməyən hissələri keşdən götürür. Altyazı/yazı düzəlişi yalnız həmin ~5 s-lik hissəni, musiqi/səs düzəlişi yalnız səsi, kəsim düzəlişi həmin klipi və ondan sonra yeri dəyişən hissələri yenidən hazırlayır. Nəticə tam renderlə kadr-kadr yoxlanıb (`tests/montaj/test_incremental.py`). Xəta olsa özü tam renderə keçir; söndürmək: `MONTAJ_INCREMENTAL=0`.
- **Kiçik düzəliş qaydası:** istifadəçi bir şey istəyəndə yalnız onu dəyiş və `render` et. Layihəni yenidən qurma, transkripsiyanı təkrarlama, başqa variant hazırlama. `render` çıxışında neçə hissənin yenidən hazırlandığı yazılır; bir söz üçün hamısı yenilənirsə səbəbini tap. `verify` yenə məcburidir.
- **Düzəlişləri bir yerdə tətbiq et:** bir mesajdakı bütün düzəlişlər → bir render.
- **Keş** `<layihə>/cache/render/`: orijinal deyil, silinə bilər (növbəti render bir dəfə uzun çəkir). Son 3 render saxlanılır; diskdə 15 GB-dan az qalanda klip keşi özü silinir.
- **Montaj reseptləri** (`montaj/playbook.json`, `python -m montaj.playbook`): yeni müştəri və ya yeni video **sıfırdan düşünülmür**. `suggest --goal satış --have danışıq` uyğun resepti, `starter --goal güvən --have danışıq,rəy` yeni müştəri üçün 5 videoluq paketi, `show R1` bütün qərarları (quruluş, kəsim, üslub, altyazı, musiqi, SFX, çəkiliş, yoxlama), `plan R1 --duration 45` plan skeletini verir.
- Resept başlanğıc nöqtəsidir: §11.1 üstünlük sırası qalır (istifadəçinin sözü > müştəri DNA). Plan skeletində mətn boşdur, yalnız danışıqdan doldurulur. «Qismən hazır» reseptin çatmayan hissəsi `show`-da yazılır və istifadəçidən gizlədilmir. Yeni resept əlavə edəndə `playbook check` keçməlidir; rədd edilmiş dəst yazıla bilməz.
- Yeni üslub dəsti əvvəlcə eskizlə göstərilir, istifadəçi bəyənəndən sonra qurulur.
