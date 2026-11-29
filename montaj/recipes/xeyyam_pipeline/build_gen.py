import sys,json,subprocess
L=sys.argv[1]; M=json.loads(sys.argv[2]); out=sys.argv[3]
inp=sys.argv[4] if len(sys.argv)>4 else f'p/{L}.mp4'; TAIL=0.35 if len(sys.argv)<=4 else 0.0
import os
o=float(os.environ.get('XF','0.2')); n=len(M); fc=''
for i,(s,t) in enumerate(M):
    ext=o if i<n-1 else TAIL
    fc+=f"[0:v]trim=start={s}:end={t+ext},setpts=PTS-STARTPTS[v{i}];"
    ae=t if i<n-1 else t+TAIL; fo=0.06 if i<n-1 else (0.3 if TAIL else 0.01)
    fc+=f"[0:a]atrim=start={s}:end={ae},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.01,afade=t=out:st={ae-s-fo:.3f}:d={fo}[a{i}];"
cur='[v0]'; off=0
for i in range(1,n):
    off+=M[i-1][1]-M[i-1][0]
    fc+=f"{cur}[v{i}]xfade=transition=fade:duration={o}:offset={off:.3f}[x{i}];"; cur=f'[x{i}]'
fc+=''.join(f'[a{i}]' for i in range(n))+f"concat=n={n}:v=0:a=1[a]"
subprocess.run(['ffmpeg','-y','-v','error','-i',inp,'-filter_complex',fc,'-map',cur,'-map','[a]','-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k',out],check=True)
print(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]).decode())
