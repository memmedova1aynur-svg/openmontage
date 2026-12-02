import sys,subprocess,glob,re,os,statistics as st
os.environ.setdefault('MONTAJ_DATA_DIR',os.path.expanduser('~/montaj-data'))
sys.path.insert(0,'/home/user/openmontage')
import numpy as np,wave
i=int(sys.argv[1]); times=[float(x) for x in sys.argv[2:]]
log=open(f'/tmp/claude-0/new_xeyyam/render_{i}.log').read()
O=re.search(r'(/root/montaj-data/out/xeyyam-t%d/xeyyam-t%d_r\d+\.mp4)'%(i,i),log).group(1)
print(O)
from montaj import store
p=store.load(f'xeyyam-t{i}')
s=sorted([c for c in p['clips'] if c['track']=='c1'],key=lambda c:c['start'])
print(' | '.join(f"{c['start']:.1f} {c['text']}" for c in s))
subprocess.run(f"ffmpeg -v error -y -i {O} -vn -ac 1 -ar 16000 /tmp/claude-0/new_xeyyam/chk.wav",shell=True)
w=wave.open('/tmp/claude-0/new_xeyyam/chk.wav'); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
ev=np.array([np.sqrt(np.mean(a[k:k+800]**2)) for k in range(0,len(a)-800,800)]); run=0
for k,v in enumerate(ev):
    if v<700: run+=1
    else:
        if run*0.05>=0.4: print('pause',round((k-run)*0.05,2),round(run*0.05,2))
        run=0
print('start',int(np.sqrt(np.mean(a[:960]**2))),'tail',[int(x) for x in ev[-6:]])
from montaj import reframe; from pathlib import Path
d=len(a)/16000
fc=reframe.detect_faces(Path(O),1,d-3,step=3)
cx=[x['faces'][0]['x']+x['faces'][0]['w']/2 for x in fc if x['faces']]
print('face',round(st.median(cx),3),round(min(cx),3),round(max(cx),3),'dur',round(d,1))
args='';
for n,t in enumerate(times):
    subprocess.run(f"ffmpeg -v error -y -ss {t} -i {O} -frames:v 1 -vf scale=200:-1 /tmp/claude-0/new_xeyyam/ck_{n}.png",shell=True); args+=f" -i /tmp/claude-0/new_xeyyam/ck_{n}.png"
subprocess.run(f"ffmpeg -v error -y {args} -filter_complex hstack={len(times)} /tmp/claude-0/new_xeyyam/ck.png",shell=True)
