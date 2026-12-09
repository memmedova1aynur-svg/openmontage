import os
DATA = os.path.expanduser(os.environ.get('MONTAJ_DATA_DIR', '~/montaj-data'))
SRC = os.environ.get('REEL_SRC_PROJECT', 'aynur-hekimova')
import json, sys, subprocess
r, pid, mid = sys.argv[1:4]
m=json.load(open(f'{DATA}/projects/{pid}/montaj.json'))
v=sorted([c for c in m['clips'] if c['track']=='v1'],key=lambda c:c.get('order',0))
P=[[round(c['srcIn'],2),round(c['srcOut'],2)] for c in v];print('P=',P)
ov=[(a,b) for a,b in zip(P,P[1:]) if b[0]<a[1]-0.05]; print('OVERLAP',ov)
w=json.load(open(f'{r}/w2.json'))
L=[(x['w'],round(x['s'],2),round(x['e'],2)) for x in w if (x['e']-x['s'])>0.3 and (x['e']-x['s'])/max(1,len(x['w']))>0.14 and any(a<=x['s']<=b for a,b in P)]
print('LONG:',L)
R=[[max(s-0.4,0),e+0.4] for _,s,e in L]
for a,b in P: R+= [[a-0.3,a+0.4],[b-0.4,b+0.3]] if False else []
R.sort(); M=[]
for a,b in R:
  if M and a<=M[-1][1]+0.3: M[-1][1]=max(M[-1][1],b)
  else: M.append([round(a,2),round(b,2)])
subprocess.run(['rm','-f']+[f'{r}/spec_{i}.png' for i in range(30)])
subprocess.run(['python3',os.path.join(os.path.dirname(os.path.abspath(__file__)),'spec.py'),f'{DATA}/projects/{SRC}/media/originals/{mid}.mp4',r,pid,json.dumps(M)])
