# montaj.studio — İstifadə təlimatı (AGENCY 2027 Final Build)

Əmr (hamısı yalnız oxuma/yerli çıxış; heç nə paylaşmır, qapını açmır):
- `python -m montaj.studio bootstrap` — mövcud təsdiqlərdən müştəri profillərini `montaj/client_profiles/` altında qurur (uydurma yoxdur).
- `python -m montaj.studio profiles` / `gate "<müştəri>"` / `pending` — profil tamlığı, istehsalat qapısı, gözləyən qərarlar.
- `python -m montaj.studio.samples_demo <qovluq>` — sintetik tam istehsalat nümunəsi.

Kod ilə:
```python
from montaj.studio import pipeline, design, feed, scoring, bts, dept, mentor
job = pipeline.Job(root=..., folder_name="Müştəri — Çəkiliş DD.MM.YY", files=[...], mode="real")   # real: qapı bağlıdırsa DRY_RUN bloku
job.run(); job.resume()          # xətadan sonra qaldığı mərhələdən
```
Mərhələlər: identify → classify → transcribe → clean → cut (montaj + 9:16 + təbii rəng) → subtitles (ASS, Azərbaycan hərfləri yoxlanır) → audio (musiqi yalnız verilərsə, SFX, −14 LUFS) → export → cover → caption (qaralama) → qc (100 bal) → archive.
Çıxış: `<kök>/<müştəri>/<iş>/…` və `archive/<iş>/{outputs,manifest.json}`.

QC: `AWAITING_HUMAN_REVIEW` = avtomatik yoxlamalar keçdi, insan baxışı (ton, hook aydınlığı, cover-brend uyğunluğu, caption tonu, tapşırıq uyğunluğu) yekun balı verir. 90+ təqdim, 80–89 düzəliş, <80 yenidən; fakt səhvi / məxfilik / yanlış müştəri = BLOK.
