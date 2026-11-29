import sys,subprocess
src,dst=sys.argv[1],sys.argv[2]
IC=[(1.7,'think'),(3.3,'sofa'),(4.96,'bulb'),(7.28,'box'),(8.28,'walk'),(10.5,'door'),(11.6,'stop'),(14.0,'users'),(17.5,'brain'),(20.1,'door2'),(22.0,'micro'),(24.3,'swap'),(29.6,'chat'),(30.6,'puzzle'),(33.9,'folder'),(38.0,'shuffle'),(42.5,'dizzy'),(46.1,'trash'),(50.0,'key'),(53.1,'shrug'),(56.8,'search'),(58.9,'book'),(62.5,'house'),(67.4,'check')]
POS=[(0.80,0.27),(0.20,0.31),(0.82,0.33),(0.18,0.26),(0.78,0.29),(0.22,0.32),(0.80,0.25),(0.20,0.28)]
P='/tmp/claude-0/icons/st/'
SZ=300; DUR=1.5
ins=['-i',src]; fc=[]; cur='[0:v]'
for n,(t0,k) in enumerate(IC):
    ins+=['-loop','1','-t',str(DUR),'-i',f'{P}{k}.png']; idx=n+1
    cx,cy=POS[n%len(POS)]
    ph=(n%3)*0.9
    pop="(1+2.2*pow(min(t/0.3,1)-1,3)+1.2*pow(min(t/0.3,1)-1,2))"
    fc.append(f"[{idx}:v]format=rgba,rotate=a='0.07*sin(2*PI*t*1.3+{ph})*min(t/0.35,1)':c=0x00000000:ow=iw:oh=ih,scale=w='max(2,trunc({SZ}*{pop}/2)*2)':h=-2:eval=frame,fade=t=in:st=0:d=0.15:alpha=1,fade=t=out:st={DUR-0.3}:d=0.3:alpha=1,setpts=PTS+{t0}/TB[i{n}]")
    fc.append(f"{cur}[i{n}]overlay=x='W*{cx}-w/2':y='H*{cy}-h/2+6*sin(2*PI*(t-{t0})*1.1)':enable='between(t,{t0},{t0+DUR})':eof_action=pass[v{n}]")
    cur=f'[v{n}]'
subprocess.run(['ffmpeg','-y','-v','error',*ins,'-filter_complex',';'.join(fc),'-map',cur,'-map','0:a','-c:v','libx264','-crf','15','-preset','medium','-pix_fmt','yuv420p','-c:a','copy',dst],check=True)
print('ok')
