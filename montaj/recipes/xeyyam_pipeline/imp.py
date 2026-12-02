import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
def hp(x,sr,fc):
    S=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr); S[f<fc]=0; return np.fft.irfft(S,len(x))
def rolling_median(x,k):
    # approximate: median over blocks via strided windows on decimated grid
    pad=k//2; xp=np.pad(x,pad,mode='edge')
    out=np.empty(len(x))
    B=200000
    for s in range(0,len(x),B):
        e=min(len(x),s+B); out[s:e]=np.median(sw(xp[s:e+2*pad],k),axis=1)
    return out
def detect(x,sr,fc=4000,k=73,ratio=5.0,minamp=60):
    h=hp(x,sr,fc); ab=np.abs(h)
    med=rolling_median(ab,k)+1
    cand=np.where((ab>ratio*med)&(ab>minamp))[0]
    ev=[]
    for p in cand:
        if ev and p-ev[-1][1]<=24: ev[-1][1]=p
        else: ev.append([p,p])
    ev=[e for e in ev if (e[1]-e[0])<=48]   # <=1 ms
    return h,ev
