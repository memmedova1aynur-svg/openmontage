import os,subprocess
BASE=os.path.dirname(os.path.abspath(__file__)); F='/home/user/openmontage/templates/expert-reels/public/fonts'
FONT=f'''
@font-face{{font-family:WS;src:url("file://{F}/worksans/WorkSans-Bold.ttf");font-weight:700}}
@font-face{{font-family:WS;src:url("file://{F}/worksans/WorkSans-Regular.ttf");font-weight:400}}
@font-face{{font-family:LO;src:url("file://{F}/lora/Lora-Italic.ttf");font-style:italic}}
*{{box-sizing:border-box}}'''
COMMON='''
body{margin:0;width:1080px;height:1350px;font-family:WS,sans-serif;position:relative;overflow:hidden}
.pill{position:absolute;left:70px;top:70px;border-radius:40px;padding:12px 26px;font-size:26px;display:flex;gap:12px;align-items:center}
.pill i{width:12px;height:12px;border-radius:50%;display:block}
.ico{position:absolute;right:70px;top:56px;width:92px;height:92px;border-radius:26px}
.ico:before{content:"";position:absolute;left:22px;top:20px;width:46px;height:46px;border-radius:12px;border:4px solid var(--ink)}
.ico:after{content:"";position:absolute;left:34px;top:14px;width:46px;height:46px;border-radius:12px;border:4px solid var(--soft)}
.kick{position:absolute;left:70px;top:196px;font-family:"DejaVu Sans Mono",monospace;font-size:24px;letter-spacing:5px}
h1{position:absolute;left:70px;right:70px;top:250px;margin:0;font-size:90px;line-height:1.06;font-weight:700;letter-spacing:-1.5px}
h1 em{font-family:LO;font-style:italic;font-weight:400;letter-spacing:0}
.hl{padding:0 20px 18px;border-radius:14px;display:inline-block;line-height:1.0;margin:4px 0}
.lab{font-family:"DejaVu Sans Mono",monospace;font-size:22px;letter-spacing:4px;margin-bottom:22px}
.turn{position:absolute;left:70px;right:70px;border-radius:30px;padding:26px 34px;display:flex;gap:24px;align-items:center;font-size:34px;line-height:1.25}
.turn small{display:block;font-family:"DejaVu Sans Mono",monospace;font-size:20px;letter-spacing:4px;margin-bottom:6px}
.turn .ic{flex:0 0 58px;height:58px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:30px}
.hint{position:absolute;left:70px;bottom:78px;font-size:30px;font-weight:700}
.cnt{position:absolute;right:70px;bottom:78px;font-size:26px}
.bar{position:absolute;left:70px;right:70px;bottom:48px;height:6px;border-radius:3px}
.bar b{display:block;height:100%;border-radius:3px}
.card{position:absolute;left:70px;right:70px;border-radius:36px;padding:36px}
.row{display:flex;align-items:center;gap:24px;border-radius:24px;padding:24px 28px;margin-bottom:18px;font-size:38px;line-height:1.2}
.row:last-child{margin-bottom:0}
.num{flex:0 0 66px;height:66px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:36px;font-weight:700}
'''
SK={}
SK['A']=''':root{--ink:#fff;--soft:rgba(255,255,255,.55)}
body{background:linear-gradient(165deg,#34966A 0%,#23724F 55%,#195C3F 100%);color:#fff}
.pill{border:2px solid rgba(255,255,255,.4);color:#EAF8EF}.pill i{background:#BDE8C9}
.ico{background:rgba(255,255,255,.12);border:2px solid rgba(255,255,255,.4)}
.kick{color:#C9EAD5}h1 em{color:#D7F3E0}.hl{background:#FFFFFF;color:#195C3F}
.card{background:#FFFDF6;color:#14402F;box-shadow:0 26px 60px rgba(0,0,0,.25);background-image:repeating-linear-gradient(#FFFDF6 0 61px,#E7EFD9 61px 63px)}
.lab{color:#6A8A73}.row{background:#fff;border:2px solid #DDE8D3;color:#14402F}
.num{background:#23724F;color:#fff}
.turn{background:#FFFDF6;color:#14402F;box-shadow:0 14px 34px rgba(0,0,0,.2)}.turn small{color:#6A8A73}.turn .ic{background:#BDE8C9}
.hint{color:#fff}.cnt{color:#C9EAD5}.bar{background:rgba(255,255,255,.25)}.bar b{background:#fff}
'''
SK['B']=''':root{--ink:#0F3B2E;--soft:#C9B98A}
body{background:linear-gradient(180deg,#FBF5E6 0%,#F4ECD4 100%);color:#0F3B2E}
.pill{border:2px solid #DCCFA6;background:#fff;color:#0F3B2E}.pill i{background:#2E9E5B}
.ico{background:#fff;border:2px solid #DCCFA6}
.kick{color:#8C7C4D}h1 em{color:#2E9E5B}.hl{background:#F6D86B;color:#0F3B2E}
.card{background:#fff;border:2px solid #E6DAB4;box-shadow:0 24px 60px rgba(90,70,10,.13);padding:0;overflow:hidden}
.tabs{display:flex;gap:8px;background:#EADFBC;padding:18px 18px 0}
.tab{background:#F6F0DC;border-radius:18px 18px 0 0;padding:14px 18px;font-size:25px;color:#6B5F38;white-space:nowrap}
.tab.on{background:#fff;color:#0F3B2E;font-weight:700}
.pane{padding:30px 34px}
.lab{color:#8C7C4D}.row{background:#F8F3E1;color:#0F3B2E}
.num{background:#2E9E5B;color:#fff}
.turn{background:#fff;border:2px solid #E6DAB4;color:#0F3B2E;box-shadow:0 12px 30px rgba(90,70,10,.1)}.turn small{color:#8C7C4D}.turn .ic{background:#F6D86B}
.hint{color:#0F3B2E}.cnt{color:#8C7C4D}.bar{background:#E6DAB4}.bar b{background:#2E9E5B}
'''
SK['C']=''':root{--ink:#F5E2B0;--soft:rgba(245,226,176,.45)}
body{background:radial-gradient(120% 80% at 70% 0%,#17322A 0%,#0C1D17 55%,#07120E 100%);color:#F3EEDF}
.pill{border:2px solid rgba(245,226,176,.35);color:#F5E2B0}.pill i{background:#F2B84B}
.ico{background:rgba(245,226,176,.08);border:2px solid rgba(245,226,176,.35)}
.kick{color:#B9A877}h1 em{color:#F2B84B}.hl{background:#F2B84B;color:#1B1405}
.card{background:rgba(255,255,255,.05);border:2px solid rgba(245,226,176,.18);box-shadow:0 30px 70px rgba(0,0,0,.45)}
.lab{color:#B9A877}.row{background:rgba(255,255,255,.07);border:2px solid rgba(245,226,176,.12);color:#F3EEDF}
.num{background:#F2B84B;color:#1B1405}
.clock{font-size:150px;font-weight:700;letter-spacing:-4px;color:#F5E2B0;line-height:1}
.turn{background:rgba(255,255,255,.07);border:2px solid rgba(245,226,176,.22);color:#F3EEDF}.turn small{color:#B9A877}.turn .ic{background:#F2B84B;color:#1B1405}
.hint{color:#F5E2B0}.cnt{color:#B9A877}.bar{background:rgba(245,226,176,.18)}.bar b{background:#F2B84B}
'''
def page(sk,i,kick,title,body,hint,n=6,hs=''):
    k=f'<div class="kick">{kick}</div>' if kick else ''
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{FONT}{COMMON}{SK[sk]}</style></head><body><div class="pill"><i></i>Xəyyam Həsənov</div><div class="ico"></div>{k}<h1{hs}>{title}</h1>{body}<div class="hint">{hint}</div><div class="cnt">{i}/{n}</div><div class="bar"><b style="width:{round(i/n*100)}%"></b></div></body></html>'
def turn(top,text): return f'<div class="turn" style="top:{top}px"><div class="ic">✎</div><div><small>SƏNİN NÖVBƏN</small>{text}</div></div>'
def rows(items,num=True,start=1):
    return ''.join(f'<div class="row">'+(f'<div class="num">{start+j}</div>' if num else '')+f'<div>{t}</div></div>' for j,t in enumerate(items))
def card(top,lab,inner): return f'<div class="card" style="top:{top}px"><div class="lab">{lab}</div>{inner}</div>'
def cmp(top,pairs):
    r=''.join(f'<div class="row" style="flex-direction:column;align-items:flex-start;gap:6px"><div style="font-size:30px;opacity:.7">{a}</div><div style="font-weight:700;font-size:40px">{b}</div></div>' for a,b in pairs)
    return card(top,'FƏRQ',r)
C={}
# ---------- A: Oxudum ≠ öyrəndim
A=[]
A.append(page('A',1,'ÖYRƏNMƏ · YOXLAMA','Oxudum ≠ <span class="hl">öyrəndim</span><br><em>özünü belə yoxla</em>',
 card(560,'TANIŞDIRMI?',rows(['Mətn tanış görünür','“Bilirəm” kimi hiss olunur','Kitabı bağlayanda boş qalır'],False))+turn(1040,'Son oxuduğun mövzunu kitabsız izah edə bilərsən? Şərhdə yaz: bəli / yox.'),'Necə yoxlamalı? Sürüşdür →'))
A.append(page('A',2,'NİYƏ ALDADIR?','Tanış görünən mövzu <span class="hl">yadda</span> qalmış deyil.',
 cmp(640,[('Oxuyanda: mətn gözünün qarşısındadır','Beyin onu tanıyır'),('Yoxlamada: mətn yoxdur','Beyin özü xatırlamalıdır')]),'Yoxlama 1 →'))
A.append(page('A',3,'YOXLAMA 1','Kitabı bağla,<br><span class="hl">izah et</span>',
 card(540,'3 ADDIM',rows(['Mövzunu bağla','Boş vərəqə bildiklərini yaz','Yazmadıqlarını işarələ'])),'Yoxlama 2 →'))
A.append(page('A',4,'YOXLAMA 2','Özünə <span class="hl">sual</span> ver',
 card(520,'3 SUAL',rows(['Bu nə üçündür?','Bir nümunə verə bilərəm?','Başqasına necə izah edərdim?'])),'Boş çıxsa? →'))
A.append(page('A',5,'BOŞ ÇIXSA','Alınmadı?<br><span class="hl">Yaxşı</span> xəbərdir.',
 cmp(600,[('Xatırlaya bilmədin','İndi hansı hissənin boş olduğunu bilirsən'),('Sadəcə təkrar oxudun','Hər şey tanışdır, boşluq görünmür')]),'Xülasə →'))
A.append(page('A',6,'XÜLASƏ','Bu gün <span class="hl">sına</span>',
 card(480,'MİNİ PLAN',rows(['Oxu','Bağla və yaz','Boşluqlara qayıt'])),'Saxla və paylaş'))
# ---------- B: 20 tab
def tabs(names,on=0): return '<div class="tabs">'+''.join(f'<div class="tab{" on" if j==on else ""}">{n}</div>' for j,n in enumerate(names))+'</div>'
def bcard(top,names,inner,lab=''): return f'<div class="card" style="top:{top}px">{tabs(names)}<div class="pane">'+(f'<div class="lab">{lab}</div>' if lab else '')+f'{inner}</div></div>'
B=[]
B.append(page('B',1,'DİQQƏT · ÇOXİŞLİLİK','Beynində <span class="hl">20 tab</span> açıqdır<br><em>hansı işləyir?</em>',
 bcard(590,['Dərs','Mesaj','Musiqi','Şəbəkə','…'],rows(['Dərs oxuyursan','Bildiriş gəlir, baxırsan, yenidən başlayırsan'],False),'EYNİ AN')+turn(1015,'Dərs oxuyanda neçə tab açıq olur? Şərhdə rəqəm yaz.'),'Niyə yorur? Sürüşdür →',hs=' style="font-size:80px"'))
B.append(page('B',2,'ÇOXİŞLİLİK','Eyni anda iki iş <span class="hl">sürətləndirmir.</span>',
 bcard(640,['Qısa müddət','Uzun müddət'],''.join(f'<div class="row" style="flex-direction:column;align-items:flex-start;gap:6px"><div style="font-size:30px;opacity:.7">{a}</div><div style="font-weight:700;font-size:40px">{b}</div></div>' for a,b in [('Qısa müddətdə','Hamısını edirsən kimi görünür'),('Uzun müddətdə','Hər keçiddə diqqəti yenidən toplamaq lazımdır')]),'FƏRQ'),'Nə etməli? →'))
B.append(page('B',3,'ÇIXIŞ YOLU','Bir dəfəyə <span class="hl">bir tab</span>',
 bcard(540,['Dərs','Telefon'],rows(['Bir mövzu seç','Telefonu səssiz et, uzaq qoy','25 dəqiqə yalnız bu mövzu']),'3 ADDIM'),'Fikir yayındırsa →'))
B.append(page('B',4,'YAYINDIRAN FİKİR','Yadına düşdü?<br><span class="hl">Yaz</span>, davam et',
 bcard(560,['Dərs','Qeyd'],rows(['Mesaj yadına düşdü → vərəqə yaz','Nəyisə axtarmaq istədin → siyahıya yaz','Fasilədə baxarsan'],False),'ƏN ASAN YOL'),'Fasilə →'))
B.append(page('B',5,'FASİLƏ','Fasilədə <span class="hl">tabı</span> dəyiş',
 bcard(560,['Dərs','Fasilə'],rows(['Ekrandan uzaqlaş','Su iç, pəncərəyə bax','Sonra eyni mövzuya qayıt'],False),'5 DƏQİQƏ'),'Xülasə →'))
B.append(page('B',6,'XÜLASƏ','Bu axşam: <span class="hl">1 tab</span>',
 bcard(480,['1 tab'],rows(['Telefon səssiz','1 mövzu','25 dəqiqə, sonra fasilə'])),'Saxla və paylaş'))
# ---------- C: imtahan gecəsi
def lock(top,time,notes):
    return f'<div class="card" style="top:{top}px"><div class="clock">{time}</div><div style="height:22px"></div>'+rows(notes,False)+'</div>'
Cc=[]
Cc.append(page('C',1,'İMTAHAN GECƏSİ','Gecə yatmaq da <span class="hl">hazırlıqdır</span><br><em>iki plan</em>',
 card(620,'HANSI PLAN?',rows(['A: səhərə qədər oxu → yorğun beyin','B: qısa təkrar + yuxu → aydın baş'],False))+turn(1010,'İmtahandan əvvəl gecə adətən neçə saat yatırsan? Şərhdə yaz.'),'Niyə? Sürüşdür →',hs=' style="font-size:80px"'))
Cc.append(page('C',2,'YUXU VƏ YADDAŞ','Beyin yatanda da <span class="hl">işləyir</span>',
 card(600,'3 ADDIM',rows(['Gün ərzində öyrənirsən','Yuxu öyrəndiyini möhkəmlətməyə kömək edir','Səhər xatırlamaq asanlaşa bilər'])),'Gecəni necə qurmalı? →'))
Cc.append(page('C',3,'GECƏ PLANI','Axşam <span class="hl">belə</span> qur',
 lock(520,'22:30',['Son mövzunu qısa yoxla','Telefon səssiz','Yatmaq vaxtı: işığı söndür'])+'','Səhər →'))
Cc.append(page('C',4,'SƏHƏR','Səhər <span class="hl">10 dəqiqə</span><br>xatırla',
 card(540,'3 ADDIM',rows(['Kitabsız əsas fikirləri yaz','Boşluqları işarələ','Yalnız onlara bax'])),'Nə etməməli? →'))
Cc.append(page('C',5,'TƏLƏSİK','Gecə yarısı yeni mövzu <span class="hl">açma</span>',
 f'<div class="card" style="top:640px"><div class="lab">FƏRQ</div>'+''.join(f'<div class="row" style="flex-direction:column;align-items:flex-start;gap:6px"><div style="font-size:30px;opacity:.7">{a}</div><div style="font-weight:700;font-size:40px">{b}</div></div>' for a,b in [('Yorğun halda yeni mövzu','Tələsik və səthi öyrənmə'),('Əvəzinə','Bildiyini möhkəmləndir, yat')])+'</div>','Xülasə →'))
Cc.append(page('C',6,'XÜLASƏ','Bu gecə <span class="hl">sına</span>',
 card(480,'MİNİ PLAN',rows(['Qısa təkrar','Telefon səssiz','Vaxtında yat'])),'Saxla və paylaş'))
for name,pages in (('2026-12-oxudum-oyrendim',A),('2026-12-20-tab',B),('2026-12-imtahan-gecesi',Cc)):
    d=os.path.join(BASE,name); os.makedirs(d,exist_ok=True)
    for i,h in enumerate(pages,1): open(f'{d}/w{i}.html','w',encoding='utf8').write(h)
js="const { chromium } = require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1350}});"
for name in ('2026-12-oxudum-oyrendim','2026-12-20-tab','2026-12-imtahan-gecesi'):
    js+=f"for(const i of [1,2,3,4,5,6]){{await p.goto('file://{BASE}/{name}/w'+i+'.html');await p.waitForTimeout(350);await p.screenshot({{path:'{BASE}/{name}/0'+i+'.png'}});}}"
js+="await b.close();})();"
open('/tmp/claude-0/shot_new3.js','w').write(js)
