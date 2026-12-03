import sys,subprocess,numpy as np
sys.path.insert(0,'/home/user/openmontage')
from pathlib import Path
from montaj import background as bg
src=Path(sys.argv[1]); sw,sh=540,960
seg=bg.Segmenter('accurate')
wr=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','gray','-s',f'{sw}x{sh}','-r','30','-i','-','-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-r','30',sys.argv[2]],stdin=subprocess.PIPE)
prev=None;n=0
for small in bg._frames(src,sw,sh,'30'):
    m=bg.refine(seg.person(small),prev,0.45); prev=m
    wr.stdin.write((m*255+.5).astype(np.uint8).tobytes()); n+=1
wr.stdin.close(); wr.wait(); print('frames',n)
