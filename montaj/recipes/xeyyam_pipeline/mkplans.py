import json,glob,os
B='/tmp/claude-0/new_xeyyam/'
MUS={1:34,2:1076,3:839,4:1167,5:729,6:5,7:1084}
SC={1:('sA',23.04,6.37,6.0),2:('sB',24.52,7.35,6.0),3:('sC',32.5,9.85,9.85),4:('sD',33.8,10.2,10.2),5:('sE',42.4,9.9,9.9),6:('sF',39.4,9.7,9.7),7:('sG',23.8,13.6,13.6)}
KEY={1:[(0.2,4.3,'Sözlər niyə unudulur?'),(16.7,6.0,'Məkan və səs yaddaşı əvvəl formalaşır'),(33.8,7.0,'Tanış məkan və ya səslə bağla')],
2:[(0.2,3.2,'Təxmin edən beyin'),(34.7,4.8,'Öyrənmək = geri çağırmaq'),(47.75,4.5,'Hazır cavab vermə, fürsət ver')],
3:[(0.2,4.4,'Öyrənməyin əsas maneəsi'),(12.6,4.0,'Diqqət öyrənmənin qapısıdır'),(42.7,8.0,'Səbəbi bilmək ilk addımdır')],
4:[(0.2,3.8,'Unutmaq problemdir?'),(16.2,7.5,'Ebbinghaus: mənasız sözlərlə sınaq'),(55.0,7.0,'Unutmaq öyrənməni dayandırmasın')],
5:[(0.2,4.4,'Plan və nəticə'),(9.2,9.0,'Yazılı plan daha uğurlu edir'),(28.8,6.5,'Özünü müşahidə et')],
6:[(3.1,3.4,'Tanış situasiya'),(20.3,6.0,'Qapı effekti'),(52.5,6.0,'Məlumat silinmir')],
7:[(0.2,3.8,'Çalışma və nəticə'),(14.7,6.5,'U-şəkilli əlaqə'),(45.9,5.0,'Optimal nöqtəni tap')]}
CORR={1:[("Niyət","Niyə"),("məhkan","məkan-"),("ipucuları","ipucları"),("etdiyə","etdikdə"),("məlumatiyyat","məlumatı yadda")],
2:[("bacarıqıdır","bacarığıdır"),("növbət","növbəti"),("təfə","dəfə"),("Beynə","Beyinə")],
3:[("mani","mane"),("yeni yetmələrdə","yeniyetmələrdə"),("aparlanan","aparılan"),("soruqlamışdır","sorğulamışdır")],
4:[("təcrübləndirəcək","təəccübləndirəcək"),("aparlıb","aparılıb"),("necədən","nə qədər"),("məsəsəsən","niyə")],
5:[("əqiqətən","həqiqətən"),("meyərdir","meyardır")],
6:[("yaşamısızmı","yaşamısınızmı"),("uğumlaşır","uyğunlaşır"),("vəlki","əvvəlki"),("xatırlamaqımız","xatırlamağımız")],
7:[("ilmi","elmi"),("aparlanan","aparılan"),("un","U-"),("xeyirdir","xeyrdir"),("baxdığımız","baxdığımız")]}
import os
WARP={}
def _rm(i):
    f=B+f'pausemap{i}.json'
    cuts=json.load(open(f))['cuts'] if os.path.exists(f) else []
    def R(t): return t-sum(min(max(t-a,0),b-a) for a,b in cuts)
    return R,cuts
for _i in (4,5,6,7):
    _R,_cuts=_rm(_i)
    if _cuts:
        _sc,_at,_d,_d0=SC[_i]; _at2=_R(_at); _d2=_R(_at+_d)-_at2
        WARP[_i]=[(round(_R(a)-_at2,3),round(b-a,3)) for a,b in _cuts if _at<=a<_at+_d]
        SC[_i]=(_sc,round(_at2,3),round(_d2,3),_d0)
        KEY[_i]=[(round(_R(st),3),du,tx) for st,du,tx in KEY[_i]]
SC[6]=('sF',999.0,1.0,1.0); WARP.pop(6,None)
for i in range(1,8):
    s,at,d,d0=SC[i]
    h=open(B+f'scenes/{s}.html',encoding='utf8').read()
    DEL={2:0.5}.get(i,0.0)
    k=1.0 if i>=4 else d0/(d-DEL)
    if i==3:
        h=h.replace('const DUR=6.2;','const DUR=9.85;').replace("ez((t-0.1)/0.4)","ez((t-0.3)/0.4)")
        h=h.replace("const k=bk((t-0.6-i*0.7)/0.5);g.setAttribute('opacity',cl((t-0.6-i*0.7)/0.15)","const RT=[0.6,1.3,2.5];const k=bk((t-RT[i])/0.5);g.setAttribute('opacity',cl((t-RT[i])/0.15)")
        h=h.replace("eio((t-1.0-i*0.7)/1.2)","eio((t-RT[i]-0.3)/1.2)").replace("const p=ez((t-3.6)/0.5);","const p=ez((t-7.2)/0.5);")
    if i==4:
        h=h.replace('const DUR=6.4;','const DUR=10.2;').replace("ez((t-0.1)/0.4)","ez((t-0.5)/0.4)")
        h=h.replace("eio((t-0.6)/3.2)","eio((t-1.0)/4.0)").replace("cl((t-0.6)/0.2)","cl((t-1.0)/0.2)").replace("(t>3.9?1:0)","(t>5.2?1:0)").replace("ez((t-3.9)/0.4)","ez((t-5.4)/0.4)").replace("ez((t-4.6)/0.4)","ez((t-6.9)/0.4)")
    if i==5:
        a=h.index('window.setTime=(t)=>{'); b=h.index('};</script>')
        h=h[:a]+"""
const strike=(gr,w,len)=>{const l=N('line',{x1:130,y1:0,x2:130,y2:0,stroke:'#E9806E','stroke-width':10,'stroke-linecap':'round'},gr);return l};
const sk=[0,1].map(i=>strike(g[i]));
const Y=[600,830,1060,1290],W_=[620,440,280,140],LB=[160,250,300,200];
const RTm=[0.5,1.2,6.3,7.4];
window.setTime=(t)=>{
 ttl.setAttribute('opacity',ez((t-0.4)/0.4)*fadeOut(t));
 g.forEach((gr,i)=>{const k=bk((t-RTm[i])/0.5);let op=cl((t-RTm[i])/0.15);
  if(i==0)op*=0.45; if(i==1&&t>5.0)op*=(1-0.55*ez((t-5.0)/0.4));
  gr.setAttribute('opacity',op*fadeOut(t));gr.setAttribute('transform','translate('+((1-k)*-120)+' 0)');
  gr.firstChild.setAttribute('width',Math.max(1,W_[i]*eio((t-RTm[i])/0.9)));
  if(i==1){const pu=(t>2.3&&t<5.0)?1+0.025*Math.sin((t-2.3)*7):1;gr.setAttribute('transform','translate('+((1-k)*-120)+' 0) translate(140 '+Y[i]+') scale('+pu+') translate(-140 '+(-Y[i])+')')}});
 sk.forEach((l,i)=>{const st=i==0?1.1:5.0;const p=eio((t-st)/0.5);l.setAttribute('y1',Y[i]);l.setAttribute('y2',Y[i]);l.setAttribute('x2',130+([800,700][i]-130)*p);l.setAttribute('opacity',p>0?1:0)});
 foot.setAttribute('opacity',ez((t-8.0)/0.4)*fadeOut(t));
 foot.setAttribute('transform','translate(0 '+((1-ez((t-8.0)/0.4))*30)+')');
"""+h[b:]
        h=h.replace('const DUR=6.4;','const DUR=9.9;')
    if i==6:
        a=h.index('window.setTime=(t)=>{'); b=h.index('};</script>')
        h=h[:a]+"""
const qs=[0,1,2].map(k=>T('?',{x:740+k*70,y:860,'font-size':54,'font-weight':800,fill:AC,opacity:0}));
window.setTime=(t)=>{
 ttl.setAttribute('opacity',ez((t-0.4)/0.4)*fadeOut(t));
 [roomA,roomB,door].forEach((g,i)=>g.setAttribute('opacity',ez((t-0.6-i*0.2)/0.4)*fadeOut(t)));
 door.firstChild.setAttribute('stroke-width',10+3*Math.sin(t*5));
 const m=eio((t-1.4)/1.6);let x=270+m*540,y=930;
 if(t>3.0){const ph=(t-3.0)*2.2;x=810+40*Math.sin(ph);y=930-30*(1-Math.cos(ph))}
 dot.setAttribute('cx',x);dot.setAttribute('cy',y);dot.setAttribute('opacity',cl((t-1.2)/0.2)*fadeOut(t));
 dot.setAttribute('fill',t>2.5?'#FFFFFF':AC);dot.setAttribute('r',38-(t>2.5?8*ez((t-2.5)/0.6):0));
 bub.setAttribute('opacity',ez((t-4.0)/0.4)*fadeOut(t));bub.setAttribute('transform','translate(0 '+(8*Math.sin(t*3))+')');
 qs.forEach((q,k)=>{const ph=t-4.6-k*0.5;if(ph<0){q.setAttribute('opacity',0);return}const u=(ph%1.5)/1.5;q.setAttribute('y',880-170*u);q.setAttribute('opacity',(1-u)*0.9*fadeOut(t))});
 tag.setAttribute('opacity',ez((t-6.0)/0.4)*fadeOut(t));tag.setAttribute('transform','translate(0 '+((1-ez((t-6.0)/0.5))*40)+')');
"""+h[b:]
        h=h.replace('const DUR=6.4;','const DUR=9.7;')
    if i==7:
        a=h.index('window.setTime=(t)=>{'); b=h.index('};</script>')
        h=h[:a]+"""
const pos=u=>[X0+u*(X1-X0),Y1-(Y1-Y0-40)*(1-Math.pow(2*u-1,2)*0.8)];
const run=N('circle',{cx:X0,cy:Y1,r:17,fill:AC,opacity:0});
const ring=N('circle',{cx:topx,cy:topy,r:26,fill:'none',stroke:AC,'stroke-width':5,opacity:0});
const q=T('?',{x:topx+150,y:topy-30,'font-size':110,'font-weight':800,fill:AC,opacity:0});
window.setTime=(t)=>{
 ttl.setAttribute('opacity',ez((t-0.5)/0.4)*fadeOut(t));
 const p=t<4.0?0.5*eio((t-0.7)/3.1):0.5+0.5*eio((t-4.0)/3.4);
 path.setAttribute('d',crv(cl(p)));path.setAttribute('opacity',cl((t-0.7)/0.2)*fadeOut(t));
 let ru=p; if(t>7.5){ru=((t-7.5)%2.4)/2.4;} const [rx,ry]=pos(cl(ru));run.setAttribute('cx',rx);run.setAttribute('cy',ry);run.setAttribute('opacity',(t>0.7?1:0)*fadeOut(t)*(t>7.5&&t<9.4?1:(t<=7.5?1:0.0)));
 pk.setAttribute('opacity',ez((t-9.5)/0.4)*fadeOut(t));tag.setAttribute('opacity',ez((t-9.9)/0.4)*fadeOut(t));
 tag.setAttribute('transform','translate(0 '+((1-ez((t-9.9)/0.5))*40)+')');
 const rp=((t-10.0)%1.2)/1.2; if(t>10.0){ring.setAttribute('r',26+60*rp);ring.setAttribute('opacity',(1-rp)*0.8*fadeOut(t))}
 q.setAttribute('opacity',ez((t-11.3)/0.3)*fadeOut(t));q.setAttribute('transform','translate(0 '+(-10*Math.abs(Math.sin(t*3)))+')');
 foot.setAttribute('opacity',ez((t-12.0)/0.4)*fadeOut(t));foot.setAttribute('transform','translate(0 '+((1-ez((t-12.0)/0.4))*30)+')');
"""+h[b:]
        h=h.replace('const DUR=6.4;','const DUR=13.6;')
    if i>=3:
        dyn = '''
;(function(){const P=[];for(let k=0;k<18;k++){const c=N('circle',{cx:0,cy:0,r:2+(k%4)*1.6,fill:'#fff',opacity:0});P.push(c)}
const o2=window.setTime;window.setTime=(t)=>{o2(t);P.forEach((c,k)=>{const sp=0.045+0.02*(k%5);const u=((t*sp+k*0.137)%1);c.setAttribute('cx',(k*173%1000)+40+34*Math.sin(t*0.9+k));c.setAttribute('cy',1960-u*2100);c.setAttribute('opacity',0.16*Math.sin(Math.PI*u)*fadeOut(t))})};
'''
        if i==3:
            dyn += '''const o4=window.setTime;window.setTime=(t)=>{o4(t);rg.forEach((g,k)=>{const on=(t>3.5)&&(Math.floor((t-3.5)/1.0)%3===k)&&(((t-3.5)%1.0)<0.7);const r=g.firstChild;r.setAttribute('stroke',on?AC:'rgba(232,251,244,.2)');r.setAttribute('stroke-width',on?6:3);g.f.setAttribute('width',760*lvl[k]*eio((t-[0.6,1.3,2.5][k]-0.3)/1.2)*(1+0.05*Math.sin(t*2.6+k*1.7)*cl((t-[0.6,1.3,2.5][k]-1.5)/0.5)))})};
'''
        if i==4:
            dyn += '''const ring=N('circle',{cx:324,cy:864.6,r:20,fill:'none',stroke:'#fff','stroke-width':4,opacity:0});
const o3=window.setTime;window.setTime=(t)=>{o3(t);const tt=t-5.2;if(tt>0){const ph=(tt%1.1)/1.1;ring.setAttribute('r',20+64*ph);ring.setAttribute('opacity',(1-ph)*0.8*fadeOut(t))}};
'''
        dyn += '})();\n'
        h=h.replace('</script>',dyn+'</script>')
    j=h.rindex('</script>')
    h=h[:j]+';(function(){const o=window.setTime;window.setTime=(t)=>o(Math.max(0,t-%.3f)*%.5f+%s);})();\n'%(DEL,k,('0' if not WARP.get(i) else '['+','.join('[%s,%s]'%(p,r) for p,r in WARP[i])+'].reduce((s,x)=>s+(t>=x[0]?x[1]:0),0)'))+h[j:]
    open(B+f'scenes/{s}_{i}.html','w',encoding='utf8').write(h)
    g=[]
    for st,du,tx in KEY[i]:
        g.append({"type":"veil","start":st,"dur":du,"a":0.0,"y":0.21,"h":0.42,"bleed":True})
        g.append({"type":"type","font":"Work Sans","align":"left","x":0.5,"w":0.88,"size":0.05,"y":0.15,"color":"#FFFFFF","text":tx,"start":st,"dur":du,"anim":{"in":"fade","d":0.5,"out":"fade","dOut":0.4}})
    if i==6:
        for t0,du in ((0.15,1.5),(12.4,1.15),(15.85,1.25)):
            for k,(xx,yy,sz,dl) in enumerate(((0.36,0.215,0.085,0.0),(0.5,0.185,0.12,0.15),(0.64,0.22,0.075,0.3))):
                g.append({'type':'type','text':'?','font':'Work Sans','align':'center','x':xx,'w':0.2,'y':yy,'size':sz,'color':'#F5D547','start':round(t0+dl,2),'dur':round(du-dl,2),'anim':{'in':'pop','d':0.3,'out':'fade','dOut':0.25}})
    if i==6:
        ICONS=[(1.7,'🤔'),(3.3,'🛋️'),(4.96,'💡'),(7.28,'📦'),(8.28,'🚶'),(10.5,'🚪'),(11.6,'✋'),(14.0,'🙋'),(17.5,'🧠'),(20.1,'🚪'),(22.0,'🔬'),(24.3,'🔄'),(29.6,'💭'),(30.6,'🧠'),(33.9,'🗂️'),(38.0,'🔄'),(42.5,'😵'),(46.1,'🗑️'),(50.0,'🔑'),(53.1,'💭'),(56.8,'🔍'),(58.9,'📚'),(62.5,'🏠'),(67.4,'✅')]
        for n,(t0,em) in enumerate(ICONS):
            xx=0.76 if n%2==0 else 0.24
            g.append({'type':'veil','start':t0,'dur':1.2,'a':0.0,'y':0.21,'h':0.42,'bleed':True})
            g.append({'type':'type','text':em,'font':'Work Sans','align':'center','x':xx,'w':0.3,'y':0.3,'size':0.12,'start':t0,'dur':1.2,'anim':{'in':'pop','d':0.3,'out':'fade','dOut':0.25}})
        for t0,du in ((0.15,1.5),(12.4,1.15),(15.85,1.25)):
            g.append({'type':'veil','start':t0,'dur':du,'a':0.0,'y':0.21,'h':0.42,'bleed':True})
    if i==6: g.append({'type':'viewfinder','bleed':True,'x':0.5,'y':0.5,'m':0.04,'start':0.0,'dur':1.65,'corners':True,'anim':{'in':'fade','d':0.25,'out':'fade','dOut':0.3}})
    html=B+f'scenes/{s}_{i}.html'
    plan={"approach":"maarif","title":f"Xəyyam t{i}","look":None,"corrections":[{"from":a,"to":b} for a,b in CORR[i]],
     "captions":{"enabled":True,"style":{"preset":"lesson","size":0.042,"weight":700,"y":(0.665 if i>=4 else 0.8),"bg":"#1B1B1F@0.85"}},
     "graphics":g,
     "broll":([] if i==6 else [{"make":{"kind":"atelier","props":{"html":html}},"mode":"cover","at":at,"dur":d}]),
     "dissolve":{"auto":"broll","dur":0.8},
     "zooms":([{"from":0.3,"to":1.35,"scale":1.09,"cy":0.5},{"from":12.5,"to":13.35,"scale":1.1,"cy":0.5},{"from":16.0,"to":17.1,"scale":1.08,"cy":0.5},{"from":43.8,"to":46.4,"scale":1.08,"cy":0.5},{"from":54.0,"to":58.4,"scale":1.07,"cy":0.5},{"from":62.0,"to":67.8,"scale":1.07,"cy":0.5}] if i==6 else []),
     "sfx":([{"kind":"pop","t":23.57,"vol":0.12},{"kind":"pop","t":24.31,"vol":0.12},{"kind":"pop","t":25.06,"vol":0.12},{"kind":"ding","t":26.54,"vol":0.14}] if i==1 else [{"kind":"pop","t":33.1,"vol":0.12},{"kind":"pop","t":33.8,"vol":0.12},{"kind":"pop","t":35.0,"vol":0.12},{"kind":"ding","t":39.8,"vol":0.14}] if i==3 else [{"kind":"pop","t":34.8,"vol":0.12},{"kind":"pop","t":39.0,"vol":0.12},{"kind":"ding","t":40.7,"vol":0.14}] if i==4 else [{"kind":"pop","t":43.6,"vol":0.12},{"kind":"snip","t":47.9,"vol":0.12},{"kind":"pop","t":48.8,"vol":0.12},{"kind":"pop","t":49.8,"vol":0.12},{"kind":"ding","t":50.5,"vol":0.14}] if i==5 else [{"kind":"pop","t":40.0,"vol":0.12},{"kind":"swish","t":41.0,"vol":0.1},{"kind":"pop","t":43.4,"vol":0.12},{"kind":"ding","t":45.5,"vol":0.14}] if i==6 else [{"kind":"pop","t":24.5,"vol":0.12},{"kind":"swish","t":27.9,"vol":0.1},{"kind":"pop","t":33.3,"vol":0.12},{"kind":"ding","t":35.8,"vol":0.14}] if i==7 else [{"kind":"pop","t":25.25,"vol":0.12},{"kind":"ding","t":28.9,"vol":0.14}] if i==2 else []),
     "music":[{"start":0.0,"volume":"auto","fadeIn":1.0,"fadeOut":2.0,"duck":True,"file":B+f'mus/m{MUS[i]}.mp3'}]}
    if i>=4:
        _Ri=_rm(i)[0]; plan['sfx']=[{**x,'t':round(_Ri(x['t']),3)} for x in plan['sfx']]
        if i==6: plan['sfx']=[{'kind':'pop','t':0.3,'vol':0.1},{'kind':'pop','t':12.5,'vol':0.1},{'kind':'pop','t':15.95,'vol':0.1}]+[{'kind':'pop','t':t0,'vol':0.07} for t0,_ in ICONS]
    json.dump(plan,open(B+f'plans/p{i}.json','w'),ensure_ascii=False,indent=1)
print('ok')
