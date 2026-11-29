import sys,glob,subprocess,numpy as np,wave
i=int(sys.argv[1]); L={4:'D',5:'E',6:'F',7:'G'}[i]
cw=glob.glob(f'/root/montaj-data/projects/xeyyam-t{i}/media/derived/*.clean.wav')[0]
def rd(f):
    w=wave.open(f); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float64); ch=w.getnchannels(); sr=w.getframerate()
    return a.reshape(-1,ch),sr
c,sr=rd(cw)
subprocess.run(f"ffmpeg -v error -y -i /tmp/claude-0/new_xeyyam/t/{L}3_cyan.mp4 -vn -ac {c.shape[1]} -ar {sr} -af highpass=f=75 /tmp/claude-0/new_xeyyam/orig_hp.wav",shell=True,check=True)
o,_=rd('/tmp/claude-0/new_xeyyam/orig_hp.wav'); n=min(len(o),len(c)); o=o[:n]; c0=c[:n].copy()
mono=c0.mean(1); fr=int(sr*0.02); nf=n//fr
e=np.array([np.sqrt(np.mean(mono[k*fr:(k+1)*fr]**2)) for k in range(nf)])
sp=e>200
m=np.zeros(n)
k=1
while k<nf:
    if sp[k-1] and not sp[k]:
        j=k
        while j<nf and not sp[j]: j+=1
        if (j-k)*0.02>=0.15 or j>=nf:
            t0=k*fr-int(0.05*sr); t1=k*fr+int(0.14*sr)
            t0=max(t0,0); t1=min(t1,n)
            ramp=int(0.04*sr)
            seg=np.ones(t1-t0); seg[:ramp]=np.linspace(0,1,ramp); seg[-ramp:]=np.linspace(1,0,ramp)
            m[t0:t1]=np.maximum(m[t0:t1],seg)
        k=j
    else: k+=1
out=c0+0.55*m[:,None]*(o-c0)
c[:n]=out
import struct
w=wave.open(cw+'.tmp','wb'); w.setnchannels(c.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.clip(c,-32768,32767).astype(np.int16).tobytes()); w.close()
import os; os.replace(cw+'.tmp',cw)
print('postclean',i,'tail zones',int((np.diff(m>0).sum())/2))
