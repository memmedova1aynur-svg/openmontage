import json,glob,os,re,subprocess,collections
from PIL import Image
import numpy as np
K='/home/user/openmontage/.claude/skills/muellim-slaydlari/'
SP='/tmp/claude-0/s/802780453727/scratchpad/'
icons=set(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(SP+'fl45/*.png'))
def strs(d):
    if isinstance(d,dict):
        for v in d.values(): yield from strs(v)
    elif isinstance(d,list):
        for v in d: yield from strs(v)
    elif isinstance(d,str): yield d
probs=collections.defaultdict(list)
used=collections.Counter()
pdfs={}
for sec in 'febrt':
    for p in glob.glob(f'{SP}out45-{sec}/*.pdf'):
        n=int(os.path.basename(p).split('-')[0]); pdfs[(sec,n)]=p
print('PDF count',len(pdfs),collections.Counter(s for s,_ in pdfs))
skip={('t',n) for n in (8,37,38,62,64,71,72)}
exp={'f':72,'e':72,'b':36,'r':36,'t':72}
for s,m in exp.items():
    for n in range(1,m+1):
        if (s,n) in skip:
            if (s,n) in pdfs: probs[f'{s}{n:02d}'].append('skip-mövzu PDF var')
            continue
        if (s,n) not in pdfs: probs[f'{s}{n:02d}'].append('PDF YOXDUR')
for (s,n),p in sorted(pdfs.items()):
    code=f'{s}{n:02d}'
    sp=f'{K}specs/4-5/{code}.json'
    if not os.path.exists(sp): probs[code].append('spec yox'); continue
    d=json.load(open(sp))
    for x in strs(d):
        if re.fullmatch(r'[a-z0-9_]+',x) and len(x)>2:
            if x not in icons: probs[code].append('ikon yox: '+x)
            else: used[x]+=1
        if not re.fullmatch(r'[a-z0-9_]+',x):
          for ch in set(x):
            if ch in 'wWñßä' or '\u0400'<=ch<='\u04ff': probs[code].append(f'qəribə hərf {ch!r} in {x[:40]}')
    info=subprocess.run(['pdfinfo',p],capture_output=True,text=True).stdout
    pg=int(re.search(r'Pages:\s+(\d+)',info).group(1))
    if pg!=12: probs[code].append(f'{pg} səhifə')
    sz=os.path.getsize(p)/1e6
    if sz>3.0: probs[code].append(f'böyük {sz:.1f}MB')
    fo=subprocess.run(['pdffonts',p],capture_output=True,text=True).stdout.splitlines()[2:]
    for l in fo:
        if ' no ' in l.split('Type')[-1][:20] or l.split()[-5:-4]==['no']: probs[code].append('font embed deyil: '+l.split()[0]); break
    # text bbox off-page
    bb=subprocess.run(['pdftotext','-bbox',p,'-'],capture_output=True,text=True).stdout
    W=H=None; pi=0
    for l in bb.splitlines():
        m=re.search(r'<page width="([\d.]+)" height="([\d.]+)"',l)
        if m: W,H=map(float,m.groups()); pi+=1; continue
        m=re.search(r'xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*)</word>',l)
        if m:
            x0,y0,x1,y1=map(float,m.groups()[:4])
            if x0<0 or y0<0 or x1>W+0.5 or y1>H+0.5: probs[code].append(f's{pi} mətn səhifədən çıxır: {m.group(5)}')
    txt=subprocess.run(['pdftotext',p,'-'],capture_output=True,text=True).stdout
    for bad in ('undefined','null','NaN','[object','TODO','XXX','{{'):
        if bad in txt: probs[code].append('mətndə '+bad)
    pages=txt.split('\f')
    for i,t in enumerate(pages[:12]):
        if len(t.strip())<15: probs[code].append(f's{i+1} demək olar boş')
    t0=d.get('title') or d.get('cover',{}).get('title','')
# icon edge cut check
cut=[]
for ic in used:
    a=np.asarray(Image.open(f'{SP}fl45/{ic}.png').convert('RGBA'))[...,3]
    e=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
    if (e>40).sum()>6: cut.append((ic,int((e>40).sum())))
print('istifadə olunan ikon sayı',len(used))
print('kənara dəyən ikonlar',sorted(cut,key=lambda x:-x[1]))
for k in sorted(probs): print(k,probs[k][:6])
print('problemli',len(probs))
