---
name: grid-studio
description: Peşəkar Instagram grid və Reels cover istehsalı — Blender ilə 3D əşya səhnələri (Poly Haven, CC0), müştərinin öz fotosu, avtomatik başlıq ölçüsü və keyfiyyət yoxlaması; bir config-dən grid önizləməsi + 1080x1920 coverlər. "grid hazırla", "səhifənin görünüşü", "cover hazırla", "səhifə dizaynı", "feed", "daha peşəkar grid", "dizayner kimi", "reklam üslubunda cover" deyiləndə işlət.
---

# Grid Studio

Bir `config.json` → `grid.jpg` (3 sütun, 3:4) + hər post üçün ayrıca 1080x1920 cover + avtomatik yoxlama. Hamısı pulsuzdur.

## Art direktor rejimi (düz rəng blokları, serif vurğu: yalnız müştəri bu üslubu istəsə)
Şablon yox, hər cover ayrıca plakat kimi qurulur: `scripts/art.py` kitabxanası ilə `covers.py` yaz (istifadə qaydası faylın başındadır).
- **Bir cover, bir ideya:** mövzunu göstərən obyekt və ya arayüz: səbir → 1% batareya, onlayn dərs → zəng pəncərəsi, səviyyə → pilləkən, ailə → telefon bildirişləri, nəticə → nəhəng rəqəm.
- **İyerarxiya:** bir nəhəng söz (200–380 px, rəqəm 800+), qalanı kiçik (110–150). Qalın sans + serif kursiv vurğu.
- **Fon:** düz marka rəngi və 1–2 həndəsi blok. Bulanıq foto, insan ətrafında işıq halqası, hər sözdə dairə qoyma.
- **Ritm:** yan-yana və alt-alta eyni rəng gəlməsin; insanlı, əşyalı, sırf yazılı coverlər növbələşsin; çərçivə, tağ, böyük plan kimi kompozisiyalar təkrarlanmasın.
- **Yoxlama gözlə aparılır:** üz və başlıq örtülmür, söz kənara çıxmır, «ə, ı, ğ, ş» eyni şriftdədir, 9:16-nın aşağı hissəsində ayaq görünmür.
`designer.py` rəng düzülüşünü ölçmək və tez variantlar üçün qalır.

## Dizayner rejimi (avtomatik variantlar)
Qrafik dizayner kimi işlə: konsept → variantlar → ölçü → seçim → öz gözünlə tənqid → düzəliş.
1. **Nümunəni oxu.** İstifadəçinin bəyəndiyi şəkil varsa, ona yaxından bax: insan ölçüsü, şrift, rəng dünyası, başlığın yeri, köməkçi elementlər. `designer.py measure grid.jpg --reference nümunə.png` rəng payını, ritmi, balansı ölçür.
2. **Hər post üçün konsept.** Mövzunu bir baxışda deyən bir fikir tap: emosiya (başını tutur), əşya (qum saatı), dialoq (buludlar). Mənasız bəzək qoyma.
3. **Emosiyalı kadr seç.** Çəkiliş videosundan kontakt vərəqi çıxar (ffmpeg `fps`+`tile`), mövzuya uyğun mimika və əl hərəkəti tap, ətrafında ən kəskin kadrı götür. Gözü yumulu, ağzı əyilmiş kadr olmaz.
4. **Kəs:** `python3 scripts/cutout.py kadr.png --out DIR` (lokal, ~10 san/foto, 8+ GB yaddaş: eyni vaxtda render işlətmə).
5. **brief.json yaz** və işlət: `python3 scripts/designer.py brief.json --out DIR`. Hər postu bir neçə rəngdə/kompozisiyada qurur, oxunaqlıq, telefon ölçüsü, boşluq, tarazlıq ölçür, sonra on minlərlə düzülüşdən ən yaxşısını seçir → `top1.jpg`, `final.json`, `hesabat.json`.
6. **Art direktor baxışı (məcburi).** top1.jpg-yə bax və tənqid et: əşya buludun altında qalıb? kadr kəsikdir? başlıqlar hamısında eyni yerdədir? üz tutqundur? Bal estetikanı ölçmür; brief-i düzəldib təkrar et (adətən 2–3 dövrə).
7. **Final:** `python3 scripts/grid.py DIR/final.json --out DIR/son --final`.

Brief: `style:"people"` (insan üzlü səhifə), `target:[göy,şərab,açıq,digər]` və ya `reference`, `photos`, `posts`. Postda `first:true` birinci xanaya bağlayır, `worlds:["wine","navy","cream"]` rəng seçimini dizaynerə verir, `options:[…]` alternativlərdir. Paylaşım sırası sabitdirsə `--fixed-order`.

### `collage` — reklam üslubu
Böyük insan, bir rəngli bulanıq fon, qalın başlıq, əllə çəkilmiş dairə, uçan kartlar.
`world`, `world_colors`, `photo`, `place:[üzün x, y, miqyas]` (≈1.6), `back` (səhnə adı və ya foto; fonda insan silueti olmasın; hər coverdə mövzuya uyğun başqa fon: `sinif`, `perde`, `onlayn`, `kreslo`, `otaq`), `blur` (7–13), `back_opacity`, `fade:[y0,y1]` (aşağını tam örtür: ayaq/çəkmə görünməsin; 9:16-da 3:4-dən aşağı hissəyə də bax), `title` (`\n` ilə), `ring` (dairəyə alınan söz; `mark:"line"` ilə alt xətt; dairə 12 coverin 3–4-ündə), `sizes:[…]` (hər sətrin ölçüsü: əsas söz 200–270, qalanı ~120), `gaps:[…]` (sətir arası əlavə boşluq, dairə qonşu sözə dəyməsin), `glow`, `raw` (öz HTML elementin: batareya, zəng düymələri, bildirişlər), `accent_lines`, `front:true`+`top` (yazı aşağıda, insanın önündə), `sticker:{text,x,y,rot,size}`, `cards:[…]`:
danışıq buludu `{text,x,y,rot,tail:"l|r",icon:"x|ok",size}` · fonsuz 3D əşya `{prop:"qum|saat|ordek|alma|kub|lovhe|dalagir",x,y,w,rot}` · ox `{arrow:1,x,y,w}` · foto `{photo,x,y,w,h}`.
Qayda: 12 postda 2–3 əşyalı (insansız), 3–4 `front` (başlıq aşağıda) cover olsun, 1–2 başlıq sola düzülsün (`align:"left"`), üz iri olsun (miqyas 1.7–1.95). Saç və ya əşya başlığın hərfini örtməsin: yoxlama bunu tutmur, gözlə bax. Buludlar üzü örtməsin. Uydurma nəticə, rəqəm, tanınmış loqo və təsdiq nişanı qoyma.

## Birbaşa config ilə iş qaydası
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
