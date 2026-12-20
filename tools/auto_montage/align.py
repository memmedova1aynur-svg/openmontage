"""Söz-dəqiqliyində uyğunlaşdırma: ssenari mətni + səs -> hər sözün dəqiq başlanğıc/son vaxtı (MMS CTC forced alignment)."""
import re, subprocess, numpy as np, torch
from ctc_forced_aligner import load_alignment_model, generate_emissions, preprocess_text, get_alignments, get_spans, postprocess_results
_M = {}
ONES = ['', 'bir', 'iki', 'üç', 'dörd', 'beş', 'altı', 'yeddi', 'səkkiz', 'doqquz']
TENS = ['', 'on', 'iyirmi', 'otuz', 'qırx', 'əlli', 'altmış', 'yetmiş', 'səksən', 'doxsan']
def num_az(n):
    n = int(n)
    if n == 0: return 'sıfır'
    out = []
    if n >= 1000: out += ([] if n // 1000 == 1 else [num_az(n // 1000)]) + ['min']; n %= 1000
    if n >= 100: out += ([] if n // 100 == 1 else [ONES[n // 100]]) + ['yüz']; n %= 100
    if n >= 10: out.append(TENS[n // 10]); n %= 10
    if n: out.append(ONES[n])
    return ' '.join(out)
def spoken(word):
    return re.sub(r'\d+', lambda m: ' ' + num_az(m.group()) + ' ', word).strip()
def model():
    if not _M:
        torch.set_num_threads(4)
        _M['m'], _M['t'] = load_alignment_model('cpu', dtype=torch.float32)
    return _M['m'], _M['t']
def load(src, a, b, sr=16000):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', src, '-t', f'{b - a:.3f}', '-vn', '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def align(src, a, b, text):
    """qaytarır: [{'w': orijinal söz, 's': mütləq vaxt, 'e': mütləq vaxt, 'score'}]"""
    m, tok = model()
    x = load(src, a, b)
    em, stride = generate_emissions(m, torch.from_numpy(x), batch_size=4)
    words = text.split()
    sp = [spoken(w) for w in words]
    ts, txt = preprocess_text(' '.join(sp), romanize=True, language='aze')
    seg, sc, blank = get_alignments(em, ts, tok)
    spans = get_spans(ts, seg, blank)
    res = postprocess_results(txt, spans, stride, sc)
    # rəqəm bir neçə söz ola bilər: orijinal sözlərə geri yığ
    out = []; i = 0
    for w, s_ in zip(words, sp):
        k = len(s_.split()); grp = res[i:i + k]; i += k
        out.append({'w': w, 's': a + grp[0]['start'], 'e': a + grp[-1]['end'], 'score': float(np.mean([g.get('score', 0) for g in grp]))})
    return out
