import os
M1=os.path.expanduser("~/montaj-data/out/")+os.environ.get("MONTAJ_PID","project")+"/musiqi/musiqi_1_mixkit-823.mp3"; M2=os.path.expanduser("~/montaj-data/out/")+os.environ.get("MONTAJ_PID","project")+"/musiqi/musiqi_2_mixkit-830.mp3"
CFG={
"notebook":dict(vid="m_45eb948a91",out="Video_58157A00_dəftər.mp4",music=M2,concept="notebook",
  fixes={6:"edirsiniz?",21:"hekayədən",35:"böyüklərin",39:"etmədiyi",40:None,61:"olsaydın,",75:"təzyiq"},nocap=set(),
  emph=["nağıl","kitab","bağlanır","götürdü","anladı","hisslərini","davranışına","söhbətdir","niyə","kömək","olsaydın","unutmayın","təzyiq","gözlənilməz","düşüncə","anlamağımıza"]),
"cinema":dict(vid="m_7c4c38a50a",out="Video_AFD4C3D5_kino.mp4",music=M2,concept="cinema",
  fixes={4:"nəyi öyrədir?",6:"həmişə",20:"hər",40:"yalnız",45:"edirik?"},nocap={15,16,17},
  emph=["pis","qəhrəmanlar","yaxşı","mənfi","müzakirə","dostunu","aldadır","niyə","başqa","səbəb","nəticə","kifayət","anlamalıdır"],
  chapters=[(0,"I · QƏHRƏMANLAR"),(46,"II · MƏNFİ OBRAZ"),(67,"III · SƏN OLSAYDIN"),(75,"IV · SƏBƏB")],title=("NAĞILLARDA","PİS QƏHRƏMANLAR"),sub="UŞAQ VƏ DAVRANIŞ"),
"compare":dict(vid="m_96a56b23bb",out="Video_68E37F8F_müqayisə.mp4",music=M2,concept="compare",
  fixes={31:"inkişafını",34:"inkişafı",51:"digəri",65:"bir-biri",66:None,75:"bacarığı",76:"ilə",78:"bacarığına",83:"irəlilədiyini"},nocap=set(),
  emph=["müqayisə","tanışdırmı","inkişafını","fərqlidir","tez","müşahidə","bir-biri","yarış","bacarığına","dünənki","bugünkü"]),
"broll":dict(vid="m_99f0cb4f5c",out="Video_5CA6C66A_broll.mp4",music=M1,concept="broll",
  fixes={9:"incimsin,",11:"narazı",32:"bilirikmi?",48:"inkişaf",58:"inkişafının",75:"sərhədləri"},nocap=set(),
  emph=["sevgidirmi","oyuncaq","itiraz","növbə","gözləmək","məyyusluqla","sərhədləri","sevgi","hə","çətinliklərlə"]),
"journey":dict(vid="m_b5044e74ae",out="Video_84EE0283_yol.mp4",music=M1,concept="journey",
  fixes={15:"qorxur.",17:"bağça,",40:"mühitə",47:"hekayəsini",80:"anlaşıqlı"},nocap=set(),
  emph=["nağıl","dəyişə","yeni","bağça","dovşanın","dost","kiçik","addımlarla","alışır","imkan","dovşan","kömək"]),
}

CFG["natural"]=dict(CFG["notebook"]); CFG["natural"].update(out="Video_58157A00_tebii.mp4",music=str(__import__("pathlib").Path("music_kids_840.mp3").resolve()),concept="natural",crop=(1.4,0.224),emph=CFG["notebook"].get("emph",[]))

from pathlib import Path as _P
CFG["cinema2"]=dict(CFG["cinema"]); CFG["cinema2"].update(out="Video_AFD4C3D5_canli.mp4",music=str(_P("music_kids_91.mp3").resolve()),concept="bright",boost="eq=saturation=1.2:contrast=1.07:brightness=0.05:gamma=1.08,vibrance=intensity=0.45,colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02",zmax=1.26,aud="highpass=f=170,afftdn=nr=26:nf=-55:tn=1,afftdn=nr=12:nf=-50,agate=threshold=0.012:ratio=2.5:attack=8:release=160:range=0.15")
CFG["compare2"]=dict(CFG["compare"]); CFG["compare2"].update(out="Video_68E37F8F_canli.mp4",boost="eq=saturation=1.25:contrast=1.06:brightness=0.03:gamma=1.05,vibrance=intensity=0.4,colorbalance=rs=0.03:bs=-0.03:rm=0.02:bm=-0.02")

CFG["broll2"]=dict(CFG["broll"]); CFG["broll2"].update(out="Video_5CA6C66A_broll_v2.mp4",nopip=True,win=[(9,2.1,"girl-sad#6","İNCİMƏK"),(18,2.2,"kids-toys#3","OYUNCAQ"),(50,2.2,"teacher-classroom-children#06","NÖVBƏ"),(78,2.0,"mother-and-child#02","SEVGİ"),(87,2.2,"kids-toys#6","ÇƏTİNLİK")])

CFG["journey2"]=dict(CFG["journey"]); CFG["journey2"].update(out="Video_84EE0283_yol_hd.mp4",crf=12,boost="hqdn3d=1.6:1.3:3:3,unsharp=7:7:0.9:5:5:0.0,unsharp=3:3:0.45:3:3:0.0")

CFG["compare3"]=dict(CFG["compare"]); CFG["compare3"].update(out="Video_68E37F8F_hd.mp4",crf=12,boost=CFG["journey2"]["boost"])

CFG["cinema3"]=dict(CFG["cinema2"]); CFG["cinema3"].update(out="Video_AFD4C3D5_canli_v2.mp4"); CFG["cinema3"].pop("boost",None)

CFG["cinema4"]=dict(CFG["cinema3"]); CFG["cinema4"].update(out="Video_AFD4C3D5_canli_v3.mp4",wind=str(_P("wind_cinema.json").resolve()))
CFG["natural2"]=dict(CFG["natural"]); CFG["natural2"].update(out="Video_58157A00_tebii_v2.mp4",crop=(1.2,0.167),zc=1.03,crf=14)

CFG["natural3"]=dict(CFG["natural2"]); CFG["natural3"].update(out="Video_58157A00_tebii_v3.mp4",card=True)
