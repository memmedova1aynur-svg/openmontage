"""Səs kəsimi mühərriki.
- Sözlərin dəqiq yeri: MMS forced alignment (align.py)
- Sözün sonu: enerji (tam + yüksək tezlik) səs-küy səviyyəsinə düşənə qədər gözlənilir + 60 ms quyruq -> söz sonu kəsilmir
- Sözlər arası: nəfəs (səssiz, küylü), "a/aha/ım" (səsli, amma ssenaridə söz yoxdur) və uzun pauzalar kəsilir
"""
import subprocess, re, numpy as np, torch
from silero_vad import load_silero_vad
import align as A
SR = 16000; HOP = 160          # 10 ms
TAIL = 0.06; PRE = 0.04        # söz sonundan sonra / başlanğıcdan əvvəl saxlanan
COMMA_PAUSE = 0.16; STOP_PAUSE = 0.26; WORD_PAUSE = 0.07
_V = {}
def vad():
    if 'v' not in _V: _V['v'] = load_silero_vad()
    return _V['v']
def feats(x):
    n = len(x) // HOP; fr = x[:n * HOP].reshape(n, HOP)
    db = 10 * np.log10((fr ** 2).mean(1) + 1e-10)
    win = np.hanning(512); spec = []
    xp = np.pad(x, (256, 256))
    for i in range(n):
        s = np.abs(np.fft.rfft(xp[i * HOP:i * HOP + 512] * win)) ** 2; spec.append(s)
    spec = np.array(spec) + 1e-12; f = np.fft.rfftfreq(512, 1 / SR)
    hf = 10 * np.log10(spec[:, f > 2500].sum(1))
    flat = np.exp(np.log(spec[:, (f > 300) & (f < 6000)]).mean(1)) / spec[:, (f > 300) & (f < 6000)].mean(1)
    lf = spec[:, (f > 80) & (f < 900)].sum(1) / spec[:, (f > 80) & (f < 6000)].sum(1)
    vm = vad(); p = []
    for i in range(0, len(x) - 512, 512): p.append(vm(torch.from_numpy(x[i:i + 512]), SR).item())
    vm.reset_states()
    vp = np.repeat(p, 512 // HOP * 1.0 and 3)[:n] if p else np.zeros(n)
    vp = np.interp(np.arange(n) * HOP, np.arange(len(p)) * 512 + 256, p) if p else np.zeros(n)
    return db, hf, flat, lf, vp
class Seg:
    def __init__(self, src, a, b, text, pad=0.6):
        self.src, self.a0 = src, max(0, a - pad)
        self.x = A.load(src, self.a0, b + pad)
        self.db, self.hf, self.flat, self.lf, self.vp = feats(self.x)
        self.floor = np.percentile(self.db, 5); self.hfloor = np.percentile(self.hf, 5)
        self.words = A.align(src, a - 0.15, b + 0.25, text)
    def i(self, t): return int(round((t - self.a0) * 100))
    def t(self, i): return self.a0 + i / 100
    def quiet(self, i, m=8):
        return self.db[i] < self.floor + m and self.hf[i] < self.hfloor + m
    def peak(self, w):
        return float(self.db[self.i(w['s']):max(self.i(w['e']), self.i(w['s']) + 1)].max())
    def voiced(self, i, P):
        return self.lf[i] > 0.5 and self.db[i] > P - 28
    def word_end(self, w, limit):
        """sözün həqiqi sonu: səsli hissə bitəndən sonra enerji sönür; söz s/ş/z/x/r/k/t... ilə bitirsə küylü quyruq (maks 0.18 s) sözə aiddir,
        sönmədən (dip) sonra yenidən qalxan küy isə nəfəsdir"""
        P = self.peak(w); last = re.sub(r'[^\wəıöüçşğ]', '', w['w'].lower())[-1:]
        noisy_end = last in set('sşzxhfçckptqr')
        i0 = self.i(w['s']); L = min(self.i(limit) + 2, len(self.db) - 3)
        lv = None; nq = nv = 0
        for i in range(i0, L):
            if self.voiced(i, P): lv = i; nq = nv = 0
            else:
                nv += 1; nq = nq + 1 if self.quiet(i) else 0
                if lv is not None and (nq >= 3 or nv >= 14): break
        if lv is None: lv = self.i(w['e']) - 1
        i = lv + 1; cap = lv + (18 if noisy_end else 6); mn = i
        while i < min(cap, L):
            if self.quiet(i) and self.quiet(i + 1): break
            if not noisy_end and self.lf[i] < 0.35: break                    # sait sonrası küy = nəfəs
            if self.db[i] < self.db[mn]: mn = i
            if self.db[i] > self.db[mn] + 4 and i - mn >= 1: i = mn; break    # dip -> yenidən qalxma: nəfəs başlayır
            i += 1
        return self.t(min(i, L))
    def word_start(self, w, limit):
        """sözün həqiqi başlanğıcı; əvvəlindəki nəfəsi götürmür"""
        P = self.peak(w); first = re.sub(r'[^\wəıöüçşğ]', '', w['w'].lower())[:1]
        noisy_start = first in set('sşzxhfçckptq')
        i = self.i(w['s'] + 0.03); L = max(self.i(limit) - 1, 3); n = 0
        while i > L and n < (12 if noisy_start else 6):
            if self.quiet(i) and self.quiet(i - 1): break
            if not noisy_start and self.lf[i] < 0.3 and not self.voiced(i, P): break   # səsli hərfdən əvvəl küy = nəfəs
            i -= 1; n += 1
        return self.t(i)
    def classify(self, s, e):
        """iki söz arasındakı boşluq: 'silent' | 'breath' | 'filler'"""
        i0, i1 = self.i(s), self.i(e)
        if i1 - i0 < 3: return 'silent', 0
        loud = np.array([not self.quiet(j, 10) for j in range(i0, i1)])
        if loud.sum() < 5: return 'silent', 0
        voiced = loud & (self.lf[i0:i1] > 0.6) & (self.flat[i0:i1] < 0.2)
        if voiced.sum() >= 8: return 'filler', int(voiced.sum())
        return 'breath', int(loud.sum())
def plan(src, a, b, text, hard_start=False, hard_end=False):
    """qaytarır: pieces [[s,e],...], words (çıxış vaxt xəttində), report"""
    S = Seg(src, a, b, text); W = S.words; rep = []
    ends, starts = [], []
    for j, w in enumerate(W):
        nxt = W[j + 1]['s'] if j + 1 < len(W) else min(w['e'] + 0.8, b + 0.3)
        prv = W[j - 1]['e'] if j else w['s'] - 0.8
        ends.append(S.word_end(w, nxt)); starts.append(S.word_start(w, prv))
    pcs = [[starts[0] - PRE, None]]
    for j in range(len(W) - 1):
        g0, g1 = ends[j], starts[j + 1]; kind, n = S.classify(g0, g1)
        punct = W[j]['w'][-1] in ',;:'; stop = W[j]['w'][-1] in '.?!'
        want = STOP_PAUSE if stop else COMMA_PAUSE if punct else WORD_PAUSE
        gap = g1 - g0
        if kind == 'silent' and gap <= want + TAIL + PRE + 0.12:
            continue                                   # təbii, qısa boşluq: toxunma
        # kəs: əvvəlki söz + quyruq (+ pauzanın səssiz hissəsi), sonrakı söz - PRE
        keep = TAIL + (want if kind == 'silent' else max(0.0, want - 0.06))
        if kind != 'silent':                           # nəfəs/filler başlamazdan əvvəl dayan
            i = S.i(g0); i1 = S.i(g1)
            while i < i1 and S.quiet(i, 10): i += 1
            keep = min(keep, max(TAIL, S.t(i) - g0 - 0.02))
        pcs[-1][1] = g0 + keep; pcs.append([g1 - PRE, None])
        rep.append({'after': W[j]['w'], 'gap': round(gap, 2), 'kind': kind, 'removed': round(gap - keep - PRE, 2)})
    ie = S.i(ends[-1]); n = 0
    while n < (4 if hard_end else 16) and ie + n < len(S.db) - 1 and S.quiet(ie + n, 10): n += 1   # sonda yalnız səssizlik saxlanır, nəfəs yox
    pcs[-1][1] = ends[-1] + max(0.03, min(TAIL + 0.1, n / 100 - 0.01))
    if hard_start: pcs[0][0] = min(pcs[0][0], a) if a > pcs[0][0] - 0.3 else pcs[0][0]
    # çıxış vaxt xəttində söz vaxtları
    out, T = [], 0.0
    for s, e in pcs:
        for j, w in enumerate(W):
            if s - 0.01 <= starts[j] < e:
                out.append({'w': w['w'], 's': round(T + starts[j] - s, 3), 'e': round(T + min(ends[j], e) - s, 3), 'score': w['score']})
        T += e - s
    return [[round(s, 3), round(e, 3)] for s, e in pcs], out, rep, S
