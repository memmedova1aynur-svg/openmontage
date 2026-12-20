"""PANNs (Cnn14, AudioSet 527 sinif) — kəsilən səsli hissələrin NƏ olduğunu müəyyən edir.

Məqsəd: autopilot sözlər arasında səsli hissə tapıb çıxaranda, bunun doldurucu/nəfəs/öskürək olduğunu,
yoxsa itirilmiş REAL söz (Speech, uzun) olduğunu bilmək. Real söz ehtimalı varsa çıxarılmır, istifadəçiyə bildirilir.
Qeyd: 0,3 s-dən qısa aralıqlarda nəticə etibarsızdır (reliable=False).
Çəki: ~/panns_data/Cnn14_mAP=0.431.pth (huggingface.co/thelou1s/panns-inference).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

CKPT = Path.home() / "panns_data" / "Cnn14_mAP=0.431.pth"
NONSPEECH = {"Breathing", "Cough", "Throat clearing", "Sniff", "Gasp", "Sigh", "Hiccup", "Burping, eructation", "Snoring", "Pant",
             "Humming", "Hum", "Groan", "Moan", "Whimper", "Silence", "White noise", "Noise", "Static", "Inside, small room"}
_model = None


def _get():
    global _model
    if _model is None:
        from panns_inference import AudioTagging

        _model = AudioTagging(checkpoint_path=str(CKPT), device="cpu")
    return _model


def classify_runs(audio16k: np.ndarray, runs: list[tuple[float, float]]) -> list[dict[str, Any]]:
    """Hər (t0,t1) aralığı üçün top siniflər. Aralıq tək başına (yanındakı nitq olmadan) 1 s-ə sıfırla doldurulur."""
    if not runs:
        return []
    import librosa
    from panns_inference import labels

    m = _get()
    batch = []
    for a, b in runs:
        seg = audio16k[int(a * 16000): int(b * 16000)]
        seg = librosa.resample(seg, orig_sr=16000, target_sr=32000)
        if len(seg) == 0:
            seg = np.zeros(1600, dtype=np.float32)
        seg = np.tile(seg, int(np.ceil(32000 / len(seg))))[:32000]   # sıfırla doldurmaq yox, təkrarla (Cnn14 ≥1 s istəyir)
        batch.append(seg.astype(np.float32))
    cw, _ = m.inference(np.stack(batch))
    out = []
    for (a, b), p in zip(runs, cw):
        idx = np.argsort(p)[::-1][:3]
        top = [(labels[i], round(float(p[i]), 2)) for i in idx]
        speech = float(p[labels.index("Speech")])
        out.append({"t0": round(a, 2), "t1": round(b, 2), "top": top, "speech_p": round(speech, 2),
                    "maybe_word": speech > 0.6 and (b - a) >= 0.30, "reliable": (b - a) >= 0.30})
    return out
