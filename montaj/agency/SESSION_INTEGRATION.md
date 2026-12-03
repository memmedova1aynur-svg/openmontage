# Müştəri sessiyalarının əlaqələndirilməsi (2026-12-03)

Heç bir yeni sessiya yaradılmayıb, heç bir mesaj göndərilməyib, əvvəlki təsdiqlər təkrar qurulmayıb. Avtomatik icra bağlıdır.

## Uyğunlaşdırma nəticəsi
Reyestrdəki hər müştəri session_id-si canlı sessiyaya uyğundur (`session_live_check.json`). **Təkrar sessiya lazım deyil.**
Artıq təsdiqlənmiş (toxunulmur): **Xəyyam Həsənov**, **Xalidə Baycan**.

## Yönləndirmə mexanizmi (yoxlanıb — simulyasiya + real reyestr)
Management hesabatı → `mgmt.assignments` → müştəri → `readiness` → reyestrdəki yeganə session_id → `dispatch.wake_spec` (tək-atımlıq trigger, `fire_trigger` YOX). Bağlantısı təsdiqlənməmiş, identifikasiyası qeyri-müəyyən, qovluğu olmayan, arxivlənmiş və ya texniki sessiya BLOKLANIR; tanınmayan müştəri atlanır (səhv yönləndirilmir). Bu gün yalnız Xəyyam və Xalidə üçün yönləndirmə açıqdır.

## Telefondan addımlar (ardıcıllıqla)
1. **Qrup A-nı təsdiq et** (aşağıdakı 8 sessiya, real iş tarixçəsi var): mənə «Əl sıxma göndər: qrup A» yaz. Mən hər sessiyaya YALNIZ oxuma xarakterli, montajsız bir yoxlama mesajı göndərəcəm.
2. Hər sessiyada telefonda **təsdiq pəncərəsi** çıxacaq → **Allow / Təsdiq et** düymələrinə bas (Xəyyam və Xalidə üçün də bu belə olub). Sessiya cavab verir («ok»), mən bunu görüb bağlantını VERIFIED yazıram.
3. Qrup B-də əvvəlcə **qərar** ver (aşağı), sonra əl sıxma göndərilir.
4. Qovluqlar: Kənan, Rəşad, Ülkər üçün «Müştəri qovluqlarını yarat» yaz — təhvil və `_exchange` qovluqları yaradılacaq (hazırda YOXDUR).
5. Fərdi/daxili (Nilufər, Pikment, Aynur Personal Brand, Company Brand): hazırda bağlantı lazım deyil — qaydalar təyin olunana qədər gözləyir.

## Qrup A — Accept tələb olunan sessiyalar (birbaşa keçid)
| Müştəri | Sessiya | Keçid |
|---|---|---|
| Sura Malik | Sura Malik | https://claude.ai/code/session_01QtEJT4rrCzaYpDGAKuNbx1 |
| Rəhimə Niyazlı | Rəhimə Niyazlı video montajı | https://claude.ai/code/session_01QtEJT6RP5TPsNuozBkaen8 |
| Aynur Həkimova | Aynur Həkimova | https://claude.ai/code/session_01QtEJT7ugwnVzwiayqpbi5X |
| Nərgiz Məmmədova | Nərgiz Məmmədova | https://claude.ai/code/session_01QtEJT4Vws97L9SRRDvT3AG |
| Aytən Cəlilova | Aytən Cəlilova | https://claude.ai/code/session_01QtEJT8dqUyat3AMSSMQ2Lz |
| Aygün Süleymanova | Aygün Süleymanova | https://claude.ai/code/session_01QtEJT4vjs4mCv5VCbVZNDj |
| Günel Dəmirova | Günel Dəmirova | https://claude.ai/code/session_01QtEJT6HxqyFLLUuTvQLgjm |
| DataClone | Data Clone | https://claude.ai/code/session_01QtEJT7J64NAYediVYvtfAa |

## Qrup B — əvvəl qərar/qovluq lazımdır (boş sessiyalar)
| Müştəri | Sessiya | Keçid | Nə çatışmır |
|---|---|---|---|
| Səidə Əliyeva | Səidə Əliyeva | https://claude.ai/code/session_01QtEJT7Cg84PBTzJFWkojCY | boş sessiya (DNA yüklənməyib) — qovluqlar var |
| Lamiyə İsmayılova | Lamiyə ismayılova | https://claude.ai/code/session_01QtEJT4djvKkd8AXsub1kCP | boş sessiya — qovluqlar var |
| Murad Elxan | Murad Mirzəyev | https://claude.ai/code/session_01QtEJT4wLqFFeWtofXEiF72 | boş sessiya + «Murad Mirzəyev» eyni şəxsdirmi? (SİZİN təsdiqiniz) |
| Ülkər Rəşidova | Ülkər | https://claude.ai/code/session_01QtEJT5XpkLFSE9SzFp4J9z | təhvil və `_exchange` qovluqları YOXDUR |
| Kənan Zərbiyev | Kənan Zərbiyev | https://claude.ai/code/session_01QtEJT7MyDc4wnTDGWNJZ6E | boş sessiya + qovluqlar YOXDUR + Management/DNA adlar siyahısında yoxdur |
| Rəşad Rəşidov | Rəşad | https://claude.ai/code/session_01QtEJT5coPYahBvLUsGVwtu | başlıq yalnız «Rəşad» + boş + qovluqlar YOXDUR + DNA siyahısında yoxdur |

## Boş sessiyalar və çatışmayan qovluqlar (ayrıca)
- **Boş sessiyalar:** Səidə, Lamiyə, Nilufər, Murad, Kənan, Rəşad (Ülkər də yalnız «nə istəyirsən?» mərhələsindədir).
- **Çatışmayan qovluqlar:** Kənan, Rəşad, Ülkər (təhvil + `_exchange`); Validə və marketinq agentliyində də yoxdur (aktiv deyil / daxili).
- **Sessiyası olmayan:** Company Brand / marketinq agentliyi. **Arxivdə:** «Aynur Məmmədova» (Personal Brand) — unarchive edilmir.
