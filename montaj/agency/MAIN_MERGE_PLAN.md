# `claude/integration-unified-editing` → `main`: təhlükəsiz birləşdirmə planı (QARALAMA — icra olunmayıb)

**Ön şərtlər (hamısı olmadan birləşdirmə YOXDUR):**
1. Real Səidə pilotu icra olunub və istifadəçi tərəfindən təsdiqlənib (`automation_gate.json → pilot_approved_by_user`). *Hazırda: pilot BLOKLANIB (Drive API girişi yoxdur).*
2. Drive girişi (OAUTH_QURULUM.md) quraşdırılıb və 44,6 MB faylın real ötürülməsi sübut olunub.
3. Management formatı real hesabatda yoxlanıb (`management_format_verified_on_real_report`) — yoxsa parser «fərziyyə» statusunda birləşdirilir və bu PR təsvirində açıq yazılır.
4. Provisional parametrlər (`provisional.json`, xüsusən Nərgiz hex kodları) təsdiqlənib və ya provisional olaraq qalması qəbul edilib.

**Addımlar:**
1. Integration branch-ı `origin/main` ilə yeniləmə yoxlaması: `git fetch origin main && git merge-base --is-ancestor origin/main HEAD` (main irəliləyibsə `git merge origin/main` integration-a, toqquşmalar əl ilə; main-ə toxunmadan).
2. Tam testlər: `pytest tests/montaj`, `node --test tests/montaj/timeline.test.mjs`, `ruff check montaj/agency tests/montaj/test_*agency* test_prevention test_gdrive_* test_integration_integrity`.
3. Bütövlük: `tests/montaj/test_integration_integrity.py` (9 branch ancestor, 13 skill, təsdiqli qaydalar itməyib, snapshot azalmayıb).
4. PR (draft) `integration → main`: təsvirdə (a) birləşən 9 branch + 13 skill, (b) birləşməyənlər, (c) provisional siyahısı, (d) pilot nəticəsi və linki, (e) rollback.
5. İstifadəçi nəzərdən keçirir və özü təsdiqləyir. Merge üsulu: **merge commit (squash YOX)** — branch tarixçəsi və müəllifliklər qalsın.
6. Birləşmədən sonra: yeni sessiyada `dna brief` + `session new` smoke; Daily Report-da qeyd.
7. Trigger yalnız bundan SONRA və yalnız qapı (3 bayraq) true olduqda.

**Geri qaytarma:** `git revert -m 1 <merge-commit>` (main-də tək əməliyyat); integration branch silinmir. Heç bir köhnə branch silinmir (əvvəlki 9 branch və qalanlar olduğu kimi qalır).
**Hələ birləşdirilməyənlər:** youthful-meitner, magical-planck, new-session-2e75k3, youthful-johnson, montaj-sistem-v2-nin qalan faylları (assets/ayra-library, remotion qaydaları) — ayrıca qərar.

---
## Vəziyyət yeniləməsi (2026-12-02, Phase 6) — HAZIRLIQ, icra YOX
- `origin/main` = `678dfcb`; integration branch ondan **86 commit irəlidədir**, `main` irəliləməyib → `git merge-tree --write-tree origin/main HEAD` **toqquşmasız** (fast-forward-a uyğun, amma plan merge-commit tələb edir).
- Testlər: 221 Python + 13 JS keçib (`test_stamp.json`), ruff yeni fayllarda təmiz.
- **Ön şərt 1 (real pilot):** istifadəçi Phase 6-da «real pilot tələb olunmur» dedi → ön şərt LƏĞV edilmiş sayılır, amma qərar sənədləşməlidir (istifadəçi merge təsdiqində bunu açıq təsdiq etsin). Ön şərt 2 (Drive OAuth): açıq, merge-i bloklamır, yalnız real fayl ötürməsini. Ön şərt 3 (Management formatı): real v1 (boş növbə) oxundu; DOLU tapşırıqlı real hesabat yoxdur → parser PR təsvirində «boş növbə ilə təsdiqlənib» yazılır. Ön şərt 4 (provisional): `provisional.json` pv01–pv06 hələ provisional.
- **PR təsvir qaralaması:** (a) 9 branch + 13 skill birləşir; (b) yeni: master/agency/client_workspaces/feedback/automation/perf/mode; (c) avtomatik icra qapısı bağlı, `.claude/settings.json` dəyişməyib; (d) test sübutu 221+13; (e) rollback `git revert -m 1 <merge>`; (f) açıq risklər: OAuth, dolu Management formatı, provisional.
- **Merge YALNIZ istifadəçinin açıq təsdiqi ilə.** Merge üsulu: merge commit (squash yox).

---
## Vəziyyət yeniləməsi (2026-12-03) — Drive OAuth inteqrasiyası, HAZIRLIQ, merge İCRA OLUNMAYIB
- **Ön şərt 2 (Drive OAuth): tamamlandı** — refresh token yenilənir, `drive.readonly`+`drive.file` təsdiqli; endirmə (MD5), yükləmə (ölçü+MD5), təkrarın qarşısı, müştəri izolyasiyası (`drive_flow.py`), Drive-əsaslı sessiyalararası növbə/nəticə (`drive_exchange.py`) real Drive-da yoxlanıb (`DRIVE_FLOW.md`).
- Hər təsdiqli müştəri üçün `Creative Production Output/<müştəri>/Edited Reels` və `_exchange` qovluqları yaradılıb/qeyd olunub (`client_workspaces/<slug>/drive_folders.json`); Company Brand və Ülkər Rəşidova (xidmət həcmi təsdiqlənməyib) atlanıb.
- `origin/main` = `678dfcb` (irəliləməyib), merge-tree toqquşmasız. Avtomatik icra qapısı BAĞLI (3 bayraq false), `.claude/settings.json` dəyişməyib.
- Açıq qalanlar: real pilot qərarı (Phase 6-da ləğv sayılıb — istifadəçi merge təsdiqində açıq yazmalıdır), dolu Management formatı, provisional pv01–pv06, müştəri söhbətlərinin `link_status`-u (çoxu UNVERIFIED), Drive-da mövcud mənbə qovluqlarına yazma (yalnız tətbiqin yaratdığı Edited Reels qovluqlarına yazılır).
- Merge YALNIZ istifadəçinin açıq təsdiqi ilə, merge commit (squash yox).

## Yekun hazırlıq (2026-12-03) — merge İCRA OLUNMAYIB
- Testlər: 231 Python keçdi / 9 buraxıldı, 13 JS keçdi; +3 sintetik Management testi keçdi (real istehsal yoxlaması DEYİL; `management_format_verified_on_real_report` false qalır).
- Ayrı Claude Code sessiyası (təmiz konteyner, eyni mühit) Drive `_exchange` kanalından nəticəni oxuyub doğruladı.
- Real pilot tələbi istifadəçi tərəfindən ləğv edilib (2026-12-03); texniki yoxlamalar və hər videonun QC-si qüvvədədir.
- Açıq: pv01–pv06 (provisional.json), dolu real Management hesabatı, `execution_enabled` bayrağının parserdə tətbiq olunmaması (istifadəçi qərarı), avtomatik icra bağlı.
- Xəritə: `CLIENT_FOLDER_MAP.md`.

## İstifadəçi qərarları və merge (2026-12-03)
- pv01, pv02, pv05 təsdiqləndi; pv03, pv04, pv06 provisional qalır (`provisional.json`, qərar qeydləri ilə). Təhlükəsizlik qaydaları `precedence.SAFETY_FLOOR` ilə hər səviyyədən üstündür.
- `execution_enabled` tətbiq olundu: false/yoxdur/etibarsız → heç bir tapşırıq icazəli deyil (`mgmt._gate`); köhnə testlər yeniləndi.
- Real pilot ləğv edildi; hər videonun QC-si məcburidir. **Dolu real Management hesabatı hələ yoxlanmayıb** (yalnız sintetik texniki fixture); `management_format_verified_on_real_report` false.
- Testlər: 250 Python (buraxılan 0; 9 bütövlük testi branch-lar fetch edildikdən sonra keçir) + 13 JS.
- Avtomatik icra bayraqları false. Avtomatik başlama dizaynı: `AUTO_START_DESIGN.md` (aktiv deyil).
- Merge: merge commit (squash yox), istifadəçinin açıq icazəsi ilə.


## Status 2026-12-03 (avto-başlama hazırlığı; main-ə YENİ merge YOXDUR)
- `automation_gate.json` yenidən strukturlaşdı: `real_pilot_performed=false` (real pilot keçirilməyib), `real_pilot_waived_by_user=true` (istifadəçi 2026-12-02-də ləğv edib), `management_format_verified_on_real_report=false`, `user_enabled_automation=false`. Köhnə `pilot_approved_by_user` adı ləğv edilib (yuxarıdakı sətir 4 tarixi qeyddir).
- Yeni: `identity.py` (çəkiliş identifikasiyası), `dispatch.py` (decide/plan/publish_checked/wake_spec), `session_audit.json` (18 sessiya faktiki auditi, link_status dəyişmir).
- Real DOLU Management hesabatı hələ yoxlanılmayıb (yalnız sintetik fikstur) — «verified» kimi göstərilmir.
