import sys,re,math,os
from PIL import Image
FL='/tmp/claude-0/s/802780453727/scratchpad/fl45/'
def trim(im):
    b=im.getchannel('A').point(lambda v:255 if v>10 else 0).getbbox(); return im.crop(b)
def make(name):
    m=re.fullmatch(r'(.+)_(x|s)(\d+)',name); base,k,n=m.group(1),m.group(2),int(m.group(3))
    src=trim(Image.open(FL+base+'.png').convert('RGBA')); S=512
    out=Image.new('RGBA',(S,S),(0,0,0,0))
    if k=='s':  # scaled, bottom-centred
        f=n/100*0.94; w=src.width*f*S/max(src.size); h=src.height*f*S/max(src.size)
        c=src.resize((max(1,round(w)),max(1,round(h))),Image.LANCZOS)
        out.paste(c,((S-c.width)//2,S-c.height-6),c)
    else:
        layout={1:(1,),2:(2,),3:(2,1),4:(2,2),5:(3,2),6:(3,3)}[n]
        rows=len(layout); cols=max(layout); cell=S/max(cols,rows)*0.98
        y0=(S-rows*cell)/2
        for r,cn in enumerate(layout):
            x0=(S-cn*cell)/2
            for c in range(cn):
                sc=cell*0.92/max(src.size); im=src.resize((round(src.width*sc),round(src.height*sc)),Image.LANCZOS)
                out.paste(im,(round(x0+c*cell+(cell-im.width)/2),round(y0+r*cell+(cell-im.height)/2)),im)
    out.save(FL+name+'.png')
for a in sys.argv[1:]: make(a); print('made',a)
