import sys,glob,shutil,numpy as np,wave
i=int(sys.argv[1]); K=float(sys.argv[2]) if len(sys.argv)>2 else 7.0
cw=glob.glob(f'/root/montaj-data/projects/xeyyam-t{i}/media/derived/*.clean.wav')[0]
shutil.copy(cw,f'/tmp/claude-0/new_xeyyam/clean{i}_pre_declick.wav')
w=wave.open(cw); ch=w.getnchannels(); sr=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float64).reshape(-1,ch); w.close()
def hp(x,fc=3000):
    S=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); S[f<fc]=0; return np.fft.irfft(S,len(x))
from numpy.lib.stride_tricks import sliding_window_view as sw
out=a.copy(); total=0
for c in range(ch):
    x=a[:,c]; h=hp(x)
    win=int(sr*0.010)|1
    ab=np.abs(h)
    # robust local scale: rolling median of |h| over 10 ms (subsample for speed)
    step=win//2
    idxs=np.arange(0,len(ab)-win,step); med=np.array([np.median(ab[k:k+win]) for k in idxs])*1.48+1.0
    scale=np.interp(np.arange(len(ab)),idxs+win//2,med)
    cand=np.where(ab>K*scale)[0]
    # cluster
    clusters=[]; 
    for p in cand:
        if clusters and p-clusters[-1][1]<=10: clusters[-1][1]=p
        else: clusters.append([p,p])
    y=x.copy(); n=0
    for p0,p1 in clusters:
        if p1-p0>40: continue            # long events (plosives/fricatives) are speech: skip
        l=max(p0-8,1); r=min(p1+9,len(x)-2)
        # linear interpolation across the click for the HF part only: replace x by x - h in window + smooth
        xs=np.arange(l,r+1)
        hl=np.interp(xs,[l-1,r+1],[h[l-1],h[r+1]])
        y[l:r+1]=x[l:r+1]-h[l:r+1]+hl
        n+=1
    out[:,c]=y; total+=n
print('clicks repaired',total//ch,'per min',round(total/ch/(len(a)/sr/60),1))
tmp=cw+'.tmp'
w=wave.open(tmp,'wb'); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.clip(out,-32768,32767).astype(np.int16).tobytes()); w.close()
import os; os.replace(tmp,cw)
