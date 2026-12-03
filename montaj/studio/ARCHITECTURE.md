# Arxitektura

```
Drive material → pipeline.Job ──► profile (Creative Master Profile) ◄── client_memory/registry (köç: bootstrap)
   identify: qovluq adı → müştəri (dna.known_names/readiness) ; elan olunan client_id ilə uyğunsuzluq = BLOK
   gate: readiness.check + profile.production_gate + queue.can_enable() (real rejim; qapı bağlıdır → DRY_RUN)
   dedup: processed.json (client_id:md5) ; resume: job.json mərhələ statusları ; orijinal sha256 əvvəl/sonra
   outputs → design (cover) → scoring (100 bal) → archive/manifest
design  : Pillow, Inter/DejaVu, glif yoxlaması, kontrast ≥4.5, 1080×1350 / 1080×1920
feed    : 3×3 / 3×4 / 3×6 ; real kafel vs KONSEPT (ştrixli) ; uyğunluq yalnız mövcud paylaşım varsa
bts     : namizəd (səs partlayışı + transkript) → ham kəsik (-c copy) ; razılıq UNVERIFIED → paylaşım/ötürmə yoxdur
dept    : vahid qeyd v1.0 (5 şöbə) → lokal outbox / Drive _exchange ; chatgpt_side_verified=False
mentor  : ağ siyahı + redaksiya yoxlaması ; mentor_access.json grants=[] ; e-poçt/icazə yoxdur
pending : 6 sabit qərar + avtomatik DNA boşluqları ; layihəni dayandırmır
```
Qoruyucu testlər: `tests/montaj/test_studio.py` (studio registry-yazan funksiyaları çağırmır, qapını açmır).
Xidmət/paket/qiymət/kvota qaydaları (300/500/750) `montaj/agency/services.py` və service_registry.json-da qalır; studio onlara YAZMIR.
