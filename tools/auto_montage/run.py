"""Bir əmrlə: kəsim + kadraj + alt yazı + musiqi + AVTOMATİK YOXLAMA.
istifadə: python3 /root/adwork/auto/run.py <video_adı>"""
import sys, json, subprocess, os, numpy as np
sys.path.insert(0, '/root/adwork/auto')
name = sys.argv[1]; O = f'/root/adwork/final/{name}'; env = {**os.environ, 'NOSR': '1', **({'FAST': '1'} if '--fast' in sys.argv else {})}
def sh(*a): subprocess.run(list(a), check=True, env=env)
if '--qa' not in sys.argv:
    sh('python3', '/root/adwork/build_final.py', name)
    sh('python3', '/root/adwork/tools/rechunk.py', name)
    sh('python3', '/root/adwork/tools/remux.py', name)
# ---------------- YOXLAMA ----------------
import qa, pose as P
from PIL import ImageFont, Image, ImageDraw
spec = json.load(open('/root/adwork/nv_specs.json'))[name]; ev = json.load(open(f'{O}/events.json'))
fails, notes = [], []
# 1) səs: ssenari ilə eşidilən müqayisəsi (itən/yarımçıq söz, aha/a/ım)
FASTQA = '--fast' in sys.argv   # yalnız kadraj dəyişəndə: ağır səs yoxlaması keçilir
iss, hyp = ([], '') if FASTQA else qa.compare(' '.join(x[3] for x in spec), f'{O}/audio.wav')
for i in iss: (fails if i['op'] in ('delete', 'insert') or len(i['script']) > 3 else notes).append(f"səs: {i}")
# 1b) Meta MMS (hərfbəhərf CTC): Whisper-in atdığı "a / ım / aha / hə" səsləri
import re as _re, mms_asr
FILL = _re.compile(r'^(a+h?a*|ı+m*|i+m+|ə+|e+|hə+|ha+|ah+|hm+|m+|ee+|aha+|ıh+|eh+)$')
mt, mw = ('', []) if FASTQA else mms_asr.transcribe(f'{O}/audio.wav')
sw_ = set(qa.norm(' '.join(x[3] for x in spec)))
for w in mw:
    ww = w['w'].replace('i̇', 'i').lower()
    if FILL.match(ww) and ww not in sw_: fails.append(f"səs: {w['s']:.2f}s-də artıq səs '{ww}' (MMS)")
# 1c) ssenari sözlərinə aid olmayan səsli parçalar (ASR-ın eşitmədiyi zəif "aha" da daxil)
import stray
for a_, b_, lv in ([] if FASTQA else stray.find(f'{O}/audio.wav', json.load(open(f'{O}/meta.json'))['words'])):
    fails.append(f'səs: {a_:.2f}-{b_:.2f}s arasında sözə aid olmayan səs (aha/a/ım ola bilər)')
# 2) alt yazı: maks 2 sətir, sabit ölçü
f = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Black.otf', ev.get('capfs', 62)); d = ImageDraw.Draw(Image.new('RGBA', (9, 9)))
for c in ev['chunks']:
    n, cur = 1, ''
    for w in c['words']:
        t = (cur + ' ' + w['w']).strip()
        if d.textlength(t, font=f) <= ev.get('capw', 880) or not cur: cur = t
        else: n += 1; cur = w['w']
    if n > 2: fails.append(f"alt yazı 3 sətir: {' '.join(w['w'] for w in c['words'])}")
    if c['e'] - c['s'] < 0.35: notes.append(f"alt yazı çox qısa görünür ({c['e']-c['s']:.2f}s)")
# 3) kadr: hər 2 saniyədən bir – əyilmə, gözün yeri, kart dekoltedə
chk = []
for t in np.arange(0.3, ev['dur'] - 0.3, 2.0):
    fr = P.frame(f'/root/adwork/final/{name}.mp4', t, flip=False); L = P.landmarks(fr)
    if L is None: fails.append(f'{t:.1f}s: insan tapılmadı'); continue
    tl, nv_ = P.tilt(fr, L['mask'], strict=True); ey = (L['leye'][1] + L['reye'][1]) / 2 / 1920
    shy = (L['lsh'][1] + L['rsh'][1]) / 2; sw = abs(L['lsh'][0] - L['rsh'][0]); mouth = (L['lmouth'][1] + L['rmouth'][1]) / 2
    if nv_ and abs(tl) > 0.8: notes.append(f'{t:.1f}s: əyilmə şübhəsi ({tl:.1f}°) – şaquli tor ilə gözlə yoxla')  # divar teksturası/pərdə yalançı xətt verir
    if not 0.30 <= ey <= 0.45: fails.append(f'{t:.1f}s: kadraj səhv, gözlər {ey:.0%} hündürlükdə')
    if 'chest' in ev:
        C = ev['chest']; top = C['y'] - C['h'] / 2
        if top < mouth + 0.25 * sw: fails.append(f'{t:.1f}s: kart çənəyə/ağıza çox yaxındır')
        vb = P.vbottom(fr, L)
        if vb is not None and vb < top - 8: fails.append(f'{t:.1f}s: dekolte kartın üstündə açıq qalır ({top - vb:.0f}px)')  # dəri kartın kənarına qədərdirsə = örtülüb
    else:
        if ev['capy'] < shy + 0.3 * sw: fails.append(f'{t:.1f}s: alt yazı sinədən çox yuxarıdır')
    for side, inner in ((fr[:, :4], fr[:, 6:14]), (fr[:, -4:], fr[:, -14:-6])):
        col = side.astype(float).mean(1)                      # hər sətirdə kənar rəngi
        dx, dxi = np.abs(np.diff(side.astype(float), axis=1)).mean(), np.abs(np.diff(inner.astype(float), axis=1)).mean()
        if dx < 0.6 and dxi > max(1.5, 3 * dx) and np.abs(np.diff(col, axis=0)).mean() > 0.3:   # düz divar yox: içəridə tekstura var, kənarda yoxdur
            fails.append(f'{t:.1f}s: kənarda uzadılmış piksel zolağı'); break
    chk.append(t)
# kadr zolağı
os.makedirs('/root/adwork/qa', exist_ok=True)
ts = np.linspace(0.5, ev['dur'] - 0.5, 6)
for i, t in enumerate(ts): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', f'/root/adwork/final/{name}.mp4', '-frames:v', '1', '-vf', 'scale=270:-1', f'/root/adwork/qa/_{i}.png'])
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + sum([['-i', f'/root/adwork/qa/_{i}.png'] for i in range(6)], []) + ['-filter_complex', 'hstack=6', f'/root/adwork/qa/{name}.png'])
print('\n==== YOXLAMA:', name, '====')
print('Eşidilən (Whisper):', ' '.join(h[0] for h in hyp)); print('Eşidilən (MMS):', mt)
for x in notes: print('  qeyd:', x)
print('NƏTİCƏ:', 'KEÇDİ ✅' if not fails else 'XƏTA ❌'); [print('  ❌', x) for x in fails]
print('kadr zolağı:', f'/root/adwork/qa/{name}.png')
sys.exit(1 if fails else 0)
