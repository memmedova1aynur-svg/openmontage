# Əsas iş axını: Drive linki → yekun MP4 (davamlı təlimat)

> **Qayda mənbəyi `MONTAJ_QAYDALARI.md`-dir.** Bu fayl yalnız əmr istinadıdır; ziddiyyətdə `MONTAJ_QAYDALARI.md` keçərlidir.

Master Editing System əmrləri (error library, repurpose, metadata, təhvil, hesabat): `MONTAJ_QAYDALARI.md` §6 — `python -m montaj.master`.
Bu fayl əmr istinadıdır (Drive linki → analiz → 3 storyboard → musiqi → MP4 addımlarının əmrləri və təfərrüatları).
İstifadəçi yalnız **Drive linkini** verir — montajın hamısı Claude-da edilir və bir dəfəyə təhvil verilir. Redaktor paneli
istifadə olunmur: linkini göndərmə, təklif etmə (yalnız istifadəçi açıq istəyəndə — faylın sonundakı "Redaktor paneli").

Hədəf: video ilk dəfədən hazır olsun, əlavə düzəliş tələb etməsin. İstifadəçi ilə yalnız **iki dəfə** əlaqə:
(1) sorğu, (2) **bir qərar mesajı** — storyboard variantları + kadraj (əvvəl/sonra) + rəng variantları + musiqi
nümunələri birlikdə göndərilir, istifadəçi bir cavabla seçir (məs. “B, musiqi 2”; rəng soruşulmur — "Görüntü keyfiyyəti"). Sonra yalnız **yekun MP4**.
Ara düzəliş raundları təklif etmə.

Tək variant (qənaət rejimi) üçün qısa yol — storyboard/variants ötülür, preflight və nisbi səs balansı: [`SURETLI_YOL.md`](SURETLI_YOL.md).

## Addımlar

1. **Qısa sorğu (ilkin sorğu məcburi deyil; yalnız müştəri adı bilinmirsə soruş — `MONTAJ_QAYDALARI.md` §1).** İstifadəçi yeni video istəyəndə (və ya link sorğusuz gəlsə)
   **bir** sorğu aç (`AskUserQuestion`): müştəri, video növü, məqsəd, arzu olunan müddət, xüsusi istək.
   Yalnız məlum olmayan sahələri soruş. **Növ sualları reyestrdən:** `python -m montaj.session types --survey` —
   əvvəl ailə (Danışıq / Reklam və rəy / Seminar, tədbir, dərs / Qrafika və animasiya), növ ailədən aydın deyilsə
   ikinci sual (həmin ailənin növləri), məqsəd (maarifləndirmə / reklam / atmosfer / dəvət). Növ materialdan
   aydınlaşacaqsa soruşma — analizdən sonra `set-type`. Statusu "qismən"/"alət yoxdur" olan növdə nəyin əl ilə
   ediləcəyini sorğudan sonra bir cümlə ilə de (`types <N>` → "çatışmır"); hazır kimi təqdim etmə.
   - Profil adlarını `ls templates/expert-reels/experts/` ilə gör; yalnız seçilən müştərinin faylını oxu
     (profildə olan məlumatı yenidən soruşma). Müddət verilməyibsə — danışığa görə özün təyin et.
   - **Müştəri hələ çəkməyibsə** (və ya yeni növ/ilk çəkiliş): `types <N> --shoot --client "<ad>"` — çəkiliş tövsiyəsini
     (planlar, 4K/fps, HDR, fokus kilidi, işıq, mikrofon, 10 s otaq sükutu, fon/geyim) olduğu kimi göndər; təkrar müştəriyə
     `--compact`. Yaxşı çəkiliş sistemin imkanlarını açır (4K → virtual multikamera, 60 fps → yavaşlatma).
   - Sorğudan sonra Drive linkini istə.
2. **Drive linki gəlir.** Asılılıqlar yoxdursa `bash scripts/cloud-setup.sh`.
   **Drive** (`montaj/drive.py`): tək fayl və **qovluq** linkləri qəbul olunur (qovluq ada görə sıralanıb fayllara açılır,
   alt qovluqlar daxil deyil). Kəsilən ötürmə qaldığı yerdən davam edir, yarımçıq fayl qəbul olunmur. Alınmasa, mesaja görə:
   - “açıq deyil” → paylaşım “Linki olan hər kəs — Baxan” olmalıdır (fayl başqasının Drive-ındadırsa, sahibi etməlidir);
   - “endirmə limitini keçib” → Drive-da *Make a copy*, yeni surətin linki; və ya bir neçə saat sonra;
   - “müvəqqəti məhdudlaşdırıb” → Google bulud serverinin IP-ni yoxlayır; 10–30 dəq sonra.
   **Daimi həll** (limit/blok təkrarlanırsa): mühitə pulsuz `GOOGLE_API_KEY` (Google Cloud → APIs → Google Drive API
   aktiv → Credentials → API key; ödəniş tələb etmir) — onda əvvəl rəsmi Drive API işlənir, anonim limitlərdən asılı deyil.
   Açarı istifadəçidən chat-a yazmasını istəmə — mühit dəyişəni kimi əlavə olunur. Şəbəkə xətası mesajında `proksi:` hissəsi
   varsa, bu mühitin şəbəkə siyasətidir (başqa sessiyada işləyirsə, mühit ayarlarını müqayisə et).
   `export MONTAJ_DATA_DIR=$HOME/montaj-data MONTAJ_OUT_DIR=$HOME/montaj-data/out`
3. **Analiz.** `python -m montaj.session new --title "<ad>" --link "<link>" --client "<profil>" --type <N> [--extra <N>]
   [--goal ...] [--subtype ...]` (növ — `types`; qarışıq videoda əsas növ + `--extra`; növ aydın deyilsə `--uncertain "<nə, niyə>"`;
   növün öz formatı varsa — məs. 15 modul dərs → 16:9 — `--aspect` verilməsə o götürülür; sonradan: `set-type <pid> <N>`)
   → `storyboard <pid>` (sonunda **material yoxlaması** çap olunur — ayrıca: `intake <pid>`: dəyişkən/qarışıq fps, HDR,
   ölçü və keyfiyyət ehtiyatı, səsin partlaması və zəifliyi, qaranlıq/çox açıq, fokus, titrəmə, kliplər arası ağ balansı/işıq
   fərqi; `!` olanları qərar mesajında bir cümlə ilə de — məs. "səs partlayır, tam düzəlmir"). Transkripsiya yerli faster-whisper `large-v3-turbo` ilə, nəticə keşlənir
   (mənbə/parametr dəyişməyibsə təkrarlanmır). Ölçü, kodek, HDR-i qısa qeyd et.
   Transkripti oxu: təkrar cümlələri, alınmayan cəhdləri, yarımçıq fikirləri tap. Köməkçi: `retakes <pid>` — ardıcıl
   təkrar/yarımçıq cümlələri və hazır `cut` təklifini göstərir (sonrakı, tam cəhd saxlanılır); yenə də özün oxuyub qərar ver.
   Müştərinin profilində `glossary` varsa (`terms`, `fixes`) — `new --client` Whisper-ə terminləri verir, `plan` düzəlişləri tətbiq edir.
   Çıxarmaq üçün: `cut <pid> [media:]başla-son …` (sərhəd səsin ən sakit yerinə çəkilir; söz kəsilmir;
   şübhəli sərhəddə material saxlanılır, çıxışda ŞÜBHƏLİ yazılır) və ya `edit --exclude N`.
2a. **B-roll / araya kadr materialı** (istifadəçi əlavə video/şəkil göndərsə — Drive linki və ya fayl):
   `add-broll <pid> --link <..> [--file <..>]` → material danışıq analizinə və kəsimə düşmür.
   Storyboard variantlarında harada işlədiləcəyini təklif et (planda `broll`):
   - `{"name": "<fayl>", "mode": "cover", "at": 6.0, "dur": 2.0, "from": 0}` — əsas videonun üstündə tam kadr;
     danışıq, altyazı, kartlar davam edir (məhsul, nümunə, emosiya kadrı üçün).
   - `"mode": "pip"` — küncdə kiçik pəncərə, mənbə nisbətində; `x`/`y` verilməsə **üzü və altyazını örtməyən**
     yer avtomatik seçilir (`scale` standart 0.42).
   - `"mode": "insert"` — araya kadr: əsas video **ən yaxın təbii pauzada** dayanır (söz və altyazı sözü bölünmür),
     kadr öz səsi ilə oynayır (`volume`, 0 — səssiz), sonra danışıq davam edir (gülməli reaksiya, keçid üçün).
   Şəkil də ola bilər (istənilən müddət). Rəng şablonu B-roll-a da tətbiq olunur. Material verilməyibsə B-roll uydurma.
3c. **Arxa fonun dəyişdirilməsi — yalnız istifadəçi istəyəndə** (yerli, pulsuz: MediaPipe insan seqmentasiyası):
   - Variantları müqayisə: `bg <pid> --preview --spec '{"mode":"blur"}' --spec '{"mode":"color"}' --spec '{...}'` →
     `arxafon.jpg` (orijinal + hər variant 3 kadrda; layihə dəyişmir) — qərar mesajına əlavə et.
   - Rejimlər: `blur` (bulanıq fon, `strength` 5–60 — ən etibarlısı, tövsiyə et), `color` (istənilən rəng və ya qradiyent:
     `color`, `color2`, `direction` vertical/horizontal/radial; rəng verilməsə müştərinin brend rəng ailəsi), `image` (şəkil faylı),
     `video` (video fon, dövrə ilə), `scene` (Claude-un səhnəsi: `kind`, `props` — `scenes` kataloqu). Seçimlər: `dim` 0–0.8
     (fonu qaraltmaq), `keepBelow` 0–1 (bu hündürlükdən aşağı orijinal qalır — masa, əllər havada qalmasın), `feather`, `smooth`,
     `model` accurate|fast.
   - Tətbiq: `bg <pid> --mode color --color '#F4EDE4' --color2 '#D9C8B4' --keep-below 0.86` (və ya `--spec '{...}'`) →
     törəmə video (orijinal dəyişmir, səs orijinaldan, kadr sayı eyni); render onu götürür. Geri: `bg <pid> --off`.
     ~2 dəq / 30 s (1080x1920). "kənar titrəməsi" çap olunur: >0.06 olsa `smooth`-u artır və ya `blur` təklif et.
   - **Təbii fon (interyer/studiya şəkilləri) — dəyişdirildiyi hiss olunmasın.** Fon kitabxanası: `bg-lib add <şəkillər> [--tag ...]`,
     `bg-lib list` (repoda: `montaj/backgrounds`, teqlər `ayaqüstə` / `oturan` / `studiya` / `interyer`; yeni fon əlavə edəndə
     duruş teqini qoy və commit et). `bg <pid> --auto --preview` — videonun otaq
     işığına (parlaqlıq, rəng temperaturu) ən uyğun 3 fon; və ya `--lib <id>`. image/video/scene üçün avtomatik:
     rəng/parlaqlıq uyğunlaşması (fon orijinal otağın işığına yaxınlaşır, insanın üzünə toxunulmur), fokus (detallı fon çox
     bulanır), kənar işığı, kameranın dənəvərliyi, **masa avtomatik tapılır — oturan şəxsdə masa və əllər orijinal qalır**,
     **ayaqüstə (tam boy) şəxsin ayağı altında yumşaq kölgə**. Çıxışda duruş və masa xətti çap olunur — yoxla. Əl ilə:
     `bgZoom`, `bgX`, `bgY` (fonun miqyası/yeri), `focus`, `wrap`, `grain`, `harmonize`, `keepBelow`, `shadow` (`--spec` JSON).
     Ayaqüstə şəxs üçün döşəməsi görünən fon (studiya, işıq dairəsi, boş otaq) seç; oturan üçün divar/rəf planı.
   - Məhdudiyyət (dürüst de): saç ucları, sürətli əl hərəkəti, fonla eyni rəngli geyim kənarda səhv verə bilər; ən təmiz nəticə
     yaşıl ekranla. **Etik qayda:** ekspertin olmadığı real məkanı (başqa ofis, ölkə) həqiqi kimi göstərmə — brend rəngi,
     qrafika, bulanıq fon normaldır.
3d. **Dərinlik effektləri (Premiere/CapCut tərzi) — danışıq və reklam videolarında, mövzuya uyğun** (yerli, pulsuz: eyni
   MediaPipe maskası + OpenCV; `montaj/depthfx.py`). Hər effekt zaman xəttində pəncərədir (`start`, `dur` — transkriptdəki
   sözün vaxtına bağla), yalnız o kadrlar emal olunur; fon dəyişdirilibsə effekt onun üstündə işləyir:
   - `behind` — **yazı insanın arxasında** (açar söz, başlıq): `text`, `y` (0.3 — başın hündürlüyü; baş hərfləri örtsün),
     `size`, `style` solid|outline, `anim` stagger (hərf-hərf, hərəkət bulanıqlığı ilə — standart)|rise|scale|slide|fade,
     `color` (standart — brend rəngi). Yazı səhnəyə "oturur" (`integrate` 0.8): başın kölgəsi hərflərə düşür, parlaqlıq
     otaq işığına uyğunlaşır, kamera dənəvərliyi.
   - `text3d` — **3D yazı** (qalınlıq, işıq, üzərindən parıltı keçir, girişdə hərəkət bulanıqlığı): `anim` swing|fly|tilt,
     `behind` true/false, `depth`, `color` + `side` (yan üz).
   - `icon3d` — **3D ikon** (əsl 3D obyekt, Three.js; yazı əvəzinə və ya yazı ilə): `kind` brain (beyin) | books (kitablar)
     | bulb (lampa — fikir) | heart | star | check; fırlanaraq peyda olur, başın yanında dayanır, bir hissəsi insanın
     arxasında (`x`/`y` "auto" — başa görə; `size`, `color`, `behind`). Danışıqdakı ANLAYIŞA bağla ("beyin" deyəndə beyin).
     Yeni ikon lazımdırsa: `montaj/icons3d_web/index.html`-ə funksiya + `icons3d.KINDS`. İlk render ~30 s (keşlənir).
   - `sticker` — **stiker kəsik**: insan azca "qalxır" (`lift`), ətrafında kəskin ağ kontur + kölgə, fon
     `dim`|`color`|`blur`|`keep` (vurğu anı, hook).
   - `focus` — **yalnız fona effekt**, insan toxunulmaz: `bg` dim|blur|gray|color|image, `amount` (diqqəti cümləyə çək).
   - `parallax` — **2.5D kamera**: insan fondan çox yaxınlaşır, fon azca sürüşür (insanın arxası avtomatik doldurulur).
   - `popout` — **çərçivədən çıxmaq**: video brend fonunda karta kiçilir (keçid həndəsidir, kadrlar qarışmır), baş kartın
     üst kənarından çölə çıxır (`cardTop` "auto" — başa görə); `title` — kartın üstündə hərf-hərf başlıq (CTA, təlimin adı).
   Maska saç səviyyəsindədir (guided filter — kənar kadrın özünü izləyir). **Səs avtomatikdir:** `--apply` hər effektə
   uyğun səs qoyur (yazı — yumşaq whoosh, 3D — whoosh + zərbə, stiker və kart — pop, fon effekti — enən səs, 2.5D — riser;
   earshot ilə, s1 trekində, `origin: fx`; təkrar `--apply` köhnələrini əvəzləyir). Səssiz: `--no-sfx`.
   Axın: `fx <pid> --add '{"type":"behind","text":"SİRR","start":3.2,"dur":2.5}'` (bir neçə dəfə) → `fx <pid> --preview`
   (`effektler.jpg`: hər effekt 3 kadrda — qərar mesajına əlavə et) → `fx <pid> --apply` → `render`. `--list`, `--remove N`,
   `--clear`; yalnız sınaq üçün `--preview --spec '{...}'` (layihəyə yazılmır). ~1 dəq / 10 s effekt (1080x1920).
   **Ölçü:** 30–60 s videoda 2–4 effekt; ən güclü anlara (hook, əsas fikir, rəqəm, CTA). Hər kəsimdə effekt olmaz.
   Sakit profillərdə (məs. ana-körpə) `focus` / `behind` yumşaq `fade` ilə; `sticker`, `text3d` swing — enerjili reklam üçün.
   Məhdudiyyət: maska saç ucunda və sürətli əl hərəkətində səhv verə bilər — önizləmədə yoxla; yazı əlin önünə düşə bilər.
3b. **Arxa səsin təmizlənməsi — HƏR videoda yoxlanır.** `voice-clean <pid>` (standart `auto`): kafe uğultusu,
   uzaq danışıq, çəngəl-bıçaq, uzaqdan musiqi azaldılır; **danışanın səsi qorunur** (zəiflətmə ≤20 dB, danışıq
   səviyyəsi orijinala bərabərləşdirilir, sinxron dəyişmir). Arxa səs azdırsa (studiya) özü tətbiq etmir.
   Orijinal dəyişmir; yalnız danışıq qatı təmizlənmiş nüsxəni işlədir (musiqi, SFX, B-roll səsi toxunulmaz).
   Təmizlənibsə `ses_evvel_sonra.m4a`-nı qərar mesajına əlavə et. Yaxında danışan başqa adamın səsi də danışıqdır —
   tam silinmir, bunu de. Model (DeepFilterNet3) internetdən endirildiyi üçün ilk işə salmada icazə soruşula bilər.
2f. **Nağıl və cizgi videoları** (VIDEO_TYPES növ 9 / M12 — obrazlar ardıcıl, üslub storyboardda təsdiqlənir,
   olmayan imkan iddia edilmir):
   - Obraz kitabxanası (`tale.tsx`, flat/sevimli üslub): **tülkü, dovşan, ayı, pişik, uşaq** — nəfəs, göz qırpma, danışma,
     əl yelləmə, tullanma, yan tərəfdən giriş. Fonlar: `forest`, `meadow`, `night`, `house`, `plain` (müştəri rəngi).
   - `tale-plan <pid>`: danışıqdakı obraz və məkanlardan səhnələr (`tale_plan.json`): danışan obraz danışır ("dedi"), sevinən
     tullanır, salamlaşan əl yelləyir; obraz video boyu eyni yerdə və görünüşdə; başlıq mətni danışıqdan.
     Kitabxanada olmayan obraz (canavar, əjdaha, nənə…) **uydurulmur** — `_review`-da; istifadəçiyə mövcud obrazla əvəz
     etməyi və ya səhnəsiz saxlamağı təklif et.
   - Rejimlər: `cover_pip` (nağıl səhnəsi tam kadr, danışan səmada dairədə — `x: 0.07, y: 0.33`), `cover`; real video üzərində
     obraz: `{"make": {"kind": "tale_char", "props": {"transparent": true, "char": {"kind": "fox", "action": "wave"}}}, "mode": "sticker"}`
     — şəffaf (ProRes 4444) obraz danışanın yanında (standart sol tərəf, altyazının üstü).
   - Real görünüşlü obraz (fotorealist) pulsuz deyil — təsdiqsiz ödənişli xidmət qoşma; cizgi üslubunu təklif et.
2g. **Video karusel** (Instagram: bir paylaşımda 2–10 qısa video slayd, 4:5) — əsas montaj təsdiqlənəndən sonra:
   - `carousel-plan <pid>` → `out/<pid>/carousel.json`: slayd = bir fikir (danışıqdakı "birincisi, ikincisi…, sonuncu" və ya
     pauzalar; yoxdursa cümlə sərhədlərində 3–7 bərabər hissə). 1-ci slayd örtükdür (hook), danışıqda çağırış varsa sonuncuda
     CTA kartı. Qısa hook (<2 s) növbəti fikirlə birləşir; slaydlar üst-üstə düşmür.
   - Başlıqlar **yalnız danışıqdan** (qısaldılmış) — `_review`-u oxu, ASR səhvini düzəlt, başlığı redaktə et (mənanı dəyişmə).
   - `carousel <pid> <carousel.json>` → `out/<pid>/carousel/slide_01.mp4…` (1080x1350, hər biri ≤60 s), `ortuk.jpg`,
     `karusel.jpg` (yoxlama üçün yan-yana). Hər slaydda sayğac "2/5", başlıq, söz-söz altyazı (y 0.84), müştəri rəngi;
     örtükdə böyük başlıq + "Sürüşdürün →". Əsas montaj dəyişmir (9:16 kartları slayda keçmir).
   - Yoxlama: `karusel.jpg`-ə bax (üz, başlıq, altyazı üst-üstə düşmür), sonra istifadəçiyə slaydları sıra ilə göndər.
2h. **Tədbir icmalı və kameraarxası — M09** (növ 5, 7; görüntülər musiqi ritmi ilə, danışıq yoxdur):
   - `new --type 5` (və ya 7) — tədbir kadrajı avtomatik; bütün klipləri/şəkilləri bir layihəyə əlavə et → `storyboard`.
   - `event-scan <pid>` → `shots.json` + `kadrlar.jpg`: hər kadr (avtomatik bölünür, xronoloji — çəkiliş vaxtı/fayl adı)
     kəskinlik, işıq, titrəmə, üz ilə qiymətləndirilir; zəif kadr (bulanıq/qaranlıq/titrək) qırmızı və seçilmir.
   - Musiqini Freesound-dan (yalnız CC0) seç → `event-plan <pid> --music <fayl> [--target 30]` → `event_A/B/C.json`:
     A xronoloji (4 vuruşluq kadrlar), B ritmik (2 vuruş), C qısa dəvət (15–20 s). Quruluş: açılış (ümumi plan, 2 qat uzun)
     → inkişaf (xronoloji, hər kadrın ən kəskin/sakit hissəsi) → final (uzun son kadr). Kəsimlər vuruşlara düşür
     (±20 ms), musiqi vuruşdan başlayır, sonda 2 s sönür; görüntünün öz səsi söndürülür (`liveSound`).
   - `_review`-da real səs namizədləri (fondan yüksək — alqış/gülüş ola bilər): dinlə, saxlamaq üçün planda
     `"liveSound": {"volume": 0, "keep": {"e5": 0.8}}` (kart id). Rəng: standart `"look": "auto"` ("Görüntü keyfiyyəti").
   - `variants <pid> event_A.json event_B.json event_C.json` → qərar mesajı → `choose` → `render` → `verify`.
   - **Yavaşlatma:** material ≥50 fps-dirsə (60 fps çəkiliş) final kadr avtomatik 0.5x yavaşlayır (`--slowmo auto|on|off`) —
     yalnız real kadrlarla, kadr uydurulmur. 30 fps materialda hamar yavaşlatma yoxdur — istifadəçiyə de, növbəti dəfə 60 fps.
     Başqa an üçün: `slowmo <pid> --media <id> --from a --to b [--speed 0.5]` → törəmə media, planda B-roll `"media"` kimi.
   - Yoxdur (iddia etmə): şəkillərdə hərəkət (Ken Burns), kadrın məzmununu tanıma (sertifikat, alqış) —
     açılış/final xronologiya və ümumi plana görə seçilir; variant şəklinə baxıb yoxla. Dəvət mətni (tarix, yer) yalnız istifadəçidən.
2i. **Sürətli, əyləncəli sual-cavab — M10** (növ 10): `new --type 10` → `storyboard` → `qa-plan <pid>` → `qa_A/B/C.json`:
   A yüngül yumor (sual səsi + sual yazısı yuxarıda, "pop", gülüş anında yüngül yaxınlaşma), B sual yalnız yazı ilə (sual səsi
   çıxır — hər cavab tək başına anlaşılmalıdır), C sakit (M01). Ölü pauza çıxır, reaksiya (gülüş, səsli pauza) qalır; cavablar
   yenidən sıralanmır. Sual: sual işarəsi / sözü / ədatı (“gəlmisənmi”, “hazırsan mı”; “kimi”, “elmi” sual deyil) və kadrarxası
   səs (kadrdakı şəxsin ağzı tərpənmir). `_review`-da hər sual-cavab: sual mətnində ASR səhvini düzəlt (yazı danışıqdandır);
   "kadrdakı şəxs özü soruşur" qeydi varsa ritorik ola bilər — sual-cavab deyilsə bu planları seçmə. Sonra `variants` → `choose`.
   Ekspert alçaldılmır, demədiyi fikir yaradılmır.
2k. **Təlim dərsləri / onlayn kurs** (növ 15, M14 — saytda satılan modul dərslər; Reels DEYİL: sakit, dinamik effekt yox):
   - **Əvvəl xəritə, sonra montaj.** Papkadakı bütün faylları transkript et (`new --link` hər fayl üçün, bir bölümün faylları — məs.
     ayrıca çəkilmiş salamlaşma + əsas hissə — bir layihədə). Hansı fayl hansı bölümə aiddir, giriş harada, sıra, təkrar və
     lazımsız kadrlar → `kurs_xeritesi.md` (bölüm, fayllar, giriş, mövzular, vaxt kodları, çıxarılacaqlar, qrafika/görüntü yerləri).
     İstifadəçi ilə razılaş, yalnız sonra montaj. Kartların sırası: `edit --order`.
   - **Kadr və keyfiyyət**: üfüqi çəkiliş (YouTube ölçüsü) — `new --type 15` (`--size` VERMƏ): çıxış mənbənin öz ölçüsü və
     keyfiyyətidir (4K mənbə → 3840x2160, kiçildilmir); render H.264 CRF 18 (gözlə fərqlənməz). 4K-da 15 dəqiqəlik render uzun çəkir —
     bölümləri tək-tək render et. Üfüqi çəkilişdə layout lazım deyil: qrafika kadrın boş tərəfinə (danışanın üzünü örtməsin —
     `verify` yoxlayır), x-i özün ver. **Görüntü keyfiyyəti** universal standartla (aşağıda 5-ci addım → "Görüntü keyfiyyəti";
     variant seçimi yoxdur). Çəkiliş şaquli (telefon) olarsa — `--size 1920x1080` və planda
     `"layout": {"speaker": "left", "width": 0.42, "bg": "#rəng"}`: danışan solda paneldə, sağ sahə qrafika üçün (plan qrafikalarının
     `x`-i avtomatik boş tərəfin mərkəzidir); fon müştərinin sakit rəngi (və ya `"blur"`). Üfüqi çəkilişdə layout lazım deyil.
   - **Bölüm açılışı**: `{"type": "lower", "text": "<ad>", "sub": "<titul>", "start": 0.5, "dur": 5, "anim": {"in": "slide-left"}}`
     (ad və titul profildən / istifadəçidən — uydurma). Bölüm adı lazım olsa `title`.
   - **Altyazı**: `"captions": {"enabled": true, "style": {"preset": "lesson"}}` — sadə ağ, nazik yarışəffaf zolaq, uzun sətir,
     söz-söz effekti yox. Sayt pleyeri üçün əlavə: `captions-file <pid>` → SRT + VTT (izləyici açıb-bağlayır). Sağdan sola axan
     altyazı lenti (ticker) yoxdur — dərsdə oxunmur, diqqəti yayındırır; istifadəçiyə belə izah et.
   - **Canlandırma (sakit, mövzuya uyğun, ~hər 30–90 s bir element)**: yan paneldə `list` (addımlar), `card` (əsas fikir),
     `choice` — 2–3 variant, `at` anında doğrusu yaşıl ✓ + avtomatik "ding" (`"items": [{"text": "...", "img": "<fayl>"}], "correct": 0`),
     mövzu üzrə hazır görüntü: `stock <pid> --query "<ingiliscə>" [--kind image]` → `secim.jpg`, seçilən fayl `add-broll --file`
     (planda `broll` insert/cover) və ya seçim kartında `img`. Yalnız qeyd tələb etməyən pulsuz lisenziya (Mixkit, Pixabay —
     `PIXABAY_API_KEY`, Wikimedia CC0/PD); `manifest.json`-dakı mənbələri təhvildə qısa siyahı ilə ver. Mətn yalnız danışıqdan.
   - **Yoxdur (dərsdə)**: zoom/punch-in, tez-tez kəsim, whoosh/pop, hook, `variation` (kursda bütün bölümlər EYNİ görünür).
     Musiqi — soruşma: `music <pid>` (növ 15 → yalnız açılış və sonluqda çox yumşaq; dərs boyu yoxdur).
   - **Kurs boyu eynilik**: ilk bölümün təsdiqlənmiş planını `kurs_sablon.json` kimi saxla (layout, captions, lower, rəng) və hər
     bölümdə ondan başla; yalnız bölümə aid qrafika/görüntülər dəyişir.
   - **Təhvil**: hər bölüm MP4 (1920x1080) + SRT/VTT; fayl adı “Bölüm N — Mövzu”.
2j. **İki nəfərin söhbəti** (növ 11; iki nəfər BİR kadrda): seçilmiş hissə tətbiq olunandan sonra (`choose`/`apply`):
   - `duo <pid> --mode switch` — kadraj danışana keçir (ağız hərəkəti; ASR iki nəfəri bir cümləyə birləşdirsə də ~2 s hissələrlə
     yoxlanır; 1.5 s-dən qısa növbə birləşir, kəsim sözlər arasındakı boşluğa düşür). Danışma payı çap olunur.
   - `duo <pid> --mode split` — bölünmüş ekran (9:16): yuxarıda soldakı, aşağıda sağdakı şəxs, ortada nazik xətt, altyazı ortada.
     Reaksiyalar itmir — mübahisə/qarşılaşdırma (M06) üçün yaxşıdır.
   - Kadrda iki nəfər tapılmasa aydın xəta verir. İki ayrı kameranın sinxronu hələ yoxdur — iddia etmə.
2e. **Motion graphics** (data, IT, analitika — qrafika ağırlıqlı):
   - Qrafik səhnələr (`session scenes`, `mg_*`): `mg_bar` (sütun), `mg_line` (zaman üzrə xətt), `mg_donut` (faiz),
     `mg_compare` (iki dəyər), `mg_steps` (proses/yol xəritəsi), `mg_code` (kod/terminal), `mg_kpi` (2–4 rəqəm). Müştəri rəngində,
     rəqəmlər Azərbaycan yazılışı ilə (1 200; 4,5).
   - `mg-scan <pid>`: danışıqdakı rəqəmlər (vaxtla, "2022-ci", "iyirmi beş" də) və uyğun səhnə təklifi. **Qrafikada yalnız
     danışıqda deyilən rəqəmlər** — rəqəm yoxdursa rəqəmsiz səhnə (mg_steps, mg_code, checklist, timeline).
   - Rejim `"mode": "cover_pip"`: səhnə bütün kadrı tutur, danışan sol-aşağıda dairədə qalır (üz hissəsi), danışıq və altyazı
     davam edir (`size`, `x`, `y` ilə dəyişmək olar). Motion graphics variantında səhnələr ardıcıl gəlir, aralarda danışan tam kadrda.
2d. **Seminar və uzun çıxış** (VIDEO_TYPES.md, növ 4 — hissə kontekstsiz anlaşılmalı, səbəb əlaqəsi təhrif olunmur):
   - `highlights <pid> [--min 20 --max 75 --top 8]`: müstəqil qısa hissə namizədləri — cümlə başında başlayır, fikir sonunda bitir;
     əvvəlki kontekstə bağlı ("bu", "ona görə", "yəni"…) və təşkilati (salam, sual-cavaba keçid, "sonra danışarıq") başlanğıclar
     seçilmir; bal və səbəb göstərilir. **Təklifdir** — transkripti oxu, istifadəçiyə 3–6 hissəni qısa izahla təklif et.
   - `extract <pid> <media>:<başla>-<son> --title ".."`: seçilən hissə ayrıca layihə olur (eyni orijinal — hard link, eyni analiz —
     təkrar transkripsiya yox, müştəri/rəng/format ana layihədən). Sonra hər hissəyə adi iş axını (retakes/cut, framefix,
     voice-clean, variants, render).
   - Kadrda bir neçə nəfər varsa `framefix` **danışan şəxsi** (ağız nahiyəsindəki hərəkət) tapıb kadrajı ona qurur; aydın deyilsə
     hamısını kadra salır və bunu deyir.
   - 16:9 çəkilişdən 9:16 kəsim kiçik ölçü verir (1080p → 608x1080). Standart: böyütmə yoxdur. İstifadəçi istəsə
     `new ... --size 1080x1920` (yumşalma `render` çıxışında bildirilir). Mümkünsə 4K və ya şaquli çəkiliş məsləhət gör.
2c. **Reklam videoları** (xidmət, təlim, məhsul) — `templates/expert-reels/VIDEO_TYPES.md` → "Reklam üçün ayrıca qayda":
   - `ad-scan <pid>`: danışıqdan təklif faktları (təklif növü, qiymət — köhnə/yeni, endirim, tarix, yer sayı, çağırış və açar söz,
     faydalar) vaxtla. Danışıqda olmayan heç nə əlavə edilmir (qiymət/tarix/nəticə/çağırış UYDURULMUR).
   - `ad-plan <pid>`: 3 variant (`ad_plan_A/B/C.json`): A təmiz + vurğu (M01+M02), B qrafik izah — fayda siyahısı (M03),
     C dinamik — Claude-un B-rollu + punch-in (M04). Ortaq: qiymət kartı (`offer`), nişan (`badge`: tarix/yer), çağırış (`cta`:
     "Şərhlərdə yazın" + açar söz). Kartlar avtomatik **üzün altına** yerləşir (yer azdırsa kiçilir, sığmırsa başın üstünə).
   - **Cümlə ardıcıllığı dəyişmir**, hook əvvələ çıxarılmır; struktur dəyişikliyi yalnız ayrıca təklif + təsdiqlə.
   - Plan fayllarındakı `_review` siyahısını yoxla: avtomatik qısaldılmış mətnləri danışığa sadiq qalaraq redaktə et, sonra `variants`.
   - Qrafika növləri planda da işlədilə bilər: `{"type": "offer", "heading", "oldPrice", "price", "note"}`,
     `{"type": "cta", "text", "keyword", "sub"}`, `{"type": "badge", "text"}`.
2b. **Claude-un hazırladığı B-roll** (istifadəçi material göndərmir — hamısını Claude hazırlayır):
   `scenes` — şablondakı animasiyalı səhnələr (siyahı, statistika, chat, zaman xətti, telefon, eskiz, illüstrasiya,
   kollaj və s., ~40). Planda: `{"make": {"kind": "checklist", "props": {...}}, "mode": "cover"|"insert", "at": .., "dur": ..}`
   — səhnə müştərinin rəng ailəsində render olunur (keşlənir), B-roll kimi qoyulur; variantlar önizləməsində görünür.
   - **Səhnədəki mətn, rəqəm, siyahı YALNIZ danışanın dediyindən** (transkriptdən) götürülür; statistika, fakt,
     vəd uydurulmur. Danışıqda rəqəm yoxdursa `stat`/`bg_number` işlətmə.
   - Səhnələrdə `times`/`at` — klipin öz başlanğıcından saniyələr (0-dan).
   - Hər storyboard variantında 0–3 B-roll; danışanın üzü ən vacib anlarda (hook, CTA) örtülmür.
   - Ayrıca sınaq: `make-broll <pid> --kind .. --props '{..}' --still`.
3a. **Kadraj düzəlişi — HƏR videoda məcburi.** `framefix <pid>`: əyrilik fondakı düz xətlərdən ölçülüb düzəldilir
   (0.4°–6°), üz/obyekt ortalanır, baş üstü boşluq təbii olur; ümumi yaxınlaşma ≤1.12x (görüntü yumşalmasın —
   lazım olsa ortalama qismən olur). Nəticə qaralamaya yazılır, variantlar və yekun montaj onu işlədir;
   `kadraj.jpg` (orijinal / düzəldilmiş) qərar mesajına əlavə olunur. Ölçülə bilməyəni (xətt yoxdur, üz yoxdur)
   düzəldilmiş kimi təqdim etmə. Əl kamerasının titrəməsi/hərəkəti izlənmir (stabilizasiya yoxdur).
4. **Vizual storyboard (hər video üçün 3 tamamilə fərqli variant — məcburi; `MONTAJ_QAYDALARI.md` §1).**
   `storyboard` çıxışının sonunda növün 3 variantı (A/B/C yanaşmaları), qaydaları və
   müştərinin son seçimləri (`history`) görünür — variantları buna görə qur, son videonun giriş/qutu/effekt ardıcıllığını
   təkrarlama. Hər planda `"approach": "M01+M02"` yaz (tarixçəyə düşür). Hər variant üçün `plan_A.json`, `plan_B.json`, `plan_C.json` yaz və
   `variants <pid> plan_A.json plan_B.json plan_C.json` → `storyboard_variantlari.jpg` (real kadrlar üzərində
   qrafika ilə) + `variant_X.mp4` (540p önizləmə). Şəkli göndər + hər variant üçün 1–2 sətir izah.
   - Variantlar **giriş, ritm, başlıq, məlumat kartları və vizual təqdimat** baxımından həqiqətən fərqlənsin
     (məs. A: sakit, söz-söz altyazı + az kart; B: güclü hook başlıq + bölmələr + punch-in; C: siyahı/kart
     ağırlıqlı, məlumat yönümlü). Yalnız rəng dəyişərək variant yaratma.
   - Planda `"title"`, `"storyboard": {"exclude": [..], "order": [..], "text": {"1": ".."}}` (giriş/sıra fərqi),
     `captions`, `graphics`, `zooms`, `sfx`.
   - **Davamlılıq + müxtəliflik** (bütün müştərilər, istifadəçi qaydası): videolar bir-birinin davamı kimi — eyni rəng ailəsi,
     oxşar ruh; amma kopya yox. `storyboard` çıxışında "bu video üçün təklif" sətri var (son videolardan fərqli ton — əsas /
     açıq / tünd / solğun / ailədə krem varsa krem —, altyazı üslubu qutu/kontur, yazı girişi): planlara `"variation": {...}`
     kimi qoy (variantlardan biri təklifi, digərləri yaxın alternativ ola bilər). Tamamilə fərqli üslub təklif etmə. `choose`
     tonu, altyazı üslubunu və animasiyanı tarixçəyə yazır — növbəti təklif onlardan fərqlənir.
   - **J/L-cut**: planda `"jl": {"auto": true, "lead": 0.25}` — fərqli kameralar (media) arasında görüntü səsdən 0.25 s əvvəl
     keçir (səs yerində); əl ilə `"cuts": {"<video klip id>": 0.3 (J) | -0.3 (L)}`. Eyni kamerada tətbiq olunmur (dodaq
     sinxronu). Danışıq kəsimində 12 ms səs keçidi avtomatikdir (söndürmək: layihədə `"speechEdgeFade": false`).
   - **Virtual multikamera** (bir rakursdan fərqli plan ölçüləri): planda `"multicam": {"style": "calm" | "dynamic"}`
     (punch-in `zooms` əvəzinə) və ya tətbiq olunmuş montaja `multicam <pid> [--style dynamic]`. Cümlə sərhədlərində
     ümumi / orta / yaxın plan; giriş ümumi, vurğulu fikir (sual, nida, rəqəm, "ən vacib"...) yaxın; eyni ölçü ardıcıl gəlmir;
     sakit üslubda vurğuda yavaş yaxınlaşma. Plan sayı keyfiyyət ehtiyatından: 4K→1080 ≈ 2x (3 plan), 1080→1080 — yalnız
     1.12x (fərq zəif — XƏBƏRDARLIQ-ı istifadəçiyə de: "növbəti çəkilişi 4K çəkin"), 16:9→9:16 — plan dəyişmir.
     **Rakurs (bucaq) dəyişmir, yeni bucaq uydurulmur** — istifadəçiyə "fərqli rakurs" kimi təqdim etmə, "fərqli plan ölçüsü" de.
   - Müştəri brendi (`brand.theme`), məqsəd və əvvəl bəyənilən montajlar: profildəki üslub qeydləri,
     `templates/expert-reels/` (README, VIDEO_TYPES, AUDIT), `instagram-ops/edit-references/`.
     Talking-head, reklam, seminar, motion graphics üçün eyni şablonu məcburi işlətmə.
   - **Brend rəngi = rəng AİLƏSİ, tək kod deyil** (istifadəçi qərarı). Profildəki `palette.family` və `theme`
     istiqamətdir: həmin ailənin yaxın çalarlarından videoya uyğun seçmək olar (məs. Nilufar — bənövşəyi ailəsi).
     “Kod təsdiqlənməyib” xəbərdarlığı vermə. Ailədən kənar rəng işlətmə; bir müştərinin rəngini başqasına keçirmə.
     Loqo yoxdursa loqo uydurma; istifadəçi loqo versə sonluqda/küncdə işlət.
   - **Storyboard təsdiqlənmədən yekun montaj qərarı tətbiq edilmir** (`variants` layihəni dəyişmir).
5. **Musiqi — storyboard ilə EYNİ qərar mesajında.** Qərar mesajının tərkibi (hamısı bir mesajda, ayrıca sual yoxdur):
   (1) `storyboard_variantlari.jpg` + hər variant 1–2 sətir; (2) `kadraj.jpg` əvvəl/sonra;
   (3) 2–3 musiqi nümunəsi; (4) arxa səs təmizlənibsə `ses_evvel_sonra.m4a`; (5) material yoxlamasının `!` qeydləri (bir cümlə,
   görüntü qüsurları daxil); (6) istifadəçi fon dəyişməsini istəyibsə `arxafon.jpg`. **Rəng variantları göndərilmir, rəng
   soruşulmur.** Yeni imkanları (davamlılıq tonu `variation`, plan ölçüləri `multicam`,
   J/L, yavaşlatma) ayrıca soruşma — uyğun olanları storyboard variantlarının içinə qoy (məs. A — təklif olunan ton, B — plan
   ölçüləri ilə), qalanını özün standart seç. Cavab bir sətir olsun: “B, musiqi 2”.
   - **Görüntü keyfiyyəti — Adaptive Image Enhancement (universal, daimi standart; istifadəçi qaydası 2026-11-25; bütün
     əvvəlki rəng qaydalarını — "həmişə C", müştəriyə bağlı sabit `look`, `reng_variantlari.jpg` ilə seçim — əvəz edir):**
     - Hədəf: təmiz, aydın, canlı, təbii, "güzgü kimi" görüntü; filtr tətbiq edildiyi **hiss olunmamalıdır**.
     - Hazır şablonlar (A, B, C, D, E, F, G, H, W) **standart olaraq tətbiq olunmur**; müştəriyə görə sabit rəng filtri yoxdur.
     - Hər video ayrıca qiymətləndirilir və **yalnız ehtiyac olan parametr** dəyişir: kəskinlik — təbii, bir qədər artır;
       canlılıq — yalnız ehtiyac olduqda çox az; işıq, kontrast, ağ balansı, ekspozisiya — yalnız zərurət olduqda.
       Orijinal kifayət qədər keyfiyyətlidirsə korreksiya edilmir.
     - Orijinal rənglər, dəri tonu, geyim və məkan rəngləri qorunur. Qırmızılıq, sarılıq, solğunluq, həddindən artıq doyma,
       süni kəskinlik **yaradılmır**. Üz hamarlaşdırma, dəri teksturasının dəyişməsi, gözəllik filtri **yoxdur**.
     - **Brend rəngləri yalnız altyazı, qrafika və dizayn elementlərinə aiddir** — çəkilmiş görüntünün rənginə yox.
     - İstifadəçidən rəng seçimi istənmir, çoxsaylı rəng variantı hazırlanmır, rəng üçün təkrar render edilmir.
     - **Texniki icra — `"look": "auto"` (standart; planda `look` yazılmasa da auto).** `plan`/`choose` hər media faylını
       (danışan, hər B-roll ayrıca) istifadə olunan hissələrinin 3 kadrında ölçür (`quality.enhance_params`) və yalnız
       ehtiyac olanı sərt həddə verir; `plan` çıxışında "görüntü (<fayl>): …" sətri səbəbləri yazır:
       - kəskinlik həmişə yüngül: 0.14–0.30 (yalnız parlaqlıq kanalı; qaranlıqda ≤0.15 — dən artmasın);
       - az işıq: yalnız parlaq hissələr də zəifdirsə (orta < 0.36 və ən parlaq < 0.72) — kölgələr ≤0.7, parlaqlıq ≤+0.03;
         üz/işıq düzgündürsə tünd fon və qara geyim (low-key) olduğu kimi qalır;
       - yanmaya yaxın ağlar (>1.2%) — `highlights`; çox açıq kadr — parlaqlıq ≤−0.03;
       - dar diapazon (solğun/dumanlı) — kontrast ≤1.06;
       - ağ balansı yalnız neytral sahələrə (divar, ağ geyim) görə, aydın çalarda (|R−B|/G > 0.07) və **yarıya qədər**
         (məkanın işığı qalır): temperatur 5800–7200 K; yaşıl/bənövşəyi çalar `tint` ≤0.03. Neytral istinad yoxdursa
         (yaxın plan dəri, çox qaranlıq kadr) ağ balansına toxunulmur;
       - canlılıq yalnız solğunluqda (orta xroma < 0.10), ≤0.06 (`vibrance` — doymuş rənglərə/dəriyə az təsir edir);
       - **heç vaxt**: `saturation` artımı, denoise, yumşaltma, üz/dəri emalı.
       Kliplər arası işıq fərqi `matchExposure` ilə (±0.04) bərabərləşir. Hazır şablonlar (`"look": "A"`…`"W"`) yalnız
       istifadəçi açıq istəyəndə; `"look": null` — heç bir düzəliş. `looks <pid>` — yalnız diaqnostika (Orijinal + auto +
       şablonlar), istifadəçiyə göndərilmir. Ölçülə bilməyən qüsuru (məs. qaranlıqda rəng çaları) qərar mesajında bir
       cümlə ilə de.
   - **Musiqi — SORUŞMA, özün seç**: `music <pid>` → sorğu profil/növə görə avtomatik (profildə `music.query` varsa o; uşaq
     mövzusu — şən kids, reklam — corporate; piano/yavaş/kədərli/bayram mövzusu YOX), Freesound **yalnız CC0** + **Mixkit** (Stock Music
     Free License — kommersiya pulsuz, müəllif qeydi tələb etmir; açarsız; Freesound açarı yoxdursa da işləyir), 2–3 namizəd + `musiqi_N.m4a`
     dinləmə nümunələri + plana hazır `music` hissəsi. Qərar mesajında nümunələri ver (“musiqi 1/2/3”); musiqinin necə, harada
     qoyulacağını soruşma — yerləşmə standartdır: Reels — bütün video boyu, danışıqda azalır; kurs dərsi — yalnız açılış (~7 s) və
     sonluq (~5 s), çox yumşaq, dərs boyu musiqi yoxdur. Planda `music` bir obyekt və ya siyahı ola bilər (`start`, `dur`, `volume`).
     Ətraflı (əl ilə yol), lisenziya kommersiya istifadəsinə uyğun olmalıdır:
     1) **Freesound** (`tools/audio/freesound_music.py`, `FREESOUND_API_KEY` mühit dəyişəni, pulsuz açar) —
        yalnız **CC0** (müəllif qeydi tələb etmir). Açar yoxdursa bu yol bağlıdır.
     2) **Müəllif qeydi tələb edən musiqi (CC BY, məs. Incompetech) İŞLƏDİLMİR** — istifadəçi caption-a ad
        yazmaq istəmir. Yalnız CC0 / qeydsiz kommersiya lisenziyası.
     3) İstifadəçinin öz faylı/linki.
     ccMixter yükləmələri bu mühitdə bloklanır (403); Pixabay Music da (403); NC (qeyri-kommersiya) lisenziyalı
     musiqi müştəri reklamında işlədilmir. Mənbə, müəllif və lisenziyanı layihədə və istifadəçiyə yaz;
     musiqini əlavə etmiş kimi göstərmə. Namizədlər üçün `music-preview <pid> f1 f2 f3` → 20 s-lik dinləmə
     nümunələri (`musiqi_N.m4a`); seçim planda `"music": {"file": "..", "volume": 0.12, "from": 0}`
     (yumşaq giriş/çıxış, danışıqda azalma avtomatik).
   - SFX məqsədli və ölçülü (whoosh/pop sintez, `sfx`).
6. **Montaj və yekun MP4 (bir dəfə).** `choose <pid> plan_X.json` (qaralama düzəlişləri → apply → plan) → `render <pid>` →
   **`verify <pid>`** → `words <pid>`. `choose` seçilən variantı (növ, yanaşma, rəng, altyazı üslubu) müştəri profilinin
   `history`-sinə yazır — növbəti videoda təkrarın qarşısını almaq üçün (profil dəyişikliyini commit et).
   - `verify` yekun faylı da yoxlayır: qara kadr, donmuş kadr (şəkil klipləri və sonluq kartı istisna), səs piki və qəfil
     səs sıçrayışı (adi səviyyədən 9 LU yuxarı), ekran yazısının oxunma müddəti (~3 söz/s, ən azı 1.2 s), texniki uyğunluq
     (ölçü, yuv420p, səs tezliyi). Davamlı bölünmə (virtual multikamera, danışana keçid) kəsim sayılmır.
   - `verify` növ qaydalarını da yoxlayır: hər növdə qrafikadakı rəqəm danışıqda olmalıdır; reklam (3), səsləndirməli
     hekayə (8), modul dərs (15) — mətnin ardıcıllığı dəyişməyib (hook əvvələ çəkilməyib); modul dərs — üfüqi çıxış.
   - `verify`: kəsim sərhədləri orijinal səsin enerjisi və söz vaxtları ilə, səs/görüntü uzunluğu, kliklər,
     kəsim yanındakı sözlər yekun səsdə yenidən tanınaraq yoxlanır. `!` olan yerləri düzəlt (`cut`/`edit` ilə
     sərhədi genişləndir, yenidən render). Yoxlanılmayan hissəni yoxlanılmış kimi təqdim etmə.
   - `render` səsi **−14 LUFS**-a gətirir (pik ≤ −1.5 dBTP, video təkrar kodlanmır); fayl 40 MB-dan böyükdürsə
     `_ig.mp4` yüngül nüsxə də yaranır (eyni ölçü/fps) — telefona onu göndər.
   - `verify` kartın/başlığın **üzü örtməsini**, qrafikaların **bir-birini örtməsini** və mətnin **Reels interfeysi zonalarına**
     (yuxarı ad, aşağı caption, sağ düymələr) düşməsini də yoxlayır — `!` varsa yeri dəyiş, yenidən render.
   - `words`: şübhəli tanınmış sözlər vaxtla — istifadəçiyə **bir qısa siyahı**. Mənanı dəyişən təxmin etmə.
     İstifadəçinin düzəlişi: `fix-word <pid> səhv düzgün` (layihədə yadda qalır); müştəriyə aid termin/ad isə
     `--remember` ilə profilin lüğətinə də yazılır (növbəti videolarda avtomatik) — profil faylını commit et (yalnız experts/*.json).
   - MP4-ü göndər (SendUserFile) + 2–4 sətir: nə edildi, nə yoxlanmalıdır.

## Danışıq və kəsim qaydaları

- Mənanı və təbii ritmi qoru; sözün başı/sonu, heca kəsilmir.
- Kəsim nöqtəsi yalnız Whisper-ə əsaslanmır: `analysis` səssizliyi ffmpeg ilə (-35 dB) tapır, `cut` ən sakit
  10 ms çərçivəni seçir, `verify` yekunda yenidən ölçür.
- **Pauzalar mexaniki olaraq saniyə həddi ilə kəsilmir** (istifadəçi qaydası, 2026-11-25 — profillərdəki "≥0.45 s kəsilir"
  qaydasını əvəz edir). Hər pauza məna və ritmə görə qərarlaşdırılır: vurğu, fikir keçidi, nəfəs pauzası qalır; yalnız
  ritmi pozan boş gözləmə, alınmayan cəhd, təkrar çıxarılır. Uzun sükut (≥1,2 s) yalnız **namizəddir**; kəsilsə də
  0,25 s nəfəs payı qalır.
- Sözün son hecası itmir, söz təkrarlanmır, cümlə yarımçıq qalmır: kəsimdən sonra sərhəddəki sözləri `verify` və
  transkriptlə yoxla; şübhədə daha çox orijinal saxla. Whisper-in tanımadığı səs (musiqi, gülüş) avtomatik atılmır.
- **Səs balansı:** danışıq həmişə aydın və üstündür (`voice-clean` yalnız ehtiyac olanda), musiqi danışıqda azalır
  (standart `volume` 0.12 — mövzuya görə aşağı/yuxarı), SFX danışığı örtmür, arxa fon səsi təbii qalır (tam boşluq yaratma);
  yekunda −14 LUFS. Yekun MP4 `verify` olmadan təhvil verilmir.

## Keyfiyyət

- Önizləmə yüngül nüsxədən; yekun **orijinaldan**, H.264 CRF 18. Ölçü kiçiltmə, süni böyütmə yoxdur;
  format tələb etmədikcə kadr tezliyi dəyişmir. “Sıfır keyfiyyət itkisi” zəmanəti vermə.

## Sonrakı düzəlişlər

- Layihə (plan, mənbə vaxtları, altyazı, qrafika, rəng, səs) `MONTAJ_DATA_DIR`-də saxlanır.
- “Bu sözü düzəlt” → `fix-word`; “mahnını dəyiş” → planda yalnız `music`, `plan` yenidən; “kartı yuxarı çək” →
  yalnız həmin element (`plan`-da həmin qrafikanın `y`-i və ya layihədə həmin klip). Digər qərarları yenidən vermə.
  Sonra `render` + `verify`.
- Konteyner müvəqqətidir. Yekun MP4-dən sonra `save <pid>` → `<pid>_layihe.tar.gz` (orijinal videolar olmadan, ~1 MB):
  istifadəçiyə göndər və ya şəxsi repoya qoy (public repoya YOX). Sonradan düzəliş: `restore <paket>` — orijinal
  Drive linkindən özü endirilir (link yoxdursa `--file mid=yol`), təsdiqlənmiş montaj olduğu kimi qayıdır.

## Qənaət və ünsiyyət

### Qənaət rejimi (standart)
- Videolar **ardıcıl** tamamlanır (paralel render/transkripsiya yox); keşlənmiş transkript və analiz təkrarlanmır.
- Üslub: eyni müştərinin videoları kopya olmasın — brend ailəsi sabit, yanaşma mövzuya görə seçilir (`variation`,
  `history`). B-roll, animasiya, qrafika, effekt yalnız məzmuna xidmət edəndə; "hər videoda olmalıdır" qaydası yoxdur.
- Sualları ilkin sorğuda bir dəfəyə topla; sonra təkrar soruşma.
- Cavablar qısa: 1–3 cümlə, hesabat yazma. Düzəlişləri bir mesajda topla, yalnız dəyişən elementi tətbiq et.
- Söhbət uzanıbsa (çox düzəliş/yazışma), istifadəçiyə növbəti video üçün **yeni sessiya** aç deyə xatırlat.
- Model Sonnet kifayətdir; montajda yeni kod/funksiya yazma, ayrıca sessiyada et.

- Hazır kodu, şablonları, keşlənmiş analizi işlət; hər video üçün kod yazma. Yalnız seçilən müştərinin profilini oxu.
- Ödənişli API/hosting qoşma.
- İstifadəçiyə uzun texniki hesabat yazma: yalnız seçimlər, vacib suallar, real maneələr və hazır nəticə.

## Redaktor paneli (yalnız istifadəçi açıq istəyəndə)
Panel (`editor`, artifact) ehtiyatdadır. İstənəndə aşağıdakı addımlar: Paneldə **Studiya** bölməsi var: rəng tonu
(müştərinin ailəsindən, dərhal görünür), altyazı qutu/kontur, arxa fon (orijinal / bulanıq / kitabxanadan şəkil), plan ölçüləri,
J/L-cut (bir neçə kamera olanda), seçilmiş klipin 0.5x yavaşladılması (60 fps material). Bu seçimlər düzəlişin `requests`
hissəsində gəlir — `apply-edits` onları icra edir, sonra `render`.

### Panel əmr addımları
9. **Əl düzəlişi üçün telefon redaktoru** (YALNIZ istifadəçi istəyəndə):
   - `python -m montaj.session editor <pid>` → `out/<pid>/editor/index.html` + `preview_<mid>.mp4` (540p, yalnız baxış üçün).
   - Artifact tool ilə `index.html`-i dərc et: `capabilities: {"db": {}, "assets": {}, "user": {}}`, `icon: "film"`. Şəxsi (yalnız sahibi açır).
   - Bulud sessiyasında `publish_files`/`upload_asset` yalnız repo qovluğundakı faylları qəbul edir (`/tmp` və `/mnt/user-data` rədd olunur):
     faylları gitignore-dakı `.montaj/` qovluğuna köçür. Capabilities `declare_capabilities` ilə verilir:
     `{"db": {"rules": [{"path": "edits", "read": "owner", "write": "owner"}]}, "assets": {}, "user": {}}`.
   - Şriftlər də asset kimi yüklənir və `--assets` JSON-da `"font:<fayl>.woff2": "/_blob/<id>"` açarı ilə verilir (`fonts.editor_font_files()`).
   - Hər `preview_*.mp4`-ü `asset: true` ilə həmin artifact-a yüklə (fayl başına ≤15 MB); `{mid: "/_blob/<id>"}` JSON-u yaz.
   - `editor <pid> --assets <json>` ilə yenidən qur və eyni fayl yolu ilə yenidən dərc et (URL dəyişmir).
   - Linki istifadəçiyə ver. Önizləmə yüklənməsə, səhifə “Videonu telefondan seç” təklif edir (fayl telefonda qalır, müddət yoxlanır).
10. İstifadəçi “düzəlişləri götür” deyəndə: `ArtifactData get` (collection `edits`, doc_id `<pid>`, `out_dir`) →
    `python -m montaj.session apply-edits <pid> <fayl>` → `render <pid>`. Və ya istifadəçinin yapışdırdığı JSON-u fayla yaz.
    Köhnə/yanlış layihə və başqa yerdə dəyişmiş elementlər avtomatik rədd olunur; təkrar tətbiq zərərsizdir.
