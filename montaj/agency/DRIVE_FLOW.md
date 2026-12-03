# Drive OAuth iş axını (`montaj/agency/drive_flow.py`)

Yeni ötürmə kodu yoxdur: token yenilənməsi `gdrive_auth`, endirmə/yükləmə və ölçü+MD5 yoxlaması `gdrive_transfer`. `drive_flow` yalnız qaydaları tətbiq edir.
Montaj qaydaları (`MONTAJ_QAYDALARI.md`), skill-lər, arxiv siyasəti və avtomatik icra qapısı (`automation_gate.json`) dəyişməyib.

| Tələb | Necə |
|---|---|
| Şəxsi fayl endirmə | `download_for_task` — yalnız müştəri növbəsindəki konkret tapşırığın mənbə ID-si; `workspace/<slug>/inbox/`; ölçü+MD5, `.part` ilə davam |
| Token yenilənməsi | `TokenManager` (yaddaşda, bitməzdən 2 dəq əvvəl); `gflow auth` token göstərmədən scope/müddəti yoxlayır |
| Müştəri qovluğuna yükləmə | `upload_result` — yalnız `register_delivery_folder` ilə təsdiqlənmiş təhvil qovluğuna |
| Bütövlük | yükləmədən sonra ölçü+MD5; `submit_result` yalnız doğrulanmış yükləmə reyestrinə uyğun link/MD5 qəbul edir |
| Təkrarın qarşısı | (qovluq, MD5) müştəri reyestri → Drive-da eyni qovluqda eyni MD5 → ad məşğul/MD5 fərqlidirsə yeni ad (üzərinə yazılmır) |
| İzolyasiya | reyestr/növbə/inbox `client_workspaces/<slug>/`; başqa müştərinin təsdiqli qovluğu və xəritədəki (folder_map) qovluq rədd edilir |
| Yazma icazəsi | `check_write`: qovluq növü, zibil qutusu, `canAddChildren` + yükləmə sessiyası açılır (fayl yaranmır). `drive.file` yalnız tətbiqin yaratdığı faylları idarə edir |
| Agent mübadiləsi | `enqueue → claim → submit_result` (fayl kilidi; prioritet P1>P2>P3; yalnız götürən agent bağlayır; COMPLETED üçün QC qaydası `taskmodel`-dədir) |

CLI: `python -m montaj.agency gflow auth|check-write|register-folder|enqueue|claim|download|upload|submit`.
Heç bir yerdə `permissions` çağırılmır (public/paylaşım yoxdur), silmə/yeniləmə yoxdur.
