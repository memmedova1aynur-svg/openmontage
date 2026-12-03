import os
import json, os, subprocess, numpy as np
from pathlib import Path
P=Path(os.path.expanduser("~/montaj-data/projects/"+os.environ.get("MONTAJ_PID","project"))); VID="m_347b700b54"
SRC=str(P/"media/originals"/f"{VID}.mp4")
def load_words():
    a=json.load(open(P/"analysis"/f"{VID}.json")); ws=[dict(w) for w in a["words"]]
    fix={7:"işləyirsiniz",24:"istəyirsiniz.",28:"dərsdən",37:"nələri",41:"psixikasına",57:"sonluğu",69:"məktəbə",90:"nağılınızı",94:"siz",99:"inkişafında"}
    out=[]
    patch=json.load(open("ad_patch.json"))
    pf={"Maniyəsi":"Maneəsi","nə":"nəyi","Köməkçi":"Köməkçi"}
    for i,w in enumerate(ws):
        if i==55: continue            # səhv tanınmış "Oynayır." çıxarılır
        if i==55-0: pass
        w=dict(w); 
        if i in fix: w["w"]=fix[i]
        out.append({"w":w["w"],"s":w["s"],"e":w["e"],"i":i})
        if i==54:                      # "nədir?"-dən sonra tapılmış cümlə
            for pw in patch[3:]:
                out.append({"w":pf.get(pw["w"],pw["w"]),"s":pw["s"],"e":pw["e"],"i":None})
    out[0]["w"]="Nağıl"
    # "ifadə" sözü ikinci sözdən sonra "nəyi ifadə" qalır; "Maneəsi nəyi ifadə edir?"
    return out
def rms_series():
    r=subprocess.run(["ffmpeg","-v","error","-i",SRC,"-vn","-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
    x=np.frombuffer(r,np.int16).astype(float)/32768; n=160
    k=len(x)//n; return np.sqrt((x[:k*n].reshape(k,n)**2).mean(axis=1)), len(x)/16000
def plan(min_pause=0.28):
    W=load_words(); rms,dur=rms_series(); act=rms[rms>np.percentile(rms,50)]; sp=np.median(act); thr=sp*0.30
    q=rms<thr; runs=[]; i=0
    while i<len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]: j+=1
            if (j-i)*0.01>=min_pause: runs.append((i*0.01,j*0.01))
            i=j
        else: i+=1
    mr=[]
    for a,b in runs:
        if mr and a-mr[-1][1]<0.16: mr[-1]=(mr[-1][0],b)
        else: mr.append((a,b))
    runs=mr
    t0=max(0.0,W[0]["s"]+0.02); t1=min(dur,W[-1]["e"]+0.32)
    cuts=[]
    for a,b in runs:
        if a<t0+0.3 or b>t1-0.2: continue
        ca,cb=a+0.07,b-0.10
        if cb-ca>=0.18: cuts.append((round(ca,2),round(cb,2)))
    kept=[]; cur=t0
    for a,b in cuts: kept.append((cur,a)); cur=b
    kept.append((cur,t1))
    return W,kept,cuts,dur
if __name__=="__main__":
    W,kept,cuts,dur=plan()
    newd=sum(b-a for a,b in kept)
    print("söz sayı",len(W),"| kəsim sayı",len(cuts),"| orijinal",round(dur,1),"s → yeni",round(newd,1),"s")
    for a,b in cuts: print(f"  kəsilir {a:.2f}-{b:.2f} ({b-a:.2f}s)")
    print(" ".join(f"{w['w']}@{w['s']:.1f}" for w in W))
