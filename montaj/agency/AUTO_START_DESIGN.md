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


---
# YENİLƏNMƏ 2026-12-03 — faktiki sınaqlar (bu bölmə yuxarıdakı fərziyyələri DÜZƏLDİR)

## Sınaq nəticələri (hamısı real, montajsız)
| Sual | Nəticə |
|---|---|
| Təmiz sessiyada `fire_trigger` var? | **Bəli** (ToolSearch ilə tapıldı). Amma default icazə rejimində hər çağırış təsdiq gözləyir (`extra_allowed_tools` yalnız çağıran sessiyanın özündə əvvəlcədən təsdiqlənmiş alətləri ötürür) → nəzarətsiz dispetçer üçün icazə rejimi əvvəlcədən həll olunmalıdır. |
| `fire_trigger` mövcud müştəri sessiyasını oyadır? | **XEYR.** Cron-suz trigger `persistent_session_id`-yə bağlı olsa belə, `fire_trigger` YENİ sessiya yaradır (`origin=force_run_trigger`, kontekst 42k). Bu, istifadəçinin «hər dəfə yeni sessiya istəmirəm» tələbini pozur → **bu yol atıldı**. |
| Mövcud sessiyanı oyatmağın işləyən yolu | **`create_trigger(persistent_session_id=<sessiya>, run_once_at=<indi+2dəq>)`** (birdəfəlik). Sınaq: Xalidə sessiyası (eyni sessiya, 668k kontekst) planlanandan ~55 saniyə sonra oyandı və `POKE-OK NX-91c2` yazdı. Trigger özü `run_once_fired` olub söndü. |
| Cron intervalı | Minimum **1 saat** (`*/5` → «minimum interval is 1 hour»). 5/10/15 dəq təkrarlanan yoxlama MÜMKÜN DEYİL. Birdəfəlik trigger-in belə minimum intervalı yoxdur (dəqiqəlik dəqiqlik). |

## Yenilənmiş arxitektura: PUSH (yoxlama/polling YOXDUR)
1. Management tapşırığı təsdiqləyir → `gflow x-publish` (**identifikasiya yoxlaması məcburi**: client_id + çəkiliş tarixi ≥ 2026-12-01 + qovluq ID + fayl ID + tam yüklənmə) → tapşırıq Drive `_exchange`-ə düşür.
2. Dərhal ardınca publisher bir birdəfəlik trigger yaradır (`dispatch.wake_spec`) → ~1–2 dəq-də MÜŞTƏRİNİN MÖVCUD sessiyası oyanır. Boş vaxtda sıfır xərc.
3. Oyanan sessiya Drive-dan yoxlayır (`x-open`), götürür (`x-claim`), montaj → `verify` → `gflow upload` → `x-result`.
4. Təhlükəsizlik şəbəkəsi (ixtiyari, ayrıca qərar): gündəlik/saatlıq `dispatch-plan` süpürgəsi — yalnız itmiş dürtmələri (iddiasız tapşırıq, STALE_CLAIM, FAILED_TO_START) hesabat edir. Cron minimumu 1 saatdır.

## Claude Max istifadəsinə təsir (ölçülmüş dəyərlər əsasında)
- Müştəri sessiyalarının konteksti 390k–900k token (Nərgiz 899k/1M). Hər oyanma bütün kontekstin keşini oxuyur: isti keşdə ~0,25 $ (list), 1 saatdan çox yuxuda qalıbsa keş yenidən yazılır — yəni səssiz oyanma belə bahalıdır. Bu səbəbdən 16 sessiyanı saatlıq yoxlamaq (384 oyanma/gün) qəbuledilməzdir; PUSH modeli yalnız real tapşırıq olanda oyadır.
- Fresh dispetçer sessiyası (saatlıq): ~0,34 $/yoxlama (list) ≈ 8 $/gün boş yoxlama üçün; PUSH-da 0.
- Əlavə ödənişli xidmət tələb olunmur.
- Risk: Nərgiz sessiyası kontekstin ~90%-dədir — növbəti montaj avto-compact ilə başlaya bilər.

## Əlavə təhlükəsizlik (kodla, `dispatch.decide`)
Təkrar montaj (nəticə/eyni mənbə), yanlış müştəri, yarımçıq yükləmə, paralel icra (bir müştəri = bir aktiv iş, ümumi ≤3), uğursuz sessiya (iddia 3 saatdan çox nəticəsiz → STALE_CLAIM eskalasiya; 3 dürtmədən sonra iddia yoxdursa FAILED_TO_START), təkrar trigger (45 dəq cooldown, 90 dəq başlama gözləmə, ≤3 cəhd). Eskalasiyalar avtomatik təkrar EDİLMİR.


**Çəkiliş həyat dövrü (aşkarlama, tarixli montaj qovluğu, baxış/düzəliş/təsdiq):** `SHOOT_LIFECYCLE.md`. Aşkarlama tapşırıq yaratmır; dispetçerin oyatma qaydaları dəyişmir.
