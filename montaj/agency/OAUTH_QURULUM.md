# Google Drive OAuth — bir dəfəlik quraşdırma (pulsuz; ödəniş və Cloud billing tələb olunmur)

**Niyə link birbaşa verilə bilmir:** Google icazə bağlantısı yalnız sizin öz «OAuth client ID»-nizlə qurulur (Google Cloud-da pulsuz yaradılır). Başqa tətbiqin client ID-sini
istifadə etmək düzgün və təhlükəsiz deyil; client ID yaratmaq üçün Google hesabınıza giriş lazımdır — bunu mən edə bilmərəm. Aşağıdakı axın rəsmi Google səhifələri ilə gedir,
hesab parolunuzu və tokenləri mən görmürəm.

## A. OAuth client (≈10 dəq, bir dəfə) — https://console.cloud.google.com (hesab: mediaaynur@gmail.com)
1. Yeni layihə (ad: `agency-montaj`). Billing/ödəniş **bağlanmır**.
2. *APIs & Services → Library → Google Drive API → Enable*.
3. *OAuth consent screen* → User type **External** → ad, e-poçt → *Scopes*: `.../auth/drive.readonly` (+ yükləmə üçün `.../auth/drive.file`).
   **Publishing status → «In production»** (Testing rejimində refresh token 7 gündən sonra bitir; Production-da bitmir). Tətbiq «doğrulanmamış» görünəcək — bu yalnız sizin öz tətbiqinizdir: *Advanced → Go to … (unsafe)*.
4. *Credentials → Create credentials → OAuth client ID → Web application* → **Authorized redirect URIs**: `https://developers.google.com/oauthplayground` → Create. `Client ID` və `Client secret`-i saxlayın (söhbətə yazmayın).

## B. İcazəni təsdiqləyin (rəsmi Google səhifəsi) — https://developers.google.com/oauthplayground
1. Sağ yuxarı ⚙ → **Use your own OAuth credentials** → Client ID/secret daxil edin.
2. Step 1: `https://www.googleapis.com/auth/drive.readonly` (və `drive.file`) yazın → **Authorize APIs** → mediaaynur@gmail.com ilə daxil olun → **Allow**.
3. Step 2: **Exchange authorization code for tokens** → yalnız **Refresh token**-i kopyalayın (access token lazım deyil).

## C. Mühitə yazın (söhbətə və GitHub-a YOX)
Cloud mühiti menyusu (sessiya başlığında) → **Edit** → *Network secrets* və ya *Environment variables*:
`GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN`. Şəbəkə siyasətində `oauth2.googleapis.com` və `www.googleapis.com` açıq olmalıdır (yoxlanıb: əlçatandır). Yeni sessiya dəyərləri götürür.

## D. Avtomatik yenilənmə və təhlükəsizlik
- Kod (`montaj/agency/gdrive_auth.py`) refresh token ilə ~1 saatlıq access token alır, **yalnız yaddaşda** saxlayır, bitməzdən 2 dəq əvvəl özü yeniləyir — hər montaj üçün əl ilə token lazım deyil.
- Token/secret loqa, istisna mətninə, hesabata, Git-ə düşmür (testlə yoxlanır, repoda token naxışı axtarılır). Daha geniş səlahiyyət (tam `drive`) rədd edilir.
- Yenidən təsdiq YALNIZ bu hallarda: icazəni siz ləğv etsəniz (https://myaccount.google.com/permissions), refresh token 6 ay istifadə olunmasa, Google hesabının təhlükəsizlik sıfırlaması. Onda kod `invalid_grant` ilə aydın xəbər verir — yalnız B addımını təkrarlayın.
- Fayllar public edilmir; kod `permissions` endpoint-ini çağırmır; yalnız oxuma (+ yeni fayl yükləmə).

## E. Alternativlər (OAuth qurmaq istəmirsinizsə)
1. Claude masaüstü tətbiqində **Remote Control** ilə kompüterinizdəki qovluğu bu sessiyaya qoşun; videonu Drive-dan kompüterə endirib o qovluğa qoyun (token tələb olunmur). Hazırda qoşulmuş kompüter qovluğu yoxdur.
2. Pilot üçün yalnız həmin videonu telefondan/kompüterdən birbaşa söhbətə əlavə etmək (ölçü limiti tətbiqdən asılıdır, yoxlanmayıb).
