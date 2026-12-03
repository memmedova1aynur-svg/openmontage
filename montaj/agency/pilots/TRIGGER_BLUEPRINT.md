# Avtomatik növbə — trigger planı (HAZIRLANIB, AKTİVLƏŞDİRİLMƏYİB)

**Faktiki imkan (yoxlanıb 2026-12-02):** planlaşdırılmış tapşırıq mexanizmi mövcuddur (`create_trigger`: cron/CRON_TZ, hər atəşdə təzə sessiya, `connectors` siyahısı).
Hesabda artıq 1 aktiv tapşırıq (gündəlik səhər brifi, `mcp_connections: []`) və 1 icra olunmuş birdəfəlik montaj tapşırığı var → mexanizm real işləyir.
Təzə sessiyada Drive konnektoru AVTOMATİK gəlmir — `connectors: ["Google Drive"]` açıq verilməlidir.
**Yaradılmayıb:** yeni trigger plan istifadəsi sərf edir və hesabda daimi dəyişiklikdir; istifadəçi icazəsi gözlənilir. Montaj trigger-dən BAŞLAMAYACAQ — yalnız dry-run.

## Təklif olunan tapşırıq (dry-run)
- Cədvəl: `CRON_TZ=Asia/Baku 0 8 * * *` (Creative Production 08:00). Control Center: əvvəl Management 06:45 / Strategy 07:15 hesabatı olmalıdır.
- Prompt (xülasə): «Control Center-i oxu. Daily Reports-da bu günün Management hesabatını tap; `python -m montaj.agency tasks queue --files <skan> --assignments <Management mətni>` ilə DRY-RUN növbə çıxar. ARCHIVE — UNVERIFIED fayllara TOXUNMA. Heç bir montaj, yükləmə və paylaşım etmə. Nəticəni `YYYY-MM-DD — Creative Production` (varsa vN) sənədinə yaz, oxuyub təsdiqlə.»
- Nəticə: yalnız hesabat; real montaj hər tapşırıq üçün istifadəçi icazəsi ilə.

## Qapı (automation_gate.json — HAMISI true olmayınca trigger yaradılmır)
1. Pilot tələbi — `real_pilot_performed` (icra olunub) VƏ YA `real_pilot_waived_by_user` (istifadəçi 2026-12-02-də ləğv etdi; real pilot KEÇİRİLMƏYİB)
2. `management_format_verified_on_real_report` — parser REAL Management hesabatında yoxlanıb (hələ real hesabat yoxdur)
3. `user_enabled_automation` — istifadəçi açıq icazə verib
Növbədə YALNIZ icazəli konkret fayl ID-ləri; 290 arxiv video heç vaxt; yeni yüklənmiş fayl 3 yoxlamadan + əvvəlki montaj sübutu yoxlamasından keçməlidir.

## Blokerlər (aktivləşdirmədən əvvəl)
1. İstifadəçi icazəsi (yeni scheduled task).
2. Management hesabatının real formatı (parser fərziyyədir).
3. Drive axtarışı səhifələməsi (agent `pageToken` döngüsü) — təzə sessiyada təkrar edilməlidir.
