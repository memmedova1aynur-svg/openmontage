---
name: grid-studio
description: Peşəkar Instagram grid və Reels cover istehsalı — Blender ilə 3D əşya səhnələri (Poly Haven, CC0), müştərinin öz fotosu, avtomatik başlıq ölçüsü və keyfiyyət yoxlaması; bir config-dən grid önizləməsi + 1080x1920 coverlər. "grid hazırla", "səhifənin görünüşü", "cover hazırla", "səhifə dizaynı", "feed", "daha peşəkar grid" deyiləndə işlət.
---

# Grid Studio

Bir `config.json` → `grid.jpg` (3 sütun, 3:4) + hər post üçün ayrıca 1080x1920 cover + avtomatik yoxlama. Hamısı pulsuzdur.

## İş qaydası
1. `bash scripts/setup.sh` — konteynerdə bir dəfə (təkrarı təhlükəsizdir).
2. Müştərinin rəng və qaydalarını oxu (`instagram-clients/<müştəri>/`, `python -m montaj.agency dna brief`). Başqa müştərinin rəngini, fotosunu, səhnə kombinasiyasını köçürmə.
3. Config-i `instagram-clients/<müştəri>/grid.json`-da yaz (git-ə düşmür). Nümunə: `example.json`.
4. Qaralama: `python3 scripts/grid.py config.json --out DIR --quick` (səhnə ~10 san). **grid.jpg-yə bax**, sonra dəyiş.
5. Təsdiqdən sonra `--final`. Uzun çəkir (səhnə ~1–3 dəq): arxa fonda işlət. Hazır səhnə təkrar render olunmur; səhnə kodu dəyişibsə `--force`.
6. «YOXLAMA: hamısı keçdi» olmadan göndərmə. Yoxlama kənara çıxan, gridin kəsdiyi, üst-üstə düşən, üzə düşən, kiçik və kontrastı zəif yazını tutur. Zövqü yoxlamır, ona gözlə bax.

## Post növləri
| `type` | sahələr |
|---|---|
| `scene` | `scene`, `title`, `sub`, `pill`, `note` (əl yazısı; yeri `note_x`), `tone:"dark"`, `fade:[a,b]` (yuxarıdan örtük), `dim`, `chalk:{text,x,y,w,size,rot}` (lövhə yazısı; yoxlama bunu tutmur, gözlə bax) |
| `portrait` | `photo`, `name` (imza), `role`, `shape: left/right/blob/none`, `base` |
| `quote` | `photo`, `title` (sitat), `shape`, `place:[x,y,miqyas]` |
| `photo` | `photo`, `place`, `title` — real kadr |
| `number` | `title` (böyük rəqəm), `sub`, `foot` |

`photos`: `cut` (fonsuz, 1080 enində), `image` (tam kadr), `face:[x,y]` üzün mərkəzi.

## Səhnələr
Açıq: `perde` pəncərə · `vereq` imtahan vərəqi · `onlayn` noutbuk · `kub` hərfli kublar · `teyyare` kağız təyyarə · `sohbet` danışıq buludu · `lovhe` lövhə · `kreslo` iki kreslo · `defter` · `sinif` · `kitab2` açıq kitab · `kitab`, `imtahan` kitab yığını · `sertifikat` · `masa` · `usaq`
Tünd: `qum` qum saatı (şərab) · `saat` (göy) · `dalagir` parta, stul, ördək (göy) · `meqafon` (şərab)

Yeni səhnə: `scenes.py`-da funksiya + `SC` siyahısı. Real model: `python3 scripts/assets.py search lamp`, sonra səhnədə `asset('desk_lamp_arm_01', x, y, z, rz)`. Vahid 10 sm. Yuxarı üçdə biri başlıq üçün boş saxla. 3D rənglər `palette3d` ilə dəyişir (navy, wine, wine_wall, navy_wall, cream, wall, desk).

## Zövq qaydaları
- Hər əşya videonun mənasını göstərsin (səbr → qum saatı). Eyni əşya gridə iki dəfə düşməsin; kitab ən çoxu bir coverdə.
- Tünd və açıq növbələşsin, 12 postda 3–4 insan üzü olsun, bir sətirdə iki portret olmasın.
- Başlıq videodakı real sözdən və ya fikirdən gəlsin, 2–3 sətir. Uydurma rəqəm və vəd yox.
- İnsan yalnız real fotodur: üzünü, bədənini dəyişmə; yalnız fon və ümumi rəng tonu.
- Rəsmi loqo və gerb (Cambridge və s.) qoyma.
- Müştəri fotosunu, config-ini və hazır coverləri git-ə əlavə etmə.
