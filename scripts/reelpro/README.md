# reelpro — avtomatik danışan-baş (talking head) reel montajı

Pulsuz, lokal, CPU-da işləyir. Hər videoda təkrarlanan əl düzəlişlərini avtomatlaşdırır.

| Problem | Həll |
|---|---|
| Arxa fon səsi (kafe, kondisioner, uğultu) | DeepFilterNet3 ilə səs əvvəlcə təmizlənir; bütün ölçmələr təmiz səs üzərində aparılır |
| Sözlərin sonu kəsilir | Nitq Silero VAD (neyron şəbəkə) ilə tapılır, hər kəsimin sonu səs həqiqətən sönənə qədər (maks. 0.4 s) uzadılır, üstəlik 90 ms ehtiyat |
| Kəsim sözün içinə düşür | Meta MMS (mms-300m forced aligner) skriptin hər sözünün başlanğıc/sonunu səsdə tapır; söz kəsim nöqtəsindən 60 ms-dən az əvvəl bitirsə, kəsim avtomatik uzadılır. Altyazı vaxtları da MMS-dən götürülür |
| ııı, əəə, hmm | Whisper transkriptindən tapılıb kəsilir |
| Kadraj | MediaPipe üz nöqtələri (göz xətti, çənə, üz ölçüsü); yalnız lazım olanda, maks. 1.12x yaxınlaşdırma |
| Altyazı ölçüsü/yeri hər dəfə fərqli | Bütün videolarda eyni ölçü (74), maks. 2 sətir, 22 simvol/sətir; yer çənədən ölçülür (sinənin yuxarısı), 0.66–0.80 zolağında |
| Səhv yoxlanmır | Render-dən sonra özü yoxlayır: sonu hələ səsli olan kəsimlər + skriptdən eşidilməyən sözlər `report.json`-a yazılır |

## Quraşdırma

```bash
pip install deepfilternet silero-vad mediapipe faster-whisper transformers
# Meta MMS modelləri Hugging Face-dən avtomatik yüklənir: MahmoudAshraf/mms-300m-1130-forced-aligner
# üz modeli (bir dəfə):
curl -o ~/montaj-data/models/face_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
```
Şrift: `~/montaj-data/fonts` (Montserrat SemiBold).

## İstifadə

```bash
python3 -I scripts/reelpro/reelpro.py plan   cfg.json   # təmizləmə + kəsimlər + transkript
python3 -I scripts/reelpro/reelpro.py render cfg.json   # altyazı + kadraj + render + yoxlama
```

`cfg.json`:
```json
{"src": "/path/video.mov", "segs": [[204.5, 214.0], [219.4, 245.5]],
 "text": "Danışılan mətn, düzəldilmiş yazılışla.", "title": "Başlıq",
 "music": ["calm/track.mp3", 15], "musicdir": "/path/music", "out": "/path/out.mp4",
 "framing": "auto", "maxzoom": 1.12, "lufs": -15, "drop": [[230.1, 231.0]]}
```
`segs` — kobud seçim (hansı dubl, hansı cümlələr); qalanını alət edir.
`framing: "none"` — kadraja toxunmur.
