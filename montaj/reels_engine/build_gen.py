import os
import sys, json, math, subprocess, re, html as H, os
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,"/home/user/openmontage"); sys.path.insert(0,".")
from montaj.render import color_filters, sharpen_filter, zoom_filter
import build as B
from _common import P, look, frame_filters2, FR
from gen_cfg import CFG
KEY=sys.argv[1]; C=CFG[KEY]; VID=C["vid"]; SRC=str(P/"media/originals"/f"{VID}.mp4")
WORK=Path(".").resolve(); FPS=30; Wd,Ht=1080,1920
E=H.escape
norm=lambda w: re.sub(r"[^\wəğıöüşçƏĞİÖÜŞÇ-]","",w.lower())
# ---------------- sözlər ----------------
A=json.load(open(P/"analysis"/f"{VID}.json")); DUR=A["duration"]
W=[]
for i,w in enumerate(A["words"]):
    t=C["fixes"].get(i,w["w"])
    if t is None: continue
    W.append(dict(w=t,s=w["s"],e=w["e"],i=i,cap=(i not in C["nocap"])))
W[0]["w"]=W[0]["w"][0].upper()+W[0]["w"][1:]
byi={w["i"]:k for k,w in enumerate(W)}
# ---------------- kəsim planı ----------------
r=subprocess.run(["ffmpeg","-v","error","-i",SRC,"-vn","-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout
x=np.frombuffer(r,np.int16).astype(float)/32768; rms=np.sqrt((x[:len(x)//160*160].reshape(-1,160)**2).mean(axis=1))
sp=np.median(rms[rms>np.percentile(rms,50)]); thr=sp*0.30
qz=rms<thr; runs=[]; i=0
while i<len(qz):
    if qz[i]:
        j=i
        while j<len(qz) and qz[j]: j+=1
        if (j-i)*0.01>=0.28: runs.append((i*0.01,j*0.01))
        i=j
    else: i+=1
mr=[]
for a,b in runs:
    if mr and a-mr[-1][1]<0.16: mr[-1]=(mr[-1][0],b)
    else: mr.append((a,b))
t0=max(0.0,W[0]["s"]+0.02); t1=min(DUR,W[-1]["e"]+0.32); cuts=[]
for a,b in mr:
    if a<t0+0.3 or b>t1-0.2: continue
    ca,cb=a+0.07,b-0.10
    if cb-ca>=0.18: cuts.append((round(ca,2),round(cb,2)))
KEPT=[]; cur=t0
for a,b in cuts: KEPT.append((cur,a)); cur=b
KEPT.append((cur,t1))
q=lambda t: round(t*FPS)/FPS
KEPT=[(q(a),q(b)) for a,b in KEPT]; starts=[]; acc=0.0
for a,b in KEPT: starts.append(acc); acc+=b-a
TOT=acc
def omap(t):
    for (a,b),s in zip(KEPT,starts):
        if a<=t<=b: return s+(t-a)
    for (a,b),s in zip(KEPT,starts):
        if a>t: return s
    return TOT
def _k(idx):
    if idx in byi: return byi[idx]
    c=[i for i in byi if i<=idx]; return byi[max(c)] if c else 0
def tw(idx): return omap(W[_k(idx)]["s"])          # orijinal söz indeksi -> yeni vaxt
def te(idx): return omap(W[_k(idx)]["e"])
# ---------------- cümlələr və yaxınlaşma ----------------
SENT=[0]+[k+1 for k,w in enumerate(W[:-1]) if w["w"][-1] in ".?!"]
ZT=[1.05,1.07,1.03,1.10,1.02,1.08,1.00,1.09,1.04,1.11,1.02,1.08,1.10,1.07,1.03,1.09,1.00,1.08,1.04,1.10,1.02,1.07,1.05,1.09,1.03,1.08]
fs=FR[VID]["s"] if FR[VID].get("mode")!="none" else 1.0; ffs=1.0/fs; zcap=1.18/ffs
zcap=C.get("zmax",1.18)/ffs
ZT=[min(z*(1.08 if C.get("zmax") else 1.0),zcap) for z in ZT]
def sent_of(t):
    k=0
    for j,si in enumerate(SENT):
        if W[si]["s"]<=t+0.01: k=j
    return k
chunks=[]
for (a,b) in KEPT:
    cut=[a]
    for j,si in enumerate(SENT):
        s=q(W[si]["s"]-0.02)
        if a+0.35<s<b-0.35: cut.append(s)
    cut.append(b)
    for k in range(len(cut)-1):
        ca,cb=cut[k],cut[k+1]; cand=[j for j,si in enumerate(SENT) if ca-0.6<=W[si]["s"]<=ca+0.05]
        chunks.append(dict(a=ca,b=cb,sent=(cand[-1] if cand else sent_of(ca+0.05)),at_sent=bool(cand)))
za=1.0
for c in chunks:
    c["za"]=za; c["zb"]=ZT[c["sent"]%len(ZT)] if c["at_sent"] else za; za=c["zb"]
# ---------------- altyazı hissələri ----------------
def make_cues(LIM,STOP={"və","ki","də","ilə","bir","bu","hər","isə","yəni","ya","da","amma","üçün","siz"}):
    ws=[w for w in W if w["cap"]]; groups=[]; cur=[]
    for k,w in enumerate(ws):
        txt=" ".join(x["w"] for x in cur+[w])
        if cur and len(txt)>2*LIM:
            carry=[]
            while len(cur)>1 and norm(cur[-1]["w"]) in STOP: carry.insert(0,cur.pop())
            groups.append(cur); cur=carry
        cur.append(w); t2=" ".join(x["w"] for x in cur); end=w["w"][-1] in ".?!"; soft=w["w"][-1] in ",;"
        gap=(ws[k+1]["s"]-w["e"]) if k+1<len(ws) else 9
        if end or (soft and len(t2)>=LIM-4) or gap>0.5: groups.append(cur); cur=[]
    if cur: groups.append(cur)
    return groups
EMPH={norm(x) for x in C["emph"]}
def cue_html(g,LIM):
    lines=B.balance([w["w"] for w in g],LIM)
    return "<br>".join(" ".join(f'<span class="m">{E(t)}</span>' if norm(t) in EMPH else E(t) for t in ln) for ln in lines)
items=[]; IMG={}
def png(i):
    if i not in IMG: IMG[i]=Image.open(WORK/"gen"/f"{i}.png").convert("RGBA")
    return IMG[i]
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def put(c,im,x,y,a=1.0):
    if a<=0.01: return
    if a<0.99:
        r_,g_,b_,al=im.split(); im=Image.merge("RGBA",(r_,g_,b_,al.point(lambda v:int(v*a))))
    c.alpha_composite(im,(int(x),int(y)))
def timed_cues(groups,pref="cap"):
    ct=[]
    for n,g in enumerate(groups): ct.append(dict(id=f"{pref}{n}",t0=max(0.0,omap(g[0]["s"])-0.03)))
    for i,c in enumerate(ct): c["t1"]=ct[i+1]["t0"] if i+1<len(ct) else TOT
    return ct
def cue_at(ct,t):
    for c in ct:
        if c["t0"]<=t<c["t1"]: return c
    return None
BOLDCSS="#t{font-family:MontBold;font-size:56px;line-height:1.2;text-align:center;color:#fff;text-shadow:0 4px 16px rgba(20,20,10,.85);width:980px;padding:6px 0 10px} .m{background:linear-gradient(transparent 62%,rgba(244,215,122,.95) 62%);padding:0 4px;color:#fff}"
SFX={"pop":(-22,"sfx4/pop_3.wav"),"pop2":(-22,"sfx4/pop_9.wav"),"scr":(-16,"sfx4/scribble_s.wav"),"scrq":(-24,"sfx4/scribble_s.wav"),"chime":(-14,"sfx4/chime_s.wav"),"whoosh":(-18,"sfx4/whoosh_s.wav"),"thump":(-19,"sfx4/thump.wav")}
sfx_ev=[]; vgraph=None; extra_inputs=[]
# =========================== KONSEPTLƏR ===========================
con=C["concept"]
if con=="notebook":
    LIM=24; groups=make_cues(LIM); ct=timed_cues(groups)
    for n,g in enumerate(groups):
        rot=-1.3 if n%2==0 else 1.0
        items.append(dict(id=f"cap{n}",pad="0px",css=f""".nb{{position:relative;width:1000px;height:300px;background:repeating-linear-gradient(#FFFDF3 0 66px,#CFE3F3 66px 68px);border-radius:12px;box-shadow:0 16px 34px rgba(0,0,0,.4);transform:rotate({rot}deg);padding:26px 36px 0 118px;box-sizing:border-box;font-family:CaveatBd;font-size:80px;line-height:68px;color:#24408F}}
.nb:before{{content:'';position:absolute;left:92px;top:0;bottom:0;width:3px;background:#E26D6D}}.holes{{position:absolute;left:22px;top:0;bottom:0;width:36px;background:radial-gradient(circle at 18px 40px,#2a2a2a 0 12px,transparent 13px) repeat-y;background-size:36px 100px}}
.tp{{position:absolute;width:170px;height:46px;background:rgba(244,215,122,.85);box-shadow:0 3px 8px rgba(0,0,0,.25)}}.m{{background:linear-gradient(transparent 60%,rgba(244,215,122,.9) 60%);color:#24408F}}""",
            html=f'<div style="padding:30px"><div class="nb"><div class="holes"></div><div class="tp" style="left:-30px;top:-14px;transform:rotate(-30deg)"></div><div class="tp" style="right:-30px;top:-14px;transform:rotate(30deg)"></div>{cue_html(g,LIM)}</div></div>'))
    for c in ct: sfx_ev.append((c["t0"]+0.03,"scrq"))
    def overlay(t):
        c=cue_at(ct,t)
        if not c: return None
        im=png(c["id"]); cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0)); put(cv,im,(Wd-im.width)//2,1350+int((1-ease((t-c["t0"])/0.14))*26),ease((t-c["t0"])/0.08)); return cv
elif con=="natural":
    LIM=24; groups=make_cues(LIM); ct=timed_cues(groups)
    CARD="#t{display:inline-block;font-family:MontBold;font-size:50px;line-height:1.22;text-align:center;color:#2D2A1E;background:rgba(255,252,242,.95);border-radius:30px;padding:20px 38px 24px;box-shadow:0 12px 30px rgba(0,0,0,.35)} .m{background:linear-gradient(transparent 60%,rgba(244,215,122,.95) 60%);padding:0 3px;color:#2D2A1E}"
    for n,g in enumerate(groups): items.append(dict(id=f"cap{n}",pad="30px",css=(CARD if C.get("card") else BOLDCSS),html=f'<div id="t">{cue_html(g,LIM)}</div>'))
    def overlay(t):
        c=cue_at(ct,t)
        if not c: return None
        cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0)); im=png(c["id"]); put(cv,im,(Wd-im.width)//2,(1600 if C.get("card") else 1640)+int((1-ease((t-c["t0"])/0.12))*12),ease((t-c["t0"])/0.07)); return cv
elif con=="bright":
    LIM=22; groups=make_cues(LIM); ct=timed_cues(groups)
    for n,g in enumerate(groups): items.append(dict(id=f"cap{n}",pad="0px",css=BOLDCSS,html=f'<div id="t">{cue_html(g,LIM)}</div>'))
    chs=[]
    for k,(idx,label) in enumerate(C["chapters"]):
        items.append(dict(id=f"ch{k}",pad="10px",css=".c{font-family:MontXBold;font-size:34px;letter-spacing:2px;color:#2A2A18;background:#FFD84D;padding:12px 28px;border-radius:34px;box-shadow:0 8px 20px rgba(0,0,0,.28)}",html=f'<div class="c">{E(label)}</div>'))
        chs.append((tw(idx) if idx>0 else 0.25,k))
    last=-9
    for w in W:
        if norm(w["w"]) in EMPH and omap(w["s"])-last>2.2 and omap(w["s"])>0.6: sfx_ev.append((omap(w["s"])-0.02,"pop" if len(sfx_ev)%2 else "pop2")); last=omap(w["s"])
    sfx_ev+=[(t+0.0,"whoosh") for t,k in chs]
    def overlay(t):
        cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0))
        for tt,k in chs:
            if tt-0.05<=t<=tt+3.2:
                a=ease((t-tt+0.05)/0.25)*(1-ease((t-(tt+2.8))/0.4) if t>tt+2.8 else 1); im=png(f"ch{k}"); put(cv,im,50-int((1-ease((t-tt+0.05)/0.3))*120),250,a)
        c=cue_at(ct,t)
        if c: im=png(c["id"]); put(cv,im,(Wd-im.width)//2,1470+int((1-ease((t-c["t0"])/0.12))*14),ease((t-c["t0"])/0.07))
        return cv
elif con=="cinema":
    LIM=24; groups=make_cues(LIM); ct=timed_cues(groups)
    for n,g in enumerate(groups):
        items.append(dict(id=f"cap{n}",pad="0px",css="#t{font-family:LoraIt;font-size:62px;line-height:1.16;text-align:center;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.9);width:1000px;padding:6px 0 10px} .m{font-family:LoraBdIt;color:#F4D77A}",html=f'<div id="t">{cue_html(g,LIM)}</div>'))
    t1_,t2_=C["title"]
    items.append(dict(id="title",pad="0px",css="body{margin:0}.s{position:relative;width:1080px;height:1920px;background:rgba(0,0,0,.62)}.tt{position:absolute;left:0;right:0;top:760px;text-align:center;font-family:LoraBd;font-size:112px;line-height:1.08;color:#F4D77A;letter-spacing:5px;text-shadow:0 6px 24px rgba(0,0,0,.6)}.ln{position:absolute;left:190px;right:190px;height:3px;background:linear-gradient(90deg,transparent,#F4D77A,transparent)}.sub{position:absolute;left:0;right:0;top:1180px;text-align:center;font-family:MontBold;font-size:34px;letter-spacing:10px;color:rgba(255,255,255,.88)}",
        html=f'<div class="s"><div class="ln" style="top:700px"></div><div class="tt">{E(t1_)}<br>{E(t2_)}</div><div class="ln" style="top:1140px"></div><div class="sub">{E(C["sub"])}</div></div>'))
    items.append(dict(id="vig",pad="0px",css="body{margin:0}.v{width:1080px;height:1920px;background:radial-gradient(ellipse 760px 1100px at 540px 900px,rgba(0,0,0,0) 40%,rgba(0,0,0,.62) 100%)}",html='<div class="v"></div>'))
    for gi in range(3):
        items.append(dict(id=f"grain{gi}",pad="0px",css="body{margin:0}",html=f'<svg width="1080" height="1920" style="opacity:.17"><filter id="n"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="{gi+2}"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#n)"/></svg>'))
    chs=[]
    for k,(idx,label) in enumerate(C["chapters"]):
        items.append(dict(id=f"ch{k}",pad="0px",css=".c{font-family:MontBold;font-size:27px;letter-spacing:6px;color:#F4D77A;padding:6px 6px 12px 0;border-bottom:3px solid #F4D77A;display:inline-block}",html=f'<div class="c">{E(label)}</div>'))
        chs.append((tw(idx) if idx>0 else 2.4,k))
    sfx_ev+= [(0.10,"whoosh")]+[(t,"thump") for t,k in chs if t>3]
    def overlay(t):
        cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0)); put(cv,png("vig"),0,0,1.0)
        put(cv,png(f"grain{int(t*FPS/2)%3}"),0,0,0.9)
        if t<2.4:
            a=(ease(t/0.35) if t<1.6 else 1-ease((t-1.6)/0.8)); put(cv,png("title"),0,0,min(1.0,a)*1.0)
        for tt,k in chs:
            if tt-0.05<=t<=tt+2.8:
                a=ease((t-tt+0.05)/0.3)*(1-ease((t-(tt+2.4))/0.4) if t>tt+2.4 else 1); put(cv,png(f"ch{k}"),60,270,a)
        c=cue_at(ct,t)
        if c and t>1.0:
            im=png(c["id"]); put(cv,im,(Wd-im.width)//2,1450+int((1-ease((t-c["t0"])/0.14))*14),ease((t-c["t0"])/0.08))
        elif c and t<=1.0 and False: pass
        return cv
elif con in ("journey","compare","broll"):
    LIM=22; groups=make_cues(LIM); ct=timed_cues(groups)
    for n,g in enumerate(groups): items.append(dict(id=f"cap{n}",pad="0px",css=BOLDCSS,html=f'<div id="t">{cue_html(g,LIM)}</div>'))
    def cap_layer(cv,t,y=1470):
        c=cue_at(ct,t)
        if c: im=png(c["id"]); put(cv,im,(Wd-im.width)//2,y+int((1-ease((t-c["t0"])/0.12))*14),ease((t-c["t0"])/0.07))
    if con=="journey":
        ST=["Yeni mühit","Bağça","Yeni dostlar","Kiçik addımlar","Alışır"]; TRG=[0.0,tw(17),tw(20),tw(59),tw(63)]
        css=""".jb{width:1008px;height:150px;border-radius:44px;background:rgba(28,38,26,.62);box-shadow:0 10px 30px rgba(0,0,0,.25);display:flex;padding:22px 30px 0;box-sizing:border-box}
.st{flex:1;position:relative;text-align:center}.st:before{content:'';position:absolute;top:27px;left:-50%;width:100%;height:6px;background:rgba(255,255,255,.28);border-radius:3px}.st:first-child:before{display:none}.st.done:before,.st.cur:before{background:#F4D77A}
.c{position:relative;z-index:2;margin:0 auto;width:56px;height:56px;border-radius:50%;background:rgba(255,255,255,.22);border:3px solid rgba(255,255,255,.55);color:#fff;font-family:MontBold;font-size:28px;line-height:50px;box-sizing:border-box}
.st.done .c{background:#F4D77A;border-color:#F4D77A;color:#3A3924}.st.cur .c{background:#fff;border-color:#F4D77A;color:#3A3924;transform:scale(1.25);box-shadow:0 0 0 8px rgba(244,215,122,.4)}
.l{margin-top:16px;font-family:MontBold;font-size:18px;letter-spacing:1px;color:rgba(255,255,255,.72);line-height:1.1}.st.cur .l{color:#fff}"""
        from lib.az_text import az_upper
        for cur_ in range(5):
            sh="".join(f'<div class="st {"done" if k<cur_ else ("cur" if k==cur_ else "")}"><div class="c">{k+1}</div><div class="l">{E(az_upper(s))}</div></div>' for k,s in enumerate(ST))
            items.append(dict(id=f"jb{cur_}",pad="20px",css=css,html=f'<div class="jb">{sh}</div>'))
        sfx_ev+=[(TRG[k]+0.02,"chime") for k in range(1,5)]+[(0.35,"pop")]
        def overlay(t):
            cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0)); k=max(i for i in range(5) if t>=TRG[i]-0.02); y=240-int((1-ease(t/0.5))*160)
            put(cv,png(f"jb{k}"),(Wd-png(f"jb{k}").width)//2,y,ease(t/0.4))
            if k>0 and t<TRG[k]+0.3: put(cv,png(f"jb{k-1}"),(Wd-png(f"jb{k-1}").width)//2,y,1-ease((t-TRG[k])/0.3))
            cap_layer(cv,t); return cv
    elif con=="compare":
        PCSS=""".cp{width:290px;border-radius:26px;padding:20px 22px 22px;box-shadow:0 12px 26px rgba(0,0,0,.3);box-sizing:border-box}.cp.on{background:#FFF7DD;border:6px solid #F4D77A;color:#3A3924}.cp.off{background:rgba(28,38,26,.7);color:#fff}
.ct{font-family:MontBold;font-size:22px;letter-spacing:1.5px;margin-bottom:10px;line-height:1.1}.ci{font-family:CaveatBd;font-size:48px;line-height:1.0;margin-top:4px}"""
        from lib.az_text import az_upper
        PEV=[ # (slot,başlanğıc idx,bitmə idx,başlıq,maddə,aktiv,xətt idx)
         (0,5,15,"Filan kəs","necə sakit oturur",True,None),(1,11,15,"Sən","niyə belə deyilsən?",False,14),
         (0,15,23,"Dostun","artıq oxuyur",True,None),(1,19,23,"Sən isə","hələ bacarmırsan",False,22),
         (0,27,37,"Uşağın inkişafı","başqa uşaqlarla ölçürük",False,36),
         (0,37,47,"Öyrənmə tempi","",True,None),(1,42,47,"Maraqlar","",True,None),(2,44,47,"Fərdi xüsusiyyətlər","",True,None),
         (0,47,63,"Tez danışan","hərəkətli oyun",True,None),(1,56,63,"Müşahidə edən","sakit",True,None),
         (0,63,73,"Müqayisə","bir-biri ilə",False,72),
         (0,73,85,"Dünənki bacarıq","",True,None),(1,77,85,"Bugünkü bacarıq","",True,None),(2,81,85,"İrəlilədiyi sahə","",True,None),
         (0,85,98,"Yarış","birinci olmaq",False,88),(1,86,98,"İnkişaf","bugünkü bacarıq",True,None)]
        for n,(slot,a,b,ti,it,act,cr) in enumerate(PEV):
            items.append(dict(id=f"pn{n}",pad="0px",css=PCSS,html=f'<div class="cp {"on" if act else "off"}"><div class="ct">{E(az_upper(ti))}</div>{("<div class=ci>"+E(it)+"</div>") if it else ""}</div>'))
        items.append(dict(id="xx",pad="0px",css="",html='<svg width="290" height="150" viewBox="0 0 290 150"><path d="M30 14 L260 136 M260 14 L30 136" stroke="#E0443A" stroke-width="13" stroke-linecap="round"/></svg>'))
        PT=[(tw(a),tw(b),slot,(tw(cr) if cr else None)) for (slot,a,b,ti,it,act,cr) in PEV]
        sfx_ev+=[(p[0]+0.02,"pop" if i%2==0 else "pop2") for i,p in enumerate(PT)]+[(p[3],"scr") for p in PT if p[3]]
        def overlay(t):
            cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0))
            for n,(a,b,slot,cr) in enumerate(PT):
                if a-0.02<=t<=b+0.25:
                    al=ease((t-a+0.02)/0.22)*(1-ease((t-b)/0.25) if t>b else 1); im=png(f"pn{n}"); x=1080-26-im.width+int((1-ease((t-a)/0.3))*140); y=300+slot*300
                    put(cv,im,x,y,al)
                    if cr and t>=cr: put(cv,png("xx"),x,y+ (im.height-150)//2-6,ease((t-cr)/0.15)*al)
            cap_layer(cv,t); return cv
    else:  # broll
        WIN=C.get("win") or [(9,12,"kids-toys#07","OYUNCAQ"),(24,25,"kids-toys#01","İSTƏK"),(50,56,"teacher-classroom-children#06","NÖVBƏ"),(78,83,"mother-and-child#02","SEVGİ"),(87,92,"child-laughing#05","SƏRHƏD")]
        items.append(dict(id="ring",pad="0px",css="",html='<svg width="420" height="420"><circle cx="210" cy="210" r="196" fill="none" stroke="#fff" stroke-width="14"/></svg>'))
        for k,(a,b,sk,tag) in enumerate(WIN): items.append(dict(id=f"tag{k}",pad="0px",css=".tg{background:#F4D77A;padding:12px 26px;border-radius:30px;font-family:MontBold;font-size:34px;color:#3A3924;display:inline-block}",html=f'<div class="tg">{E(tag)}</div>'))
        WT=[(tw(a)-0.1,tw(a)-0.1+b) for (a,b,sk,tag) in WIN] if C.get("win") else [(tw(a)-0.15,te(b)+0.35) for (a,b,sk,tag) in WIN]
        sfx_ev+=[(w[0]+0.05,"whoosh") for w in WT]+[(w[1]-0.1,"pop") for w in WT]
        def overlay(t):
            cv=Image.new("RGBA",(Wd,Ht),(0,0,0,0))
            for k,(a,b) in enumerate(WT):
                if a<=t<=b:
                    al=ease((t-a)/0.2)*(1-ease((t-(b-0.2))/0.2) if t>b-0.2 else 1)
                    put(cv,png(f"tag{k}"),50,290,al)
                    if not C.get("nopip"): put(cv,png("ring"),640,300,al)
            cap_layer(cv,t); return cv
        # stok video qrafı
        import glob
        STK=Path(os.path.expanduser("~/montaj-data/out/")+os.environ.get("MONTAJ_PID","project")+"/stock")
        def stock_file(key):
            fo,n=key.split("#"); p=sorted(glob.glob(str(STK/fo/"0*.mp4")))[int(n)-1]
            m=re.search(r"mixkit_(\d+)",p)
            for r_ in ("1080","720"):
                h=Path(f"/tmp/hd/{m.group(1)}-{r_}.mp4")
                if m and h.exists() and h.stat().st_size>500000:
                    return str(h) if r_!="1080" or "1080" in subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=height","-of","csv=p=0",str(h)],capture_output=True,text=True).stdout else p
            return p
        for k,(a,b,sk,tag) in enumerate(WIN): extra_inputs.append(stock_file(sk))
        def vgraph(vb,base_idx):
            lines=[]; cur=vb
            lines.append(f"[{vb}]split=2[vbm][vbp]" if not C.get("nopip") else f"[{vb}]null[vbm]"); cur="vbm"
            for k,(wa,wb) in enumerate(WT):
                idx=base_idx+k; d=wb-wa
                lines.append(f"[{idx}:v]trim=start=0:end={d+0.1:.3f},setpts=PTS-STARTPTS+{wa:.3f}/TB,fps={FPS},format=yuv420p,split=2[sa{k}][sb{k}]")
                lines.append(f"[sa{k}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=45,eq=brightness=-0.1:saturation=1.1[sg{k}]")
                lines.append(f"[sb{k}]scale=1080:-2:flags=lanczos,unsharp=5:5:0.6:3:3:0[sf{k}]")
                lines.append(f"[sg{k}][sf{k}]overlay=0:(H-h)/2,format=yuva420p,fade=t=in:st={wa:.3f}:d=0.2:alpha=1,fade=t=out:st={wb-0.2:.3f}:d=0.2:alpha=1[bk{k}]")
                lines.append(f"[{cur}][bk{k}]overlay=0:0:format=auto:eof_action=pass[bo{k}]"); cur=f"bo{k}"
            # PiP: üz dairəsi (güzgülənmiş kadrdan)
            if C.get("nopip"): return lines,cur
            lines.append(f"[vbp]crop=560:560:x={PIPX}:y={PIPY},scale=380:380,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lte(hypot(X-190,Y-190),190),255,0)'[pip]")
            en="+".join(f"between(t,{wa:.3f},{wb:.3f})" for (wa,wb) in WT)
            lines.append(f"[{cur}][pip]overlay=x=660:y=320:enable='{en}'[vbo]")
            return lines,"vbo"
# face center for PiP (compare/broll)
PIPX,PIPY=260,420
if con=="broll" and not C.get("nopip"):
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    fd=vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(base_options=BaseOptions(model_asset_path=os.path.expanduser("~/montaj-data/models/blaze_face_short_range.tflite"))))
    subprocess.run(["ffmpeg","-v","error","-y","-ss","12","-i",SRC,"-frames:v","1","-vf",",".join(frame_filters2(VID))+",hflip","sb/_pip.png"],check=True)
    im_=np.array(Image.open("sb/_pip.png").convert("RGB")); rr=fd.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(im_)))
    b_=rr.detections[0].bounding_box; PIPX=int(max(0,min(1080-560,b_.origin_x+b_.width/2-280))); PIPY=int(max(0,min(1920-560,b_.origin_y+b_.height/2-300)))
    print("PiP üz mərkəzi",PIPX,PIPY)
# =========================== ORTAQ HİSSƏ ===========================
def prep():
    json.dump(items,open(f"gen_{KEY}.json","w"),ensure_ascii=False)
    subprocess.run(["node","gen.js",f"gen_{KEY}.json",str(WORK/"fonts")],check=True)
EMPTY=bytes(Wd*Ht*4)
def frame_bytes(t):
    o=overlay(t); return EMPTY if o is None else o.tobytes()
CROPF=""
if C.get("crop"):
    Zc,Y0=C["crop"]; CROPF=f",crop=iw/{Zc}:ih/{Zc}:(iw-iw/{Zc})/2:ih*{Y0},scale=1080:1920:flags=lanczos"
    ZT=[min(z,C.get("zc",1.06)) for z in ZT]
    for c_ in chunks: c_["za"]=min(c_["za"],C.get("zc",1.06)); c_["zb"]=min(c_["zb"],C.get("zc",1.06))
AUDF=C.get("aud") or "highpass=f=75,afftdn=nr=8:nf=-45" if not C.get("crop") else "highpass=f=120,afftdn=nr=24:nf=-55:tn=1,afftdn=nr=12:nf=-50,agate=threshold=0.012:ratio=2.5:attack=8:release=160:range=0.15"
def build(out,crf=16):
    prep(); adj=look(VID,SRC,DUR); base=color_filters(adj)+sharpen_filter(adj)+([C["boost"]] if C.get("boost") else []); ffj=",".join(frame_filters2(VID))
    fg=[]; nv=len(chunks)
    for i,c in enumerate(chunks):
        d=c["b"]-c["a"]; R=max(0.3,min(0.9,0.6*d)); xx=f"min(n_/{R*FPS:.1f},1)"; s=f"(3*pow({xx},2)-2*pow({xx},3))"; zf=""
        if abs(c["zb"]-c["za"])>0.001: zf=","+zoom_filter(f"({c['za']:.3f}+({c['zb']-c['za']:.3f})*{s})")
        elif abs(c["za"]-1)>0.001: zf=","+zoom_filter(f"{c['za']:.3f}")
        fg.append(f"[0:v]trim=start={c['a']:.4f}:end={c['b']:.4f},setpts=PTS-STARTPTS,fps={FPS},{ffj},hflip{CROPF}{zf}[v{i}]")
    fg.append("".join(f"[v{i}]" for i in range(nv))+f"concat=n={nv}:v=1:a=0,{','.join(base)},format=yuv420p[vb]")
    nsf=len(sfx_ev); base_idx=3+nsf
    vl="vb"
    if vgraph:
        lines,vl=vgraph("vb",base_idx); fg+=lines
    fg.append("[1:v]format=rgba[ov]"); fg.append(f"[{vl}][ov]overlay=0:0:format=auto:eof_action=pass[vout]")
    for k,(a,b) in enumerate(KEPT):
        d=b-a; fg.append(f"[0:a]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.008,afade=t=out:st={d-0.008:.4f}:d=0.008[a{k}]")
    fg.append("".join(f"[a{k}]" for k in range(len(KEPT)))+f"concat=n={len(KEPT)}:v=0:a=1,{AUDF}[vc]")
    if C.get("wind"):
        W_=json.load(open(C["wind"])); env="+".join(f"between(t,{a:.2f},{c:.2f})" for a,c in W_)
        sm_="+".join(f"(between(t,{a:.2f},{c:.2f})*min(1,min(t-{a:.2f},{c:.2f}-t)/0.12))" for a,c in W_)
        fg.append("[vc]acrossover=split=300:order=4th[wl][wh]")
        fg.append(f"[wl]volume=eval=frame:volume='1-0.8*min(1,{sm_})'[wl2]")
        fg.append("[wl2][wh]amix=inputs=2:normalize=0[vc]")
    fg.append("[vc]acompressor=threshold=0.08:ratio=2.2:attack=8:release=140:makeup=2.5,asplit=2[sp1][sp2]")
    fg.append(f"[2:a]atrim=0:{TOT:.3f},asetpts=PTS-STARTPTS,volume=-21dB,afade=t=in:st=0:d=1.2,afade=t=out:st={TOT-2.0:.3f}:d=2.0[mus]")
    fg.append("[mus][sp1]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[md]")
    labels=["[sp2]","[md]"]
    for j,(t,key) in enumerate(sfx_ev):
        g,f=SFX[key]; ms=int(round(max(0,t)*1000)); fg.append(f"[{3+j}:a]volume={g}dB,adelay={ms}|{ms},apad[s{j}]"); labels.append(f"[s{j}]")
    fg.append("".join(labels)+f"amix=inputs={len(labels)}:normalize=0:duration=first:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={TOT:.3f}[aout]")
    (WORK/f"fg_{KEY}.txt").write_text(";\n".join(fg),encoding="utf-8")
    cmd=["ffmpeg","-v","error","-y","-i",SRC,"-f","rawvideo","-pix_fmt","rgba","-s",f"{Wd}x{Ht}","-r",str(FPS),"-i","-","-i",C["music"]]
    for t,key in sfx_ev: cmd+=["-i",SFX[key][1]]
    for f in extra_inputs: cmd+=["-i",f]
    cmd+=["-filter_complex_script",f"fg_{KEY}.txt","-map","[vout]","-map","[aout]","-c:a","aac","-b:a","256k","-ar","44100","-c:v","libx264","-preset","slow","-crf",str(crf),"-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-t",f"{TOT:.3f}","-movflags","+faststart",str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(int(math.ceil(TOT*FPS))): p.stdin.write(frame_bytes(i/FPS))
    except BrokenPipeError: pass
    p.stdin.close(); print("ffmpeg çıxış kodu",p.wait(),"| müddət",round(TOT,2))
if __name__=="__main__":
    if sys.argv[2]=="info":
        print(KEY,"chunk",len(chunks),"| TOT",round(TOT,2),"| orijinal",round(DUR,1),"| kəsim",len(cuts),"| cue",len(ct),"| zcap",round(zcap,3),"| ff",round(ffs,3))
        print("kəsimlər:",cuts)
    elif sys.argv[2]=="stills":
        prep(); adj=look(VID,SRC,DUR); vf=",".join(frame_filters2(VID)+["hflip"]+([CROPF[1:]] if CROPF else [])+color_filters(adj)+sharpen_filter(adj)+([C["boost"]] if C.get("boost") else [])); tiles=[]
        for t in [float(x_) for x_ in sys.argv[3:]]:
            src_t=None
            for (a,b),s in zip(KEPT,starts):
                if s<=t<=s+(b-a): src_t=a+(t-s)
            subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{src_t:.3f}","-i",SRC,"-frames:v","1","-vf",vf,"sb/_g.png"],check=True)
            im=Image.open("sb/_g.png").convert("RGBA"); o=overlay(t)
            if o: im.alpha_composite(o)
            tiles.append(im.convert("RGB").resize((360,640),Image.LANCZOS))
        Wi=Image.new("RGB",(370*len(tiles),640),(255,255,255))
        for i,tl in enumerate(tiles): Wi.paste(tl,(i*370,0))
        Wi.save(f"sb/gen_{KEY}.jpg",quality=90)
    else: build(sys.argv[2],C.get('crf',16))
