import os
import sys, json, subprocess, html as H, os, base64, math, glob
sys.path.insert(0,'/home/user/openmontage'); sys.path.insert(0,'.')
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from lib.az_text import az_upper
from montaj import quality
from montaj.render import color_filters, sharpen_filter
P=Path(os.path.expanduser("~/montaj-data/projects/"+os.environ.get("MONTAJ_PID","project"))); STOCK=Path(os.path.expanduser("~/montaj-data/out/")+os.environ.get("MONTAJ_PID","project")+"/stock")
FR=json.load(open(P/"storyboard_draft.json"))["frames"]
Path("crf").mkdir(exist_ok=True); Path("crs").mkdir(exist_ok=True)
def frame_filters2(mid):
    fr=FR[mid]; f=[]; rot=float(fr.get("rotate") or 0)
    if abs(rot)>0.05:
        f.append(f"rotate={rot}*PI/180:ow=iw:oh=ih:c=black"); r=math.radians(abs(rot)); z=math.cos(r)+max(1080/1920,1920/1080)*math.sin(r)
        f.append(f"scale=iw*{z:.4f}:ih*{z:.4f},crop=iw/{z:.4f}:ih/{z:.4f}")
    k=fr["keys"][0]; sc=float(fr["s"])
    f.append(f"crop=w='iw*{sc:.5f}':h='ih*{sc:.5f}':x='max(0,min(iw-ow,iw*{k['cx']}-ow/2))':y='max(0,min(ih-oh,ih*{k['cy']}-oh/2))'"); f.append("scale=1080:1920:flags=lanczos"); return f
def look(mid,src,dur):
    fr=[]
    for k in range(8):
        t=dur*(k+0.5)/8
        r=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.2f}","-i",src,"-frames:v","1","-vf",",".join(frame_filters2(mid))+",scale=540:-2","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True)
        fr.append(np.frombuffer(r.stdout,np.uint8).reshape(-1,540,3).astype(np.float32)/255)
    adj,_=quality.enhance_params(fr); return adj

def du(path):
    ext='png' if str(path).endswith('png') else 'jpeg'
    return f'data:image/{ext};base64,'+base64.b64encode(open(path,'rb').read()).decode()
