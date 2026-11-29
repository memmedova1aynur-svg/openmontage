import json,glob,os
B='/tmp/claude-0/new_xeyyam/'
MUS={1:34,2:1076,3:839,4:1167,5:729,6:5,7:1084}
SC={1:('sA',23.04,6.37,6.0),2:('sB',24.52,7.35,6.0),3:('sC',32.5,9.85,9.85),4:('sD',33.8,10.2,10.2),5:('sE',45.84,7.01,6.4),6:('sF',32.38,6.23,6.4),7:('sG',31.16,6.19,6.4)}
KEY={1:[(0.2,4.3,'Sözlər niyə unudulur?'),(16.7,6.0,'Məkan və səs yaddaşı əvvəl formalaşır'),(33.8,7.0,'Tanış məkan və ya səslə bağla')],
2:[(0.2,3.2,'Təxmin edən beyin'),(34.7,4.8,'Öyrənmək = geri çağırmaq'),(47.75,4.5,'Hazır cavab vermə, fürsət ver')],
3:[(0.2,4.4,'Öyrənməyin əsas maneəsi'),(12.6,4.0,'Diqqət öyrənmənin qapısıdır'),(42.7,8.0,'Səbəbi bilmək ilk addımdır')],
4:[(0.2,3.8,'Unutmaq problemdir?'),(16.2,7.5,'Ebbinghaus: mənasız sözlərlə sınaq'),(55.0,7.0,'Unutmaq öyrənməni dayandırmasın')],
5:[(0.2,4.4,'Plan qurarkən nəyə diqqət?'),(9.2,9.0,'Yazılı plan daha uğurlu edir'),(28.8,6.5,'Özünü müşahidə et')],
6:[(0.2,3.6,'Mən bura niyə gəlmişdim?'),(20.3,6.0,'Qapı effekti'),(52.5,6.0,'Məlumat silinmir')],
7:[(0.2,3.8,'Kim daha uğurlu olur?'),(14.7,6.5,'U-şəkilli əlaqə'),(45.9,5.0,'Optimal nöqtəni tap')]}
CORR={1:[("Niyət","Niyə"),("məhkan","məkan-"),("ipucuları","ipucları"),("etdiyə","etdikdə"),("məlumatiyyat","məlumatı yadda")],
2:[("bacarıqıdır","bacarığıdır"),("növbət","növbəti"),("təfə","dəfə"),("Beynə","Beyinə")],
3:[("mani","mane"),("yeni yetmələrdə","yeniyetmələrdə"),("aparlanan","aparılan"),("soruqlamışdır","sorğulamışdır")],
4:[("təcrübləndirəcək","təəccübləndirəcək"),("aparlıb","aparılıb"),("necədən","nə qədər"),("məsəsəsən","niyə")],
5:[("əqiqətən","həqiqətən"),("meyərdir","meyardır")],
6:[("yaşamısızmı","yaşamısınızmı"),("uğumlaşır","uyğunlaşır"),("vəlki","əvvəlki"),("xatırlamaqımız","xatırlamağımız")],
7:[("ilmi","elmi"),("aparlanan","aparılan"),("un","U-"),("xeyirdir","xeyrdir"),("baxdığımız","baxdığımız")]}
for i in range(1,8):
    s,at,d,d0=SC[i]
    h=open(B+f'scenes/{s}.html',encoding='utf8').read()
    DEL={2:0.5}.get(i,0.0)
    k=d0/(d-DEL)
    if i==3:
        h=h.replace('const DUR=6.2;','const DUR=9.85;').replace("ez((t-0.1)/0.4)","ez((t-0.3)/0.4)")
        h=h.replace("const k=bk((t-0.6-i*0.7)/0.5);g.setAttribute('opacity',cl((t-0.6-i*0.7)/0.15)","const RT=[0.6,1.3,2.5];const k=bk((t-RT[i])/0.5);g.setAttribute('opacity',cl((t-RT[i])/0.15)")
        h=h.replace("eio((t-1.0-i*0.7)/1.2)","eio((t-RT[i]-0.3)/1.2)").replace("const p=ez((t-3.6)/0.5);","const p=ez((t-7.2)/0.5);")
    if i==4:
        h=h.replace('const DUR=6.4;','const DUR=10.2;').replace("ez((t-0.1)/0.4)","ez((t-0.5)/0.4)")
        h=h.replace("eio((t-0.6)/3.2)","eio((t-1.0)/4.0)").replace("cl((t-0.6)/0.2)","cl((t-1.0)/0.2)").replace("(t>3.9?1:0)","(t>5.2?1:0)").replace("ez((t-3.9)/0.4)","ez((t-5.4)/0.4)").replace("ez((t-4.6)/0.4)","ez((t-6.9)/0.4)")
    j=h.rindex('</script>')
    h=h[:j]+';(function(){const o=window.setTime;window.setTime=(t)=>o(Math.max(0,t-%.3f)*%.5f);})();\n'%(DEL,k)+h[j:]
    open(B+f'scenes/{s}_{i}.html','w',encoding='utf8').write(h)
    g=[]
    for st,du,tx in KEY[i]:
        g.append({"type":"veil","start":st,"dur":du,"a":0.0,"y":0.21,"h":0.42,"bleed":True})
        g.append({"type":"type","font":"Work Sans","align":"left","x":0.5,"w":0.88,"size":0.05,"y":0.15,"color":"#FFFFFF","text":tx,"start":st,"dur":du,"anim":{"in":"fade","d":0.5,"out":"fade","dOut":0.4}})
    html=B+f'scenes/{s}_{i}.html'
    plan={"approach":"maarif","title":f"Xəyyam t{i}","look":None,"corrections":[{"from":a,"to":b} for a,b in CORR[i]],
     "captions":{"enabled":True,"style":{"preset":"lesson","size":0.042,"weight":700,"y":0.8,"bg":"#1B1B1F@0.85"}},
     "graphics":g,
     "broll":[{"make":{"kind":"atelier","props":{"html":html}},"mode":"cover","at":at,"dur":d}],
     "dissolve":{"auto":"broll","dur":0.8},
     "sfx":([{"kind":"pop","t":23.57,"vol":0.12},{"kind":"pop","t":24.31,"vol":0.12},{"kind":"pop","t":25.06,"vol":0.12},{"kind":"ding","t":26.54,"vol":0.14}] if i==1 else [{"kind":"pop","t":33.1,"vol":0.12},{"kind":"pop","t":33.8,"vol":0.12},{"kind":"pop","t":35.0,"vol":0.12},{"kind":"ding","t":39.8,"vol":0.14}] if i==3 else [{"kind":"pop","t":34.8,"vol":0.12},{"kind":"pop","t":39.0,"vol":0.12},{"kind":"ding","t":40.7,"vol":0.14}] if i==4 else [{"kind":"pop","t":25.25,"vol":0.12},{"kind":"ding","t":28.9,"vol":0.14}] if i==2 else []),
     "music":[{"start":0.0,"volume":"auto","fadeIn":1.0,"fadeOut":2.0,"duck":True,"file":B+f'mus/m{MUS[i]}.mp3'}]}
    json.dump(plan,open(B+f'plans/p{i}.json','w'),ensure_ascii=False,indent=1)
print('ok')
