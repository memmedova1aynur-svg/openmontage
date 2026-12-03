import json,subprocess
M=[[5.91,9.69],[9.95,16.89],[19.29,25.41],[28.45,39.01],[42.11,53.65],[67.8,81.09]]
o=0.2; n=len(M); fc=''
for i,(s,t) in enumerate(M):
    ext=o if i<n-1 else 0.35
    fc+=f"[0:v]trim=start={s}:end={t+ext},setpts=PTS-STARTPTS[v{i}];"
    ae=t if i<n-1 else t+0.35; fo=0.012 if i<n-1 else 0.3
    fc+=f"[0:a]atrim=start={s}:end={ae},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.01,afade=t=out:st={ae-s-fo:.3f}:d={fo}[a{i}];"
cur='[v0]'; off=0
for i in range(1,n):
    off+=M[i-1][1]-M[i-1][0]
    fc+=f"{cur}[v{i}]xfade=transition=fade:duration={o}:offset={off:.3f}[x{i}];"; cur=f'[x{i}]'
fc+=''.join(f'[a{i}]' for i in range(n))+f"concat=n={n}:v=0:a=1[a]"
subprocess.run(['ffmpeg','-y','-v','error','-i','p/B.mp4','-filter_complex',fc,'-map',cur,'-map','[a]','-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','t/B2.mp4'],check=True)
print(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','t/B2.mp4']).decode())
