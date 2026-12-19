---
name: muellim-slaydlari
description: Məktəbəqədər müəllim və təlimçinin göndərdiyi dərs slaydlarını (uşaq məşğələləri, 2–5 yaş) və müəllim təlimi materiallarını (seminar, vebinar, metodik vəsait) yoxlayıb ən yaxşı versiyada yenidən qurmaq — açıq bej 16:9 PowerPoint + PDF, yeni şəkil yaratmadan, kəsik şəkilsiz. İstifadə et: istifadəçi PDF/PPTX dərs slaydı, məşğələ materialı, təlim materialı göndərəndə (mətn olmasa belə), "düzəlt göndər", "ən yaxşı versiyada hazırla" deyəndə.
---

# Müəllim slaydları və təlim materialları

Bu qaydaları istifadəçi 2026-11 — 2026-12 aylarında verib və təsdiqləyib. İş daimidir: istifadəçi yeni slayd göndərəndə eyni qaydada düzəlt.

## İstifadəçi
- Məktəbəqədər müəllim və müəllim təlimçisidir. **Yalnız Azərbaycan dilində** cavab ver.
- Telefondan işləyir. Ondan kompüter açmağı və ya terminal əmri yazmağı istəmə.
- Ad, e-poçt və digər şəxsi məlumatları fayla və ya xarici xidmətə yazma.

## İş axını
1. **Fayl mətnsiz gəlibsə**, əvvəlcə qısa rəy yaz və bir dəfə soruş: "Bu şəkildə hazırlayıb göndərim?"
   - Rəyi bölmələrə ayır: 🔴 vacib səhvlər, 🟡 keyfiyyət, ✅ yaxşı tərəflər, sonra düzəltmə təklifi.
   - Mətn çıxar: `pdftotext -layout`. Şəkil siyahısı: `pdfimages -list`, burada ppi-yə bax.
   - Bütün səhifələrin kontakt vərəqini çıxar (`pdftoppm` + `montage`) və şübhəli səhifələri böyüdüb bax.
2. **"Aha / düzəlt göndər" deyəndə**, qur → özün vizual yoxla → göndər.
3. **Bir neçə material gələndə**, hər materialı **ayrı mesajla, sırası ilə** göndər (1/7, 2/7…). Bir materialın bütün versiyaları göndərilib qurtarandan sonra növbətiyə keç. Qruplaşdırıb az sayda mesajla göndərmə.

## Sıfırdan dərs hazırlamaq — istifadəçinin standart promptu (2026-12-19)
İstifadəçi yalnız **mövzu və yaş qrupu** yazır, məsələn "Kvadrat və dairənin fərqi, 4–5 yaş". Material bu prompta görə hazırlanır:
- **Format:** PDF məşğələ materialı, **A4 üfüqi** (11.69×8.27 in), **12 səhifə**. Eyni faylın PPTX-i də verilir.
- **Dizayn:**
  - açıq krem fon `FFF8EE`, pastel rənglər, yumru künclü ağ kartlar;
  - iri başlıqlar (32 pt);
  - hər səhifədə mövzuya uyğun, fərqli rəngli 3D illüstrasiyalar;
  - hər səhifənin aşağısında "Mövzu · yaş" və səhifə nömrəsi;
  - bütün səhifələr vahid üslubda.
- **Səhifələr:**
  1. Üz qabığı və böyük illüstrasiya.
  2. Plan və mərhələlər, məqsəd və materiallar.
  3. Motivasiya: sehrli qutu, oyun və ya tapmaca.
  4. Dərketmə: şəkil və sadə izah.
  5. Dialoq: düşündürücü suallar.
  6. Mövzunun davamı, məsələn müqayisə cədvəli.
  7. Möhkəmləndirmə və gündəlik həyatla əlaqə.
  8. Didaktik tapşırıq 1: uyğunlaşdır, seç, yerləşdir.
  9. Didaktik tapşırıq 2: müşahidə, müqayisə, tətbiq.
  10. Hərəkətli didaktik oyun.
  11. Yekun: "Nə öyrəndik?" və refleksiya.
  12. "Afərin!" — təşviq.
- **Pedaqogika:**
  - yaşa uyğun, qısa cümlələr;
  - nitq, təfəkkür, diqqət, yaddaş, yaradıcılıq inkişaf etdirilir;
  - 3–11-ci səhifələrdə alt zolaqda **"Müəllim: …"** və **"Uşaq: …"** yazılır, cavablar müəllim zolağında olur;
  - təkrar olmur, hər səhifəyə yeni məzmun verilir.
- **Nümunə şablon:** `scripts/numune-kvadrat-daire-a4.js` ("Kvadrat və dairə", istifadəçi bəyəndi). Yeni mövzu üçün kopyala, məzmunu dəyiş, quruluşu saxla.

## İllüstrasiyalar
- İstifadəçi GPT-dəki kimi 3D şəkil istəyir. Ödənişli xidmət, limit və kredit xərcləmək olmaz.
- **Canva** (istifadəçinin ödənişli hesabı) qoşulub, amma "generate-image" və "create-design" alətləri komanda admini tərəfindən bağlıdır. Hesab Canva Education komandasındadır, istifadəçi "Member" roludur. Admin Settings → Permissions → Magic and AI bölməsində açmayınca Canva ilə şəkil yaratmaq olmur. Açılıbsa, Canva-ya keç: əvvəlcə bir sınaq şəkli göstər.
- **Hazırkı yol — pulsuz:** Microsoft **Fluent Emoji 3D** (MIT lisenziyası), 256 px PNG, şəffaf fon.
  - Yükləmək: `https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/<Ad>/3D/<ad>_3d.png`. İnsanlar üçün: `<Ad>/Default/3D/<ad>_3d_default.png`.
  - Məsələn: `Girl`, `Boy`, `Child`, `Teacher`, `Wrapped gift`, `Light bulb`, `Puzzle piece`, `Trophy`, `Glowing star`, `Sparkles`, `Party popper`, `Window`, `Package`, `Mantelpiece clock`, `Cookie`, `Coin`, `House`, `Check mark button`, `Cross mark`.
  - Ölçü: ≤2,8 in göstər, keyfiyyət qorunur.
  - 3D "circle" emojisi kürə kimi görünür. Həndəsi anlayışlar (fiqur, künc, say) **native düz fiqurlarla** çəkilir, 3D şəkillər səhnə və bəzək üçündür.
- Pollinations kimi pulsuz AI saytları limitə düşür, etibarlı deyil. Burada GPU yoxdur.

## Nə hazırlanır
- **Uşaq dərs slaydları:**
  - `<slug>-slaydlar.pptx`: 16:9 PowerPoint.
  - `<slug>.pdf`: eyni slaydların PDF-i. Telefonda və çap üçün PDF etibarlıdır, iPhone-da PPTX bəzən pozulur.
- **Müəllim təlimi materialları:** istifadəçi çap edir, seminarda da göstərir.
  - `<slug>.pdf`: A4 çap sənədi (tam mətn).
  - `<slug>-slaydlar.pptx`: təqdimat.
  - `<slug>-slaydlar.pdf`: təqdimatın PDF-i.
- **Fayllar kiçik olmalıdır**, çünki telefonda açılmalıdır.
  - 59 MB PPTX açılmadı; PPTX < 15 MB saxla.
  - Şəkilləri JPEG q≈88–90, ≤1400 px et.
  - `zip -dq file.pptx '*/'` ilə qovluq girişlərini sil.

## Dizayn qaydaları (dəyişməz)
- **Fon açıq bejdir `FAF3E6`, buz mavisi olmaz.** Kartlar ağ `FFFFFF`, sərhəd `E8DCC8`. Başlıq rəngi navy `1B3F65`, ikinci dərəcəli mətn `7D6E5C`.
- **Mərhələ rəngləri:**
  - Motivasiya `FFA62B`
  - Dərketmə `3FA968`
  - Tətbiqetmə `3D8BD9`
  - Yekun `8E5BC7`
  - xəbərdarlıq/çıxma `E5675C`
- **Şrift:** Inter.
- **Mətn ölçüsü:** əsas mətn ≥16 pt (uşaq slaydında ≥18 pt), başlıq 32–36 pt. Yalnız altlıq və etiketlər 11–15 pt ola bilər.
- **Kölgə istifadə etmə**, iPhone-da pozulur. Yalnız native fiqurlar (kart, dairə, ulduz, balon) işlət.
- **Yeni şəkil yaratma (AI şəkil yox).** Orijinaldan yalnız kəsilməyən, mətnlə uyğun gələn, kifayət qədər aydın şəkilləri saxla.
  - Kəsik şəkil, yarımçıq söz olan infoqrafika, mətnlə uyğun olmayan şəkil çıxarılır.
  - Şəkli böyük göstərmə, aşağı ppi-li şəkil bulanıqlaşır. Şəkli ağ çərçivəli kartda yerləşdir.
- **Müəllim üçün tam izah** hər slaydın qeydlər hissəsinə yazılır (`addNotes`). Cavablar da orada olur.
- **A4 çap PDF:**
  - Səhifə fonu ağdır, bej yalnız üz qabığı zolağında və qutularda olur.
  - Boş və ya yarıboş səhifə, səhifə sonunda tək qalan başlıq olmaz.

## Uşaq dərsləri — metodika yoxlaması
- **Mərhələlər:** Motivasiya → Dərketmə → Tətbiqetmə → Yekun. Dialoq, oyun və tapşırıqlar bu mərhələlərin içində verilir.
- **Sayma və riyaziyyat:**
  - Hər tapşırıqda əşyaların sayı dəqiq və tam görünməlidir. Kəsik obyekt "2 yoxsa 3?" çaşqınlığı yaradır.
  - Əşyaları native fiqurlarla çək (top, alma, ulduz, balon), hər birinin sayı dəqiq olsun.
- **Diapazon:** suallar dərsin diapazonundan çıxmamalıdır. Məsələn, "3 dairəsi" dərsində "Üçdən sonra hansı say gəlir?" olmaz.
- **Cavab slaydda görünməməlidir**, məsələn qrupun altında "3 əşya" yazılmaz. Cavablar qeydlərə yazılır.
- **Şəkil ilə mətn uyğun olmalıdır.** Məsələn, şəkil çiyələkdirsə, mətn "top" deməməlidir.
- **Toplama və çıxma:** əvvəlcə əşyalarla göstər, sonra rəqəmlə.
- **Əlavə slaydlar:** "Müəllim üçün: məqsəd və materiallar" slaydı əlavə et. Çətin tapşırığı "istəyə görə" kimi işarələ.
- **Ümumi quruluş:** üz qabığı → plan → … → "Nə öyrəndik?" → "Afərin!".

## Təlim materialları — məzmun qaydaları
- Müəllifin məzmununu və səsini saxla. Faktları uydurma.
- **Yazılış:** "vebinar" (webinar yox), "praktik" (praktiki yox).
- Terminologiyanı vahid saxla, nömrələməni yoxla (`1 1.` kimi təkrar olmasın).
- İnstitut adlarını ümumiləşdir. Uydurma nümunələri "uydurma" kimi işarələ.
- Təsdiqlənməyən rəqəm/il/telefon kimi faktları istifadəçiyə yoxlamağa ver.
- Sənəd qısalırsa, istifadəçiyə səbəbini izah et. Məsələn, təkrarlanan şəkillər çıxarıldı, mətn azalmadı.
- **Təqdimatın quruluşu:** üz qabığı → plan → məzmun → "Əsas mesaj" → mənbələr → "Diqqətinizə görə təşəkkür edirik!".

## Texniki alətlər
- **Hazırlıq:** iş qovluğu scratchpad-də olur. pptxgenjs-i orada qur: `npm i pptxgenjs@3.12.0`.
  - Qlobal playwright-ı `node_modules`-a symlink et: `ln -s $(npm root -g)/playwright node_modules/`, eyni ilə `playwright-core`.
  - `NODE_PATH=<qovluq>/node_modules node deck.js`.
- **Köməkçi fayllar:**
  - `scripts/deck-helpers.js`: rənglər, `base()` (bej fon, mərhələ etiketi, başlıq, altlıq, nömrə, qeydlər), `card`, `txt`, `ball`, `apple`, `star`, `balloon`, `emptySlot`, `numCircle`, `numCard`, `img`. Ya kopyala və altına slaydları yaz, ya da `require` et.
  - `scripts/html2pdf.js`: A4 HTML → PDF (Playwright): `node html2pdf.js in.html out.pdf`.
- **Slayd PDF-i:** `soffice --headless --convert-to pdf file.pptx`.
- **Yoxlama:**
  - pptx skill-inin `scripts/office/validate.py` faylı "All validations PASSED" deməlidir.
  - `pdftoppm -r 40..60` + `montage` ilə hər slayda özün bax: daşma, üst-üstə düşmə, kəsik, kartdan çıxan element olmasın.
  - `pdftotext | grep` ilə səhv sözləri yoxla.
- **Göndərmə:** `SendUserFile`, qısa Azərbaycanca başlıqla. Sonra nə dəyişdiyini və istifadəçinin nəyi yoxlamalı olduğunu qısa yaz.

## Perspektiv plan üzrə seriya (2026-12-19-dan)
- İstifadəçi perspektiv planın bütün mövzularını sıra ilə hazırlatdırır. Başlanğıc 2–3 yaş qrupudur.
- Siyahı və gediş `movzular-2-3-yas.md` faylındadır. Hər mövzu göndəriləndən sonra `[x]` qoy, commit və push et.
- Sıra sənəddəki kimidir:
  1. Hərəkətlərin inkişafı (72);
  2. Ətraf mühitlə tanışlıq və nitq inkişafı;
  3. Sensor tərbiyə;
  4. Təsviri fəaliyyət.
- **2–3 yaş üçün uyğunlaşdırma:**
  - məşğələ 15 dəqiqədir;
  - cümlələr çox qısadır, cavablar 1–2 sözlük olur;
  - oyuncaq personaj işlət (ayıcıq, dovşan);
  - hərəkət və təkrar çox olsun;
  - riyazi anlayışlar yalnız "bir–çox", "böyük–kiçik" səviyyəsində olur.
- **Hərəkət məşğələləri** üçün materialı oyun-hekayə kimi qur.
  - Nümunə: `scripts/numune-2-3-yas-ritmle-yeris.js`.
  - Ayaq izini özün çəkmə, pis görünür. `walking` ikonu və rəngli dairələr ("daşlar") işlət.
- **Fayl adı:** `NN-movzu-2-3-yas.pdf/.pptx`. Hər mövzunu ayrı mesajla göndər.

## Avtomatik seriya istehsalı (2026-12-19, istifadəçi qərarı)
- İstifadəçi metodistdir, bağçanın proqramı kimi hazırlayır. **Musiqi üçün material yoxdur**, onu musiqi müəllimi keçir.
- **Yalnız PDF göndərilir.** PPTX lazım olanda sonra istənəcək. Hər mövzunun spec faylı repoda saxlanılır, PPTX istənəndə yenidən qurulur.
- **İstifadəçidən soruşma**, növbəti mövzuya özün keç. Saatlıq planlı tapşırıq bu söhbətə yazır: "növbəti 5 mövzunu hazırla".
- **Bir mövzunun axını:**
  1. `movzular-2-3-yas.md` faylında ilk `[ ]` mövzunu tap.
  2. `specs/2-3/<kod>.json` yaz (h = Hərəkət, e = Ətraf mühit, s = Sensor, t = Təsviri; nümunə `h02.json`). İkon adları yalnız `fluent-names.txt`-dən götürülür.
  3. `scripts/build.sh spec.json <outdir>` işlət.
  4. Kontakt vərəqinə özün bax: daşma, üst-üstə düşmə, "MISSING ICONS" olmamalıdır.
  5. PDF-i `NN-slug.pdf` adı ilə `SendUserFile` (status proactive, display attach) ilə göndər.
  6. `[x]` qoy, commit və push et.
- **Məzmun:** hər mövzu fərqli olmalıdır, əvvəlki mövzunun oyununu və tapşırığını təkrarlama. Yaşa uyğun, qısa cümlələr. Hər səhifədə müəllim və uşaq rolu yazılır.
- **"Niyyət üzrə" mövzuları** sərbəst mövzudur. Planın mövsümünə uyğun mövzu seç və başlıqda "(niyyət üzrə)" yaz.
- **Bitəndə:** 2–3 yaş bitəndə planlı tapşırığı söndür və istifadəçiyə yekun hesabatı yaz. Növbəti yaş qrupuna yalnız istifadəçi deyəndə keçilir.
- Planlı tapşırıq: `trig_01FoGiKG3fK2rVnx7DuuS8Fs`. Hər saat :39-da bu söhbətə yazır, hər dəfə 10 mövzu hazırlanır.
- İstifadəçi istəyi (2026-12-19): "Hər 5 dəqiqədə bir mövzu" — söhbət aktiv olanda mövzuları dayanmadan bir-bir hazırla: spec → `scripts/run1.sh specs/2-3/hNN.json` → kontakt vərəqinə bax → PDF-i göndər → dərhal növbəti. Saatlıq tapşırıq ehtiyat kimi qalır.
