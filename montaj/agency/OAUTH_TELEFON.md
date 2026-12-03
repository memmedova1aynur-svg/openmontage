# Google Drive OAuth — telefondan, rəsmi Google səhifələri ilə (pulsuz, bir dəfəlik)

**Vəziyyət:** bu mühitdən Google-un icazə pəncərəsini mən aça bilmirəm (sizin Google hesabınıza giriş lazımdır), cihaz-kodu axını `drive.readonly`-ni dəstəkləmir, `request_credential` formasından isə uzunmüddətli yenilənən giriş yaranmır. Ən az addımlı rəsmi yol aşağıdadır. Telefonda Chrome/Safari brauzerində açın (hesab: mediaaynur@gmail.com).

1. https://console.cloud.google.com/projectcreate → ad `agency-montaj` → Create. (Billing açılmır.)
2. https://console.cloud.google.com/apis/library/drive.googleapis.com → **Enable**.
3. https://console.cloud.google.com/auth/overview (OAuth consent / Google Auth platform) → Get started → App name `agency-montaj`, e-poçt, Audience **External** → Create. *Data access* → scope `…/auth/drive.readonly` (+ `drive.file`). *Audience* → **Publish app (In production)** — yoxsa token 7 gündən sonra bitir.
4. https://console.cloud.google.com/auth/clients → Create client → **Web application** → Authorized redirect URI: `https://developers.google.com/oauthplayground` → Create → Client ID və Client secret-i kopyalayın.
5. https://developers.google.com/oauthplayground → ⚙ → *Use your own OAuth credentials* → ID/secret yazın → scope `https://www.googleapis.com/auth/drive.readonly` → Authorize APIs → hesabı seçin → Allow («doğrulanmamış tətbiq» → Advanced → Go to) → *Exchange authorization code for tokens* → **Refresh token**-i kopyalayın.
6. Claude tətbiqi → bu cloud mühitinin ayarları (Environment) → Environment variables / Network secrets: `GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`. **Söhbətə yazmayın.**
7. Mənə «OAuth hazırdır» yazın — `python -m montaj.agency automation oauth` dəyərlərin varlığını (yalnız ad: var/yox) yoxlayır, sonra 44,6 MB faylın real endirilməsi/yüklənməsi avtomatik sınanır.

**Səlahiyyət:** yalnız oxuma (+ yeni fayl yükləmə), fayllar public edilmir, token diskə/Git-ə yazılmır, 1 saatlıq access token özü yenilənir. Ləğv: https://myaccount.google.com/permissions.
**OAuth olmadan:** konnektor ≤7,5 MB yükləmə / ≤10 MB endirmə limitlidir; 40+ MB videolar parça-parça yüklənir, amma tək hazır video linki alınmır (`automation delivery --size …`) → bu halda montaj COMPLETED yazılmır.

## Minimal icazələr (scope)
| Məqsəd | Scope | Niyə |
|---|---|---|
| Video endirmə (xam fayllar) | `https://www.googleapis.com/auth/drive.readonly` | Yalnız oxuma; mövcud faylları dəyişə/silə bilmir |
| Hazır montajı Drive-a qaytarma | `https://www.googleapis.com/auth/drive.file` | Yalnız tətbiqin özünün yaratdığı fayllar; digər faylları görmür/dəyişmir |
Tam `drive` scope-u istənmir və kod tərəfindən rədd edilir. Qeyd: `drive.file` ilə yükləmə mövcud 01–10 qovluqlarına icazə verməyə bilər (qovluğu tətbiq yaratmayıb) — onda nəticə tətbiqin öz yaratdığı «Montaj nəticələri» qovluğuna yüklənir və link Daily Report-a yazılır; sizin qovluqlara köçürmək sizin ixtiyarınızdadır (dəyişdirmə/silmə yoxdur).

## Təhlükəsizlik qeydi
Mühit dəyişənləri həmin mühitdəki bütün sessiyalar tərəfindən oxuna bilər (bütün müştəri söhbətləri eyni mühitdədir). Token yalnız `drive.readonly`+`drive.file` səlahiyyətlidir və istənilən vaxt https://myaccount.google.com/permissions ilə ləğv olunur. Dəyərlər YENİ sessiyada görünür — mövcud sessiyalar yenilənmir.
