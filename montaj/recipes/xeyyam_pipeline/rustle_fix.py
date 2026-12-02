import sys,glob,subprocess,numpy as np,wave,shutil
from numpy.lib.stride_tricks import sliding_window_view as sw
from rustle import analyse
i=int(sys.argv[1]); gain=float(sys.argv[2]) if len(sys.argv)>2 else 0.25
cw=glob.glob(f'/root/montaj-data/projects/xeyyam-t{i}/media/derived/*.clean.wav')[0]
shutil.copy(cw,f'/tmp/claude-0/new_xeyyam/clean{i}_backup.wav')
def rd(f):
    w=wave.open(f); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float64); ch=w.getnchannels(); return a.reshape(-1,ch),w.getframerate()
c,sr=rd(cw)
subprocess.run(f"ffmpeg -v error -y -i {cw} -vn -ac 1 -ar 16000 /tmp/claude-0/new_xeyyam/q.wav",shell=True,check=True)
w=wave.open('/tmp/claude-0/new_xeyyam/q.wav'); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
n,fr,flat,el,eh,v=analyse(a)
def med(x,k):
    xp=np.pad(x,k//2,mode='edge'); return np.median(sw(xp,k),axis=1)
act=el>np.percentile(el,30); burst=el>2.2*med(el,21)
f=act&(v<0.4)&(el>3*eh)&burst&(flat>0.03)
fd=f.copy(); fd[1:]|=f[:-1]; fd[:-1]|=f[1:]
g=np.ones(n); g[fd]=gain
# smooth gain at 16k frame rate -> sample rate
t=np.arange(len(c))/sr; tf=(np.arange(n)+0.5)*0.02
gs=np.interp(t,tf,g)
k=int(sr*0.015); gs=np.convolve(gs,np.ones(k)/k,'same')
out=c*gs[:,None]
# extra: gentle highpass 90 Hz via ffmpeg after write
tmp=cw+'.tmp.wav'
w=wave.open(tmp,'wb'); w.setnchannels(c.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.clip(out,-32768,32767).astype(np.int16).tobytes()); w.close()
subprocess.run(f"ffmpeg -v error -y -i {tmp} -af highpass=f=90 {cw}",shell=True,check=True)
import os; os.remove(tmp)
print('flagged frames',int(fd.sum()),'of',n,'=',round(fd.sum()*0.02,1),'s')
