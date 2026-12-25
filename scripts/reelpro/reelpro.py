"""reelpro: automatic talking-head reel editor (free, local, CPU).

What it fixes compared with plain energy cutting:
  * Background noise (cafe, AC, hum) is removed with DeepFilterNet before anything else,
    so pauses are real silence and cut points are measured on clean speech.
  * Speech is found with Silero VAD (neural), not a loudness threshold.
  * Word tails are protected: every cut end is pushed forward until the clean signal has
    actually decayed (final consonants such as -q, -k, -t, -r survive), then padded.
  * Fillers (ııı, əəə, hmm ...) transcribed by Whisper are cut out.
  * Framing is decided from MediaPipe face landmarks (eye line, face size), conservatively.
  * Subtitles: one fixed size for every video, max 2 lines, chunked by characters, and placed
    on the upper chest from the measured chin position, clamped to a safe band.
  * Self-check: after rendering it transcribes the result and lists script words that are
    missing, plus any cut whose last 40 ms is still loud.

usage:
  python3 -I reelpro.py plan   cfg.json      # denoise + VAD + cut list + transcript of the cut
  python3 -I reelpro.py render cfg.json      # subtitles, framing, render, self-check
cfg keys: src, segs [[a,b],..] (rough source seconds), text (spoken script, corrected),
          title (optional, \\N for line break), music [file, offset] | null, out,
          framing "auto"|"none" (default auto), maxzoom (default 1.12), lufs (default -15),
          drop [[a,b],..] extra source ranges to remove, workdir (default: next to cfg)
"""
import sys, os, json, re, subprocess, difflib, unicodedata, types
import numpy as np

MODE, CF = sys.argv[1], sys.argv[2]
C = json.load(open(CF))
WD = C.get('workdir') or os.path.join(os.path.dirname(os.path.abspath(CF)), 'reelpro_' + os.path.splitext(os.path.basename(CF))[0])
os.makedirs(WD, exist_ok=True)
SRC = C['src']; W, H, FPS = 1080, 1920, 30
PREVIEW = C.get('preview', False)  # 750x1334 fast draft for approval
OW, OH = (750, 1334) if PREVIEW else (W, H)
# optional top crop (fraction of the 9:16 frame removed from the TOP only, bottom untouched)
CT = float(C.get('crop_top', 0.0))
H2 = int(round(H * (1 - CT))) // 2 * 2; OH2 = int(round(OH * (1 - CT))) // 2 * 2
GRADE = (C['grade'] + ',') if C.get('grade') else ''  # optional ffmpeg colour/sharpness filter chain, applied before scaling
SUBPOS = C.get('sub_pos', 'chest')  # 'chest' (under the chin) or 'wall' (free space above the head)
DATA = os.path.expanduser('~/montaj-data')
SR = 48000

def run(c, **k): return subprocess.run(c, check=True, **k)
def log(*a): print('[reelpro]', *a, flush=True)

def read_audio(path, sr, ss=None, t=None, mono=True):
    cmd = ['ffmpeg', '-v', 'error']
    if ss is not None: cmd += ['-ss', f'{ss:.4f}']
    if t is not None: cmd += ['-t', f'{t:.4f}']
    cmd += ['-i', path, '-map', '0:a:0', '-ac', '1' if mono else '2', '-ar', str(sr), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()

def write_wav(path, x, sr):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-c:a', 'pcm_s16le', path], stdin=subprocess.PIPE)
    p.communicate(np.clip(x, -1, 1).astype(np.float32).tobytes())

def db10(x, sr):  # 10 ms RMS in dBFS
    n = sr // 100; m = len(x) // n
    return 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-7)

# ---------------------------------------------------------------- denoise
def denoiser():
    m = types.ModuleType('torchaudio.backend'); c = types.ModuleType('torchaudio.backend.common')
    class AudioMetaData: pass
    c.AudioMetaData = AudioMetaData; m.common = c
    sys.modules.setdefault('torchaudio.backend', m); sys.modules.setdefault('torchaudio.backend.common', c)
    from df.enhance import enhance, init_df
    model, st, _ = init_df(log_level='ERROR')
    import torch
    def f(x):
        y = enhance(model, st, torch.from_numpy(x)[None], atten_lim_db=C.get('atten_db', 40))
        return y[0].numpy()
    return f

# ---------------------------------------------------------------- plan
def plan():
    import torch
    from silero_vad import load_silero_vad, get_speech_timestamps
    vad = load_silero_vad(); dn = denoiser()
    PAD_HEAD, PAD_TAIL = C.get('pad', [0.03, 0.06])
    keep = []
    for si, (s0, s1) in enumerate(C['segs']):
        TAILX = 0.45  # rough segment ends are hand-picked: allow the last word to finish past them
        x = read_audio(SRC, SR, s0, s1 - s0 + TAILX)
        y = dn(x)
        write_wav(f'{WD}/seg{si}.wav', y, SR)
        y16 = y[::3].copy()
        ts = get_speech_timestamps(torch.from_numpy(y16), vad, sampling_rate=16000, threshold=C.get('vad_th', 0.45),
                                   min_silence_duration_ms=C.get('min_sil_ms', 80), min_speech_duration_ms=120, speech_pad_ms=0)
        e = db10(y, SR); sp = np.percentile(e, 90); floor = max(np.percentile(e, 10), sp - 60)
        thr = floor + 0.35 * (sp - floor)  # "still audible" level on clean audio
        regs = []
        for t in ts:
            a, b = t['start'] / 16000, t['end'] / 16000
            if a >= s1 - s0 - 0.03: continue  # speech that starts after the chosen end is not ours
            b = min(b, s1 - s0)
            # tail protection: walk forward while clean signal is still above threshold (max 0.4 s)
            k = int(b * 100)
            cap = 0.15 if b >= s1 - s0 - 0.01 else 0.40  # past a hand-picked end only a word tail, never a new word
            while k < len(e) - 1 and e[k] > thr and (k / 100 - b) < cap: k += 1
            if k / 100 - b < cap - 0.005: b = k / 100  # signal decayed: that was the tail
            elif b >= s1 - s0 - 0.01: b = s1 - s0     # still talking: a new word starts, stay at the chosen end
            k = int(a * 100)
            while k > 0 and e[k - 1] > thr and (a - k / 100) < 0.20: k -= 1
            a = k / 100
            # padding after the word stops where the next sound starts (never grabs the onset of a new word)
            pe = b; k = int(b * 100)
            while pe < b + PAD_TAIL and k < len(e) and e[k] < thr: k += 1; pe = k / 100
            ph = a; k = int(a * 100) - 1
            while ph > a - PAD_HEAD and k >= 0 and e[k] < thr: k -= 1; ph = (k + 1) / 100
            regs.append([max(0, ph), min(s1 - s0 + TAILX, pe)])
        # merge overlapping regions
        mg = []
        for a, b in regs:
            if mg and a - mg[-1][1] < C.get('min_gap', 0.04): mg[-1][1] = max(mg[-1][1], b)
            else: mg.append([a, b])
        # tight mode: also remove every quiet stretch INSIDE a region (breaths, clicks, 0.1-0.3 s hesitations).
        # cut only where the clean signal is below the audible threshold, keep 40 ms after / 20 ms before speech.
        SPLIT = C.get('split_gap', 0.09); tight = []
        for a, b in mg:
            t = a; k = int(a * 100); kb = min(int(b * 100), len(e))
            while k < kb:
                if e[k] < thr:
                    j = k
                    while j < kb and e[j] < thr: j += 1
                    q0, q1 = k / 100 + 0.04, j / 100 - 0.02
                    if j < kb and q1 - q0 >= SPLIT - 0.06 and (j - k) / 100 >= SPLIT and q0 > t:
                        tight.append([t, q0]); t = q1
                    k = j
                else: k += 1
            tight.append([t, b])
        mg = [r for r in tight if r[1] - r[0] > 0.06]
        for a, b in mg: keep.append([round(s0 + a, 3), round(s0 + b, 3), si])
    # explicit force-keep ranges (quiet word onsets/endings the energy gate misses): union into the same seg
    for f0, f1 in C.get('force', []):
        si = next((i for i, (s0, s1) in enumerate(C['segs']) if s0 <= f0 < s1), None)
        if si is None: continue
        keep.append([f0, f1, si]); keep.sort(key=lambda k: (k[2], k[0])); mk = []  # segs may be listed out of source order
        for k in keep:
            if mk and mk[-1][2] == k[2] and k[0] <= mk[-1][1] + 0.001: mk[-1][1] = max(mk[-1][1], k[1])
            else: mk.append(list(k))
        keep = mk
    # explicit drops
    for d0, d1 in C.get('drop', []):
        nk = []
        for a, b, si in keep:
            if d1 <= a or d0 >= b: nk.append([a, b, si]); continue
            if a < d0: nk.append([a, round(d0, 3), si])
            if d1 < b: nk.append([round(d1, 3), b, si])
        keep = nk
    keep = [k for k in keep if k[1] - k[0] > 0.12]
    json.dump(keep, open(f'{WD}/keep.json', 'w'))
    build_audio(keep); words = transcribe(f'{WD}/cut.wav', C.get('text'))
    # filler removal: map filler words back to source and drop them
    FILL = re.compile(r'^(ı+|ə+|e{2,}|a{2,}|h?m+|hı+|eh+|ıı+m*)$')
    acc = offsets(keep); fills = []
    for w in words:
        if FILL.match(norm(w['w'])):
            s, e2 = o2s(acc, w['s']), o2s(acc, w['e'])
            if s is not None and e2 is not None and e2 > s: fills.append((s - 0.02, e2 + 0.02)); log('filler', w['w'], round(s, 2))
    if fills:
        nk = []
        for a, b, si in keep:
            t = a
            for f0, f1 in sorted(fills):
                if a <= f0 < b and f0 > t: nk.append([t, round(f0, 3), si]); t = min(b, round(f1, 3))
            if b - t > 0.12: nk.append([t, b, si])
        keep = nk; json.dump(keep, open(f'{WD}/keep.json', 'w'))
        build_audio(keep); words = transcribe(f'{WD}/cut.wav', C.get('text'))
    if C.get('text') and C.get('mms', True):
        al = mms_align(f'{WD}/cut.wav', C['text'])
        if al:
            n = 0
            for _ in range(3):  # heal joints inside words, re-align, repeat until clean
                h = heal_inside_words(keep, al)
                if not h: break
                log('MMS: merged', h, 'cut(s) that fell inside a word'); n += h
                build_audio(keep); al = mms_align(f'{WD}/cut.wav', C['text'])
            n += protect_tails(keep, al)
            if n:
                log('MMS: extended', n, 'cut(s) that ended inside a word')
                json.dump(keep, open(f'{WD}/keep.json', 'w')); build_audio(keep)
                words = transcribe(f'{WD}/cut.wav', C.get('text')); al = mms_align(f'{WD}/cut.wav', C['text'])
            # micro-gaps (<100 ms) between pieces of continuous speech are not pauses: join them, no jump cut
            mk = []
            for k in keep:
                if mk and mk[-1][2] == k[2] and k[0] - mk[-1][1] < C.get('min_cut', 0.10) and \
                   not any(mk[-1][1] - 0.02 <= d0 and d1 <= k[0] + 0.02 for d0, d1 in C.get('drop', [])):
                    mk[-1][1] = k[1]
                else: mk.append(list(k))
            if len(mk) != len(keep):
                log('joined', len(keep) - len(mk), 'micro-gap(s)'); keep[:] = mk
                json.dump(keep, open(f'{WD}/keep.json', 'w')); build_audio(keep)
                words = transcribe(f'{WD}/cut.wav', C.get('text')); al = mms_align(f'{WD}/cut.wav', C['text'])
            json.dump(al, open(f'{WD}/align.json', 'w'))
    json.dump(words, open(f'{WD}/words.json', 'w'), ensure_ascii=False)
    L = sum(b - a for a, b, _ in keep)
    log('pieces', len(keep), 'length', round(L, 2), 'removed', round(sum(b - a for a, b in C['segs']) - L, 2))
    print(' '.join(w['w'] for w in words))

def offsets(keep):
    acc = []; o = 0
    for a, b, si in keep: acc.append((a, b, o)); o += b - a
    return acc

def o2s(acc, t):
    for a, b, o in acc:
        if o - 1e-6 <= t <= o + (b - a) + 1e-6: return a + t - o
    return None

def build_audio(keep):
    """clean speech for the kept pieces, 10 ms fades at every joint"""
    segs = {}
    out = []
    for a, b, si in keep:
        if si not in segs: segs[si] = read_audio(f'{WD}/seg{si}.wav', SR)
        s0 = C['segs'][si][0]; x = segs[si][int((a - s0) * SR):int((b - s0) * SR)].copy()
        n = int(0.010 * SR); r = np.linspace(0, 1, n, dtype=np.float32)
        if len(x) > 2 * n: x[:n] *= r; x[-n:] *= r[::-1]
        out.append(x)
    y = np.concatenate(out); write_wav(f'{WD}/cut.wav', y, SR)
    return y

_WM = None
def transcribe(path, prompt=None):
    global _WM
    from faster_whisper import WhisperModel
    if _WM is None: _WM = WhisperModel(C.get('whisper', 'large-v3-turbo'), device='cpu', compute_type='int8')
    x = read_audio(path, 16000)
    pr = (prompt or '') + ' ııı, əəə.'
    seg, _ = _WM.transcribe(x, language='az', word_timestamps=True, condition_on_previous_text=False, initial_prompt=pr)
    return [{'w': w.word.strip(), 's': round(w.start, 2), 'e': round(w.end, 2)} for s in seg for w in s.words]

def norm(s): return re.sub(r'[^\wəöüğıçş]', '', unicodedata.normalize('NFC', s.lower().replace('i̇', 'i')))

# ---------------------------------------------------------------- Meta MMS forced alignment
ROMAN = {'ə': 'e', 'ı': 'i', 'ş': 'sh', 'ç': 'ch', 'ğ': 'g', 'ö': 'o', 'ü': 'u', 'â': 'a', 'î': 'i', 'û': 'u'}
_AL = None
def mms_align(path, text):
    """word start/end for every token of the script, measured on the audio with Meta MMS (CTC forced alignment).
    tokens with no letters (numbers, dashes) get None."""
    global _AL
    import torch, torchaudio.functional as F
    from transformers import Wav2Vec2ForCTC
    from huggingface_hub import snapshot_download
    if _AL is None:
        p = snapshot_download('MahmoudAshraf/mms-300m-1130-forced-aligner', allow_patterns=['*.json', '*.txt', 'model.safetensors'])
        _AL = (Wav2Vec2ForCTC.from_pretrained(p).eval(), json.load(open(p + '/vocab.json')))
    model, vocab = _AL
    x = read_audio(path, 16000)
    x = (x - x.mean()) / (x.std() + 1e-7)
    em = []
    with torch.inference_mode():
        step = 16000 * 30
        for i in range(0, len(x), step):
            em.append(model(torch.from_numpy(x[i:i + step + 1600])[None]).logits[0][: (min(len(x), i + step) - i) // 320 + 1])
    lp = torch.log_softmax(torch.cat(em), -1)
    toks = text.split(); ids = []; owner = []
    for wi, t in enumerate(toks):
        r = ''.join(ROMAN.get(ch, ch) for ch in unicodedata.normalize('NFC', t.lower().replace('i̇', 'i')))
        r = [ch for ch in r if ch in vocab and ch not in ('<blank>', '<pad>', '</s>', '<unk>', "'")]
        for ch in r: ids.append(vocab[ch]); owner.append(wi)
    if not ids or len(ids) > lp.shape[0]: return None
    ali, sc = F.forced_align(lp[None], torch.tensor([ids], dtype=torch.int32), blank=0)
    spans = F.merge_tokens(ali[0], sc[0].exp())
    fr = 320 / 16000; out = [None] * len(toks)
    for k, s in enumerate(spans):
        w = owner[k]; a, b = s.start * fr, s.end * fr
        out[w] = [a, b] if out[w] is None else [out[w][0], b]
    return out

def heal_inside_words(keep, align):
    """a joint that falls inside an aligned word (e.g. the silent closure before t/k/p) is undone:
    the two pieces are merged back into one continuous piece of the source."""
    acc = offsets(keep); spans = [a for a in align if a]; merge = set()
    for i in range(len(acc) - 1):
        a, b, o = acc[i]; j = o + b - a
        if keep[i][2] != keep[i + 1][2]: continue
        if any(keep[i][1] - 0.02 <= d0 and d1 <= keep[i + 1][0] + 0.02 for d0, d1 in C.get('drop', [])): continue  # deliberate cut
        if any(ws + 0.02 < j < we - 0.02 for ws, we in spans): merge.add(i)
    if not merge: return 0
    nk = []
    for i, k in enumerate(keep):
        if nk and (i - 1) in merge: nk[-1][1] = k[1]
        else: nk.append(list(k))
    keep[:] = nk
    return len(merge)

def protect_tails(keep, align):
    """if an aligned word ends in the last 60 ms of a piece, the cut is probably inside the word: extend it."""
    acc = offsets(keep); changed = 0
    ends = sorted(e for (s, e) in [a for a in align if a])
    for i, (a, b, o) in enumerate(acc):
        pe = o + b - a
        hit = [e for e in ends if pe - 0.06 <= e <= pe + 0.02]
        if hit and i + 1 < len(keep):
            nb = b + 0.12
            for d0, d1 in C.get('drop', []):  # never extend into a deliberately removed range
                if d0 >= b - 0.02: nb = min(nb, d0)
            if keep[i + 1][2] != keep[i][2] or nb < keep[i + 1][0]:
                lim = C['segs'][keep[i][2]][1]  # the planner already handled tails past a hand-picked end
                if keep[i][1] >= lim - 0.005: continue
                keep[i][1] = round(min(nb, lim), 3); changed += 1
    return changed

# ---------------------------------------------------------------- framing
def face_stats(keep):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=f'{DATA}/models/face_landmarker.task'), num_faces=1))
    per = {}
    for a, b, si in keep:
        for t in np.arange(a + 0.2, b, 4.0):
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', SRC, '-frames:v', '1', '-vf', 'scale=540:960',
                                  '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            if len(raw) != 540 * 960 * 3: continue
            r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.frombuffer(raw, np.uint8).reshape(960, 540, 3).copy()))
            if not r.face_landmarks: continue
            p = r.face_landmarks[0]
            per.setdefault(si, []).append([(p[33].y + p[263].y) / 2, p[152].y, p[10].y, p[1].x])
    st = {si: np.median(np.array(v), 0).tolist() for si, v in per.items()}  # eye, chin, forehead, x
    allv = np.median(np.array(sum(per.values(), [])), 0).tolist() if per else [0.4, 0.5, 0.33, 0.5]
    return {si: st.get(si, allv) for si in range(len(C['segs']))}

def framing(fs, sw, sh):
    """returns per-segment crop box (w,h,x,y) in source px and face geometry in OUTPUT coords"""
    res = {}
    if C.get('framing') == 'zoom':
        # fixed closer shot straight to the final (top-cropped) frame: eyes at eye_to of the frame height
        z = float(C.get('zoom', 1.15)); et = float(C.get('eye_to', 0.40))
        for si, (eye, chin, fh, fx) in fs.items():
            cw = sw / z; ch = cw * OH2 / OW
            top = min(max(eye * sh - et * ch, 0), sh - ch); left = min(max(fx * sw - cw / 2, 0), sw - cw)
            o = lambda y: CT + (1 - CT) * (y * sh - top) / ch   # pre-top-crop coords, as the subtitle code expects
            res[si] = dict(box=(int(cw) // 2 * 2, int(ch) // 2 * 2, int(left), int(top)), zoom=round(z, 3), direct=True,
                           eye=o(eye), chin=o(chin), face=o(chin) - o(fh))
        return res
    for si, (eye, chin, fh, fx) in fs.items():
        z = 1.0
        if C.get('framing', 'auto') == 'auto':
            face = chin - fh
            # zoom in only when the face is small or the eyes sit low; never beyond maxzoom
            want = max(0.145 / max(face, 1e-3), 1.0) if face < 0.13 else 1.0
            if eye > 0.47: want = max(want, 1.06)
            z = float(min(want, C.get('maxzoom', 1.12)))
        ch = sh / z; cw = ch * W / H
        top = min(max(eye * sh - 0.40 * ch, 0), sh - ch); left = min(max(fx * sw - cw / 2, 0), sw - cw)
        o = lambda y: (y * sh - top) / ch
        res[si] = dict(box=(int(cw) // 2 * 2, int(ch) // 2 * 2, int(left), int(top)), zoom=round(z, 3),
                       eye=o(eye), chin=o(chin), face=o(chin) - o(fh))
    return res

# ---------------------------------------------------------------- shot changes
def split_for_shots(keep):
    """a shot that starts inside a long piece splits it (picture only, on a whole frame, so sound and sync are untouched)"""
    out = []
    for a, b, o in offsets(keep):
        si = next(k[2] for k in keep if k[0] == a and k[1] == b); p = a
        for t, _, _ in C['shots']:
            c = a + round((t - o) * FPS) / FPS
            if c - p > 0.3 and b - c > 0.3 and p < c < b: out.append([p, c, si]); p = c
        out.append([p, b, si])
    return out

def shot_plan(keep):
    """C['shots'] = [[cut_time, zoom_from, zoom_to], ...]: reframe on the nearest existing cut and push slowly inside each shot.
    Returns (zoom_from, zoom_to) for every kept piece, or None. Subtitles stay where framing() puts them."""
    if not C.get('shots'): return None
    acc = offsets(keep); L = acc[-1][2] + acc[-1][1] - acc[-1][0]; starts = [o for _, _, o in acc]
    sh = [(min(starts, key=lambda o: abs(o - t)), z0, z1) for t, z0, z1 in C['shots']]
    for (s, _, _), (t, _, _) in zip(sh, C['shots']):
        if abs(s - t) > 0.15: log(f'WARNING shot at {t} moved to the cut at {s:.2f}')
    res = []
    for a, b, o in acc:
        k = max((j for j in range(len(sh)) if sh[j][0] <= o + 1e-6), default=0)
        s0, z0, z1 = sh[k]; s1 = sh[k + 1][0] if k + 1 < len(sh) else L
        z = lambda t: z0 + (z1 - z0) * (t - s0) / max(s1 - s0, 1e-3)
        res.append((z(o), z(o + b - a)))
    return res

def shot_chain(zz, face, dur, sw, sh):
    """one sub-pixel resample from the top-cropped source to the output, so slow pushes do not jitter"""
    eye, _, _, fx = face; bh = int(sw * OH2 / OW) // 2 * 2; y0 = sh - bh; q = []
    for z in zz:
        w, h = sw / z, bh / z
        et = float(C.get('eye_to', 0.40)) + 0.15 * max(z - 1.15, 0)  # closer shots sit a little lower: room for the text above the head
        q.append((min(max(fx * sw - w / 2, 0), sw - w), min(max(eye * sh - y0 - et * h, 0), bh - h), w, h))
    n = max(round(dur * FPS), 1)
    e = [f"({p:.3f}+({r - p:.3f})*min(on/{n},1))" for p, r in zip(*q)]
    x, y, w, h = e
    return (f"crop={sw}:{bh}:0:{y0},{GRADE}perspective=x0='{x}':y0='{y}':x1='{x}+{w}':y1='{y}':x2='{x}':y2='{y}+{h}'"
            f":x3='{x}+{w}':y3='{y}+{h}':sense=source:interpolation=cubic:eval=frame,scale={OW}:{OH2}:flags=lanczos")

# ---------------------------------------------------------------- subtitles
FS = int(C.get('sub_size', 78))   # one size for every reel (1080x1920)
SUBFONT = C.get('sub_font', 'Montserrat Reel Bold')  # plain white, bold enough to stand out on a light wall
MAXC = 22        # characters per line
ENCLITIC = {'da', 'də', 'ki', 'isə'}                            # never start a caption or a line
PROCLITIC = {'və', 'bir', 'bu', 'o', 'ən', 'daha', 'çox', 'hər', 'heç', 'nə', 'yaxud'}  # never end a caption cut by length
def chunks(toks):
    out = []; cur = []
    def flush():
        nonlocal cur
        if cur: out.append(cur); cur = []
    for j, t in enumerate(toks):
        line = ' '.join(toks[k] for k in cur + [j])
        if cur and len(line) > MAXC * 2 - 4 and not (norm(t) in ENCLITIC and len(line) <= MAXC * 2 + 2):
            carry = []
            while len(cur) > 2 and toks[cur[-1]].lower() in PROCLITIC: carry.insert(0, cur.pop())
            flush(); cur = carry
        cur.append(j)
        if re.search(r'[.?!…]$', t) or (re.search(r'[,:;]$', t) and len(' '.join(toks[k] for k in cur)) >= MAXC * 0.8): flush()
    flush()
    # glue orphans (single short word) to the neighbour
    g = []
    for c in out:
        if g and len(c) == 1 and len(' '.join(toks[k] for k in g[-1] + c)) <= MAXC * 2 and not re.search(r'[.?!]$', toks[g[-1][-1]]): g[-1] += c
        else: g.append(c)
    return g

def two_lines(ws):
    s = ' '.join(ws)
    if len(s) <= MAXC: return s
    best = min(range(1, len(ws)), key=lambda i: abs(len(' '.join(ws[:i])) - len(' '.join(ws[i:])))
               + 8 * (norm(ws[i]) in ENCLITIC) + 4 * (ws[i - 1].lower() in PROCLITIC))
    return ' '.join(ws[:best]) + r'\N' + ' '.join(ws[best:])

def subtitles(keep, fr, words):
    acc = offsets(keep); L = acc[-1][2] + acc[-1][1] - acc[-1][0]
    toks = C['text'].split()
    A = [norm(w['w']) for w in words]; B = [norm(t) for t in toks]
    ts = [None] * len(B)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): ts[j1 + k] = (words[i1 + k]['s'], words[i1 + k]['e'])
        elif tag == 'replace':
            s0, e0 = words[i1]['s'], words[i2 - 1]['e']; n = j2 - j1
            for k in range(n): ts[j1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
    if os.path.exists(f'{WD}/align.json'):  # Meta MMS timing is exact for the script words; whisper only fills gaps
        al = json.load(open(f'{WD}/align.json')) or []
        if len(al) == len(B):
            for j, a in enumerate(al):
                if a and (ts[j] is None or abs(a[0] - ts[j][0]) < 1.0): ts[j] = tuple(a)
    for j in range(len(B)):
        if ts[j] is None:
            p = next((ts[k][1] for k in range(j - 1, -1, -1) if ts[k]), 0.0)
            q = next((ts[k][0] for k in range(j + 1, len(B)) if ts[k]), L)
            ts[j] = (p, max(p + 0.05, min(q, p + 0.3)))
    def seg_at(t):
        for a, b, o in acc:
            if t <= o + b - a: return next(si for (x, y, si) in keep if x == a and y == b)
        return keep[-1][2]
    def at(t):
        t = max(0, t); return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"
    ev = []; cs = chunks(toks)
    for n, c in enumerate(cs):
        s = ts[c[0]][0]; e = ts[c[-1]][1] + 0.15
        if n + 1 < len(cs): e = min(e + 0.25, ts[cs[n + 1][0]][0])
        g = fr[seg_at(s)]
        # centre of the text block on the upper chest: 1.5 face-heights under the chin, safe band 0.66..0.80
        if SUBPOS == 'wall':
            # top of head ~ half a face-height above the forehead landmark; text block centre 0.12 above it
            head_top = (g['chin'] - 1.5 * g['face'] - CT) / (1 - CT)
            if C.get('title'):  # title box sits at the very top; text goes between title and head
                cy = min(max(head_top - 0.09, 0.212), 0.30)
            else:
                cy = min(max(head_top - 0.12, 0.14), 0.24)
        else:
            cy = (min(max(g['chin'] + 1.5 * g['face'], 0.66), 0.80) - CT) / (1 - CT)
        cy = float(C.get('sub_y', cy))  # fixed height for the whole video (fraction of the output frame)
        ev.append((s, e, two_lines([toks[j] for j in c]), cy))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H2}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,{SUBFONT},{FS},&H00FFFFFF,&H00FFFFFF,&H50000000,&H78000000,0,0,0,0,100,100,0,0,1,1.8,2.5,5,90,90,0,1
Style: T,Montserrat Thin SemiBold,62,&H00222222,&H00222222,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,3,22,0,8,120,120,{int(H2 * (0.045 if SUBPOS == 'wall' else 0.10))},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    for s, e, t, cy in ev:
        if C.get('sub_shade'):  # soft dark glow behind the letters, for white text on a light wall (0..1 = strength)
            head += (f"Dialogue: 0,{at(s)},{at(e)},S,,0,0,0,,{{\\pos({W // 2},{int(cy * H2)})\\1a&HFF&\\shad0\\bord14\\blur16"
                     f"\\3c&H000000&\\3a&H{int(255 * (1 - float(C['sub_shade']))):02X}&}}{t}\n")
        head += f"Dialogue: 1,{at(s)},{at(e)},S,,0,0,0,,{{\\pos({W // 2},{int(cy * H2)})\\blur0.6}}{t}\n"
    if C.get('title') and not C.get('title_style'): head += f"Dialogue: 1,{at(0)},{at(L)},T,,0,0,0,,{C['title']}\n"
    open(f'{WD}/subs.ass', 'w').write(head)
    return L, ev

# ---------------------------------------------------------------- title card (PNG overlay, cleaner than an ASS box)
def title_png(lines, style, path, Wt, Ht, top=0.045):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    k = Wt / 1080; FB = f'{DATA}/fonts/montserrat-reel-700.ttf'
    im = Image.new('RGBA', (Wt, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FB, int(54 * k)); lh = int(70 * k); px, py = int(52 * k), int(34 * k)
    tw = max(d.textlength(l, font=f) for l in lines)
    bw, bh = tw + 2 * px, lh * len(lines) + 2 * py - (lh - int(54 * k)); x0, y0 = (Wt - bw) / 2, Ht * top
    if style == 'glass':
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], int(30 * k), fill=(20, 20, 22, 165)); col = (255, 255, 255)
    else:  # 'card': white rounded card with a soft shadow
        sh = Image.new('RGBA', (Wt, Ht), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 8 * k, x0 + bw, y0 + bh + 8 * k], int(30 * k), fill=(0, 0, 0, 70))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(18 * k))); d = ImageDraw.Draw(im)
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], int(30 * k), fill=(255, 255, 255, 240)); col = (28, 28, 30)
    for i, l in enumerate(lines): d.text((Wt / 2, y0 + py + i * lh), l, font=f, fill=col, anchor='mt')
    im.save(path)

# ---------------------------------------------------------------- render
def lufs(p):
    o = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', o)[-1])

def render():
    keep = json.load(open(f'{WD}/keep.json')); words = json.load(open(f'{WD}/words.json'))
    info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', SRC]))['streams'][0]
    sw, sh = info['width'], info['height']
    fs = face_stats(keep); fr = framing(fs, sw, sh)
    for si, g in fr.items(): log(f'seg{si} zoom {g["zoom"]} eyes@{g["eye"]:.2f} chin@{g["chin"]:.2f}')
    L, ev = subtitles(keep, fr, words)
    full = keep; keep = split_for_shots(keep) if C.get('shots') else keep; shots = shot_plan(keep)
    vf = []
    # whole-frame lengths taken from the running total, so rounding never adds up and the picture stays on the sound
    at = [round(o * FPS) for _, _, o in offsets(keep)] + [round(sum(b - a for a, b, _ in keep) * FPS)]
    for i, (a, b, si) in enumerate(keep):
        cw, ch, cl, ct = fr[si]['box']
        crop = '' if fr[si]['zoom'] == 1.0 and (cw, ch) == (sw, sh) else f'crop={cw}:{ch}:{cl}:{ct},'
        tail = f"scale={OW}:{OH2}:flags=lanczos" if fr[si].get('direct') else f"scale={OW}:{OH}:flags=bicubic,crop={OW}:{OH2}:0:{OH - OH2}"
        body = shot_chain(shots[i], fs[si], b - a, sw, sh) if shots else f"{crop}{GRADE}{tail}"
        vf.append(f"[{i}:v]trim=0:{b - a + 0.1:.4f},setpts=PTS-STARTPTS,fps={FPS},trim=end_frame={at[i + 1] - at[i]},{body},setsar=1[v{i}]")
    n = len(keep)
    inputs = sum([['-ss', f'{a:.4f}', '-t', f'{b - a + 0.2:.4f}', '-i', SRC] for a, b, _ in keep], [])
    if C.get('title') and C.get('title_style'):
        tp = f'{WD}/title.png'; title_png(C['title'].split('\\N'), C['title_style'], tp, OW, OH2)
        inputs += ['-loop', '1', '-t', f'{L + 0.5:.3f}', '-i', tp]
        vf.append(''.join(f'[v{i}]' for i in range(n)) + f"concat=n={n}:v=1:a=0,ass={WD}/subs.ass:fontsdir={DATA}/fonts[vc];"
                  f"[vc][{n}:v]overlay=0:0:shortest=1,format=yuv420p[vo]")
        n_extra = 1
    else:
        vf.append(''.join(f'[v{i}]' for i in range(n)) + f"concat=n={n}:v=1:a=0,ass={WD}/subs.ass:fontsdir={DATA}/fonts,format=yuv420p[vo]")
        n_extra = 0
    speech = f'{WD}/cut.wav'; inputs += ['-i', speech]; si_ = n + n_extra
    sl = lufs(speech); gain = C.get('lufs', -15) - sl
    af = [f"[{si_}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain:.2f}dB[sp]"]
    if C.get('music'):
        mus, off = C['music']; mus = mus if os.path.isabs(mus) else f"{C.get('musicdir', DATA + '/music')}/{mus}"
        g = (C.get('lufs', -15) - C.get('musdb', 22)) - lufs(mus)
        inputs += ['-ss', str(off), '-i', mus]
        af += ["[sp]asplit=2[s1][sc]",
               f"[{si_ + 1}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{L:.3f},volume={g:.2f}dB,afade=t=in:d=1.2,afade=t=out:st={L - 2:.3f}:d=2[m0]",
               "[m0][sc]sidechaincompress=threshold=0.03:ratio=3:attack=80:release=600[md]",
               "[s1][md]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:attack=3:release=60:latency=1[ao]"]
    else:
        af += ["[sp]alimiter=limit=0.89:attack=3:release=60:latency=1[ao]"]
    open(f'{WD}/graph.fc', 'w').write(';'.join(vf + af))
    OUT = C['out']; os.makedirs(os.path.dirname(OUT), exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex_script', f'{WD}/graph.fc', '-map', '[vo]', '-map', '[ao]',
         '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast' if PREVIEW else C.get('x264_preset', 'slow'), '-crf', '21' if PREVIEW else str(C.get('crf', 16)), '-profile:v', 'high', '-pix_fmt', 'yuv420p',
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
         '-movflags', '+faststart', OUT])
    check(OUT, full)

def check(OUT, keep):
    y = read_audio(f'{WD}/cut.wav', SR); e = db10(y, SR); sp = np.percentile(e, 90)
    acc = offsets(keep); bad = []
    for a, b, o in acc[:-1]:
        k = int((o + b - a) * 100)
        tail = e[max(0, k - 2):k]  # last 20 ms still near speech level = cut inside sound (a decaying tail is fine)
        if len(tail) and tail.max() > sp - 14: bad.append(round(o + b - a, 2))
    out_words = transcribe(OUT, C.get('text'))
    A = [norm(w['w']) for w in out_words]; B = [norm(t) for t in C['text'].split()]
    miss = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag in ('delete', 'replace') and j2 - j1 > 0 and (tag == 'delete' or (i2 - i1) < (j2 - j1) - 1):
            miss.append(' '.join(C['text'].split()[j1:j2]))
    rep = dict(out=OUT, lufs=lufs(OUT), length=round(acc[-1][2] + acc[-1][1] - acc[-1][0], 2), loud_cut_ends=bad, script_words_not_heard=miss,
               heard=' '.join(w['w'] for w in out_words))
    json.dump(rep, open(f'{WD}/report.json', 'w'), ensure_ascii=False, indent=1)
    log('LUFS', rep['lufs'], 'length', rep['length'])
    log('cuts still loud at the end:', bad or 'none')
    log('script words not heard:', miss or 'none')
    print(rep['heard'])

if MODE == 'plan': plan()
elif MODE == 'render': render()
elif MODE != 'lib': sys.exit(__doc__)
