import os
import json, re, subprocess, sys, os
from pathlib import Path
W,H=1920,1080
PROJ=Path.home()/"montaj-data/projects"/os.environ.get("MONTAJ_PID","project")
WORK=Path(__file__).parent
YEL="&H7AD7F4&"   # #F4D77A (BGR)

# ASR düzəlişləri: indeks -> mətn ("" = sözü sil / əvvəlki ilə birləşdi)
FIX={
 "m_5ab0e53b96":{2:"bağça",5:"məktəb",6:"müəlliməsinizsə,",11:"fərqli",95:"oynaya biləcəyini"},
 "m_32eb9f747e":{31:"quş",62:"gücü də",98:"qoşula"},
 "m_ba261f3f5a":{20:"hekayəni",31:"dərinləşirik.",32:"",67:"bacarığı",86:"addım-addım",87:""},
}
# vurğu sözləri (rəngli)
EMPH={
 "m_5ab0e53b96":["nağıl","terapiyası","hiss","ehtiyac","qapıdan","emosiyalarını","təlim","təlimində"],
 "m_32eb9f747e":["oyuncaq","qorxunu","dostluğu","qəzəbi","inamın.","nağıl","terapiyası","təlimimdə"],
 "m_ba261f3f5a":["nağıl","terapiyasında","terapiyası","qəhrəman","hiss","addım-addım","təlimimdə"],
}
# personaj tetikləyiciləri: (söz indeksi, personaj, ifadə)
TRIG={
 "m_5ab0e53b96":[(13,"bear","normal"),(17,"bird","talk"),(19,"bear","sleepy"),(22,"lion","angry"),(27,"rabbit","worried"),(55,"door","normal"),(59,"teddy","normal"),(61,"book","normal"),(70,"heart","normal"),(89,"crown","normal")],
 "m_32eb9f747e":[(4,"teddy","normal"),(19,"rabbit","normal"),(24,"bear","normal"),(27,"lion","normal"),(31,"bird","normal"),(49,"crown","normal"),(74,"book","normal"),(90,"heart","normal")],
 "m_ba261f3f5a":[(1,"book","normal"),(22,"crown","normal"),(35,"crown","normal"),(39,"heart","normal"),(86,"steps","normal")],
}

def load(mid):
    a=json.load(open(PROJ/"analysis"/f"{mid}.json")); ws=[dict(w) for w in a["words"]]
    for i,t in FIX.get(mid,{}).items(): ws[i]["w"]=t
    out=[]
    for i,w in enumerate(ws):
        if w["w"]=="": 
            if out: out[-1]["e"]=w["e"]
            continue
        w["i"]=i; out.append(w)
    return out,a["duration"]

def cues(ws,LIM=20):
    """məna vahidi ilə: durğu, fasilə və uzunluğa görə böl; ≤2 sətir, sətir ≤20 simvol"""
    groups=[];cur=[]
    def flush():
        nonlocal cur
        if cur: groups.append(cur); cur=[]
    for k,w in enumerate(ws):
        cur.append(w)
        txt=" ".join(x["w"] for x in cur)
        end=w["w"][-1] in ".?!"
        soft=w["w"][-1] in ",;"
        gap=(ws[k+1]["s"]-w["e"]) if k+1<len(ws) else 9
        if end or (soft and len(txt)>=16) or len(txt)>=2*LIM-4 or gap>0.6: flush()
    flush()
    # çox qısa (1 söz) qrupları qonşuya birləşdir
    res=[]
    for g in groups:
        if res and len(g)==1 and len(" ".join(x["w"] for x in res[-1]+g))<=2*LIM-4 and g[0]["s"]-res[-1][-1]["e"]<0.5 and res[-1][-1]["w"][-1] not in ".?!": res[-1]=res[-1]+g
        else: res.append(g)
    return res

def balance(tokens,LIM=20):
    txt=" ".join(tokens)
    if len(txt)<=LIM: return [tokens]
    best=None
    for k in range(1,len(tokens)):
        a=" ".join(tokens[:k]);b=" ".join(tokens[k:])
        if tokens[k-1].lower().rstrip(",") in ("və","ki","də","ilə","bir","bu","hər") : continue
        s=abs(len(a)-len(b))
        if best is None or s<best[0]: best=(s,k)
    k=best[1] if best else len(tokens)//2
    return [tokens[:k],tokens[k:]]

def esc(s): return s.replace("{","(").replace("}",")")

def ass(mid, style, ws, dur):
    LIM={"A":20,"B":17,"C":20}[style]; cs=cues(ws,LIM); emph=set(EMPH.get(mid,[]))
    S={"A":("MontBold",72,"&H00FFFFFF","&H00FFFFFF","&H2624393A",3,16,0),
       "B":("MontXBold",74,"&H00FFFFFF","&H00FFFFFF","&H0024393A",1,7,3),
       "C":("LoraBd",68,"&H00243839","&H00243839","&H00DCF6FF",3,18,0)}[style]
    fam,size,prim,sec,outl,bs,outw,sh=S
    if style=="B": prim,sec=YEL,"&H00FFFFFF"
    hdr=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,{fam},{size},{prim},{sec},{outl},&H80000000,0,0,0,0,100,100,0,0,{bs},{outw},{sh},2,100,100,620,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    def T(t):
        h=int(t//3600);m=int(t%3600//60);s=t%60
        return f"{h}:{m:02d}:{s:05.2f}"
    ev=[]
    ecol={"A":YEL,"C":"&HA06F2F&","B":None}[style]
    for n,g in enumerate(cs):
        s=g[0]["s"]; e=g[-1]["e"]+0.25
        if n+1<len(cs): e=min(e,cs[n+1][0][0]["s"] if False else cs[n+1][0]["s"])
        e=max(e,s+0.9)
        toks=[w["w"] for w in g]
        lines=balance(toks,LIM); idx=0; parts=[]
        for ln in lines:
            seg=[]
            for tk in ln:
                w=g[idx]; idx+=1
                if style=="B":
                    cs_=max(1,round((w["e"]-w["s"])*100))
                    seg.append("{\\kf%d}%s"%(cs_,esc(tk)))
                else:
                    if tk.lower() in emph and ecol: seg.append("{\\c%s}%s{\\c}"%(ecol,esc(tk)))
                    else: seg.append(esc(tk))
            parts.append(" ".join(seg))
        text="\\N".join(parts)
        fade="{\\fad(120,100)}" if style!="B" else "{\\fad(80,80)}"
        ev.append(f"Dialogue: 0,{T(s)},{T(e)},Cap,,0,0,0,,{fade}{text}")
    return hdr+"\n".join(ev)+"\n"

def charplan(mid, ws, style, dur):
    byi={w["i"]:w for w in ws}; tr=[(byi[i],c,e) for i,c,e in TRIG[mid] if i in byi]
    out=[]
    for k,(w,c,e) in enumerate(tr):
        t0=max(0,w["s"]-0.1); nxt=tr[k+1][0]["s"]-0.1 if k+1<len(tr) else dur
        t1=min(max(t0+1.7,min(nxt,t0+2.6)),dur-0.05) if nxt>t0+1.2 else t0+1.5
        side="L" if k%2==0 else "R"
        out.append(dict(t0=t0,t1=t1,name=f"{'S' if style=='S' else 'D'}_{c}_{e}",side=side))
    return out

def build_filter(chars, assfile, size):
    X0={"L":50,"R":1080-50-size}; Y=262
    fg=[f"[0:v]ass='{assfile}':fontsdir=fonts[v0]"]; last="v0"; ins=[]
    for k,c in enumerate(chars):
        d=c["t1"]-c["t0"]
        off=-(size+80) if c["side"]=="L" else (size+80)
        fg.append(f"[{k+1}:v]scale={size}:{size},format=rgba,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st={d-0.25:.2f}:d=0.25:alpha=1,setpts=PTS+{c['t0']:.3f}/TB[c{k}]")
        x=f"{X0[c['side']]}+({off})*pow(1-min(max((t-{c['t0']:.3f})/0.45,0),1),3)"
        y=f"{Y}+14*sin(2*PI*(t-{c['t0']:.3f})/2.2)"
        fg.append(f"[{last}][c{k}]overlay=x='{x}':y='{y}':eof_action=pass[v{k+1}]"); last=f"v{k+1}"
    return ";\n".join(fg), last

def render(mid, variant, out, ss=None, dur_s=None, crf=18):
    style_cap,style_ch,size={"1":("A",None,0),"2":("C","S",340),"3":("B","D",330)}[variant]
    ws,dur=load(mid)
    af=WORK/f"{mid}_{variant}.ass"; af.write_text(ass(mid,style_cap,ws,dur),encoding="utf-8")
    chars=charplan(mid,ws,style_ch,dur) if style_ch else []
    if ss is not None: chars=[c for c in chars if c["t1"]>ss and c["t0"]<ss+dur_s]
    fgr,last=build_filter(chars,af.name,size)
    (WORK/"fg.txt").write_text(fgr,encoding="utf-8")
    cmd=["ffmpeg","-v","error","-y","-i",str(PROJ/"media/originals"/f"{mid}.mov")]
    for c in chars: cmd+=["-loop","1","-framerate","30","-t",f"{c['t1']-c['t0']:.2f}","-i",f"png/{c['name']}.png"]
    cmd+=["-filter_complex_script","fg.txt","-map",f"[{last}]","-map","0:a","-c:a","copy"]
    if ss is not None: cmd+=["-ss",str(ss),"-t",str(dur_s)]
    cmd+=["-c:v","libx264","-preset","medium","-crf",str(crf),"-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-movflags","+faststart",str(out)]
    subprocess.run(cmd,cwd=WORK,check=True)

if __name__=="__main__":
    mid,variant,out=sys.argv[1:4]
    ss=float(sys.argv[4]) if len(sys.argv)>4 else None; d=float(sys.argv[5]) if len(sys.argv)>5 else None
    render(mid,variant,out,ss,d)
