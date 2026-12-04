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
**Rəng — sarılıq/narıncılıq YOX (istifadəçi təsdiqi, 2026-12-01).** Korreksiyadan sonra üz sarı-narıncı olmamalıdır ("sarı işıqda çəkilmiş kimi" — dəfələrlə rədd edilib); ton neytral, azca soyuq, ağ paltar təmiz ağ. Yalnız dəri tonunu seçib solğunlaşdıran LUT İŞLƏTMƏ (Həll 1 v14: üz boz, pomada qeyri-təbii — rədd edildi); bütün rəngləri bərabər çevir: `hue=h=-5:s=0.88` + ağ üçün white_neutral LUT (Həll 1 v15, Reel 1 ilə uyğun). Hər korreksiyanın sonunda və üz ölçülür: hue ≈ 18–20°, doyma ≤ 0.40 (0.45+ = sarı/narıncı — düzəlt). Kölgə göyərməsin (qara fon neytral qalsın).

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

## 6. Danışıq videosu — təsdiqlənmiş üslub (Aytən Cəlilova, Həll 1 v15, 2026-12-03)
İstifadəçi bəyəndi: "montaja bayıldım". Növbəti danışıq videoları bu sistemlə qurulur:
- **Fasilə yoxdur:** ≥0,22 s sükut kəsilir, hər tərəfdə 0,05 s saxlanır (enerji ≤ −48 dB); kəsik kənarında səs ≤ −46 dB — deyilsə nöqtəni sakit yerə çək. Söz kəsilmir.
- **Keçid hiss edilmir:** hər kəsikdə 2 kadrlıq (0,067 s) xfade + acrossfade; plan növbəsi ümumi 1,00 ↔ yaxın 1,08; hər hissədə yavaş itələmə +3% (smoothstep). Sərt atlama, dissolve-ghosting yoxdur.
- **Titrəmə yoxdur:** zoompan 3× ölçüdə (3240×5760) hesablanıb 1080×1920-ə endirilir.
- **Sinxron:** hər hissədə video `-frames:v N`, səs dəqiq `N/30` s; kadr sərhədləri qlobal vaxt xəttinə bağlı.
- **Kadraj:** yer/döşəmə görünmür (oturaqda `crop=810:1440:171:260`), baş üstündə qrafika üçün yer.
- **Rəng:** SABİT düzəliş YOX — hər çəkiliş ölçülür və hədəfə gətirilir: üz tonu ≈15–17°, doyma ≈0,40–0,42, parlaqlıq ƏVVƏLKİDƏN AŞAĞI OLMAZ (Reel 2 v2: sabit −5° üzü çəhrayı-tünd etdi, rədd edildi). Nümunə: Həll 1 (üz 22°) → `hue=h=-5:s=0.88`; Reel 2 danışıq (üz 12°) → `eq=gamma=1.03,hue=h=4:s=0.92`. Ağ üçün white_neutral; dəri-seçici LUT yox.
- **Kadr arxası suallar** (rejissor/SMM səsi): ElevenLabs Azərbaycan səsi ilə əvəz olunur (kişi səsi: «Aytən — kadr arxası (gənc kişi)», voice_id e8e8zjpyrG9xmmhUnCHb — ElevenLabs-də dizayn edilib, istifadəçi seçdi 2026-12-04). Vurğu: Azərbaycan sözlərində vurğu adətən son hecadadır; model səhv salırsa iki üsul: eleven_v4 + vurğulu hecanı BÖYÜK hərflə ("bilirDİN" — ton/intonasiya ən yaxşı, istifadəçi bəyəndi) və ya eleven_v3 + hecanı defislə və vurğu işarəsi ilə ("bilir-dín" — tələffüz tam doğru). Hər yeni sətir üçün 2 variant yarat, istifadəçi dinləyib seçsin; orijinal səs həmin anda susdurulur.
- **İzlətmə:** ilk 4 s hook-sual kartı; karaoke altyazı (Montserrat, tünd göy, aktiv söz açıq mavi); düşüncə buludları; 1 B-roll (ilk izah cümləsində); sonda təlimin adı «Öyrənməyi öyrən».
- **Musiqi:** yüngül ritmli (Mixkit "Raising Me Higher" tipli), danışığın altında.
- **Təhvildən əvvəl məcburi:** `python -m montaj.final_qa <mp4> --script ... --captions ... --allow-cuts ...` — "TƏHVİLƏ HAZIRDIR" olmadan göndərmə.

### Rəng — bir videoda iki çəkiliş (Reel 2 təcrübəsi, təsdiqlənib)
- Bir videoda fərqli çəkilişlər varsa, hamısının üz tonunu müştərinin bəyəndiyi hissəyə uyğunlaşdır: ölç (dəri maskası), sonra `hue` və `s` ilə tən et. Bəyənilən hədəf: üz tonu ≈ 9–16°, doyma ≈ 0.34–0.38. Parlaqlığı azaltma.
- Reel 2-nin son versiyası: `projects/ayten-celilova/reel2-edit/Reel2_edit_v8.mp4` (= final-8/3_Reel2.mp4). Müştəri "Reel 2" deyəndə bunu göndər.
