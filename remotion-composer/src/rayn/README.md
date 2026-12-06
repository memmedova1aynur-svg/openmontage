# RAYN AGENCY — "Tezliklə" Reels

1080×1920 · 30 fps · 6.8 s · H.264. Composition id: `RaynTezlikle`.

## Dəyişmək üçün
Hər şey `src/rayn/config.ts` faylındadır:
- **Rənglər** — `colors` (black / orange / ivory)
- **Mətn** — `text.headline`, `text.fontSize`, `text.showDash`
- **Vaxt** — `timing` (saniyə ilə): `contact` = klaketin bağlandığı an, `beamArrive`, `logoIn`, `headlineIn`, `duration`
- **Loqo yeri / ölçüsü** — `logo.top`, `logo.width`
- **Klaket** — `clapper.openAngle`, `clapper.scale`, `clapper.hinge`

## Loqo
`public/rayn/logo.svg` — rəsmi SVG-ni bu faylın yerinə qoyun. Qara hərflər avtomatik
fil dişinə çevrilir, narıncı hissələr saxlanılır. R-nin narıncı diaqonalına `id="r-beam"`,
AGENCY qrupuna `id="agency"` verin; sonra `logo.beamCenter` və `logo.beamAngleDeg`
dəyərlərini yeni SVG-yə uyğunlaşdırın (şüa məhz bu xətt boyunca uçub gəlir).

## Səs
Səs tam sintez olunur (lisenziyasız). Vaxtı dəyişəndən sonra yenidən yaradın:
```
cd remotion-composer
python3 scripts/rayn_audio.py <contact> <beamArrive> <duration>   # məs. 1.7 2.7 6.8
```

## Render
```
cd remotion-composer
npx remotion studio                       # canlı baxış və prop redaktəsi
npx remotion render RaynTezlikle out/rayn_raw.mp4 --codec=h264 --crf=16 --pixel-format=yuv420p
# Instagram üçün son fayl (yuv420p, klaket səsi kadrla dəqiq):
ffmpeg -i out/rayn_raw.mp4 -i public/rayn/rayn_tezlikle_audio.wav -map 0:v -map 1:a \
  -vf "scale=in_range=pc:out_range=tv,format=yuv420p" -c:v libx264 -crf 18 -preset slow \
  -c:a aac -b:a 192k -shortest -movflags +faststart RAYN_Tezlikle_Reels.mp4
```
