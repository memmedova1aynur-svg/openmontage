# Çəkiliş → montaj → baxış → təsdiq (HAZIR, avtomatik icra AKTİV DEYİL)

Kod: `montaj/agency/lifecycle.py` · CLI: `python -m montaj.agency lifecycle …` · testlər: `tests/montaj/test_lifecycle.py`

## Adlandırma (istifadəçi qaydası 2026-12-03)
- Xam: `Rəhimə Niyazlı – Çəkiliş 03.12.26` (yalnız xam videolar). Montaj: `Rəhimə Niyazlı – Montaj 03.12.26`.
- Montaj qovluğunda: `Təsdiq gözləyən` · `Düzəliş edilən` · `Təsdiqlənmiş videolar` · `Kamera arxası`. Yerləşmə: müştərinin təsdiqlənmiş `Creative Production Output/<müştəri>/` qovluğu altında.

## Avtomatik aşkarlama (`lifecycle scan`) — hər çəkiliş üçün əl ilə qovluq ID-si YOXDUR
Ad konvensiyasına uyğun qovluqlar Drive-da tapılır; müştəri adı reyestrlə **dəqiq** uyğun olmalıdır (oxşarlıq yoxdur) və daimi `client_id` reyestrdən götürülür.
Yoxlamalar: tarix ≥ 01.12.2026 və gələcəkdə deyil · qovluq hesabın sahibliyindədir (kənar paylaşım qəbul edilmir) · başqa müştəriyə aid deyil · hər video tam yüklənib (MD5, ölçü>0, son dəyişiklikdən ≥15 dəq) · video olmayan fayllar çəkilişə qatılmır, xəbərdarlıq verilir.
Statuslar: READY · UPLOADING · NO_CLIENT_MATCH · NOT_OWNED · BAD_DATE · ARCHIVE_IGNORED · CONFLICT. READY çəkiliş `identity.sync` ilə qeyd olunur (sonradan gələn fayllar eyni `shoot_id`-yə əlavə edilir).
**Qeydiyyat montaj icazəsi DEYİL:** tapşırıq yenə yalnız istifadəçinin birbaşa tapşırığı / Management təsdiqi ilə yaranır (arxiv siyasəti).

## Baxış və təsdiq
1. Montaj + verify/QC keçdi → `lifecycle submit` → fayl `..._v1.mp4` kimi **Təsdiq gözləyən**-ə düşür (QC keçməyibsə qəbul edilmir). Müştəri söhbəti videonu istifadəçiyə baxış üçün göstərir (`lifecycle list`).
2. İstifadəçi düzəlişi həmin müştərinin söhbətində deyir → `lifecycle revise` (kateqoriya GLOBAL/CLIENT/VIDEO RULE, standart VIDEO RULE): cari versiya **Düzəliş edilən**-ə köçür (tarixçə), yeni `_v2` **Təsdiq gözləyən**-ə gəlir. Heç bir versiya silinmir.
3. `lifecycle approve --video <id…|all> --by <istifadəçi> --confirmation "<sözləri>"` — yalnız istifadəçinin açıq təsdiqi ilə; əvvəl hamısı yoxlanır (Drive-da fayl, MD5, qovluq), sonra köçürülür (ya hamısı, ya heç biri). Tək-tək və ya hamısı birlikdə mümkündür. Agent/dispetçer adı ilə təsdiq rədd olunur; dispetçer kodu təsdiq funksiyasını çağırmır.
4. `Kamera arxası`: xam bloopers **kopyası** (orijinal toxunulmaz, xam audio).

## Qadağalar (kodla və `SAFETY_FLOOR`)
Müştəriyə göndərmə, sosial paylaşım, public paylaşım, xam material silmə/dəyişmə, səbəbsiz təkrar montaj (eyni mənbə üçün video varsa yeni tapşırıq `publish_checked`-də və `submit_version`-də rədd olunur; yalnız `REVISING` vəziyyətində yeni versiya qəbul edilir).
