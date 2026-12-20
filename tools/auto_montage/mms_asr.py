"""Meta MMS-1b-all nitq tanıma (Azərbaycan, latın). CTC model: eşitdiyini hərfbəhərf yazır, "a/ım/aha" kimi səsləri atmır.
Hər söz üçün vaxt da qaytarır (CTC çərçivələri 20 ms)."""
import subprocess, numpy as np, torch
from transformers import Wav2Vec2ForCTC, AutoProcessor
_M = {}
def model():
    if not _M:
        torch.set_num_threads(4)
        p = AutoProcessor.from_pretrained('facebook/mms-1b-all', target_lang='azj-script_latin')
        m = Wav2Vec2ForCTC.from_pretrained('facebook/mms-1b-all', target_lang='azj-script_latin', ignore_mismatched_sizes=True).eval()
        _M['p'], _M['m'] = p, m
    return _M['p'], _M['m']
def load(path, a=None, b=None):
    cmd = ['ffmpeg', '-v', 'error'] + (['-ss', f'{a:.3f}'] if a is not None else []) + ['-i', path] + (['-t', f'{b - a:.3f}'] if b is not None else []) + ['-vn', '-f', 'f32le', '-ac', '1', '-ar', '16000', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
def transcribe(path, a=None, b=None, chunk=20.0):
    """qaytarır: (mətn, [{'w','s','e'}]) — vaxtlar faylın/parçanın başlanğıcına görə"""
    p, m = model(); x = load(path, a, b); off = a or 0.0
    words, texts = [], []
    n = int(chunk * 16000)
    for c0 in range(0, len(x), n):
        seg = x[c0:c0 + n]
        if len(seg) < 4000: continue
        with torch.no_grad():
            lg = m(**p(seg, sampling_rate=16000, return_tensors='pt')).logits[0]
        ids = lg.argmax(-1).numpy(); voc = p.tokenizer.convert_ids_to_tokens(list(range(lg.shape[-1])))
        blank = p.tokenizer.pad_token_id; dt = len(seg) / 16000 / len(ids)
        cur, cs, ce, prev = '', None, None, -1
        for i, k in enumerate(ids):
            if k != prev and k != blank:
                ch = voc[k]
                if ch in ('|', ' '):
                    if cur: words.append({'w': cur, 's': round(off + c0 / 16000 + cs, 2), 'e': round(off + c0 / 16000 + ce, 2)}); cur = ''
                else:
                    if not cur: cs = i * dt
                    cur += ch; ce = (i + 1) * dt
            elif k == prev and k != blank and cur: ce = (i + 1) * dt
            prev = k
        if cur: words.append({'w': cur, 's': round(off + c0 / 16000 + cs, 2), 'e': round(off + c0 / 16000 + ce, 2)})
    return ' '.join(w['w'] for w in words), words
