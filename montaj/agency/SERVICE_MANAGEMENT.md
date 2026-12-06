# AGENCY 2027 — Dinamik xidmət idarəetməsi

Kanonik mənbə: `montaj/agency/service_registry.json` (repo). Drive-dakı 4 Google Sheet onun oxunaqlı kopyasıdır (agentlər OXUYUR, yazmır).
Drive qovluğu AGENCY 2027 (`1P_90c2rXLnUSFp0boNQMZwUYDbvawREV`): `AGENCY 2027 — Master Client Registry | Service Package Rules | Add-on Services | Change History`.

## Quruluş
- **Paketlər** (qiymətdən ayrıdır): CONTENT_PRODUCTION 300 AZN; INSTAGRAM_MANAGEMENT 500 (Content-in hamısı + əlavələr); BRAND_MANAGEMENT 750 (Instagram-ın hamısı + əlavələr); INDIVIDUAL (qaydalar hələ təyin olunmayıb).
- **Müştərilər**: 16 Content Production; Nilufər Mehdiyeva və Pikment — fərdi; Aynur Məmmədova Personal Brand və gələcək marketinq agentliyi — daxili; Validə — qeyri-aktiv (faylları toxunulmazdır).
- **Standart paketdə olmayan**: hazır kontent mövzuları, danışıq ssenariləri, kreativ reklam, gündəlik story, DM və satış idarəsi — yalnız add-on kimi, istifadəçi təsdiqi ilə.
- **client_id və Drive qovluq xəritəsi** dəyişmir; yeni məlumat təxmin edilmir.

## Qaydalar
- Dəyişikliklər YALNIZ istifadəçidən (açıq təsdiqlə); agent/avtomatik `by` rədd olunur.
- Tarixçə append-only; `terms_for(client, ay)` tarixçəni təkrar oxuyur — keçmiş aylar dəyişmir (effective_month < cari ay rədd olunur).
- Öhdəliklər (commitments) heç vaxt avtomatik ləğv olunmur.
- Paketdən kənar xidmət icazəsiz aktivləşmir (`is_service_allowed`).
- Dayandırılmış/INDIVIDUAL/qeyri-aktiv müştəri üçün montaj tapşırığı yaranmır.

## CLI (`python -m montaj.agency services …`)
show, terms, allowed, add-client, change-package, set-price, addon-on/off, pause, resume, commitment-add/end, verify, export, publish [--dry], check-drive.
Çəkiliş tapşırıqları: `lifecycle plan-tasks` (qapı bağlıykən yalnız dry-run).

## Çəkiliş dövrü
Giriş «Müştəri – Çəkiliş DD.MM.YY», çıxış «Müştəri – Montaj DD.MM.YY» (Təsdiq gözləyən / Düzəliş edilən / Təsdiqlənmiş videolar / Kamera arxası). Ətraflı: `SHOOT_LIFECYCLE.md`.

## 5 ChatGPT agent inteqrasiyası
`agent_registry.json`: AGT-1..5 slotları (ad/rol təsdiqlənməyib, `can_write_registry: false`). Hamısı eyni reyestri OXUYUR; yazma yalnız istifadəçi əmri ilə bu sistem vasitəsilə.

## Hələ aktiv deyil
`automation_gate.json` bütün bayraqlar bağlıdır; real icra, sosial media paylaşımı, müştəriyə göndərmə, main-ə merge yoxdur.

## Final integration (2026-12-03)
- Agentlər: `agent_registry.json` (5 təsdiqlənmiş ad, Bakı saatları); mübadilə imkanları: `exchange_channels.json` (push əsas, polling ehtiyat; dəstəklənməyən imkan işlək göstərilmir).
- Hazırlıq: `python -m montaj.agency readiness all|client|intake` — identifikasiya və texniki bağlantısı təsdiqlənməyən müştəri avtomatik icradan bloklanır.
- Giriş qovluğu: «Yeni çəkilişlər» (`intake_folder.json`); yalnız o və qeydiyyatlı çəkiliş qovluqları yoxlanılır.
- Dispetçer scope: `scope.py` (silmə/paylaşma/sosial/müştəriyə göndərmə/təsdiq/reyestr yazma qadağan; yazma yalnız müştərinin qeydiyyatlı qovluqlarına).
- Texniki sınaq təcridi: `technical.json`, `technical_check.json`.
- ChatGPT üçün ID/format: `CHATGPT_INTEGRATION.md`.

## İstifadəçi qərarları — 2026-12-03 (sonrakı)
- **Murad Mirzəyev = Murad Elxan** (eyni şəxs; identity CONFIRMED). Link hələ təsdiqlənməyib (əl sıxma gözlənilir).
- **Səidə, Lamiyə** sessiyaları boşdur (istifadəçi təsdiqi); identity EMPTY_SHELL, link UNVERIFIED.
- **Müştəri qovluqları yaradıldı** (Creative Production Output altında `Edited Reels` + `_exchange`, qeydiyyata alındı):
  - Kənan Zərbiyev — client `1Lx2RVNuUGDtmLGOj3x7p5cGSqxxcF4J3`, Edited Reels `13DZeHCDKXt5VRKsJSImVn3tBCK_6WlHy`, _exchange `1DbD6IqhOvvWyAqxUfs0i71ewXNh572vt`
  - Rəşad Rəşidov — client `1kqHACwFbuXVKcLEmeXYx9UtE5NWS2-XI`, Edited Reels `1qq2mODL555yEZs7tWp1Tu_3XWxRL_IZK`, _exchange `1U16mu1XEARxzbAgod7or6ty4uzDIhMsJ`
  - Ülkər Rəşidova — client `1meTNtf4rUVlFNyN_XRzv9eJv0XPRXbYc`, Edited Reels `17LM2mIV5dZpA4GOrgMwyK6mmFrQtvLaE`, _exchange `1bHRH1rXBJGXMpX0vU8RNJXC_5b-6_5a8`
  - Üçü də hələ icraya hazır deyil (identity/link təsdiqlənməyib).
- **Nilufər Mehdiyeva**: paket `INDIVIDUAL_NILUFER` — ayda 2 çəkiliş + montaj. Instagram səhifəsi agentlikdə deyil; mövzu/content strategiyası hazırlanmır (idealarını özü hazırlayır). Qiymət və Reels sayı verilməyib (təxmin edilmir; Reels kvotası təyin olunanadək montaj tapşırıqları bloklanır).
- **Aynur Məmmədova — Personal Brand**: Instagram Claude-a bağlıdır; planlar sonra müzakirə olunacaq (dəyişiklik yoxdur).
- **Company Brand / gələcək marketinq agentliyi**: HOLD, qərar yoxdur, birləşdirmə yoxdur.
- **Validə**: daimi müştəri deyil, sistemə əlavə EDİLMİR (INACTIVE qalır). Bir yarımçıq uşaq oyuncaq/bitki reklamı ayrıca təhvil veriləcək.
