# Təsdiqlənmiş tapşırıqların müştəri sessiyasında avtomatik başlaması — dizayn (HAZIR, AKTİV DEYİL)

Məqsəd: Management-in təsdiqlədiyi, Drive `_exchange` növbəsinə qoyulmuş tapşırıq müvafiq müştərinin ÖZ Claude sessiyasında özü başlasın; istifadəçi hər söhbətə ayrıca yazmasın.
Status: kod hazırdır (`dispatch.py`, plan/dry-run), scheduled task YARADILMAYIB, automation_gate.json 3 bayraq `false`. Aktivləşdirmə yalnız istifadəçinin açıq təsdiqi ilə.

## Araşdırılan imkanlar (faktlar)

| İmkan | Nə sübut olunub | Nəticə |
|---|---|---|
| Scheduled task → konkret sessiya (`persistent_session_id`) | Hesabda 2026-11-25 tarixli «Nərgiz 3 video montajı» bu sessiyaya bağlı idi və `SUCCEEDED` fire etdi; prompt scheduled task prompt kimi çatdırılır (tapşırıq statusu, «peer mesajı» deyil). Sessiyanın sonradan nə etdiyini bu söhbətdə yoxlamadım. | Ən güclü yol. Cron minimumu saatlıqdır (gecikmə ≤1 saat). `cron`suz yaradılan task «poke-only»dir: özü fire etmir, yalnız `fire_trigger` ilə. |
| `send_message` | Çatdırılır, amma CLAUDE.md §15: qəbul edən müştəri söhbəti peer mesajına istifadəçi icazəsi olmadan əməl etmir. | Əsas mexanizm OLA BİLMƏZ (yalnız köməkçi bildiriş). |
| Drive növbəsi (`_exchange`) | Təmiz konteynerdə real ayrı sessiya növbəni/nəticəni oxuyub doğruladı. | Həqiqət mənbəyi. Mesaj/task mətni heç vaxt icazə deyil. |
| Hər sessiyanın saatlıq yoxlaması (polling) | İmkan var, lakin 16 müştəri × 24 oyanma/gün; boş olsa da hər dəfə söhbət konteksti/token xərci. | Rədd (xərc və səs-küy). |
| Hər fire-da yeni sessiya (`create_new_session_on_fire`) | Təmiz, amma müştərinin mövcud söhbət davamlılığını itirir (istifadəçi bunu istəmir). | Ehtiyat variant. |
| Drive push bildirişi (`watch_url`) | Mümkün, lakin imzalı webhook + Drive `changes.watch` qurulumu mürəkkəbdir. | Gələcək optimallaşdırma. |

## Tövsiyə olunan arxitektura: hadisə-əsaslı dispetçer + yuxuda poke-only müştəri task-ları

1. Management tapşırığı (konkret fayl ID, `execution_enabled:true`, qapı açıq) → `drive_exchange.publish_task` ilə müştərinin `_exchange` qovluğuna.
2. **Bir dispetçer** (saatlıq scheduled task, YENİ sessiya, kiçik prompt) `python -m montaj.agency automation dispatch-plan` işlədir (qapıya bağlı; Drive-ı yalnız oxuyur). Plan `would_fire` verirsə, hər müştəri üçün onun poke-only task-ını `fire_trigger` ilə dürtür (`text` = `dispatch.fire_text`).
3. **Hər müştəri üçün bir poke-only scheduled task** (`persistent_session_id` = müştərinin mövcud sessiyası, cron yoxdur → boşda sıfır xərc). Fire olunanda sessiya: DNA brief → `x-open` → `x-claim` → montaj (MONTAJ_QAYDALARI) → `verify` → `gflow upload` → `x-result`.
4. Dürtmə mətni tapşırıq məlumatı daşımır; sessiya Drive-dan yoxlayır (boşdursa heç nə etmir).

Təhlükəsizlik: (a) gate 3 bayraq; (b) yalnız `link_status=VERIFIED` sessiya (hazırda yalnız Xəyyam, Xalidə); (c) bir icrada ≤3 müştəri (`archive.MAX_PER_RUN`); (d) iki agent eyni tapşırığı götürə bilmir (`claim` qalibi); (e) arxiv videoları və təsdiqsiz fayllar heç vaxt növbəyə düşmür (`mgmt` + `archive`); (f) verify keçmədən COMPLETED yoxdur; (g) kill switch: `user_enabled_automation=false` və ya dispetçer task-ını `enabled=false`.

## Açıq risklər / hələ yoxlanmayanlar (aktivləşdirmədən əvvəl)
- Dispetçer sessiyasının `fire_trigger` alətinə malik olması bu mühitdə TƏSDİQLƏNMƏYİB (alət bu sessiyada var; təmiz sessiyada yoxlanmalıdır).
- Müştəri sessiyaları: 18-dən yalnız 2-si VERIFIED; digərlərində scheduled prompt-un həqiqətən icra olunması hər müştəri üçün bir texniki dürtmə ilə yoxlanmalıdır (montajsız, «TECHNICAL: do not edit»).
- `connection=disconnected` sessiyalar: fire yuxuda olan sessiyanı oyadır (Xalidə üçün sübut var), qalanlarında yoxlanmayıb.
- Real Management hesabatı hələ DOLU tapşırıqla yoxlanmayıb; `pilot_approved_by_user` bayrağı artıq mənasız olub (pilot ləğv edilib) — aktivləşdirmə zamanı bayraqların mənası istifadəçi ilə yenidən razılaşdırılmalıdır.
- Gecikmə: cron saatlıq → tapşırıq ≤1 saat sonra başlayır.

## Aktivləşdirmə yoxlama siyahısı (hamısı istifadəçi təsdiqi tələb edir)
1. Bayraqların mənası + `user_enabled_automation=true` (istifadəçi).
2. Pilot sessiyalar: Xəyyam və Xalidə üçün poke-only task yarat → bir texniki dürtmə (montaj YOX) → `x-open` icrasını yoxla.
3. Dispetçer task-ı yarat (disabled başlasın) → `dispatch-plan` nəticəsini bir neçə gün izlə → yalnız sonra `enabled=true`.
4. Qalan müştəri sessiyalarını bir-bir VERIFIED et.
