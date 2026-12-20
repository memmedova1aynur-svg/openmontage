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
lab, k = ndimage.label(ndimage.binary_dilation(alpha, iterations=6))  # yaxın hissələri (ip, konfeti) birləşdir
cells = {i: [] for i in range(len(names))}
for j, sl in enumerate(ndimage.find_objects(lab), 1):
    m = lab[sl] == j
    if m.sum() < 400: continue
    ys, xs = np.nonzero(m); cy = (ys.mean() + sl[0].start) / H; cx = (xs.mean() + sl[1].start) / W
    idx = min(int(cy * rows), rows - 1) * cols + min(int(cx * cols), cols - 1)
    if idx in cells: cells[idx].append(j)
for i, n in enumerate(names):
    if not cells[i]: print('EMPTY', n); continue
    mask = np.isin(lab, cells[i]) & alpha
    ys, xs = np.nonzero(mask); bb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    rgba = cut_all.copy(); rgba[..., 3] = np.where(mask, rgba[..., 3], 0)
    obj = Image.fromarray(rgba, 'RGBA').crop(bb); s = max(obj.size) + 16
    sq = Image.new('RGBA', (s, s)); sq.paste(obj, ((s - obj.width) // 2, (s - obj.height) // 2))
    edge = bb[0] < 3 or bb[1] < 3 or bb[2] > W - 3 or bb[3] > H - 3
    sq.resize((512, 512), Image.LANCZOS).save(os.path.join(out, n + '.png'))
    print(('EDGE ' if edge else 'ok ') + n)
