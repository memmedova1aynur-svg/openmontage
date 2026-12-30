def kitab():
    room();book(-.05,0,0,3.3,2.3,.62,NAVY,'Teaching Skills',.02,.25);book(.05,.05,.62,3.15,2.2,.58,NAVY,'Methodology',-.05,.25);book(-.05,0,1.2,2.9,2.05,.5,NAVY,'ELT',.05,.25)
    cup(2.05,.9);s=sun((58,0,-52));gobo(s,tgt=(.3,2.5,3.2));area((-6,-5,7),(0,0,1),5,260)
    cam((.25,-11.5,2.7),(.25,0,2.45),62,.035,(0,-1.1,1))
def defter():
    room(wy=6);notebook(.75,-.3,0,-.32);pen(1.35,-.55,.17,1.05);
    box(-1.7,.7,.06,2.6,1.9,.09,GRAY,.05,rz=.35)
    plant(-2.0,-2.2,-.9,1.0,30,None,1.0);plant(-1.4,5,0,1.5,34,CER,1.7)
    s=sun((52,0,-58));gobo(s,tgt=(.4,0,.5),pw=2.4,ph=2.6);area((5,-4,7),(0,0,0),5,170)
    cam((.1,-7.6,4.3),(.1,.9,1.25),50,.03,(.9,-.5,.1))
def sinif():
    room(mat('w2','#D9CFC4',.9),mat('fl','#B79F86',.35,.05,10),30)
    fr=mat('fr','#2A3040',.4,metal=.3);gl=mat('gl','#EAF1F6',.2,emit=.8)
    for i in range(4):box(-12+i*7,29.8,13,5.6,.05,13,gl);box(-12+i*7,29.6,13,.2,.1,13,fr);box(-8.5+i*7,29.4,12,1.1,.4,20,NAVY)
    for r in range(4):
        for c in range(3):
            x=-9.5+c*9.5;y=1+r*7.5;asset('SchoolDesk_01',x,y,0,math.pi+random.uniform(-.05,.05));asset('SchoolChair_01',x+random.uniform(-.5,.5),y-4.6,0,math.pi+random.uniform(-.2,.2))
    sun((56,0,150),3.4);area((14,-10,18),(0,8,4),12,2600);bg.inputs[1].default_value=.75
    cam((.6,-24,11),(.3,8,8.6),46,.05,(0,-2,6))
def dalagir():
    """Bir parta, bir stul: üstündə rezin ördək və kağız təyyarə."""
    room(mat('nw',PAL['navy_wall'],.9,.1,8),mat('nd','#0F1D35',.4,.04,20),9)
    asset('SchoolDesk_01',-1.6,1.2,0,math.pi+.3);asset('SchoolChair_01',3.4,-1.6,0,.75)
    asset('rubber_duck_toy',-3.2,.6,8.35,.35,.8);plane(.4,.4,9.0,(.12,.1,-.9),1.5,PAPER);plane(-3.4,-5.5,.55,(.05,.12,-.5),1.4,WINE)
    for p in((3.9,-5.4,.42),(-4.4,-2.2,.42)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=.45,location=p);o=bpy.context.object
        for v in o.data.vertices:v.co*=random.uniform(.72,1.08)
        ob(o,PAPER)
    s=sun((57,0,-52),5.5);gobo(s,22,(0,8,9),6,8,.6);area((-14,-16,16),(0,0,5),9,2600);area((9,-16,8),(0,0,5),6,900)
    cam((0,-37,12),(0,0,9.6),54,.12,(0,-1,7))
def lovhe():
    room(wy=9);e=asset('standing_chalkboard_01',.8,1.5,0,.22);CH=mat('ch','#F3EEE4',.95)
    b=empty(.8,1.5,0,.22);t=empty(-.1,-2.65,9.6);t.parent=b;t.rotation_euler=(-.2,0,0);text('Lesson 1',3.3,(0,0,0),(math.pi/2,0,0),'hand',par=t,m=CH,al='CENTER')
    asset('potted_plant_01',-5.6,4.5,0,.4,.9)
    s=sun((56,0,-52));gobo(s,22,(.5,8,9),6,8,.6);area((-15,-16,18),(0,0,5),10,2200)
    cam((0,-42,11),(0,0,11.6),54,.12,(0,0,7))
def kreslo():
    """Söhbət: iki kreslo və kiçik masa."""
    room(wy=8);asset('mid_century_lounge_chair',-4.4,0,0,.75,.92);asset('mid_century_lounge_chair',4.4,0,0,-.75,.92);asset('side_table_01',0,1.6,0,0,.8);asset('ceramic_vase_01',0,1.6,4.4,0,.8)
    s=sun((56,0,-52));gobo(s,22,(.5,7,10),6,8,.6);area((-15,-16,18),(0,0,5),10,2200)
    cam((0,-42,11),(0,0,9.6),52,.12,(0,0,5))
def meqafon():
    room(mat('ww',PAL['wine_wall'],.9,.1,14),mat('wd','#390F1B',.4,.04,30),5)
    asset('Megaphone_01',.2,0,.05,.35,.95);s=sun((57,0,-52),5);gobo(s,tgt=(.2,3,3));area((-6,-6,6),(0,0,1.2),5,420);area((4,-7,4),(0,0,1.2),3,160)
    cam((.1,-13,3.4),(.1,0,3.1),58,.05,(0,-.5,1.5))
def imtahan():
    room(wy=5)
    R=mat('red','#6E1428',.5)
    book(.75,0,0,4.0,2.4,.72,NAVY,'C2 Proficiency',.03,.25,(R,.16),'English');book(.95,.05,.72,3.9,2.3,.66,NAVY,'C1 Advanced',-.03,.25,(CREAMC,.16),'English');book(1.15,0,1.38,3.7,2.25,.62,NAVY,'B2 First',.05,.25,(R,.16),'English')
    plant(-1.75,2.6,0,1.35,36,CORK,1.7)
    s=sun((60,0,-50));gobo(s,tgt=(0,4,3.4));area((-5,-6,6),(0,0,1),5,260)
    cam((-.5,-9.4,2.6),(-.05,0,2.2),58,.03,(0,-1.2,1.1))
def onlayn():
    room(wy=5);h=laptop(.35,.35,-.22,'#F3EADD')
    # ekranda zəng pəncərələri
    cs=[mat('p%d'%i,c,.5,emit=.35) for i,c in enumerate(['#12233F','#54101F','#C9AF94','#12233F'])];w=mat('sk','#F3E3D2',.5,emit=.4)
    for i in range(4):
        x=-.68+(i%2)*1.36;z=1.42-(i//2)*.8;box(x,-.037,z,1.28,.004,.72,cs[i],par=h)
        o=cyl(x,-.041,z+.08,.13,.004,w,rot=(math.pi/2,0,0));o.parent=h;o=cyl(x,-.041,z-.24,.24,.004,w,rot=(math.pi/2,0,0),v=48);o.scale=(1,.55,1);o.parent=h
    mug(2.05,-1.0,NCER,.95,.4);notebook(-1.75,-1.35,0,.25,1.7,1.2,WINE);pen(-1.6,-1.4,.17,.9,WINE,1.1)
    asset('potted_plant_04',-2.0,1.9,0,.4,1.15);s=sun((56,0,-52));gobo(s,tgt=(.2,3,2.6));area((-5,-6,7),(0,0,1),5,240)
    cam((.1,-10,4.3),(.1,.2,2.15),56,.03,(.3,.2,1))
def usaq():
    room(wy=4)
    def blk(x,y,z,l,m,rz):
        e=empty(x,y,z,rz);box(0,0,.36,.72,.72,.72,WOODP,.05,par=e);box(0,-.362,.36,.56,.01,.56,m,.004,par=e);text(l,.52,(0,-.372,.36),(math.pi/2,0,0),'pf',e,al='CENTER')
    blk(-.95,-.5,0,'A',NAVY,.12);blk(-.12,-.55,0,'B',WINE,-.07);blk(-.52,-.5,.72,'C',NAVY,.05)
    book(1.35,.7,0,2.3,1.7,.4,WINE,'',-.1);book(1.3,.7,.4,2.1,1.6,.34,CREAMC,'',.08)
    # alma
    A=mat('al','#8E1F2E',.25,.03,8,.3,3)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=.36);o=bpy.context.object
    for v in o.data.vertices:
        r=math.hypot(v.co.x,v.co.y)/.36
        if v.co.z>0:v.co.z-=.17*max(0,1-r*1.7)
        else:v.co.x*=1+.35*v.co.z;v.co.y*=1+.35*v.co.z
    ob(o,A,0,True);o.location=(1.3,.6,1.08);cyl(1.32,.6,1.42,.018,.25,STEM,rot=(.1,.2,0));
    for i,(c,rz) in enumerate(((NAVY,.35),(WINE,.12),(GOLD,-.2))):
        e=pencil(-.1+i*.35,-1.75+i*.12,.04,(math.pi/2,0,-math.pi/2+rz),c if c!=GOLD else mat('mus','#D3A04E',.4),1.3,.045)
    s=sun((56,0,-54));gobo(s,tgt=(.2,2.6,2.8));area((-6,-5,7),(0,0,1),5,260)
    cam((.2,-10.5,3.0),(.2,0,2.35),60,.03,(0,-.8,.7))
def kitab2():
    room(wy=6);openbook(.15,-.2,0,.22);mug(-1.75,1.1,CER,1,2.4);pen(1.5,-1.35,.075,.5,WINE);asset('potted_plant_02',2.4,3.6,0,.3,.42)
    s=sun((50,0,-56));gobo(s,tgt=(0,.4,.6),pw=2.6,ph=2.8);area((5,-4,7),(0,0,0),5,170)
    cam((.1,-8.6,4.9),(.1,.8,1.5),52,.03,(.1,-.6,.2))
def otaq():
    room(wy=9);gl=mat('gl','#FFF9EF',.2,emit=.9);fr=mat('fr','#F6F0E7',.5)
    box(3.6,8.9,5.8,3.6,.05,6,gl)
    for x in(1.8,3.6,5.4):box(x,8.8,5.8,.16,.15,6,fr)
    for z in(2.8,5.8,8.8):box(3.6,8.8,z,3.7,.15,.16,fr)
    box(-3.4,8.4,4.3,3.6,.9,.12,WOOD,.02);box(-3.4,8.4,6.9,3.6,.9,.12,WOOD,.02)
    cyl(-4.2,8.3,5.0,.35,1.2,NCER,.05,r2=.25);cyl(-3.2,8.3,4.75,.4,.75,CER,.05)
    plant(-2.5,8.2,6.96,.8,26,CER,.9);plant(3.6,7.2,1.3,1.5,36,CORK,1.8)
    s=sun((62,0,60),2.6);area((-4,-3,9),(0,8,4),7,520)
    cam((0,-6,4.6),(0,8,4.9),50,.05,(0,-1.5,4.6))
def masa():
    # yuxarıdan: sakit krem masa, küncdə yarpaq kölgəsi
    room(wy=30);notebook(1.45,-1.7,0,-.25,1.9,1.35,NAVY);pen(.95,-1.5,.06,1.1,WINE);mug(-1.55,-1.9,NCER,.9,2.5)
    s=sun((38,0,-50));gobo(s,tgt=(0,.6,0),pw=2.2,ph=2.6);area((4,-3,8),(0,0,0),5,160)
    cam((0,-1.2,11.5),(0,.05,0),62)
def sertifikat():
    room(wy=5)
    P=PAPER;R=mat('rib','#7A1F35',.35)
    e=empty(-.1,-.3,.32,.18);n=900;v=[];f=[]
    for i in range(n):
        t=i/n*5*2*math.pi;r=.2+.018*t/ (2*math.pi)*1.0;v+=[(-1.5,r*math.cos(t),r*math.sin(t)),(1.5,r*math.cos(t),r*math.sin(t))]
    for i in range(n-1):f.append((2*i,2*i+1,2*i+3,2*i+2))
    M=bpy.data.meshes.new('r');M.from_pydata(v,[],f);o=bpy.data.objects.new('r',M);S.collection.objects.link(o);o.parent=e;ob(o,P,0,True)
    o=cyl(0,0,0,.306,.24,R,rot=(0,math.pi/2,0));o.parent=e
    for q in(-.2,.2):
        o=cyl(q,0,0,.309,.03,GOLD,rot=(0,math.pi/2,0));o.parent=e
    book(.9,1.6,0,2.6,1.9,.5,NAVY,'',.1);book(.85,1.6,.5,2.4,1.8,.42,WINE,'',-.06)
    plant(-1.9,2.6,0,1.25,32,CER,1.5);s=sun((56,0,-52));gobo(s,tgt=(.2,3,2.6));area((-5,-6,7),(0,0,1),5,260)
    cam((.1,-9.4,3.2),(.1,0,2.2),56,.03,(0,-.5,.4))

def lathe(prof,m,par,n=72,sub=1):
    v=[];f=[];k=len(prof)
    for i in range(n):
        a=2*math.pi*i/n
        for r,z in prof:v.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(n):
        for j in range(k-1):f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1))
    M=bpy.data.meshes.new('m');M.from_pydata(v,[],f);o=bpy.data.objects.new('m',M);S.collection.objects.link(o);o.parent=par;ob(o,m,0,True)
    if sub:q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=1
    return o
def curtain(x0,x1,y,z0,z1,m,k=9,amp=.16):
    n=k*16;v=[];f=[]
    for i in range(n+1):
        t=i/n;x=x0+(x1-x0)*t;a=amp*(1+.4*math.sin(t*7))
        for z,s in((z0,1.15),((z0+z1)/2,1),(z1,.7)):v.append((x+.05*math.sin(t*k*6.28*2)*s,y+a*s*math.sin(t*k*6.28+.5*math.sin(t*9)),z))
    for i in range(n):
        for j in(0,1):b=i*3+j;f.append((b,b+3,b+4,b+1))
    M=bpy.data.meshes.new('c');M.from_pydata(v,[],f);o=bpy.data.objects.new('c',M);S.collection.objects.link(o);ob(o,m,0,True)
def perde():
    box(-14.4,3,8,24,.3,24,WALL);box(14.4,3,8,24,.3,24,WALL);box(0,3,-1.3,6,.3,4,WALL)
    gl=mat('gl','#FFF6E6',.3,emit=1.5);fr=mat('fr','#F4EDE2',.5);box(0,5,6,14,.05,14,gl)
    for x in(-2.35,0,2.35):box(x,3.0,5,.13,.16,12,fr)
    for z in(.75,3.6,7):box(0,3.01,z,4.8,.15,.135,fr)
    box(0,2.75,.62,5.6,.9,.14,CER,.03)
    L=mat('lin','#EDE2D3',.9,.25,120)
    curtain(-3.6,-1.15,2.2,-2,12,L,8,.17);curtain(1.35,3.7,2.2,-2,12,L,8,.17)
    asset('potted_plant_04',.55,2.75,.69,.3,.8)
    s=sun((60,0,158),4.5);area((-4,-6,7),(0,2,3),7,420)
    cam((0,-10.5,3.0),(0,2.4,3.15),66,.05,(.4,2.6,1.5))
def vereq():
    room(wy=7);e=empty(.35,-.35,0,-.2);box(0,0,.015,2.75,3.5,.02,PAPER,.006,par=e);box(.1,.06,.004,2.8,3.5,.012,CREAMC,.004,par=e)
    text('English  C2',.2,(-1.15,1.45,.03),(0,0,0),'pf',e,NAVY)
    box(0,1.24,.027,2.35,.012,.003,NAVY,par=e)
    I=mat('ink','#12264A',.5);RR=mat('rk','#5E6B82',.7);random.seed(4)
    for c in range(2):
        for r in range(11):
            x=-1.1+c*1.2;z=.98-r*.23;text(str(r+1+c*11),.09,(x,z,.03),(0,0,0),'dm',e,GRAYT);pick=random.randrange(4)
            for k in range(4):
                xx=x+.26+k*.2
                if k==pick and not(c==1 and r>4):o=cyl(xx,z,.028,.066,.004,I);o.parent=e
                else:
                    bpy.ops.mesh.primitive_torus_add(major_radius=.062,minor_radius=.0085,major_segments=32,minor_segments=6,location=(xx,z,.027));o=bpy.context.object;o.parent=e;ob(o,RR)
    e=pencil(1.05,-.45,.06,(math.pi/2,0,2.3),WINE,1.7,.05)
    mug(-1.9,1.5,NCER,1,2.4)
    s=sun((48,0,-56));gobo(s,tgt=(.2,.6,.4),pw=2.4,ph=2.6);area((5,-4,7),(0,0,0),5,170)
    cam((.1,-8.0,5.6),(.1,.75,.95),52,.045,(.3,-.4,.1))
def qum():
    room(mat('ww',PAL['wine_wall'],.9,.1,14),mat('wd','#390F1B',.4,.04,30),4)
    e=empty(.35,0,0,.35);H=2.55
    for z in(.09,H-.09):o=cyl(0,0,z,.72,.16,GOLD,.05);o.parent=e
    for i in range(3):
        a=i*2.094+.4;o=cyl(.6*math.cos(a),.6*math.sin(a),H/2,.035,H-.2,GOLD);o.parent=e
    g=bpy.data.materials.new('glass');g.use_nodes=True;b=next(x for x in g.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Transmission Weight'].default_value=1;b.inputs['Roughness'].default_value=.0;b.inputs['IOR'].default_value=1.12
    m=H/2;P=[(.44,.18),(.5,.35),(.5,.62),(.38,.95),(.16,1.17),(.055,m),(.16,H-1.17),(.38,H-.95),(.5,H-.62),(.5,H-.35),(.44,H-.18)];lathe(P,g,e)
    sd=mat('sand','#E8CBA2',.95,.6,90)
    lathe([(0,m+.02),(.05,m+.03),(.13,H-1.17),(.27,H-1.02),(.24,H-1.03),(0,H-1.1)],sd,e,sub=0);lathe([(0,.18),(.43,.18),(.48,.35),(.47,.52),(.3,.68),(.1,.86),(0,.9)],sd,e,sub=0);o=cyl(0,0,1.05,.012,.42,sd);o.parent=e
    s=sun((57,0,-52),5);gobo(s,tgt=(.2,3,3));area((-6,-6,6),(0,0,1.2),5,330);area((5,-2,4),(0,0,1.3),2.5,130)
    cam((.1,-10.5,2.9),(.1,0,2.5),60,.045,(.3,0,1.2))
def kub():
    room(wy=4)
    def blk(x,y,z,l,m,rz):
        e=empty(x,y,z,rz);box(0,0,.36,.72,.72,.72,WOODP,.05,par=e);box(0,-.362,.36,.56,.01,.56,m,.004,par=e);text(l,.52,(0,-.372,.36),(math.pi/2,0,0),'pf',e,al='CENTER')
    blk(-1.15,-.5,0,'A',NAVY,.12);blk(-.32,-.55,0,'B',WINE,-.07);blk(-.72,-.5,.72,'C',NAVY,.05)
    MU=mat('mus','#CF9A3F',.4);PK=mat('pk','#C98F92',.45)
    cup(1.35,.35,CER,.42,1.05,8,[NAVY,WINE,MU,PK])
    for i,(c,rz) in enumerate(((NAVY,.35),(MU,.1))):pencil(.35+i*.3,-1.6+i*.2,.045,(math.pi/2,0,-math.pi/2+rz),c,1.2,.045)
    s=sun((56,0,-54));gobo(s,tgt=(.2,2.6,2.8));area((-6,-5,7),(0,0,1),5,260)
    cam((.1,-10.5,3.0),(.1,0,2.35),60,.05,(0,-.7,.8))
def plane(x,y,z,rot,s,m):
    v=[(0,1.25,0),(-.05,-1,.03),(.05,-1,.03),(-.78,-1,.2),(.78,-1,.2),(0,-1,-.36)];f=[(0,3,1),(0,2,4),(0,1,5),(0,5,2)]
    M=bpy.data.meshes.new('p');M.from_pydata(v,[],f);o=bpy.data.objects.new('p',M);S.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=rot;o.scale=(s,)*3;ob(o,m);q=o.modifiers.new('q','SOLIDIFY');q.thickness=.012
def teyyare():
    room(wy=2.6)
    plane(-.95,.3,1.0,(.5,.35,-.95),.78,mat('p1','#FBF6EC',.8,.05,80));plane(1.05,.5,2.15,(.55,.3,-.85),.62,mat('p2','#520F20',.8,.05,80));plane(.75,-.2,.75,(.45,.4,-1.1),.45,mat('p3','#10234A',.8,.05,80))
    s=sun((56,0,-48));gobo(s,tgt=(.2,2.4,2.8));area((-6,-5,7),(0,0,1),5,260)
    cam((.1,-10.5,2.6),(.1,0,2.5),62,.06,(0,.2,1.3))
def saat():
    room(mat('nw',PAL['navy_wall'],.9,.1,14),mat('nd','#101F38',.38,.04,30),4)
    e=empty(.35,0,1.12,-.22);X=(math.pi/2,0,0)
    o=cyl(0,0,0,1.0,.5,WINE,.08,96,rot=X);o.parent=e
    o=cyl(0,-.24,0,.92,.08,GOLD,.02,96,rot=X);o.parent=e
    o=cyl(0,-.285,0,.84,.02,PAPER,0,96,rot=X);o.parent=e
    for i in range(60):
        a=i*math.pi/30;L=.13 if i%5==0 else .04;o=box(.74*math.sin(a),-.298,.74*math.cos(a),.03 if i%5==0 else .012,.006,L,NAVY,par=e);o.rotation_euler=(0,a,0)
    for a,L,w in((math.radians(-55),.42,.05),(math.radians(62),.62,.032)):
        o=box(.4*L*math.sin(a),-.31,.4*L*math.cos(a),w,.01,L,NAVY,.004,par=e);o.rotation_euler=(0,a,0)
    o=cyl(0,-.32,0,.05,.03,GOLD,rot=X);o.parent=e
    for sg in(-1,1):o=cyl(sg*.58,0,-.95,.05,.42,GOLD,rot=(0,-sg*.45,0),r2=.09);o.parent=e
    s=sun((57,0,-52),5.5);gobo(s,tgt=(.2,3,3));area((-6,-6,6),(0,0,1.2),5,420);area((3,-7,3),(0,0,1.2),3,120)
    cam((.1,-10.5,2.9),(.1,0,2.5),60,.05,(.3,-.3,1.1))
def sohbet():
    room(wy=4)
    def bub(x,y,z,w,hh,m,sg,rz,tm):
        e=empty(x,y,z,rz);o=box(0,0,hh/2+.3,w,.34,hh,m,.15,par=e);o.modifiers['b'].segments=8
        v=[(sg*.25,-.15,.4),(sg*.75,-.15,.4),(sg*.8,-.12,0),(sg*.25,.15,.4),(sg*.75,.15,.4),(sg*.8,.12,0)];M=bpy.data.meshes.new('t');M.from_pydata(v,[],[(0,1,2),(3,5,4),(0,2,5,3),(1,4,5,2),(0,3,4,1)]);o=bpy.data.objects.new('t',M);S.collection.objects.link(o);o.parent=e;ob(o,m,.03)
        for i in range(3):o=cyl((i-1)*.34,-.18,hh/2+.3,.09,.04,tm,.01,rot=(math.pi/2,0,0));o.parent=e
    bub(-.55,-.2,0,1.9,1.15,NAVY,-1,.16,PAPER);bub(.95,.7,.0,1.7,1.9,WINE,1,-.2,mat('gd','#E5C7A4',.5))
    s=sun((56,0,-52));gobo(s,tgt=(.2,2.8,2.8));area((-6,-5,7),(0,0,1),5,260)
    cam((.1,-10.5,2.9),(.1,0,2.4),60,.05,(0,-.2,.9))
def ordek():
    room();asset('rubber_duck_toy',0,0,0,.45,1);sun((50,0,-40),4);area((-8,-8,8),(0,0,1.5),5,500);area((6,-8,3),(0,0,1.5),4,200);cam((0,-14,4),(0,0,1.5),80)
def alma():
    room();asset('food_apple_01',0,0,0,.4,3);sun((50,0,-40),4);area((-8,-8,8),(0,0,1.5),5,500);area((6,-8,3),(0,0,1.5),4,200);cam((0,-14,4),(0,0,1.5),80)
SC=dict(ordek=ordek,alma=alma,dalagir=dalagir,lovhe=lovhe,kreslo=kreslo,meqafon=meqafon,perde=perde,vereq=vereq,qum=qum,kub=kub,teyyare=teyyare,saat=saat,sohbet=sohbet,kitab=kitab,defter=defter,sinif=sinif,imtahan=imtahan,onlayn=onlayn,usaq=usaq,kitab2=kitab2,otaq=otaq,masa=masa,sertifikat=sertifikat)
