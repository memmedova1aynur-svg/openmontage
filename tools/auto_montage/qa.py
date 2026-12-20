"""Avtomatik yoxlama: ASR ilə ssenarini müqayisə (itən söz / artıq söz: aha, a, ım), kəsim nöqtələrində enerji."""
import sys, json, re, subprocess, numpy as np, difflib
from faster_whisper import WhisperModel
def norm(t): return [w for w in re.sub(r"[^\wəıöüçşğ' -]", ' ', t.lower().replace('-', ' ')).split() if w]
def asr(wav):
    m = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8', cpu_threads=4)
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout, np.float32)
    seg, _ = m.transcribe(x, language='az', beam_size=5, word_timestamps=True, vad_filter=False, initial_prompt='Aha, hə, ım.')
    return [(w.word.strip(), w.start, w.end) for s in seg for w in s.words]
def compare(script, wav):
    import align as A
    hyp = asr(wav); H = norm(' '.join(h[0] for h in hyp)); R = norm(' '.join(A.spoken(w) for w in script.split()))
    sm = difflib.SequenceMatcher(None, R, H, autojunk=False); issues = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal': continue
        rr, hh = ' '.join(R[i1:i2]), ' '.join(H[j1:j2])
        if op == 'replace' and difflib.SequenceMatcher(None, rr, hh).ratio() > 0.6: continue   # kiçik ASR yazılış fərqi
        issues.append({'op': op, 'script': rr, 'heard': hh})
    return issues, hyp
if __name__ == '__main__':
    script, wav = sys.argv[1], sys.argv[2]
    iss, hyp = compare(open(script).read() if script.endswith('.txt') else script, wav)
    print('HEARD:', ' '.join(h[0] for h in hyp)); print('ISSUES:', iss if iss else 'yoxdur')
