# ChatGPT ↔ Claude ikitərəfli mübadilə (Drive `_exchange`, ID 1RNUo1C77V_JcJc59x2H35rCprb6u922h)

## 1. ChatGPT-nin yazacağı tapşırıq — `task_<ID>.json`
```json
{"task_id": "TECH-0003", "client": "TEXNİKİ", "source_file_id": "<ixtiyari Drive fayl ID>",
 "task_type": "TECH_CHECK", "priority": "P3", "status": "QUEUED"}
```
Qaydalar: `task_id` = `HƏRFLƏR-0000` və fayl adındakı ID ilə eyni; `priority` P1|P2|P3; `status` həmişə `QUEUED`; token/sirr yazılmır; mövcud ID-nin üzərinə yazılmır (yeni ID).
Fayl adı dəqiq: `task_<task_id>.json`.

## 2. Claude-un qaytaracağı nəticə — `result_<ID>.json`
`schema, task_id, agent ("claude-exchange"), task_type, client, handled_at, status, checks[{check, ok, detail}], all_ok, next_stage`.
`status`: DONE (bütün yoxlamalar keçdi) | FAILED (yoxlama uğursuz) | REJECTED (tapşırıq formatı yanlış, `errors` siyahısı) | NEEDS_OPERATOR (növ avtomatik icra olunmur) | DUPLICATE.
Köməkçi fayl: `claim_<ID>__claude-exchange__<hex>.json` (iddia; təkrar icranın qarşısı).

## 3. Nə avtomatik icra olunur
Yalnız `TECH_CHECK`: qovluq oxunur, `source_file_id` metadata ilə yoxlanır (məzmun yüklənmir), qapının bağlı olduğu təsdiqlənir. Heç bir montaj/render/yükləmə/paylaşım/silmə yoxdur.
Digər hər növ (MONTAGE, EDIT, …) → `NEEDS_OPERATOR`, icra edilmir.

## 4. Aşkarlama mexanizmi (DÜRÜST VƏZİYYƏT)
- Drive-da «push» yoxdur: ChatGPT-nin yazması Claude-u oyatmır. Claude yalnız `python -m montaj.studio.exchange poll` işləyəndə görür.
- Faktiki sınaq: TECH-0001 və TECH-0002 poll ilə DONE oldu (bu sessiyadan). Təkrar poll boşdur (idempotent).
- Saatlıq scheduled task yaradıldı və FİRE edildi: təzə sessiya repo klonu və `/home/user/openmontage` olmadan açıldı → poll icra OLUNMADI. Task söndürüldü (`trig_01DM18wUeDB1BsQMrm34wA5d`, silinməyib). Səbəb: tool ilə repo mənbəyi (source) əlavə etmək olmur; ayrıca, kod `main`-də yox, inkişaf branch-indədir (main-ə merge qadağandır).
- Nəticə: mövcud şəraitdə sessiyanın açıq qalması və ya əl ilə «poll» tələb olunur. Tam avtomatik üçün istifadəçi tərəfdə: claude.ai Routines-da həmin scheduled task-ı repo + branch `claude/oauth-drive-integration-7zdowc` ilə yenidən qurmaq (saatlıq minimum; ani cavab yoxdur) və ya həmin sessiyaya persistent_session_id ilə saatlıq oyatma (kontekst bahalıdır).
- ChatGPT tərəfinin yazma qabiliyyəti: TECH-0001 faylını ChatGPT yazıb və biz oxuduq (real). `result_*` faylını ChatGPT-nin oxuması hələ təsdiqlənməyib.
