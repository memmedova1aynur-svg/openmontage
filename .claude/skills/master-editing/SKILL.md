---
name: master-editing
description: "Master Editing & Production System: müştəri Drive materialından Instagram Reels montajı, keyfiyyət yoxlaması, Editing Error Library, istifadə edilməmiş materialdan əlavə kontent (funny/BTS/B-roll…), Content Planner metadata, 01–10 təhvil qovluqları və yekun hesabat. İstifadəçi Drive linki + montaj/təhvil/hesabat/düzəliş qeydi/əlavə kontent istəyəndə işlət."
---

# Master Editing & Production

Qayda mənbəyi: `montaj/MONTAJ_QAYDALARI.md` (§1–§5 montaj, **§6 Master inteqrasiyası və ziddiyyət həlləri**). Əmr istinadı: `montaj/IS_AXINI.md`. Bu skill yalnız qısa axındır.

## Axın
1. `errors rules --client "<ad>"` oxu və tətbiq et; `ledger check <kod> --client "<ad>"` (`processed` → ötür, `other_client` → dayan).
2. `handoff init --client "<ad>" --batch "<paket>"`, hər mənbə üçün `handoff source`.
3. Hər video: `montaj.session` axını (new → storyboard → framefix → voice-clean → music → variants → choose → render → verify). Avto rejim yalnız istifadəçi istəyəndə.
4. İstifadəçi düzəliş verəndə dərhal `errors add …` (5 sahə). Müştəri qaydası dərhal qüvvədədir, ümumi qayda istifadəçi təsdiqindən sonra (`errors approve`).
5. Əsas videolardan sonra `repurpose <pid> --sheet <qovluq>`; kontakt şəklinə bax, 11 kateqoriyanı təyin et. Funny/Bloopers — xam (musiqisiz, altyazısız, effektsiz). Məxfi/icazəsiz hissə ictimai kontentə girmir.
6. Metadata (11 sahə, yalnız danışıq/profildən) → `meta export`.
7. `handoff place` (02/03/04–08, `--qc` ilə tapılan/düzəldilən/yoxlanmayan), `handoff errorlib`, `handoff drive-plan`, `handoff report`.

Əmr prefiksi: `python -m montaj.master`. Orijinallar silinmir; Drive-a yazma avtomatik deyil (link alınmayınca "yükləndi" demə); ödənişli xidmət yoxdur.

## AGENCY 2027 (montaj/MONTAJ_QAYDALARI.md §7)
Control Center oxu → eyni tarixli Management/Strategy hesabatını yoxla (yoxdursa asılı iş BLOCKED) → `python -m montaj.agency tasks scan` (namizəd + dublikat) → `dna sync/brief` (təsdiqli profil registry-dən üstündür) → montaj (§1–§6) → Output qovluğuna yüklə → `report build` ilə `YYYY-MM-DD — Creative Production` sənədini Daily Reports-a yaz, oxuyub `report verify` et. COMPLETED yalnız `verify` + Drive linki ilə.

## Mərhələ 2 (MONTAJ_QAYDALARI.md §8)
Səlahiyyət: Management təyin edir, Strategy istiqamət verir, istifadəçinin birbaşa tapşırığı etibarlıdır. BLOCKED/FAILED/PENDING işlənmiş sayılmır. Drive axtarışını səhifələ (`drive merge`). Hesabat yenilənmirsə `v2` ayrıca sənəd. Real montaj sınağı — ayrıca icazə. Konnektor yükləmə ≈7,5 MB limitlidir; özəl fayllar `drive.py` ilə endirilmir.

## Müştəri yaddaşı (MONTAJ_QAYDALARI.md §9)
Müştəri tapşırığından əvvəl `python -m montaj.agency dna brief --client "<ad>"` və `memory conflicts`. Yeni düzəliş `clientmem.merge` ilə (yalnız əlavə). Müştəri-səviyyəli təsdiqli metodlar ümumi qaydadan istisnadır; ziddiyyəti istifadəçi həll edir.

## ARXİV SİYASƏTİ (MONTAJ_QAYDALARI.md §10 — DAİMİ)
Mövcud Drive videoları `ARCHIVE — UNVERIFIED`: montaj tapşırığı sayma, növbəyə qoyma, təkrar montaj etmə, kütləvi montaj etmə; '✅ yoxdur' ≠ montaj edilməyib; 01.12.2026-dan sonrakı fayl da avtomatik 'edilməmiş' deyil (3 yoxlama: yükləmə tamam, müştəri təsdiqli, əvvəl edilməyib). Yalnız istifadəçinin birbaşa və ya Management-in təsdiqlənmiş tapşırığı (konkret fayl ID-ləri). Hər yeni montaj: mənbə fayl ID, müştəri, tarix, status, link (`montaj.agency.records`). Növbə yalnız dry-run.

## Phase 3 (MONTAJ_QAYDALARI.md §11–§12)
Üstünlük: istifadəçinin ən son təsdiqli göstərişi > müştəri DNA > Error Library > Master > ilkin (`precedence.py`; `dna brief` effektiv qaydaları göstərir). Birdəfəlik düzəliş daimi qayda olmur. Standart: bir keyfiyyətli yekun montaj. Error Prevention: `prevention.json` (səbəb/düzəliş/müştəri/test). Drive: PUBLIC etmə, token Git-ə yazma; böyük fayl → `gdrive_transfer` (OAuth) və ya ≤5,5 MB konnektor parçaları. Pilot/real montaj — ayrıca icazə.

## SÜRƏT STANDARTI (MONTAJ_QAYDALARI.md §14 — DAİMİ)
Vaxt: endirmədən QC-dən keçmiş MP4-ə — standart 4–5 dəq, mürəkkəb 6–7, maksimum 10 (`perf.Run` hər mərhələni qeyd edir; gözləmə/şəbəkə ayrıca). Whisper yalnız large-v3-turbo; model/analiz keşi; QC paralel (`qc_suite`); bir keyfiyyətli final variant; yalnız dəyişəni yenidən render. 10 dəq aşılsa: səbəb, lazımsız əməliyyatı dayandır, işi qoru, hesabatda göstər; yoxlanılmamış videonu COMPLETED yazma. PRODUCTION rejimi: hər video üçün tam test YOX (`mode.needs_full_tests`), konkret video QC həmişə; DEVELOPMENT: kod/test. İstifadəçi telefondadır — kompüter/terminal tələb etmə.

## PHASE 6 — Management ↔ müştəri iş mühitləri (MONTAJ_QAYDALARI.md §15)
Bu söhbət yalnız sistem/qayda/skill/avtomatlaşdırma üçündür; müştəri montajı burada icra olunmur. Müştəri söhbətində: `automation next --client "<ad>"` (növbə), `dna brief`, `feedback rules --client … --file-id …` oxu; iş bitəndə `automation complete` (COMPLETED yalnız link + QC keçib). Düzəlişi GLOBAL/CLIENT/VIDEO RULE kimi yaz (defolt VIDEO; daimiləşdirmə yalnız istifadəçi qərarı). Dublikat/arxiv növbəyə düşmür; icra qapısı bağlıdır.

## Sürətli mühərrik və reseptlər (MONTAJ_QAYDALARI.md §16)
Yeni müştəri/video: `python -m montaj.playbook suggest|starter|show|plan` ilə hazır reseptdən başla (sıfırdan dizayn etmə). Düzəliş: yalnız istənilən şeyi dəyiş, bütün düzəlişləri bir renderdə topla; `render` dəyişməyən hissələri keşdən götürür. Sonra `verify`.
