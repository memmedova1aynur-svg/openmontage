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

## Sıfırdan dərs hazırlamaq (mövzu və ya prompt ilə)
- İstifadəçi yalnız mövzu verə bilər, məsələn "Rənglər, 3–4 yaş". Eyni dizaynla, eyni quruluşla, PPTX + PDF hazırla.
- Yaş qrupu verilməyibsə, bir dəfə soruş. Müddət verilməyibsə, 20–25 dəqiqə götür.
- Şəkil yaradılmır. Hər şey native fiqurlarla çəkilir. İstifadəçi öz şəklini göndərsə, kəsik deyilsə və aydındırsa, onu işlət.
- **Quruluş:**
  - üz qabığı;
  - plan (4 mərhələ);
  - Müəllim üçün: məqsəd və materiallar;
  - Motivasiya (oyunla, sirrlə);
  - Dərketmə, içində dialoq sualları;
  - Tətbiqetmə: 2–3 tapşırıq və hərəkətli didaktik oyun;
  - Yekun: "Nə öyrəndik?" və refleksiya;
  - "Afərin!".
  - Cəmi 14–16 slayd.
- Məzmun yaşa uyğun olmalı və mövzu diapazonunda qalmalıdır. Hər slaydın qeydlər hissəsində müəllimin nə deyəcəyi və cavablar yazılır.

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
