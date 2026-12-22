#!/usr/bin/env python3
"""GPT-dən gələn şəkil dəstini (4 sütun şəbəkə) ayrı ikonlara bölür, fonu silir (rembg), kvadrat 512px saxlayır.
usage: split_sheet.py SHEET.png "Dəst N" OUTDIR   (adlar gpt-desetler.json-dan)
"""
import sys, os, json, numpy as np
from PIL import Image
from rembg import remove, new_session
sheet, key, out = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
ent = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'gpt-desetler.json')))[key]
names, cols = (ent, 4) if isinstance(ent, list) else (ent['names'], ent['cols'])
im = Image.open(sheet).convert('RGB'); W, H = im.size
rows = (len(names) + cols - 1) // cols
sess = new_session('isnet-general-use')
from scipy import ndimage
cut_all = np.array(remove(im, session=sess, post_process_mask=True))
alpha = cut_all[..., 3] > 20
lab, k = ndimage.label(ndimage.binary_dilation(alpha, iterations=2))
comps = []
for j, sl in enumerate(ndimage.find_objects(lab), 1):
    m = lab[sl] == j; area = int(m.sum())
    if area < 150: continue
    ys, xs = np.nonzero(m); comps.append((j, area, ys.mean() + sl[0].start, xs.mean() + sl[1].start))
med = np.median([c[1] for c in comps]); big = [c for c in comps if c[1] >= 0.15 * med]; small = [c for c in comps if c[1] < 0.15 * med]
big.sort(key=lambda c: c[2])
# sıralara böl: ən böyük y-boşluqları
gaps = sorted(range(1, len(big)), key=lambda i: big[i][2] - big[i - 1][2], reverse=True)[:rows - 1]
cuts = [0] + sorted(gaps) + [len(big)]
order = []; extra = {}
for r in range(len(cuts) - 1):
    row = sorted(big[cuts[r]:cuts[r + 1]], key=lambda c: c[3])
    want = min(cols, len(names) - r * cols)
    while len(row) > want:  # bir obyekt iki hissəyə bölünübsə — ən yaxın qonşuları birləşdir
        i = min(range(len(row) - 1), key=lambda i: row[i + 1][3] - row[i][3])
        a, b = row[i], row[i + 1]; extra.setdefault(a[0], []).extend([b[0]] + extra.pop(b[0], []))
        row[i] = (a[0], a[1] + b[1], (a[2] + b[2]) / 2, (a[3] + b[3]) / 2); del row[i + 1]
    order += row
if len(order) != len(names):
    print(f'WARN: {len(order)} obyekt tapıldı, {len(names)} gözlənirdi')
cells = {i: [order[i][0]] + extra.get(order[i][0], []) for i in range(min(len(order), len(names)))}
for c in small:  # kiçik hissələri (ip, konfeti) ən yaxın böyük obyektə əlavə et
    d = [((c[2] - o[2]) ** 2 + (c[3] - o[3]) ** 2, i) for i, o in enumerate(order[:len(names)])]
    if d: cells[min(d)[1]].append(c[0])
cells = {i: cells.get(i, []) for i in range(len(names))}
for i, n in enumerate(names):
    if not cells[i]: print('EMPTY', n); continue
    mask = np.isin(lab, cells[i]) & alpha
    ys, xs = np.nonzero(mask); bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    rgba = cut_all.copy(); rgba[..., 3] = np.where(mask, rgba[..., 3], 0)
    obj = Image.fromarray(rgba, 'RGBA').crop(bb); s = max(obj.size) + 16
    sq = Image.new('RGBA', (s, s)); sq.paste(obj, ((s - obj.width) // 2, (s - obj.height) // 2))
    edge = bb[0] < 3 or bb[1] < 3 or bb[2] > W - 3 or bb[3] > H - 3
    (sq if os.environ.get('NATIVE') else sq.resize((512, 512), Image.LANCZOS)).save(os.path.join(out, n + '.png'))
    print(('EDGE ' if edge else 'ok ') + n)
