import sys,json,subprocess,statistics as st,re; sys.path.insert(0,'/home/user/openmontage')
from pathlib import Path
import numpy as np
from montaj import reframe,store
i=int(sys.argv[1]); L='ABCDEFG'[i-1]
p=store.load(f'xeyyam-t{i}'); v=[c for c in p['clips'] if c['track']=='v1'][0]
print('frame',v['frame'],v.get('adjust'))
import glob
O=Path(sorted([x for x in glob.glob(f'/root/montaj-data/out/xeyyam-t{i}/xeyyam-t{i}_r*.mp4') if '_ig' not in x])[-1]) if not [a for a in sys.argv if a.endswith('.mp4')] else Path([a for a in sys.argv if a.endswith('.mp4')][0])
fc=reframe.detect_faces(O,1,45,step=3)
cx=[x['faces'][0]['x']+x['faces'][0]['w']/2 for x in fc if x['faces']]
print('face',O.name,round(st.median(cx),3),round(min(cx),3),round(max(cx),3))
def stats(f,mir):
    import cv2
    cap=cv2.VideoCapture(str(f)); cap.set(cv2.CAP_PROP_POS_MSEC,3000)
    Y=[];S=[];SH=[];SD=[]
    for k in range(40):
        for _ in range(15): cap.grab()
        ok,fr=cap.read()
        if not ok: break
        fr=cv2.resize(fr,(270,480))[130:340]; hsv=cv2.cvtColor(fr,cv2.COLOR_BGR2HSV); g=cv2.cvtColor(fr,cv2.COLOR_BGR2GRAY)
        Y.append(g.mean());SD.append(g.std()); S.append(hsv[...,1].mean()); SH.append(cv2.Laplacian(g,cv2.CV_64F).var())
    return round(np.mean(Y),1),round(np.mean(SD),1),round(np.mean(S),1),round(np.mean(SH),1)
print('orig Y,Ystd,sat,sharp',stats(f'/tmp/claude-0/new_xeyyam/t/{L}.mp4',0))
print('out ',stats(O,0))
