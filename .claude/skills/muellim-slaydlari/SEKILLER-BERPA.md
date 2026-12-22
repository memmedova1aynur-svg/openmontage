# Slayd şəkilləri — saxlanma və bərpa

Bütün slaydlarda (2-3, 3-4, 4-5 yaş) istifadə olunan 823 PNG şəkil (GPT vərəqlərindən kəsilib-təmizlənmiş + kompozit ikonlar)
istifadəçinin Drive-ında **"Slayd şəkilləri"** qovluğunda saxlanılır (şəxsi, paylaşılmayıb):
- Qovluq id: `1oci_2K5W_abM15T4O3sgrmDp-fl-IYp_`
- 24 arxiv: `Slayd-sekilleri-01.zip` … `Slayd-sekilleri-24.zip` (hər biri ≤6 MB — Drive connector limiti ~7 MB). Hər arxiv müstəqil açılır.

## Bir slaydı yenidən qurmaq
1. Drive-dan 24 zip-i `download_file_content` ilə endir, hamısını bir qovluğa aç (məs. `$SP/fl45`).
2. `export FLUENT_DIR=<həmin qovluq>` — `gen.js` şəkilləri adla buradan götürür (fl-gpt bu kitabxananın alt çoxluğudur; 2-3 və 3-4 də eyni qovluqla qurulur).
3. Spec: `specs/<yaş>/<kod>NN.json` (f/e/b/r/t; 2-3 yaşda öz kodları). `bash scripts/build.sh <spec> <out_dir>`.
4. Yeni şəkil lazımdırsa: istifadəçi GPT-də çəkir, kəsilir, `FLUENT_DIR`-ə əlavə edilir; kompozit (`ad_xN`, `ad_sP`) üçün scratchpad-dakı `mkcomp.py` məntiqi: N nüsxə şəbəkədə / P%×0.94 miqyas, alt-mərkəz.
5. Fayl adı: `NN-<slug-sonu>.pdf`, NN = plandakı nömrə. Drive-da köhnə faylı əvəz et.

Hazır PDF-lər Drive-da: "2-3 yaş", "3-4 yaş", "4-5 yaş" qovluqları (bölmələr üzrə alt qovluqlar).

## Endirmə (yoxlanılıb 2026-12-22)
`download_file_content(fileId)` zip-i base64-süz, birbaşa diskə yazır; nəticənin birinci sətirində yol var
("Binary content (application/zip, …) saved to <PATH>"). `cp <PATH> $SP/sekil/NN.zip`, `unzip -t`, sonra bir qovluğa aç.
Hissə 24 sınaqdan keçdi: sha256 eyni, xəta yoxdur.
