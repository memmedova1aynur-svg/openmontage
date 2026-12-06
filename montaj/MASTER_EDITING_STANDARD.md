# AGENCY 2027 — FINAL EDITING WORKFLOW & MASTER EDITING STANDARD (daimi, 2026-12-03)

Tətikləyici: müştərinin öz mövcud Claude Code sessiyasında «Yeni videoları montaj et». Bu bir cümlə bütün axını başladır.

## 1. Prinsiplər
- Hər müştəri yalnız öz mövcud sessiyasında montaj olunur. Yeni agent/skill/sessiya/Routine yoxdur; sessiyalararası avtomatik yönləndirmə tələb olunmur.
- Müştərinin Editing DNA-sı, tarixçəsi, təsdiqlənmiş qaydaları qorunur (`python -m montaj.agency dna brief --client "<ad>"`).
- Drive = yalnız xam material mənbəyi. Hazır montaj müştərinin sessiyasında təqdim olunur; Drive-a avtomatik yüklənmir (`production_scope.json: drive_upload=false`).
- Orijinallar silinmir/dəyişmir; Instagram-a avtomatik paylaşım yoxdur.

## 2. Material analizi
Drive qovluğunda yeni faylları tap, endir (ledger: əvvəl işlənənləri təkrarlama); vizual+audio analiz; Azərbaycan transkripti (`large-v3-turbo`); uzun çəkilişdən (5–10+ dəq) 1+ müstəqil mənalı Reels seç; lazımsız söhbət/hazırlıq/təkrar/uğursuz çəkiliş/artıq pauza at; ən güclü danışıq hissələrini seç; yarımçıq fikirdən video yox; formatı təyin et (reklam/ekspert/danışıq/maarifləndirici/kreativ/BTS).

## 3. Storyboard (MƏCBURİ qapı)
Hər video üçün: mövzu və məqsəd, mənbə fayl, zaman intervalları, hook, müddət, kadr/kompozisiya, kəsimlər, altyazı üslubu, musiqi, SFX, B-roll/animasiya ehtiyacı, kreativ konsepsiya. İstifadəçiyə təqdim et, TƏSDİQDƏN SONRA montaja başla. (Bu qayda əvvəlki «birbaşa icra» qaydalarını bu iş axınında üstələyir: ən son konkret istifadəçi göstərişi.)

## 4. Master Editing Standard
- Kadr: döşəmə/ayaq görünməsin, oturaq çəkiliş oturacaq səviyyəsinə kəsilsin, rakurs səhvləri düzəldilsin, həddən artıq zoom yox.
- Rəng: təbii, dəri tonu dəyişməsin, yüngül kəskinlik/canlılıq, solğunluq getsin, süni filtr yox.
- Kəsim: lazımsız hissə, uğursuz təkrar, artıq pauza, yarımçıq cümlə çıxarılsın; ritm və mənası qorunsun; keçidlər hiss olunmasın.
- Səs: icazəli musiqi (Mixkit və s.), danışığı örtməsin, fon səsi təmizlənsin, səs tembri dəyişməsin, SFX yalnız məqsədli.
- Altyazı: orfoqrafik səhvsiz, sinxron, sadə/oxunaqlı, müştəri kimliyinə uyğun, lazımsız animasiya yox.
- Kreativ: eyni şablon yox; format məzmuna görə seçilir (B-roll/animasiya yalnız ehtiyac olduqda).
- Texniki: 1080×1920, 9:16, MP4, H.264, AAC, orijinal FPS, Reels üçün yüksək keyfiyyət.

## 5. QC (təqdimatdan əvvəl, faktiki yoxlanmayan meyar uğurlu yazılmır)
kadr/rakurs; döşəmə-ayaq; rəng; kəsimlər; yarımçıq cümlə; keçidlər; səs təmizliyi; musiqi balansı; altyazı düzgünlüyü/sinxron; kreativ uyğunluq; Editing DNA; Instagram texniki uyğunluq. Səhvləri təqdimatdan əvvəl özün düzəlt (hədəf: ilk təqdimatda maksimum keyfiyyət). Avtomatik ölçülə bilməyən meyarlar «insan baxışı gözləyir» qeyd olunur.

## 6. Təhvil və arxiv
Video müştəri sessiyasında təqdim olunur (SendUserFile; Reels ≤ ~48 MB). Storyboard, tarixçə, düzəlişlər, təsdiqlər həmin sessiyada və müştəri yaddaşında (`client_memory/`, append-only) saxlanır. Texniki məhdudiyyət: bulud sessiyasının diski müvəqqətidir, konteyner bitəndə fayllar itir; hazır video yalnız çatdırıldığı söhbətdə və ya istifadəçinin saxladığı yerdə qalır.

## 7. İnteqrasiya
Bu standart bütün fərdi müştəri sessiyalarına vahid qaydadır (CLAUDE.md-dən oxunur; sessiyalar branch-i çəkməlidir). Əvvəlki DNA-lar və təsdiqlənmiş qaydalar qalır; konflikt olduqda precedence: ən son konkret istifadəçi göstərişi > müştəriyə xas DNA > Error Library > ümumi Master. Main-ə merge yoxdur.
