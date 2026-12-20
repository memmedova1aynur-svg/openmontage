#!/usr/bin/env python3
"""GPT-dən gələn şəkil dəstini (4 sütun şəbəkə) ayrı ikonlara bölür, fonu silir (rembg), kvadrat 512px saxlayır.
usage: split_sheet.py SHEET.png "Dəst N" OUTDIR   (adlar gpt-desetler.json-dan)
"""
import sys, os, json, numpy as np
from PIL import Image
from rembg import remove, new_session
sheet, key, out = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
names = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'gpt-desetler.json')))[key]
im = Image.open(sheet).convert('RGB'); W, H = im.size
cols = 4; rows = (len(names) + cols - 1) // cols
sess = new_session('isnet-general-use')
for i, n in enumerate(names):
    r, c = divmod(i, cols)
    cell = im.crop((c * W // cols, r * H // rows, (c + 1) * W // cols, (r + 1) * H // rows))
    cut = remove(cell, session=sess, post_process_mask=True)
    bb = cut.getbbox()
    if not bb: print('EMPTY', n); continue
    cut = cut.crop(bb); s = max(cut.size) + 16
    sq = Image.new('RGBA', (s, s)); sq.paste(cut, ((s - cut.width) // 2, (s - cut.height) // 2))
    # kənara toxunursa — kəsik ola bilər
    edge = bb[0] < 2 or bb[1] < 2 or bb[2] > cell.width - 2 or bb[3] > cell.height - 2
    sq.resize((512, 512), Image.LANCZOS).save(os.path.join(out, n + '.png'))
    print(('EDGE ' if edge else 'ok ') + n)
