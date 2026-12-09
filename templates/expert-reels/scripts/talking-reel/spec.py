import os
DATA = os.path.expanduser(os.environ.get('MONTAJ_DATA_DIR', '~/montaj-data'))
SRC = os.environ.get('REEL_SRC_PROJECT', 'aynur-hekimova')
import sys, json, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, d, pid = sys.argv[1], sys.argv[2], sys.argv[3]; R = json.loads(sys.argv[4])
W=json.load(open(f"{d}/w2.json"))
m=json.load(open(f"{DATA}/projects/{pid}/montaj.json"))
P=[(x["srcIn"],x["srcOut"]) for x in m["clips"] if x["track"]=="v1"]
F=ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../../../.claude/skills/ig-carousel/fonts/Montserrat-500.ttf"),13)
panels=[]
for a,b in R:
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(a),"-t",str(b-a),"-i",src,"-ac","1","-ar","16000","-f","f32le","-"],capture_output=True).stdout
    x=np.frombuffer(raw,np.float32); hop=80; win=512
    n=(len(x)-win)//hop
    S=np.abs(np.fft.rfft(np.stack([x[i*hop:i*hop+win]*np.hanning(win) for i in range(n)]),axis=1))[:,:96].T
    S=20*np.log10(S+1e-6); S=np.clip((S-S.max()+60)/60,0,1)[::-1]
    pxs=int((b-a)*300); im=Image.fromarray((S*255).astype(np.uint8)).resize((pxs,192)).convert("RGB")
    can=Image.new("RGB",(pxs,262),(255,255,255)); can.paste(im,(0,20)); dr=ImageDraw.Draw(can)
    for p0,p1 in P:
        x0,x1=max(0,(p0-a)*300),min(pxs,(p1-a)*300)
        if x1>x0: dr.rectangle([x0,214,x1,220],fill=(0,150,0))
    for k,w in enumerate(W):
        if w["e"]>a and w["s"]<b:
            x0=(w["s"]-a)*300; dr.line([x0,20,x0,212],fill=(255,0,0)); dr.text((x0+2,224 if k%2 else 242),w["w"],font=F,fill=(0,0,0))
    for k in range(int(a*10)+1,int(b*10)+1):
        xx=(k/10-a)*300; dr.line([xx,14,xx,20],fill=(0,0,200))
        if k%5==0: dr.text((xx+1,0),f"{k/10:.1f}",font=F,fill=(0,0,200))
    panels.append(can)
for i in range(0,len(panels),3):
    grp=panels[i:i+3]; H=sum(p.height for p in grp); Wd=max(p.width for p in grp)
    sheet=Image.new("RGB",(Wd,H),(255,255,255)); y=0
    for p in grp: sheet.paste(p,(0,y)); y+=p.height
    sheet.save(f"{d}/spec_{i//3}.png")
print(len(panels))
