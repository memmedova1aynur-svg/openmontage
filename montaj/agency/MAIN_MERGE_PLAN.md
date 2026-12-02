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
