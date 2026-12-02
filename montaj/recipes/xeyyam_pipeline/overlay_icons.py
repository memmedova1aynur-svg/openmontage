import sys,json,subprocess
src,dst=sys.argv[1],sys.argv[2]
IC=json.load(open('/tmp/claude-0/new_xeyyam/icons6.json'))
P='/tmp/claude-0/icons/png/'
ins=['-i',src]; fc=[]; cur='[0:v]'
SZ=330; DUR=1.3
for n,(t0,k) in enumerate(IC):
    ins+=['-loop','1','-t',str(DUR),'-i',f'{P}{k}.png']
    idx=n+1
    cx=0.80 if n%2==0 else 0.20
    # pop-in scale (easeOutBack) then hold, fade out
    sc=f"{SZ}*(if(lt(t,{DUR}),(1+2.2*pow(min(t/0.28,1)-1,3)+1.2*pow(min(t/0.28,1)-1,2)),1))"
    fc.append(f"[{idx}:v]format=rgba,scale=w='max(2,trunc({sc}/2)*2)':h=-2:eval=frame,fade=t=in:st=0:d=0.18:alpha=1,fade=t=out:st={DUR-0.3}:d=0.3:alpha=1,setpts=PTS+{t0}/TB[i{n}]")
    fc.append(f"{cur}[i{n}]overlay=x='W*{cx}-w/2':y='H*0.285-h/2':enable='between(t,{t0},{t0+DUR})':eof_action=pass[v{n}]")
    cur=f'[v{n}]'
cmd=['ffmpeg','-y','-v','error',*ins,'-filter_complex',';'.join(fc),'-map',cur,'-map','0:a','-c:v','libx264','-crf','15','-preset','medium','-pix_fmt','yuv420p','-c:a','copy',dst]
subprocess.run(cmd,check=True)
print('ok',dst)
