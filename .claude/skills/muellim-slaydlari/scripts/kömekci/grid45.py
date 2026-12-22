import sys,glob
from PIL import Image
sec=sys.argv[1]; SP='/tmp/claude-0/s/802780453727/scratchpad'
fs=sorted(glob.glob(f'{SP}/sheets45-{sec}/*.png'))
for g in range(0,len(fs),9):
    ims=[Image.open(f).convert('RGB') for f in fs[g:g+9]]
    w=900; ims=[i.resize((w,int(i.height*w/i.width))) for i in ims]
    h=max(i.height for i in ims)
    G=Image.new('RGB',(w*3,h*3),'white')
    for k,i in enumerate(ims): G.paste(i,((k%3)*w,(k//3)*h))
    G.save(f'{SP}/G45{sec}{g//9}.jpg',quality=70)
    print(f'{SP}/G45{sec}{g//9}.jpg', [f.split('/')[-1] for f in fs[g:g+9]])
