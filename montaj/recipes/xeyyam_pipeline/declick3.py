import sys,numpy as np,wave
sys.path.insert(0,'/tmp/claude-0/new_xeyyam')
from imp import hp,rolling_median
src,dst=sys.argv[1],sys.argv[2]; c=float(sys.argv[3]) if len(sys.argv)>3 else 3.5
w=wave.open(src); ch=w.getnchannels(); sr=w.getframerate(); A=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float64).reshape(-1,ch); w.close()
x=A[:,0].copy()
for it in range(2):
    h=hp(x,sr,3000)
    env=rolling_median(np.abs(h),97)+2.0
    lim=c*env
    # smooth the limit slightly so it doesn't follow the clicks themselves
    k=25; lim=np.convolve(lim,np.ones(k)/k,'same')
    hc=np.clip(h,-lim,lim)
    x=x-h+hc
    print('iter',it,'shaved energy share %',round(100*np.sum((h-hc)**2)/np.sum(h**2),2))
out=np.repeat(x[:,None],ch,axis=1)
w=wave.open(dst,'wb'); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.clip(out,-32768,32767).astype(np.int16).tobytes()); w.close()
