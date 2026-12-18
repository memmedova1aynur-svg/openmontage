"""Sura Malik Reels cover templates. 1080x1920, title inside 4:5 safe zone (y 285..1635).
usage: from cover import make; make(tpl, title, out, photo=None, kicker=None)
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

F = '/root/montaj-data/fonts/'
PF = {w: F + f'playfairdisplay-wght-{w}.ttf' for w in (500, 600, 700)}
MS = {400: F + 'montserrat-wght-400.ttf', 500: F + 'montserrat-wght-500.ttf',
      600: F + 'montserrat-600.ttf', 700: F + 'montserrat-wght-700.ttf'}
W, H = 1080, 1920
SAFE_T, SAFE_B = 285, 1635

# Sura brand palette (from her existing posts)
BORDO = (160, 48, 66)      # #A03042  sol sütun fonu
BORDO_D = (130, 36, 52)    # #822434
MORUQ = (184, 66, 84)      # #B84254
ROSE = (203, 90, 102)      # #CB5A66  vurğu / zolaq
ROSE_L = (243, 182, 182)   # #F3B6B6  qızılgül-somon
PUDRA = (253, 245, 244)    # #FDF5F4  orta sütun fonu (krem)
SUD = (255, 255, 255)
TXT_M = (203, 90, 102)     # #CB5A66  açıq fonda başlıq
WHITE = (255, 255, 255)


REC = None   # list when exporting editable layers


def shape(d, box, fill=None, radius=0, outline=None, width=0, kind='rect'):
    if REC is not None:
        REC.append(dict(t='shape', box=[float(v) for v in box], fill=fill, radius=radius,
                        outline=outline, width=width, kind=kind)); return
    if kind == 'ellipse':
        d.ellipse(box, fill=fill)
    elif radius:
        d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    else:
        d.rectangle(box, fill=fill, outline=outline, width=width)


def rule(d, x0, y, x1, fill, width=4):
    shape(d, (x0, y - width / 2, x1, y + width / 2), fill=fill)


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(d, text, path, maxw, maxlines, start, minsize=48):
    s = start
    while s > minsize:
        f = font(path, s)
        L = wrap(d, text, f, maxw)
        if len(L) <= maxlines and all(d.textlength(l, font=f) <= maxw for l in L):
            return f, L, s
        s -= 4
    f = font(path, minsize)
    return f, wrap(d, text, f, maxw), minsize


def draw_lines(d, lines, f, size, x, y, fill, align='left', lh=1.12, boxw=None):
    if REC is not None:
        mw = max(d.textlength(l, font=f) for l in lines)
        w = mw * 1.06
        REC.append(dict(t='text', text=' '.join(lines), font='Playfair Display', path=f.path, size=size,
                        x=(x + (boxw - w) / 2 if align == 'center' else x), y=y, w=w, color=fill, align=align, lh=lh))
        return y + len(lines) * size * lh
    for i, l in enumerate(lines):
        yy = y + i * size * lh
        if align == 'center':
            tw = d.textlength(l, font=f)
            d.text((x + (boxw - tw) / 2, yy), l, font=f, fill=fill)
        else:
            d.text((x, yy), l, font=f, fill=fill)
    return y + len(lines) * size * lh


def photo_fill(photo, w, h, fy=0.35):
    """cover-fit photo into w x h; fy = vertical focus (0 top .. 1 bottom)."""
    im = Image.open(photo).convert('RGB')
    from PIL import ImageEnhance
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.12)).enhance(1.03)
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def kick(d, text, x, y, fill, size=30, align='left', boxw=None, spacing=6):
    f = font(MS[600], size)
    t = text.upper()
    if REC is not None:
        tw = sum(d.textlength(c, font=f) + spacing for c in t) - spacing
        REC.append(dict(t='text', text=t, font='Montserrat', path=f.path, size=size, x=(x if align != 'center' else x),
                        y=y, w=(boxw if align == 'center' else tw * 1.15 + 20), color=fill,
                        align=align, lh=1.0, spacing=spacing)); return
    if align == 'center':
        tw = sum(d.textlength(c, font=f) + spacing for c in t) - spacing
        x = x + (boxw - tw) / 2
    for c in t:
        d.text((x, y), c, font=f, fill=fill)
        x += d.textlength(c, font=f) + spacing


# ---------------- LEFT (bordo) ----------------
def L1(title, photo=None, kicker='Sura Malik'):
    im = Image.new('RGB', (W, H), BORDO); d = ImageDraw.Draw(im)
    d.ellipse((430, 980, 1500, 2050), fill=MORUQ)          # soft big arc
    d.ellipse((560, 1110, 1370, 1920), fill=BORDO)
    d.ellipse((690, 1240, 1240, 1790), fill=(146, 42, 58))
    f, L, s = fit(d, title, PF[700], 860, 4, 124)
    y = draw_lines(d, L, f, s, 110, 420, WHITE)
    rule(d, 110, y + 50, 250, WHITE, 4)
    if kicker: kick(d, kicker, 110, y + 90, ROSE_L)
    return im


def L2(title, photo=None, kicker='0–6 yaş'):
    im = Image.new('RGB', (W, H), BORDO); d = ImageDraw.Draw(im)
    cx, cy = 540, 1520                                       # rainbow arcs
    for r, c in [(470, ROSE_L), (390, ROSE), (310, MORUQ), (230, (222, 132, 138)), (150, BORDO_D)]:
        d.pieslice((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=c)
    d.rectangle((0, cy, W, H), fill=BORDO_D)
    f, L, s = fit(d, title, PF[600], 780, 4, 104)
    th = len(L) * s * 1.12
    top = 470; pad = 70
    shape(d, (90, top - pad, W - 90, top + th + pad - 10), radius=48, outline=WHITE, width=4)
    draw_lines(d, L, f, s, 90, top, WHITE, align='center', boxw=W - 180)
    if kicker: kick(d, kicker, 0, top - pad - 70, ROSE_L, align='center', boxw=W)
    return im


def L3(title, photo, kicker='Sura Malik'):
    im = Image.new('RGB', (W, H), BORDO); d = ImageDraw.Draw(im)
    d.rectangle((0, 1180, W, H), fill=BORDO_D)
    aw, ah, ax, ay = 560, 820, 450, 760                      # arch window right
    ph = photo_fill(photo, aw, ah, 0.18)
    m = Image.new('L', (aw, ah), 0); md = ImageDraw.Draw(m)
    md.ellipse((0, 0, aw, aw), fill=255); md.rectangle((0, aw // 2, aw, ah), fill=255)
    im.paste(ph, (ax, ay), m)
    d.arc((ax - 18, ay - 18, ax + aw + 18, ay + aw + 18), 180, 360, fill=ROSE_L, width=3)
    f, L, s = fit(d, title, PF[700], 880, 3, 96)
    y = draw_lines(d, L, f, s, 90, 340, WHITE)
    rule(d, 90, y + 30, 220, WHITE, 4)
    if kicker: kick(d, kicker, 90, 1540, ROSE_L, size=28)
    return im


# ---------------- MIDDLE (pudra / süd ağı) ----------------
def M1(title, photo=None, kicker='Analıq'):
    im = Image.new('RGB', (W, H), PUDRA); d = ImageDraw.Draw(im)
    d.ellipse((560, 1050, 1300, 1790), fill=(248, 222, 221))
    d.ellipse((-200, 1350, 420, 1970), fill=SUD)
    d.ellipse((700, 1190, 1160, 1650), fill=SUD)
    if kicker: kick(d, kicker, 110, 380, MORUQ)
    f, L, s = fit(d, title, PF[700], 860, 4, 122)
    y = draw_lines(d, L, f, s, 110, 450, TXT_M)
    rule(d, 110, y + 50, 250, TXT_M, 4)
    return im


def M2(title, photo=None, kicker='Sura Malik'):
    im = Image.new('RGB', (W, H), SUD); d = ImageDraw.Draw(im)
    d.rounded_rectangle((70, 330, W - 70, 1590), radius=60, fill=PUDRA)
    f, L, s = fit(d, title, PF[600], 800, 5, 112)
    th = len(L) * s * 1.12
    top = 960 - th / 2
    if kicker: kick(d, kicker, 0, top - 110, MORUQ, align='center', boxw=W)
    y = draw_lines(d, L, f, s, 0, top, TXT_M, align='center', boxw=W)
    rule(d, 470, y + 50, 610, TXT_M, 4)
    for i, r in enumerate((14, 10, 14)):                       # small dots ornament
        cx = 500 + i * 40
        shape(d, (cx - r / 2, y + 110 - r / 2, cx + r / 2, y + 110 + r / 2), fill=ROSE, kind='ellipse')
    return im


def M3(title, photo, kicker='Analıq'):
    im = Image.new('RGB', (W, H), PUDRA); d = ImageDraw.Draw(im)
    if kicker: kick(d, kicker, 110, 330, MORUQ)
    f, L, s = fit(d, title, PF[700], 860, 3, 100)
    y = draw_lines(d, L, f, s, 110, 390, TXT_M)
    pw, phh, px = 860, 1580 - int(y) - 70, 110
    ph = photo_fill(photo, pw, phh, 0.15)
    m = Image.new('L', (pw, phh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, pw, phh), radius=50, fill=255)
    im.paste(ph, (px, int(y) + 60), m)
    return im


# ---------------- RIGHT (real kadr) ----------------
def _shade(im, top):
    g = Image.new('L', (1, H), 0)
    for yy in range(H):
        g.putpixel((0, yy), int(max(0, min(1, (yy - top) / 500)) * 150))
    g = g.resize((W, H))
    im.paste(Image.new('RGB', (W, H), (60, 15, 30)), (0, 0), g)


def R1(title, photo, kicker=None, block_y=1260):
    im = photo_fill(photo, W, H, 0.5); d = ImageDraw.Draw(im)
    f, L, s = fit(d, title, PF[600], 780, 2, 78)
    th = len(L) * s * 1.15; pad = 42
    bw = max(d.textlength(l, font=f) for l in L) + 2 * 70
    x0 = (W - bw) / 2; y0 = block_y
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 10, x0 + bw, y0 + th + 2 * pad + 10), radius=36, fill=90)
    if REC is None: im.paste((40, 10, 20), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
    shape(d, (x0, y0, x0 + bw, y0 + th + 2 * pad), radius=36, fill=ROSE_L)
    draw_lines(d, L, f, s, x0, y0 + pad - s * 0.12, WHITE, align='center', boxw=bw, lh=1.15)
    return im


def R2(title, photo, kicker='Sura Malik', block_y=1240):
    im = photo_fill(photo, W, H, 0.5)
    _shade(im, block_y - 300); d = ImageDraw.Draw(im)
    f, L, s = fit(d, title, PF[700], 880, 3, 92)
    th = len(L) * s * 1.12
    shape(d, (0, block_y, W, block_y + th + 150), fill=ROSE_L)
    if kicker: kick(d, kicker, 0, block_y + 32, ROSE, size=26, align='center', boxw=W)
    draw_lines(d, L, f, s, 0, block_y + 90, WHITE, align='center', boxw=W)
    return im


def R3(title, photo, kicker='Ekspert fikri', block_y=1200):
    im = photo_fill(photo, W, H, 0.5); d = ImageDraw.Draw(im)
    f, L, s = fit(d, title, PF[700], 720, 3, 84)
    th = len(L) * s * 1.12
    x0, y0, x1 = 80, block_y, W - 80
    y1 = y0 + th + 170
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 12, x1, y1 + 12), radius=40, fill=80)
    if REC is None: im.paste((40, 10, 20), (0, 0), sh.filter(ImageFilter.GaussianBlur(20)))
    shape(d, (x0, y0, x1, y1), radius=40, fill=ROSE_L)
    shape(d, (x0 + 50, y0 + 50, x0 + 58, y1 - 50), fill=ROSE)
    if kicker: kick(d, kicker, x0 + 95, y0 + 48, ROSE, size=26)
    draw_lines(d, L, f, s, x0 + 95, y0 + 100, WHITE)
    return im


TPL = dict(L1=L1, L2=L2, L3=L3, M1=M1, M2=M2, M3=M3, R1=R1, R2=R2, R3=R3)


def L4(title, photo=None, kicker='Erkən təhsil'):
    im = Image.new('RGB', (W, H), BORDO_D); d = ImageDraw.Draw(im)
    d.rectangle((60, 300, W - 60, 1620), fill=BORDO)
    d.rectangle((90, 330, W - 90, 1590), outline=ROSE_L, width=2)
    fq = font(PF[700], 260); d.text((W / 2 - 70, 380), '\u201c', font=fq, fill=MORUQ)
    f, L, s = fit(d, title, PF[600], 760, 5, 104)
    th = len(L) * s * 1.12; top = 1000 - th / 2
    y = draw_lines(d, L, f, s, 0, top, WHITE, align='center', boxw=W)
    rule(d, 470, y + 50, 610, WHITE, 3)
    if kicker: kick(d, kicker, 0, y + 100, ROSE_L, align='center', boxw=W)
    return im


def L5(title, photo, kicker='Sura Malik'):
    im = Image.new('RGB', (W, H), BORDO); d = ImageDraw.Draw(im)
    ph = photo_fill(photo, W, 960, 0.32); im.paste(ph, (0, 0))
    d.rectangle((0, 960, W, H), fill=BORDO)
    d.ellipse((860, 880, 1020, 1040), fill=MORUQ)
    f, L, s = fit(d, title, PF[700], 860, 3, 96)
    y = draw_lines(d, L, f, s, 100, 1110, WHITE)
    rule(d, 100, y + 35, 240, WHITE, 4)
    if kicker: kick(d, kicker, 100, y + 70, ROSE_L, size=28)
    return im


def M4(title, photo=None, kicker='Doğuşa hazırlıq'):
    im = Image.new('RGB', (W, H), SUD); d = ImageDraw.Draw(im)
    aw = 620; ax = (W - aw) // 2
    d.pieslice((ax, 330, ax + aw, 330 + aw), 180, 360, fill=PUDRA)
    d.rectangle((ax, 330 + aw // 2, ax + aw, 900), fill=PUDRA)
    d.ellipse((W / 2 - 70, 600, W / 2 + 70, 740), fill=ROSE)
    if kicker: kick(d, kicker, 0, 980, MORUQ, align='center', boxw=W)
    f, L, s = fit(d, title, PF[700], 860, 4, 104)
    y = draw_lines(d, L, f, s, 0, 1050, TXT_M, align='center', boxw=W)
    rule(d, 470, y + 45, 610, TXT_M, 3)
    return im


def M5(title, photo, kicker='Analıq'):
    im = Image.new('RGB', (W, H), PUDRA); d = ImageDraw.Draw(im)
    im.paste(photo_fill(photo, W, 1120, 0.12), (0, 0))
    f, L, s = fit(d, title, PF[700], 820, 4, 96)
    th = len(L) * s * 1.12
    y0 = 1060; y1 = y0 + th + 190
    shape(d, (70, y0, W - 70, y1), radius=44, fill=SUD)
    if kicker: kick(d, kicker, 130, y0 + 55, MORUQ)
    y = draw_lines(d, L, f, s, 130, y0 + 110, TXT_M)
    rule(d, 130, y + 30, 270, TXT_M, 4)
    return im


def R4(title, photo, kicker='Sura Malik', block_y=1230):
    im = photo_fill(photo, W, H, 0.5); d = ImageDraw.Draw(im)
    f, L, s = fit(d, title, PF[700], 820, 2, 80)
    fk = font(MS[600], 26); kt = kicker.upper()
    kw = sum(d.textlength(c, font=fk) + 5 for c in kt) + 60
    shape(d, ((W - kw) / 2, block_y, (W + kw) / 2, block_y + 58), radius=29, fill=ROSE)
    kick(d, kicker, 0, block_y + 14, WHITE, size=26, align='center', boxw=W, spacing=5)
    th = len(L) * s * 1.15
    bw = max(d.textlength(l, font=f) for l in L) + 120
    y0 = block_y + 80
    shape(d, ((W - bw) / 2, y0, (W + bw) / 2, y0 + th + 70), radius=30, fill=ROSE_L)
    draw_lines(d, L, f, s, (W - bw) / 2, y0 + 30, WHITE, align='center', boxw=bw, lh=1.15)
    return im


def R5(title, photo, kicker='Sual-cavab', block_y=1180):
    im = photo_fill(photo, W, H, 0.5)
    g = Image.new('L', (1, H), 0)
    for yy in range(H):
        g.putpixel((0, yy), int(max(0, min(1, (yy - (block_y - 260)) / 300)) * 235))
    im.paste(Image.new('RGB', (W, H), ROSE_L), (0, 0), g.resize((W, H)))
    d = ImageDraw.Draw(im)
    if kicker: kick(d, kicker, 0, block_y + 20, ROSE, size=28, align='center', boxw=W)
    f, L, s = fit(d, title, PF[700], 900, 3, 96)
    y = draw_lines(d, L, f, s, 0, block_y + 80, WHITE, align='center', boxw=W)
    rule(d, 470, y + 40, 610, WHITE, 3)
    return im


TPL.update(L4=L4, L5=L5, M4=M4, M5=M5, R4=R4, R5=R5)


def make(tpl, title, out, photo=None, **kw):
    im = TPL[tpl](title, photo, **kw)
    im.save(out, quality=95)
    return im


def grid(ims, out, cols=3):
    """profile-grid preview: 4:5 centre crop of each cover."""
    tw, th, g = 360, 450, 4
    rows = (len(ims) + cols - 1) // cols
    G = Image.new('RGB', (cols * tw + (cols - 1) * g, rows * th + (rows - 1) * g), 'white')
    for i, im in enumerate(ims):
        c = im.crop((0, SAFE_T, W, SAFE_B)).resize((tw, th), Image.LANCZOS)
        G.paste(c, ((i % cols) * (tw + g), (i // cols) * (th + g)))
    G.save(out, quality=92)
