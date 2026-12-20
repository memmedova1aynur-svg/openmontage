"""Ssenaridəki heç bir sözə aid olmayan səsli parçalar (aha, a, ım, mızıldanma). ASR-dan asılı deyil."""
import numpy as np, autocut as C, align as A
def find(wav, words, min_len=0.08):
    x = A.load(wav, 0, 10_000); db, hf, fl, lf, vp = C.feats(x)
    speech = np.percentile(db[db > np.percentile(db, 50)], 70)
    voiced = (db > speech - 30) & (lf > 0.6)
    cov = np.zeros(len(db), bool)
    for w in words: cov[max(0, int((w['s'] - 0.06) * 100)):int((w['e'] + 0.10) * 100)] = True
    out, i = [], 0
    while i < len(db):
        if voiced[i] and not cov[i]:
            j = i
            while j < len(db) and voiced[j] and not cov[j]: j += 1
            if (j - i) / 100 >= min_len: out.append((round(i / 100, 2), round(j / 100, 2), round(float(db[i:j].max() - speech), 1)))
            i = j
        else: i += 1
    return out
