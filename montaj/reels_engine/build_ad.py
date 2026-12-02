import os
import sys, json, math, subprocess, re, html as H, os
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,"/home/user/openmontage"); sys.path.insert(0,".")
from ad_plan import plan, SRC, VID, P
from montaj.render import color_filters, sharpen_filter, zoom_filter
import build as B
from _common import look
WORK=Path(".").resolve(); FPS=30; Wd,Ht=1080,1920
W,KEPT,CUTS,DUR=plan()
q=lambda t: round(t*FPS)/FPS
KEPT=[(q(a),q(b)) for a,b in KEPT]
starts=[]; acc=0.0
for a,b in KEPT: starts.append(acc); acc+=b-a
TOT=acc
def omap(t):
    for (a,b),s in zip(KEPT,starts):
        if a<=t<=b: return s+(t-a)
    for (a,b),s in zip(KEPT,starts):
        if a>t: return s
    return TOT
norm=lambda w: re.sub(r"[^\wəğıöüşçƏĞİÖÜŞÇ]","",w.lower())
def find(tok,frm=0):
    for i in range(frm,len(W)):
        if norm(W[i]["w"])==norm(tok): return i
    raise KeyError(tok)
# ---------- cümlə başlanğıcları və yaxınlaşma planı ----------
SENT=[0]+[i+1 for i,w in enumerate(W[:-1]) if W[i]["w"][-1] in ".?!"]
ZT=[1.05,1.07,1.03,1.10,1.02,1.08,1.00,1.09,1.04,1.11,1.02,1.08,1.10,1.07,1.03]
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
        ca,cb=cut[k],cut[k+1]
        cand=[j for j,si in enumerate(SENT) if ca-0.6<=W[si]["s"]<=ca+0.05]
        at_sent=bool(cand); sj=cand[-1] if cand else sent_of(ca+0.05)
        chunks.append(dict(a=ca,b=cb,sent=sj,at_sent=at_sent))
za=1.0
for c in chunks:
    c["za"]=za; c["zb"]=ZT[c["sent"]] if c["at_sent"] else za
    za=c["zb"]
# ---------- bildiriş (overlay) hadisələri ----------
EV=[("Pedaqoqlar","pedagogların",True,0),("Əyləncə","əyləndirmək",True,0),("Emosiyalar","emosiyalarını",True,0),("Davranış","davranışlarını",False,0),("Daxili dünya","dünyasını",False,0),
 ("4 dərs","4",True,1),("Nağılın təsiri","psixikasına",True,0),("Yaş qrupları","yaş",False,0),("Problem","problemi",True,0),("Maneə","maneəsi",False,0),("Köməkçi obraz","köməkçi",False,0),
 ("Sonluq","sonluğu",True,0),("Mesaj","mesajı",False,0),("Qorxu","qorxu",True,0),("Özünə inam","özünə",False,0),("Qıskançlıq","qıskançlıq",False,0),("Ayrılıq","ayrılıq",False,0),
 ("Dostluq","dostluq",True,0),("Agresiya","agresiya",False,0),("Məktəbə adaptasiya","məktəbə",False,0),("Praktik hissə","praktik",True,1),("Öz nağılın","nağılınızı",False,0)]
notes=[]; ptr=0; gi=-1; gk=0
for tx,tok,newg,big in EV:
    ptr=find(tok,ptr); t=omap(W[ptr]["s"])-0.04
    if newg: gi+=1; gk=0
    else: gk+=1
    notes.append(dict(id=f"n{len(notes)}",text=tx,t=max(0.2,t),g=gi,k=gk,big=big,newg=newg))
for n in notes: n["end"]=TOT
for i,n in enumerate(notes):
    for m in notes[i+1:]:
        if m["g"]!=n["g"]: n["end"]=m["t"]; break
ti_yox=omap(W[find("yox")]["s"])
i_sh=find("şərhlərdə"); t_cm=omap(W[i_sh]["s"])-0.05
i_nag=len(W)-1-[norm(w["w"]) for w in W[::-1]].index("nağıl")
t_type=omap(W[i_nag]["s"]); t_press=omap(W[-1]["e"])-0.05
for n in notes:
    if n["g"]==notes[-1]["g"]: n["end"]=min(n["end"],t_cm)
# ---------- altyazı hissələri ----------
LIM=22; STOP={"və","ki","də","ilə","bir","bu","hər","isə","yəni","ya","da","amma","üçün","siz"}
def cues6():
    groups=[]; cur=[]
    for k,w in enumerate(W):
        txt=" ".join(x["w"] for x in cur+[w])
        if cur and len(txt)>2*LIM:
            carry=[]
            while len(cur)>1 and norm(cur[-1]["w"]) in STOP: carry.insert(0,cur.pop())
            groups.append(cur); cur=carry
        cur.append(w); t2=" ".join(x["w"] for x in cur); end=w["w"][-1] in ".?!"; soft=w["w"][-1] in ",;"
        gap=(W[k+1]["s"]-w["e"]) if k+1<len(W) else 9
        if end or (soft and len(t2)>=LIM-4): groups.append(cur); cur=[]
    if cur: groups.append(cur)
    return groups
CUES=cues6()
EMPH={norm(x) for x in ["pedagogların","yox","emosiyalarını","davranışlarını","dünyasını","4","psixikasına","yaş","problemi","maneəsi","köməkçi","sonluğu","mesajı","qorxu","özünə","inam","qıskançlıq","ayrılıq","dostluq","agresiya","məktəbə","praktik","nağılınızı","şərhlərdə","nağıl"]}
cap_items=[]; cap_t=[]
for n,g in enumerate(CUES):
    lines=B.balance([w["w"] for w in g],LIM); out=[]
    for ln in lines: out.append(" ".join(f'<span class="m">{H.escape(t)}</span>' if norm(t) in EMPH else H.escape(t) for t in ln))
    cap_items.append(dict(id=f"cap{n}",pad="0px",css="#t{font-family:MontBold;font-size:56px;line-height:1.2;text-align:center;color:#fff;text-shadow:0 4px 16px rgba(20,20,10,.85);width:980px;padding:6px 0 10px} .m{background:linear-gradient(transparent 62%,rgba(244,215,122,.95) 62%);padding:0 4px;color:#fff}",html='<div id=t>'+"<br>".join(out)+'</div>'))
    cap_t.append(dict(id=f"cap{n}",t0=max(0.0,omap(g[0]["s"])-0.03)))
for i,c in enumerate(cap_t): c["t1"]=cap_t[i+1]["t0"] if i+1<len(cap_t) else TOT
# ---------- PNG elementləri (Chromium) ----------
COL=["#FFE066","#FFB3C7","#B8E1FF","#C9F2C7"]; ROT=[-4,3,-3.5,4]
items=list(cap_items)
for n in notes:
    c=COL[n["k"]%4]; r=ROT[n["k"]%4]; fs=100 if n["big"] else 50; h=250 if n["big"] else 190
    items.append(dict(id=n["id"],pad="0px",css=".w{position:relative;width:300px;height:%dpx}.sn{position:absolute;right:0;top:20px;width:252px;padding:34px 12px 26px;box-shadow:0 10px 18px rgba(0,0,0,.3);font-family:CaveatBd;font-size:%dpx;line-height:1.0;color:#3A3924;text-align:center;background:%s;transform:rotate(%sdeg)}.sn:before{content:'';position:absolute;left:50%%;margin-left:-60px;top:-14px;width:120px;height:30px;background:rgba(255,255,255,.55);box-shadow:0 2px 4px rgba(0,0,0,.15)}"%(h+40,fs,c,r),
        html=f'<div class="w"><svg style="position:absolute;left:0;top:{70 if not n["big"] else 100}px" width="52" height="50" viewBox="0 0 52 50"><defs><filter id="w"><feTurbulence baseFrequency="0.04" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="5"/></filter></defs><g filter="url(#w)" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"><path d="M48 18 C38 8 24 30 8 24"/><path d="M20 8 L7 24 L22 38"/></g></svg><div class="sn">{H.escape(n["text"])}</div></div>'))
items.append(dict(id="cross",pad="0px",css="",html='<svg width="270" height="200" viewBox="0 0 270 200"><path d="M24 20 L246 180 M246 20 L24 180" stroke="#E0443A" stroke-width="13" stroke-linecap="round"/></svg>'))
items.append(dict(id="squig",pad="0px",css="",html='<svg width="620" height="50" viewBox="0 0 620 50"><defs><filter id="w"><feTurbulence baseFrequency="0.03" numOctaves="2" seed="3"/><feDisplacementMap in="SourceGraphic" scale="7"/></filter></defs><g filter="url(#w)" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"><path d="M10 28 q40 -22 80 0 t80 0 t80 0 t80 0 t80 0 t80 0 t80 0"/></g></svg>'))
CMCSS=""".cl{font-family:CaveatBd;font-size:92px;color:#fff;text-shadow:0 5px 18px rgba(0,0,0,.6);transform:rotate(-3deg);margin:0 0 22px 20px}.cm{width:980px;height:150px;border-radius:80px;background:#fff;box-shadow:0 14px 34px rgba(0,0,0,.35);display:flex;align-items:center;padding:0 30px 0 24px;gap:22px;box-sizing:border-box}
.av{width:90px;height:90px;border-radius:50%;background:linear-gradient(135deg,#F4D77A,#E3A04A)}.tx{flex:1;font-family:MontBold;font-size:56px;color:#2E2D1A}.cur{display:inline-block;width:5px;height:58px;background:#2E8BEF;vertical-align:middle;margin-left:4px}.pb{font-family:MontBold;font-size:40px;color:#2E8BEF;padding:14px 26px;border-radius:40px}.pb.on{background:#2E8BEF;color:#fff}"""
for k in range(6):
    items.append(dict(id=f"cm{k}",pad="0px",css=CMCSS,html=f'<div><div class="cl">Şərhdə yaz:</div><div class="cm"><div class="av"></div><div class="tx">{"nağıl"[:k]}<span class="cur"></span></div><div class="pb">Paylaş</div></div></div>'))
items.append(dict(id="cm6",pad="0px",css=CMCSS,html='<div><div class="cl">Şərhdə yaz:</div><div class="cm"><div class="av"></div><div class="tx">nağıl<span class="cur"></span></div><div class="pb on">Paylaş</div></div></div>'))
def prep():
    json.dump(items,open("adb.json","w"),ensure_ascii=False)
    subprocess.run(["node","gen.js","adb.json",str(WORK/"fonts")],check=True)
IMG={}
def png(i):
    if i not in IMG: IMG[i]=Image.open(WORK/"gen"/f"{i}.png").convert("RGBA")
    return IMG[i]
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def put(c,im,x,y,a=1.0):
    if a<=0.01: return
    if a<0.99:
        r,g,b,al=im.split(); im=Image.merge("RGBA",(r,g,b,al.point(lambda v:int(v*a))))
    c.alpha_composite(im,(int(x),int(y)))
EMPTY=bytes(Wd*Ht*4)
def overlay(t):
    elems=[]
    for n in notes:
        if t<n["t"] or t>n["end"]+0.3: continue
        a_in=ease((t-n["t"])/0.22); a_out=1-ease((t-n["end"])/0.25) if t>n["end"] else 1
        im=png(n["id"]); x=1080-26-im.width+int((1-ease((t-n["t"])/0.30))*150); y=300+n["k"]*205-(25 if n["big"] else 0)+(70 if (n["k"]>=1 and notes[[m["id"] for m in notes].index(n["id"])-n["k"]]["big"]) else 0)
        elems.append((im,x,y,a_in*a_out))
    if t>=ti_yox and t<=notes[1]["end"]+0.3:
        n1=notes[1]; a=ease((t-ti_yox)/0.15)*(1-ease((t-n1["end"])/0.25) if t>n1["end"] else 1)
        elems.append((png("cross"),1080-26-252-10+(0),300-6,a))
    for c in cap_t:
        if c["t0"]<=t<c["t1"]:
            im=png(c["id"]); elems.append((im,(1080-im.width)//2,1470+int((1-ease((t-c["t0"])/0.12))*14),ease((t-c["t0"])/0.07))); break
    if t<t_cm: elems.append((png("squig"),180,1712,ease((t-0.6)/0.4)*(1-ease((t-(t_cm-0.3))/0.3))))
    if t>=t_cm:
        k=0
        if t>=t_type: k=min(5,1+int((t-t_type)/0.09))
        key="cm6" if t>=t_press else f"cm{k}"
        im=png(key); elems.append((im,50,1110+int((1-ease((t-t_cm)/0.35))*170),ease((t-t_cm)/0.25)))
    if not elems: return None
    c=Image.new("RGBA",(Wd,Ht),(0,0,0,0))
    for e in elems: put(c,*e)
    return c
def frame_bytes(t):
    o=overlay(t); return EMPTY if o is None else o.tobytes()
# ---------- səs hadisələri ----------
SFXG={"pop":(-22,"sfx4/pop_3.wav"),"pop2":(-22,"sfx4/pop_9.wav"),"scr":(-14,"sfx4/scribble_s.wav"),"chime":(-12,"sfx4/chime_s.wav"),"ka":(-17,"sfx4/key_a.wav"),"kb":(-15,"sfx4/key_b.wav"),"send":(-18,"sfx4/send.wav")}
def sfx_events():
    ev=[]
    for i,n in enumerate(notes):
        ev.append((n["t"]+0.02,"chime" if n["text"] in("4 dərs","Praktik hissə") else ("pop" if i%2==0 else "pop2")))
    ev.append((ti_yox,"scr"))
    for k in range(5): ev.append((t_type+0.09*k,"ka" if k%2==0 else "kb"))
    ev.append((t_press,"send"))
    return ev
def build(out,crf=16):
    prep()
    adj=look(VID,SRC,DUR); base=color_filters(adj)+sharpen_filter(adj)
    fg=[]; nv=len(chunks)
    for i,c in enumerate(chunks):
        d=c["b"]-c["a"]; R=max(0.3,min(0.9,0.6*d)); x=f"min(n_/{R*FPS:.1f},1)"; s=f"(3*pow({x},2)-2*pow({x},3))"
        zf=""
        if abs(c["zb"]-c["za"])>0.001: zf=","+zoom_filter(f"({c['za']:.3f}+({c['zb']-c['za']:.3f})*{s})")
        elif abs(c["za"]-1)>0.001: zf=","+zoom_filter(f"{c['za']:.3f}")
        fg.append(f"[0:v]trim=start={c['a']:.4f}:end={c['b']:.4f},setpts=PTS-STARTPTS,fps={FPS},hflip{zf}[v{i}]")
    fg.append("".join(f"[v{i}]" for i in range(nv))+f"concat=n={nv}:v=1:a=0,{','.join(base)},format=yuv420p[vb]")
    fg.append("[1:v]format=rgba[ov]"); fg.append("[vb][ov]overlay=0:0:format=auto:eof_action=pass[vout]")
    for k,(a,b) in enumerate(KEPT):
        d=b-a; fg.append(f"[0:a]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.008,afade=t=out:st={d-0.008:.4f}:d=0.008[a{k}]")
    fg.append("".join(f"[a{k}]" for k in range(len(KEPT)))+f"concat=n={len(KEPT)}:v=0:a=1,highpass=f=75,afftdn=nr=8:nf=-45,acompressor=threshold=0.08:ratio=2.2:attack=8:release=140:makeup=2.5,asplit=2[sp1][sp2]")
    fg.append(f"[2:a]atrim=0:{TOT:.3f},asetpts=PTS-STARTPTS,volume=-21dB,afade=t=in:st=0:d=1.2,afade=t=out:st={TOT-2.0:.3f}:d=2.0[mus]")
    fg.append("[mus][sp1]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[md]")
    ev=sfx_events(); labels=["[sp2]","[md]"]
    for j,(t,key) in enumerate(ev):
        g,f=SFXG[key]; ms=int(round(t*1000)); fg.append(f"[{3+j}:a]volume={g}dB,adelay={ms}|{ms},apad[s{j}]"); labels.append(f"[s{j}]")
    fg.append("".join(labels)+f"amix=inputs={len(labels)}:normalize=0:duration=first:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={TOT:.3f}[aout]")
    (WORK/"fg_ad.txt").write_text(";\n".join(fg),encoding="utf-8")
    cmd=["ffmpeg","-v","error","-y","-i",SRC,"-f","rawvideo","-pix_fmt","rgba","-s",f"{Wd}x{Ht}","-r",str(FPS),"-i","-","-i",os.path.expanduser("~/montaj-data/out/")+os.environ.get("MONTAJ_PID","project")+"/musiqi/musiqi_1_mixkit-823.mp3"]
    for t,key in ev: cmd+=["-i",SFXG[key][1]]
    cmd+=["-filter_complex_script","fg_ad.txt","-map","[vout]","-map","[aout]","-c:a","aac","-b:a","256k","-ar","44100","-c:v","libx264","-preset","slow","-crf",str(crf),"-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-t",f"{TOT:.3f}","-movflags","+faststart",str(out)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(int(math.ceil(TOT*FPS))): p.stdin.write(frame_bytes(i/FPS))
    except BrokenPipeError: pass
    p.stdin.close(); print("ffmpeg çıxış kodu",p.wait(),"| müddət",round(TOT,2))
if __name__=="__main__":
    if sys.argv[1]=="info":
        print("chunk sayı",len(chunks),"| TOT",round(TOT,2),"| qeyd sayı",len(notes),"| cue sayı",len(CUES))
        for c in chunks: print(f"  {c['a']:.2f}-{c['b']:.2f} cümlə {c['sent']} z {c['za']:.2f}->{c['zb']:.2f}")
        print("notes:",[(n['text'],round(n['t'],2),round(n['end'],1)) for n in notes][:8]); print("comment",round(t_cm,2),round(t_type,2),round(t_press,2),"yox",round(ti_yox,2))
    elif sys.argv[1]=="stills":
        prep()
        adj=look(VID,SRC,DUR); vf=",".join(color_filters(adj)+sharpen_filter(adj)); tiles=[]
        for t in [float(x) for x in sys.argv[2:]]:
            # çıxış vaxtı t -> mənbə vaxtı
            src_t=None
            for (a,b),s in zip(KEPT,starts):
                if s<=t<=s+(b-a): src_t=a+(t-s)
            subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{src_t:.3f}","-i",SRC,"-frames:v","1","-vf","hflip,"+vf,"sb/_ad.png"],check=True)
            im=Image.open("sb/_ad.png").convert("RGBA"); o=overlay(t)
            if o: im.alpha_composite(o)
            tiles.append(im.convert("RGB").resize((360,640),Image.LANCZOS))
        Wi=Image.new("RGB",(370*len(tiles),640),(255,255,255))
        for i,tl in enumerate(tiles): Wi.paste(tl,(i*370,0))
        Wi.save("sb/ad_stills.jpg",quality=90)
    else: build(sys.argv[1])
