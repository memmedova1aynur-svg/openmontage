import sys,json,math,re,os
sys.path.insert(0,'/home/user/openmontage')
os.environ.setdefault('MONTAJ_DATA_DIR',os.path.expanduser('~/montaj-data'))
from montaj import store
B='/tmp/claude-0/new_xeyyam/'
exec(open(B+'mkplans.py').read().split("for i in range(1,8):")[0])
CX=json.load(open(B+'cx.json')); CX['A']=0.585; CX['B']=0.58; CX['C']=0.58; CX['D']=0.5; CX['E']=0.508; CX['F']=0.503; CX['G']=0.519
ADJ={'A':dict(shadows=0.1,contrast=1.05,depth=0.4,highlights=1.0,vibrance=0.0,sharpen=0.4,brightness=-0.04,saturation=0.97)}
for L in 'BC': ADJ[L]=ADJ['A']
for L in 'DEFG': ADJ[L]=ADJ['A']
SS={L:round(max(0.84,min(0.9091,(1-CX[L])/0.48)),4) for L in 'ABCDEFG'}
SS['A']=0.82; SS['B']=0.82; SS['C']=0.82; SS['D']=0.82; SS['E']=0.82; SS['F']=0.82; SS['G']=0.82
CY={'A':0.5}
PH={ # sequence replacements on stripped tokens
1:[(['məhkan','səs'],['məkan-səs']),(['etdiyə','də'],['etdikdə']),(['etdiyik','də'],['etdikdə']),(['məlumatiyyatla'],['məlumatı','yadda']),(['məlumatiyyat','da'],['məlumatı','yadda'])],
2:[(['növbət','təfə'],['növbəti','dəfə']),(['növbətdəfə'],['növbəti','dəfə'])],
3:[(['yeni','yetmələrdə'],['yeniyetmələrdə'])],
4:[(['necədən'],['nə','qədər']),(['nəyə','məsəsəsən'],['niyə']),(['nəyə','məsəsən'],['niyə'])],
7:[(['un','şəkilli'],['U-şəkilli']),(['dəli','ilə'],['Beləliklə'])]}
WORD={1:{'niyət':'Niyə','ipucuları':'ipucları'},2:{'bacarıqıdır':'bacarığıdır','bacarıqdır':'bacarığıdır','məlumata':'məlumatı','beynə':'Beyinə'},3:{'mani':'mane','yeniyyətmələrdə':'yeniyetmələrdə','aparlanan':'aparılan','soruqlamışdır':'sorğulamışdır','bilirsək':'bilirsiniz','3':'üç'},
4:{'unuturuq':'unuduruq','təcrübləndirəcək':'təəccübləndirəcək','təcübləndirəcək':'təəccübləndirəcək','əzmərləyir':'əzbərləyir','aparlıb':'aparılıb'},5:{'əqiqətən':'həqiqətən','meyərdir':'meyardır','meyyardır':'meyardır','aparlan':'aparılan'},
6:{'yaşamısızmı':'yaşamısınızmı','uğumlaşır':'uyğunlaşır','vəlki':'əvvəlki','xatırlamaqımız':'xatırlamağımız'},
7:{'ilmi':'elmi','aparlanan':'aparılan','xeyirdir':'xeyrdir','mütənazib':'mütənasib','qrafika':'qrafikə'}}
def strip(w): return re.sub(r'[^\wəğıİöüşçƏĞÖÜŞÇ-]','',w).lower()
def punct(w):
    m=re.search(r'[.,?!:;]+$',w); return m.group(0) if m else ''
def fix(i,W):
    T=[dict(w=w['w'],s=w['s'],e=w['e']) for w in W]
    for a,b in PH.get(i,[]):
        k=0
        while k<=len(T)-len(a):
            if [strip(x['w']) for x in T[k:k+len(a)]]==a:
                pu=punct(T[k+len(a)-1]['w']); cap=T[k]['w'][0].isupper()
                s,e=T[k]['s'],T[k+len(a)-1]['e']
                n=len(b); new=[]
                for j,x in enumerate(b):
                    t=s+(e-s)*j/n; te=s+(e-s)*(j+1)/n
                    new.append(dict(w=x,s=t,e=te))
                new[-1]['w']+=pu
                if cap: new[0]['w']=new[0]['w'][0].upper()+new[0]['w'][1:]
                T[k:k+len(a)]=new; k+=n
            else: k+=1
    for x in T:
        s=strip(x['w']); 
        if s in WORD.get(i,{}):
            r=WORD[i][s]; 
            if x['w'][0].isupper() and r[0].islower(): r=r[0].upper()+r[1:]
            x['w']=r+punct(x['w'])
    # tire merge
    M=[]
    for x in T:
        if M and (x['w'].startswith('-') or M[-1]['w'].endswith('-')):
            M[-1]['w']+=x['w'].lstrip() ; M[-1]['e']=x['e']
        else: M.append(x)
    return M
def split_sentence(S):
    # comma phrases then ≤3 balanced
    phr=[[]]
    for x in S:
        phr[-1].append(x)
        if x['w'].endswith(',') or x['w'].endswith(':'): phr.append([])
    phr=[p for p in phr if p]
    # merge tiny phrases (1 word) with next if total ≤3
    out=[]
    for p in phr:
        if out and len(out[-1])+len(p)<=3 and len(p)<=1: out[-1]+=p
        else: out.append(list(p))
    blocks=[]
    for p in out:
        k=math.ceil(len(p)/3); n=len(p); sizes=[n//k+(1 if j<n%k else 0) for j in range(k)]
        pos=0
        for sz in sizes: blocks.append(p[pos:pos+sz]); pos+=sz
    return blocks
def run(i):
    L='ABCDEFG'[i-1]; pid=f'xeyyam-t{i}'+os.environ.get('PIDSUF','')
    p=store.load(pid)
    W=json.load(open(B+f'tw{i}.json'))
    T=fix(i,W)
    sents=[[]]
    for x in T:
        sents[-1].append(x)
        if re.search(r'[.?!]$',x['w']): sents.append([])
    sents=[s for s in sents if s]
    # drop trailing outro words ("İzlədiyiniz ...") if present
    sents=[s for s in sents if not s[0]['w'].startswith('İzlədiyiniz')]
    blocks=[b for s in sents for b in split_sentence(s)]
    sc,at,d,_d0=SC[i]; w0,w1=at-0.1,at+d-0.4
    for sen in sents:
        s0=sen[0]['s']
        if at+d-1.3<s0<at+d-0.1: w1=min(w1,s0-0.03)
    keep=[]
    for j,b in enumerate(blocks):
        s=b[0]['s']; e=b[-1]['e']+0.12
        if j+1<len(blocks): e=min(e,blocks[j+1][0]['s']) if blocks[j+1][0]['s']-b[-1]['e']<0.5 else e
        if s>=w0 and s<w1: continue
        if s<w0 and e>w0: e=w0
        keep.append((s,e,' '.join(x['w'] for x in b)))
    subs=[c for c in p['clips'] if c.get('track')=='c1' and str(c.get('id','')).startswith('sub_')]
    tpl=subs[0]
    p['clips']=[c for c in p['clips'] if c not in subs]
    for j,(s,e,t) in enumerate(keep):
        c=dict(tpl); c['id']=f'sub_x{j}'; c['start']=round(s,3); c['srcIn']=0; c['srcOut']=round(e-s,3); c['text']=t
        c.pop('words',None) if 'words' in c else None
        p['clips'].append(c)
    for c in p['clips']:
        if c['track']=='v2': c['fadeOut']=1.0
    cx=CX[L]; cyv=CY.get(L,0.5)
    for v in [c for c in p['clips'] if c['track']=='v1']:
        fr=v.get('frame') or {}
        if fr.get('smoothZoom') or fr.get('push') or fr.get('pull'):
            fr=dict(fr); fr['s']=SS[L]; fr['aspect']='source'; fr['rotate']=0
            fr['keys']=[{**k,'cx':cx,'cy':cyv} for k in (fr.get('keys') or [{'t':v.get('srcIn',0)}])]
            v['frame']=fr
        else:
            v['frame']={'aspect':'source','s':SS[L],'mode':'auto','keys':[{'t':v.get('srcIn',0),'cx':cx,'cy':cyv}],'rotate':0}
        v['adjust']={**(v.get('adjust') or {}),**ADJ[L],'mirror':True}
    store.save(pid,p,p.get('revision'))
    print(pid,len(keep),'blocks; cx',cx)
    for s,e,t in keep[:6]+keep[-3:]: print(f'  {s:5.2f}-{e:5.2f} {t}')
if __name__=='__main__':
    for i in map(int,sys.argv[1:]): run(i)
