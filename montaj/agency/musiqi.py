"""Reklam/Reels üçün öz kodumuzla yazılan musiqi (lisenziya problemi yoxdur): pop-house, hissələri videonun keçidlərinə bağlıdır.

make(D, END, b, t0, secs, seed, tr, var) -> (n, 2) float, 48 kHz
  D — uzunluq (s); END — danışığın bitdiyi an (final akkordu); b — bir vuruş (s, 0.5 = 120 BPM); t0 — birinci vuruş;
  secs — [(başlanğıc vuruş, tip)]: a groove, b sakit, c yüksəliş, d tam güc; seed/tr/var — hər videoya fərqli musiqi (toxum/ton/melodiya).
"""
# ruff: noqa
import numpy as np
from functools import lru_cache
SR=48000
def make(D,END,b,t0,secs,seed=3,tr=0,var=0):   # secs: [(başlanğıc vuruş, tip)], tip: a groove, b sakit, c yüksəliş, d tam güc
    n=int(D*SR); N=n+5*SR; rg=np.random.default_rng(seed); B={k:np.zeros((N,2)) for k in('dr','bs','kd','rv')}; F=lambda m:440*2**((m+tr-69)/12); T=lambda d:np.arange(int(d*SR))/SR; M=np.zeros(N)
    def add(k,x,t,g,p=0,rv=0):
        i=int(t*SR)
        if i<0 or i>=n: return
        y=np.stack([x*(1-max(0,p)),x*(1+min(0,p))],1)*g; B[k][i:i+len(x)]+=y
        if rv: B['rv'][i:i+len(x)]+=y*rv
    def nz(d,lo,hi): m=int(d*SR); x=np.fft.rfft(rg.standard_normal(m)); f=np.fft.rfftfreq(m,1/SR); y=np.fft.irfft(x/np.sqrt(1+(f/hi)**6)/np.sqrt(1+(lo/np.maximum(f,1))**6),m); return y/np.abs(y).max()
    t=T(.34); kick=np.tanh(1.6*np.sin(2*np.pi*(48*t+7.5*(1-np.exp(-t*32))))*np.exp(-t*9))*np.minimum(1,t/.001); kick[:240]+=.35*nz(.005,1500,8000)[:240]*np.linspace(1,0,240)
    t=T(.26); clap=nz(.26,900,7500)*(np.exp(-t*20)+sum(.7*np.exp(-np.abs(t-q)*420) for q in(.0,.011,.022))); clap/=np.abs(clap).max()
    t=T(.09); snap=nz(.09,1600,5200)*np.exp(-t*70); hat=nz(.09,7500,15000)*np.exp(-t*75); t=T(.2); oh=nz(.2,6500,14000)*np.exp(-t*17); t=T(.07); shk=nz(.07,5000,11000)*np.sin(np.pi*t/.07)**1.5
    @lru_cache(None)
    def bass(m,d): t=T(d); f=F(m); y=np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t)+.28*np.sin(6*np.pi*f*t)*np.exp(-t*9); return np.tanh(1.7*y)*np.minimum(1,t/.004)*np.minimum(1,(d-t)/.025)
    @lru_cache(None)
    def piano(m,d,v=1): t=T(d); f=F(m); return sum(np.sin(2*np.pi*f*k*np.sqrt(1+.0004*k*k)*t+k*1.3)*np.exp(-t*(2.2+1.3*k))*v**(k-1)/k**1.15 for k in range(1,9))*np.minimum(1,t/.0015)*np.minimum(1,(d-t)/.05)
    @lru_cache(None)
    def pluck(m,d=.5): t=T(d); f=F(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*7)+.55*np.sin(2*np.pi*f*4*t)*np.exp(-t*20)+.3*np.sin(2*np.pi*f*2.01*t)*np.exp(-t*10)+.12*np.sin(2*np.pi*f*9.2*t)*np.exp(-t*50))*np.minimum(1,t/.0012)*np.minimum(1,(d-t)/.05)
    CH=[(41,(57,60,64,67)),(43,(59,62,67,71)),(45,(60,64,67,69)),(48,(55,60,64,71))]; ME=[(0,76),(.75,79),(1.5,76),(2.25,74),(3,72),(3.5,74)],[(0,74),(.75,79),(1.5,74),(2.5,71),(3,74),(3.5,76)],[(0,76),(.75,81),(1.5,79),(2.25,76),(3,72),(3.5,71)],[(0,72),(.75,76),(1.5,79),(2.5,79),(3,76),(3.5,74)]
    if var:   # ikinci melodiya: daha sakit, düşündürücü başlanğıc, açıq final
        CH=[(45,(57,60,64,67)),(41,(57,60,64,69)),(48,(55,60,64,67)),(43,(55,59,62,69))]; ME=[(0,69),(1,72),(1.5,76),(2.5,74),(3.5,72)],[(0,72),(1,69),(1.5,72),(2.5,76),(3.5,74)],[(0,79),(1,76),(1.5,74),(2.5,76),(3.5,72)],[(0,74),(1,71),(1.5,74),(2.5,79),(3.25,76)]
    nb=int((END-t0)/b); sec=lambda q:[s for a,s in secs if a<=q+1e-6][-1]; st={a for a,_ in secs}
    for q in range(nb+1):
        u=t0+q*b; s=sec(q); r,c=CH[(q//4)%4]; w=q%4; full=s in'ad'; nx=(q+1) in st
        if u>END-.05: break
        if full or (s=='c'): 
            if not (s=='c' and nx): add('dr',kick,u,.95 if full else .6); e=T(.3); i=int(max(0,u)*SR); M[i:i+len(e)]=np.maximum(M[i:i+len(e)],np.exp(-e*10))
        if w in(1,3) and s!='c': add('dr',clap if full else snap,u,.42 if s=='d' else .34,.0,.35)
        if s=='c': 
            for h in range(2 if q%8<4 else 4): add('dr',clap,u+h*b/(2 if q%8<4 else 4),.10+.02*(q%8),0,.2)
        for h in range(4):
            v=u+h*b/4+(b*.028 if h%2 else 0); add('dr',shk,v,(.10,.05,.13,.06)[h]*(1 if full else .6),.3)
            if full and h==2: add('dr',oh,v,.17,-.25)
            if s=='d' and h%2: add('dr',hat,v,.10,.35)
        if nx and full:
            for h in(1,2,3): add('dr',clap,u+h*b/4,.16+.07*h,0,.3)
        if full or s=='b':
            for o,d in (((0,.42),(.75,.22),(1.5,.4),(2.5,.42),(3.25,.22),(3.5,.42)) if full else ((0,1.6),(2.5,1.2))):
                if int(o)==w: add('bs',bass(r-(12 if r>44 else 0),d*b*1.5),u+(o-w)*b,.40 if full else .26)
        for o in ((0,.75,1.5,2.5,3.25) if s in'ad' else (0,2) if s=='b' else (0,.5,1,1.5,2,2.5,3,3.5)):
            if int(o)==w: [add('kd',piano(m,.55 if s!='b' else 1.6,1 if s=='d' else .8),u+(o-w)*b+j*.004,.10 if s!='c' else .05+.008*(q%8),(-.3,.3,-.15,.2)[j],.35) for j,m in enumerate(c)]
        if s in'abd':
            for o,m in ME[(q//4)%4]:
                if int(o)==w: add('kd',pluck(m),u+(o-w)*b,.19 if s=='d' else .15,(-.25,.25)[int(o*2)%2],.5); s=='d' and add('kd',pluck(m+12),u+(o-w)*b,.07,(.3,-.3)[int(o*2)%2],.6)
    for a,s in secs:
        u=t0+a*b
        if a and s in'ad': x=nz(1.7,3500,13000)*np.exp(-T(1.7)*3); add('dr',x,u,.26)
        if s=='c': z=[p for p,_ in secs if p>a][0]; d=(z-a)*b; e=T(d); add('dr',nz(d,1200,9000)*(e/d)**2,u,.34)
    e=T(2.4)   # final: tək akkord vuruşu
    for j,m in enumerate((41,53,60,64,69,72,76)): add('kd',piano(m,2.4),END+.04,.15,(-.3,.3)[j%2],.5)
    add('dr',kick,END+.04,1.); add('dr',nz(1.7,3500,13000)*np.exp(-T(1.7)*2.6),END+.04,.24); [add('kd',pluck(m,.9),END+.55+j*b/2,.15,(-.3,.3)[j%2],.7) for j,m in enumerate((76,79,84))]
    L=N; e=T(1.3); ir=np.stack([nz(1.3,300,6500)*np.exp(-e*5) for _ in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); m=2**int(np.ceil(np.log2(N+len(ir)))); wet=np.fft.irfft(np.fft.rfft(B['rv'],m,axis=0)*np.fft.rfft(ir,m,axis=0),m,axis=0)[:N]
    g=(1-.55*M)[:,None]; x=B['dr']+B['bs']*g+B['kd']*g+.5*wet*g; x=x[:n]; X=np.fft.rfft(x,axis=0); f=np.fft.rfftfreq(n,1/SR); X*=(1-.38*np.exp(-(np.log2(np.maximum(f,1)/2000)/.8)**2))[:,None]/np.sqrt(1+(32/np.maximum(f,1))**4)[:,None]   # nitqin aydınlıq zolağında yer
    x=np.fft.irfft(X,n,axis=0); x=np.tanh(x*1.15); x[-int(.6*SR):]*=np.linspace(1,0,int(.6*SR))[:,None]; return x
