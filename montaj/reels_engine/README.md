# reels_engine — danışan-baş reels montaj mühərriki

Kameraya danışan bir nəfərin şaquli (1080×1920) videosunu reklam/maarif reels-inə çevirən skriptlər. Bir müştəri layihəsində hazırlanıb və təsdiqlənib; müştəri adı və şəxsi məlumat burada yoxdur.

## Tələblər

- `montaj` session layihəsi (`python -m montaj.session new ...`) — `~/montaj-data/projects/$MONTAJ_PID/` altında `analysis/<media>.json` (söz-söz vaxtlar), `storyboard_draft.json` (framefix), `media/originals/<media>.mp4`.
- `MONTAJ_PID` mühit dəyişəni = layihə id-si.
- ffmpeg, Node + Playwright Chromium (`gen.js` şəffaf PNG qrafika), PIL, numpy; B-roll PiP üçün mediapipe.
- Musiqi: `montaj.session music` (M1/M2) və ya Mixkit kids bölməsi: `https://assets.mixkit.co/music/<id>/<id>.mp3` (işlədilən: 840 "Jumping Around", 91) → `music_kids_840.mp3`, `music_kids_91.mp3` adı ilə bu qovluğa.
- Stok B-roll: `montaj.session stock` 360p yükləyir — keyfiyyət üçün eyni id-nin 720p/1080p versiyasını `/tmp/hd/<id>-720.mp4` kimi qoy (`build_gen.py` avtomatik götürür).

## İşlətmə

```bash
cd montaj/reels_engine
export MONTAJ_PID=<layihə-id>
python3 build_gen.py <konfiq> info            # kəsimlər, müddət, cue sayı
python3 build_gen.py <konfiq> stills 1 8 16   # sb/gen_<konfiq>.jpg yoxlama kadrları
python3 build_gen.py <konfiq> out.mp4         # render
```

Konfiqlər `gen_cfg.py`-dadır (`vid`, `fixes` ASR söz düzəlişləri, `nocap`, `emph`, `concept`, `music`, `crop`, `boost`, `aud`, `wind`, `card`, `crf` ...). Reklam üçün ayrıca `build_ad.py` (müəllimin lövhəsi konsepti).

Instagram üçün ixrac (master çox böyük olur):

```bash
ffmpeg -i out.mp4 -c:v libx264 -preset slow -crf 20 -maxrate 9M -bufsize 18M -profile:v high -level 4.1 \
  -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -ar 44100 -movflags +faststart out_ig.mp4
```

## Konseptlər (`concept`)

| ad | nə edir |
|---|---|
| `natural` | sadə, təbii söhbət; `card=True` → krem kart altyazı; `crop=(Z,Y0)` kadr düzəlişi |
| `bright` | başlıqsız açılış, sarı fəsil etiketləri (pill), pop/whoosh SFX, bold altyazı |
| `compare` | sağda müqayisə panelləri, qırmızı X, pop/scribble SFX |
| `journey` | yuxarıda 5 stansiyalı yol zolağı, keçiddə chime |
| `broll` | cümləyə uyğun ~2 s stok klip (`win`), `nopip=True`; landşaft klip tam eni ilə + bulanıq fon |
| `notebook`, `cinema` | ilkin variantlar (müştəri bəyənmədi; saxlanılıb) |

## Təsdiqlənmiş üslub qaydaları

- Xam video güzgü ilə çəkilibsə → `hflip` (hamısında var).
- Rəng: təbii; yalnız yüngül kəskinləşdirmə. Doyğunluq/vibrance artırmaq, tünd başlıq, vinyetka, dən — bəyənilmədi.
- Keyfiyyət: `boost="hqdn3d=1.6:1.3:3:3,unsharp=7:7:0.9:5:5:0.0,unsharp=3:3:0.45:3:3:0.0"`, `crf=12–16`.
- Səs: enerji ilə fasilə kəsimi, highpass + afftdn, kompressor, loudnorm −14 LUFS / TP −1.5; külək üçün `aud` (highpass 170, ikiqat afftdn, gate) + `wind` json (300 Hz altı zolaq ~80% azaldılır).
- Musiqi −21 dB, sidechain ducking; dinamik kids musiqisi.
- Altyazı üzə/ağıza toxunmur, aşağıda; ikon/ox başa, saça, gözə toxunmur.
- Kadr: ümumi böyütmə ≤ ~1.2× (1.4× "çox yaxın" sayıldı).
