import numpy as np,wave,glob,subprocess,sys
def L(f):
    w=wave.open(f); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
def analyse(a,sr=16000):
    fr=int(sr*0.02); n=len(a)//fr
    X=a[:n*fr].reshape(n,fr)*np.hanning(fr); S=np.abs(np.fft.rfft(X,axis=1))+1e-9; fq=np.fft.rfftfreq(fr,1/sr)
    band=(fq>150)&(fq<3000)
    flat=np.exp(np.log(S[:,band]**2).mean(1))/ (S[:,band]**2).mean(1)
    e_low=S[:,(fq>100)&(fq<2000)].sum(1); e_hi=S[:,(fq>4000)&(fq<8000)].sum(1)+1
    # voicing: autocorrelation peak
    voiced=np.zeros(n)
    for k in range(n):
        x=a[k*fr:(k+1)*fr]; x=x-x.mean()
        if np.sqrt((x**2).mean())<50: continue
        ac=np.correlate(x,x,'full')[len(x)-1:]; ac=ac/(ac[0]+1e-9)
        lo,hi=int(sr/400),int(sr/70)
        voiced[k]=ac[lo:hi].max()
    return n,fr,flat,e_low,e_hi,voiced
if __name__=='__main__':
    for i in (4,5,6,7):
        cw=glob.glob(f'/root/montaj-data/projects/xeyyam-t{i}/media/derived/*.clean.wav')[0]
        subprocess.run(f"ffmpeg -v error -y -i {cw} -vn -ac 1 -ar 16000 /tmp/claude-0/new_xeyyam/q.wav",shell=True)
        a=L('/tmp/claude-0/new_xeyyam/q.wav'); n,fr,flat,el,eh,v=analyse(a)
        flag=(flat>0.30)&(el>np.percentile(el,55))&(el>3*eh)&(v<0.45)
        print(i,'flagged frames/min',round(flag.sum()/(n*0.02/60),1),'share %',round(100*flag.mean(),1))
