import os
import sys,json,subprocess,wave,numpy as np
L,i=sys.argv[1],int(sys.argv[2]); thr=float(sys.argv[3]) if len(sys.argv)>3 else 420
src=f'/tmp/claude-0/new_xeyyam/t/{L}2_cyan.mp4'
import glob
cw=glob.glob(f'/root/montaj-data/projects/xeyyam-t{i}/media/derived/*.clean.wav')[0]
subprocess.run(f"ffmpeg -v error -y -i {cw} -vn -ac 1 -ar 16000 /tmp/claude-0/new_xeyyam/tz.wav",shell=True,check=True)
w=wave.open('/tmp/claude-0/new_xeyyam/tz.wav'); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
fr=320; n=len(a)//fr; e=np.array([np.sqrt(np.mean(a[k*fr:(k+1)*fr]**2)) for k in range(n)])
sp=e>thr
# smooth: speech if any frame in +-2 is speech (avoid tiny dips)
sm=np.convolve(sp.astype(int),np.ones(3,int),'same')>0
dur=n*0.02
cuts=[];k=0
while k<n:
    if not sm[k]:
        j=k
        while j<n and not sm[j]: j+=1
        gs,ge=k*0.02,j*0.02
        if gs>0.05 and j<n and (ge-gs)>float(os.environ.get('TG_MIN','0.31')):   # interior pause
            cuts.append([round(gs+float(os.environ.get('TG_PE','0.10')),2),round(ge-float(os.environ.get('TG_PS','0.10')),2)])
        k=j
    else: k+=1
import os
mf=f'/tmp/claude-0/new_xeyyam/manual{i}.json'
if os.path.exists(mf):
    for ma,mb in json.load(open(mf)):
        cuts=[c for c in cuts if not (c[0]<mb+0.05 and c[1]>ma-0.05)]+[[ma,mb]]
    cuts.sort()
tot=sum(b-a for a,b in cuts)
print(L,i,'pauses cut',len(cuts),'removed s',round(tot,2),cuts)
json.dump({'cuts':cuts},open(f'/tmp/claude-0/new_xeyyam/pausemap{i}.json','w'))
tend=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',src]))
M=[];prev=0.0
for ca,cb in cuts: M.append([prev,ca]); prev=cb
M.append([prev,round(tend,3)])
subprocess.run(['python3','/tmp/claude-0/new_xeyyam/build_gen.py',L,json.dumps(M),f'/tmp/claude-0/new_xeyyam/t/{L}3_cyan.mp4',src],check=True,cwd='/tmp/claude-0/new_xeyyam')
print(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f'/tmp/claude-0/new_xeyyam/t/{L}3_cyan.mp4']).decode().strip(),'(was',round(tend,2),')')
