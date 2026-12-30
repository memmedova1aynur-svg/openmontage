#!/usr/bin/env python3
"""Grid Studio: 3D səhnə renderi (Blender/Cycles, CPU). setup.sh-ın qurduğu venv ilə işləyir.
  studio.py <səhnə> --out DIR [--quick|--final] [--palette palette.json]
Kadr 1080x1920-dir; ortadakı 1080x1440 (3:4) Instagram gridində görünən hissədir.
Ölçü vahidi: 1 = 10 sm. Səhnələr scenes.py-dadır.
"""
import argparse, json, math, os, random, sys
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import assets
ap = argparse.ArgumentParser(); ap.add_argument("scene"); ap.add_argument("--out", required=True)
ap.add_argument("--quick", action="store_true"); ap.add_argument("--final", action="store_true"); ap.add_argument("--palette")
ap.add_argument("--tone", choices=["light", "navy", "wine"]); ap.add_argument("--view", default="wide", choices=["wide", "close", "up"]); ap.add_argument("--name"); ap.add_argument("--prop", action="store_true", help="fonsuz tək əşya (PNG)")
A = ap.parse_args()
PAL = dict(navy="#0E1E3A", wine="#54101F", wine_wall="#44121F", navy_wall="#12233F", cream="#E9DCCB", wall="#EFE6DA", desk="#EADFD0")
if A.palette: PAL.update(json.load(open(A.palette)))
FONTS = os.path.join(assets.CACHE, "fonts")
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.engine = "CYCLES"; C = S.cycles
C.samples = 20 if A.quick else 30 if A.final else 28
C.use_denoising = True; C.max_bounces = 5
S.render.resolution_x = 1080; S.render.resolution_y = 1920
S.render.resolution_percentage = 30 if A.quick else 100 if A.final else 67
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .82
def lin(h):
    h=h.lstrip('#');return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in(0,2,4))+(1,)
def mat(n,c,r=.5,bump=0,bs=200,noise=0,ns=3,metal=0,sheen=0,trans=0,stretch=(1,1,1),emit=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;b=t.nodes.get('Principled BSDF')
    if not b:b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=lin(c);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=metal
    if trans:b.inputs['Subsurface Weight'].default_value=trans;b.inputs['Subsurface Radius'].default_value=(.2,.3,.1)
    if emit:b.inputs['Emission Color'].default_value=lin(c);b.inputs['Emission Strength'].default_value=emit
    if bump or noise:
        tc=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;t.links.new(tc.outputs['Object'],mp.inputs[0])
    if bump:
        n1=t.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=bs;n1.inputs['Detail'].default_value=6;bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.02
        t.links.new(mp.outputs[0],n1.inputs['Vector']);t.links.new(n1.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
    if noise:
        n2=t.nodes.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=ns;n2.inputs['Detail'].default_value=8;n2.inputs['Distortion'].default_value=.6
        r2=t.nodes.new('ShaderNodeValToRGB');k=lin(c);r2.color_ramp.elements[0].position=.3;r2.color_ramp.elements[1].position=.7
        r2.color_ramp.elements[0].color=tuple(x*(1-noise) for x in k[:3])+(1,);r2.color_ramp.elements[1].color=tuple(min(1,x*(1+noise*.5)) for x in k[:3])+(1,)
        t.links.new(mp.outputs[0],n2.inputs['Vector']);t.links.new(n2.outputs[0],r2.inputs[0]);t.links.new(r2.outputs[0],b.inputs['Base Color'])
    return m
NAVY=mat('navy',PAL['navy'],.55,.25,260);WINE=mat('wine',PAL['wine'],.55,.25,260);CREAMC=mat('cc',PAL['cream'],.6,.2,260)
PAGE=mat('page','#F1E7D6',.85,.7,60,.13,60,stretch=(.05,.05,3));PAPER=mat('paper','#FBF6EC',.8,.08,120)
WALL=mat('wall',PAL['wall'],.9,.12,14);DESK=mat('desk',PAL['desk'],.42,.05,30);WOOD=mat('wood','#C99A68',.42,.12,24,.28,2.2,stretch=(.35,6,6))
CORK=mat('cork','#C6A27A',.8,.5,40,.25,22);BLACK=mat('black','#17181C',.32);GOLD=mat('gold','#C79A5B',.24,metal=1);STEEL=mat('steel','#B9B6B2',.26,metal=1)
LEAF=mat('leaf','#4E7A3A',.42,.15,10,.25,4,trans=.15);STEM=mat('stem','#5A7340',.6);CER=mat('cer','#F4EEE4',.28);NCER=mat('ncer','#1B2F52',.25);COF=mat('cof','#3A1E10',.12);SOIL=mat('soil','#3A2A20',.9)
TXT=mat('txt','#F3E6D2',.45);GRAY=mat('gray','#8E8C8B',.35,metal=.8)
def ob(o,m,b=0,sm=False,seg=3):
    o.data.materials.clear();o.data.materials.append(m)
    if b:
        x=o.modifiers.new('b','BEVEL');x.width=b;x.segments=seg;x.limit_method='ANGLE'
    if sm or b:
        for p in o.data.polygons:p.use_smooth=True
    if b:
        w=o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def box(x,y,z,sx,sy,sz,m,b=0,rz=0,par=None):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(sx,sy,sz);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.location=(x,y,z);o.rotation_euler=(0,0,rz)
    if par:o.parent=par
    return ob(o,m,b)
def cyl(x,y,z,r,h,m,b=0,v=64,r2=None,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=v,radius1=r,radius2=r if r2 is None else r2,depth=h,location=(x,y,z),rotation=rot);o=bpy.context.object;ob(o,m,b,True)
    if not b:
        for p in o.data.polygons:p.use_smooth=len(p.vertices)<5
    return o
def empty(x,y,z,rz=0):
    e=bpy.data.objects.new('e',None);S.collection.objects.link(e);e.location=(x,y,z);e.rotation_euler=(0,0,rz);return e
def text(s,size,loc,rot,font='pf',par=None,m=TXT,al='LEFT'):
    c=bpy.data.curves.new('t','FONT');c.body=s;c.size=size;c.font=bpy.data.fonts.load(os.path.join(FONTS,font+'.ttf'));c.extrude=.0015;c.align_x=al;c.align_y='CENTER'
    o=bpy.data.objects.new('t',c);S.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;c.materials.append(m)
    if par:o.parent=par
    return o
def book(x,y,z,L,W,H,m,title='',rz=0,ts=.2,band=None,sub=None,font='pf'):
    # kitab: kürəyi -y tərəfdə, uzunluq x
    e=empty(x,y,z,rz);t=.035
    box(0,0,t/2,L,W,t,m,.014,par=e);box(0,0,H-t/2,L,W,t,m,.014,par=e)
    # yumru kürək
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=H/2,depth=L,rotation=(0,math.pi/2,0));o=bpy.context.object;bpy.ops.object.transform_apply(rotation=True);o.scale=(1,.32,1);bpy.ops.object.transform_apply(scale=True);o.location=(0,-W/2+.01,H/2);o.parent=e;ob(o,m,.012)
    box(0,.02,H/2,L-.09,W-.12,H-2*t,PAGE,par=e)
    f=-W/2-.16*H+.004
    if band:
        bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=H/2+.002,depth=band[1],rotation=(0,math.pi/2,0));o=bpy.context.object;bpy.ops.object.transform_apply(rotation=True);o.scale=(1,.33,1);bpy.ops.object.transform_apply(scale=True);o.location=(-L/2+band[1]/2+.12,-W/2+.008,H/2);o.parent=e;ob(o,band[0],0,True)
    x0=-L/2+(.62 if band else .5)
    if title:text(title,ts,(x0,f-.004,H/2-(.1 if sub else 0)),(math.pi/2,0,0),font,e)
    if sub:text(sub,ts*.62,(x0,f-.004,H/2+.12),(math.pi/2,0,0),'dm',e)
    return e
def leaf(e,p,az,el,L,W,m=LEAF):
    n=10;v=[];fc=[]
    for i in range(n+1):
        t=i/n;w=W*math.sin(math.pi*min(1,t**.75))*(1-.15*t)+.002
        r=L*t;d=-.38*L*t*t
        for s in(-1,0,1):
            v.append((r*math.cos(el),s*w,r*math.sin(el)+d+abs(s)*w*.28))
    for i in range(n):
        for k in(0,1):a=i*3+k;fc.append((a,a+1,a+4,a+3))
    M=bpy.data.meshes.new('l');M.from_pydata(v,[],fc);o=bpy.data.objects.new('l',M);S.collection.objects.link(o);o.location=p;o.rotation_euler=(random.uniform(-.3,.3),0,az);o.parent=e;ob(o,m,0,True)
    s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=2;q=o.modifiers.new('q','SOLIDIFY');q.thickness=.006
def plant(x,y,z,s=1,n=34,pot=CER,h=1.6,hw=(.6,.95)):
    e=empty(x,y,z);e.scale=(s,s,s)
    if pot:
        o=cyl(0,0,.45,.36,.9,pot,.03,r2=.5);o.parent=e;o=cyl(0,0,.9,.44,.02,SOIL);o.parent=e
    for i in range(n):
        a=i*2.399+random.uniform(-.3,.3);t=(i+.5)/n;hh=.95+h*t*random.uniform(.75,1.1);r=.5*(1-t*.6)*random.uniform(.5,1.2)
        p=(r*math.cos(a),r*math.sin(a),hh)
        cu=bpy.data.curves.new('c','CURVE');cu.dimensions='3D';cu.bevel_depth=.014;sp=cu.splines.new('BEZIER');sp.bezier_points.add(1)
        for bp,co in zip(sp.bezier_points,((0,0,.85),p)):bp.co=co;bp.handle_left_type=bp.handle_right_type='AUTO'
        o=bpy.data.objects.new('c',cu);S.collection.objects.link(o);o.parent=e;cu.materials.append(STEM)
        leaf(e,p,a,random.uniform(.15,.85),random.uniform(*hw),random.uniform(.17,.26))
    return e
def pencil(x,y,z,rot,m=BLACK,L=1.75,r=.038):
    e=empty(x,y,z);e.rotation_euler=rot
    for o in(cyl(0,0,L/2,r,L,m,v=6),cyl(0,0,L+.075,r,.15,WOODP,v=24,r2=.012),cyl(0,0,L+.165,.012,.03,BLACK,v=12,r2=.001)):o.parent=e
    return e
WOODP=mat('wp','#DDB483',.6)
def cup(x,y,m=CORK,r=.36,h=1.0,n=6,cols=None):
    o=cyl(x,y,h/2,r,h,m,.02);cyl(x,y,h+.001,r-.05,.004,SOIL)
    for i in range(n):
        a=i*2.4;pencil(x+.12*math.cos(a),y+.12*math.sin(a),.25,(-.17*math.sin(a),.17*math.cos(a),0),(cols or [BLACK])[i%len(cols or [1])],L=random.uniform(1.25,1.6))
def mug(x,y,m=CER,s=1,rz=.6,saucer=True):
    e=empty(x,y,0,rz);e.scale=(s,)*3
    prof=[(0,.05),(.26,.05),(.34,.12),(.40,.35),(.42,.74),(.395,.75),(.37,.4),(.3,.16),(0,.12)]
    n=72;v=[];f=[]
    for i in range(n):
        a=2*math.pi*i/n
        for r,z in prof:v.append((r*math.cos(a),r*math.sin(a),z))
    k=len(prof)
    for i in range(n):
        for j in range(k-1):f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1))
    M=bpy.data.meshes.new('m');M.from_pydata(v,[],f);o=bpy.data.objects.new('m',M);S.collection.objects.link(o);o.parent=e;ob(o,m,0,True);q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=2
    o=cyl(0,0,.63,.385,.01,COF);o.parent=e
    bpy.ops.mesh.primitive_torus_add(major_radius=.2,minor_radius=.042,major_segments=48,rotation=(math.pi/2,0,0),location=(.5,0,.42));o=bpy.context.object;o.parent=e;ob(o,m,0,True)
    if saucer:
        o=cyl(0,0,.03,.42,.05,m,.015,r2=.68);o.parent=e
def openbook(x,y,z,rz,L=2.0,W=1.45,m=NAVY,lines=True):
    e=empty(x,y,z,rz);box(0,0,.02,2*W+.12,L+.1,.035,m,.012,par=e)
    n=26
    for s in(-1,1):
        v=[];f=[]
        for i in range(n+1):
            t=i/n;zt=.05+.17*(math.sin(math.pi*min(1,t*1.02)**.5))*(1-.35*t)+.04
            for yy in(-L/2,L/2):v+=[(s*t*W,yy,zt),(s*t*W,yy,.035)]
        for i in range(n):
            a=i*4;b=a+4;f+=[(a,b,b+2,a+2),(a,a+1,b+1,b),(a+2,b+2,b+3,a+3)]
        f.append((n*4,n*4+1,n*4+3,n*4+2));M=bpy.data.meshes.new('p');M.from_pydata(v,[],f);o=bpy.data.objects.new('p',M);S.collection.objects.link(o);o.parent=e;ob(o,PAPER)
        for p in o.data.polygons:p.use_smooth=abs(p.normal.z)>.5
        if lines:
            for r in range(17):
                yy=L/2-.24-r*.1
                pts=[];w=1 if r%6!=5 else .55
                for i in range(12):
                    t=.12+(.76*w)*i/11;zt=.05+.17*(math.sin(math.pi*min(1,t*1.02)**.5))*(1-.35*t)+.043
                    if s<0:t0=.88-.76+(.76*w)*i/11;t=1-t0;zt=.05+.17*(math.sin(math.pi*min(1,t*1.02)**.5))*(1-.35*t)+.043
                    pts.append((s*t*W,yy,zt))
                cu=bpy.data.curves.new('c','CURVE');cu.dimensions='3D';cu.bevel_depth=.006;sp=cu.splines.new('POLY');sp.points.add(11)
                for q,c in zip(sp.points,pts):q.co=(*c,1)
                o=bpy.data.objects.new('ln',cu);S.collection.objects.link(o);o.parent=e;cu.materials.append(GRAYT)
    return e
GRAYT=mat('gt','#8D8781',.8)
def pen(x,y,z,rz,m=BLACK,L=1.35):
    e=empty(x,y,z,rz)
    R=(0,math.pi/2,0)
    for o in(cyl(0,0,0,.055,L*.55,m,.01,rot=R),cyl(L*.29,0,0,.06,.035,GOLD,rot=R),cyl(L*.55,0,0,.052,L*.48,m,.01,rot=R,r2=.046),cyl(-L*.275-.12,0,0,.014,.26,GOLD,rot=R,r2=.052),cyl(L*.8,0,0,.047,.03,GOLD,rot=R)):o.parent=e
    o=box(L*.58,0,.066,.45,.025,.014,GOLD,.004,par=e)
    return e
def notebook(x,y,z,rz,L=2.2,W=1.55,m=None):
    e=empty(x,y,z,rz);box(0,0,.06,W,L,.1,PAPER,.012,par=e);box(0,0,.012,W+.03,L+.03,.02,m or CREAMC,.006,par=e)
    for i in range(17):box(.06,L/2-.3-i*.105,.1115,W-.34,.005,.0015,GRAYT,par=e)
    for i in range(26):
        bpy.ops.mesh.primitive_torus_add(major_radius=.075,minor_radius=.011,major_segments=24,minor_segments=8,location=(-W/2+.03,-L/2+.1+i*(L-.2)/25,.075),rotation=(math.pi/2,0,0));o=bpy.context.object;o.parent=e;ob(o,GOLD,0,True)
def laptop(x,y,rz,scr='#22365A'):
    e=empty(x,y,0,rz);box(0,0,.05,3.0,2.05,.08,GRAY,.03,par=e);box(0,.3,.092,2.6,.95,.006,BLACK,.003,par=e)
    for r in range(5):
        for c in range(13):box(-1.2+c*.2,.68-r*.185,.1,.165,.15,.015,BLACK,.008,par=e)
    box(0,-.62,.0925,.95,.55,.004,GRAY,.002,par=e)
    h=empty(0,1.02,.09);h.parent=e;h.rotation_euler=(math.radians(-18),0,0)
    box(0,.0,1.0,3.0,.05,2.0,GRAY,.02,par=h);box(0,-.028,1.0,2.9,.006,1.88,BLACK,.003,par=h)
    box(0,-.033,1.0,2.76,.004,1.72,mat('scr',scr,.3,emit=.45),par=h);return h
def asset(name,x,y,z=0,rz=0,s=1,only=None,rx=0):
    """Poly Haven modelini real ölçüsündə qoyur; altı z səviyyəsinə oturur."""
    with bpy.data.libraries.load(assets.get(name)) as (a,b):b.objects=a.objects
    O=[o for o in b.objects if o and not o.name.startswith('wdg_') and o.type in('MESH','EMPTY') and (not only or any(k in o.name for k in only))]
    for o in O:S.collection.objects.link(o)
    bpy.context.view_layer.update()
    M=[o for o in O if o.type=='MESH'];P=[o.matrix_world@Vector(c) for o in M for c in o.bound_box]
    lo=[min(p[k] for p in P) for k in range(3)];hi=[max(p[k] for p in P) for k in range(3)]
    e=empty(x,y,z,rz);e.rotation_euler[0]=rx;e.scale=(10*s,)*3;c=empty(-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]);c.parent=e
    for o in O:
        if not o.parent or o.parent not in O:
            m=o.matrix_world.copy();o.parent=c;o.matrix_parent_inverse.identity();o.matrix_basis=m
    return e
# --- işıq
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;bg=next(n for n in W.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=lin('#FFF3E4');bg.inputs[1].default_value=.62
def sun(rot,e=4.2,ang=.8,col='#FFE3C0'):
    l=bpy.data.lights.new('s','SUN');l.energy=e;l.angle=math.radians(ang);l.color=lin(col)[:3];o=bpy.data.objects.new('s',l);S.collection.objects.link(o);o.rotation_euler=[math.radians(a) for a in rot];return o
def area(loc,tgt,size,e,col='#FFF1E0'):
    l=bpy.data.lights.new('a','AREA');l.energy=e;l.size=size;l.color=lin(col)[:3];o=bpy.data.objects.new('a',l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def gobo(s,dist=9,tgt=(0,0,1),pw=2.2,ph=3.2,gap=.22,nx=2,nz=2,leaves=True):
    # pəncərə kölgəsi: günəş istiqamətinə perpendikulyar çərçivə
    e=empty(*(Vector(tgt)+s.rotation_euler.to_matrix()@Vector((0,0,dist))));e.rotation_euler=s.rotation_euler
    X=nx*(pw+gap);Y=nz*(ph+gap)
    for i in range(nx+1):box(-X/2+i*(pw+gap),0,0,gap,Y+gap,.05,BLACK,par=e)
    for i in range(nz+1):box(0,-Y/2+i*(ph+gap),0,X+gap,gap,.05,BLACK,par=e)
    for sx,sy,w,h in((-X/2-15,0,30,60),(X/2+15,0,30,60),(0,Y/2+15,X,30),(0,-Y/2-15,X,30)):box(sx,sy,0,w,h,.05,BLACK,par=e)
    n0=len(S.objects)
    if leaves:
        for i in range(12):leaf(e,(random.uniform(-X/2,X/2*.1),random.uniform(-Y/2,Y/2),1.5+random.random()*2),random.uniform(-1,1.5),0,random.uniform(.8,1.5),random.uniform(.2,.34),BLACK)
    for o in S.objects:
        if o.parent==e:o.visible_camera=False;o.visible_diffuse=False;o.visible_glossy=False
FOC=dict(perde=(.6,.64),dalagir=(.56,.64),qum=(.55,.66),saat=(.54,.665),vereq=(.55,.65),onlayn=(.55,.63),kub=(.5,.72),lovhe=(.5,.63))
def cam(loc,tgt,lens=60,f=None,focus=None):
    c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.lens=lens*.75;c.sensor_width=36;c.sensor_fit='VERTICAL';c.sensor_height=36;S.camera=o
    # kadrın yaxınlığı: obyektin mərkəzi (FOC) lazım olan yerə gəlir
    if A.view!='wide':
        fx,fy=FOC.get(A.scene,(.5,.67));z,ty=(1.55,.70) if A.view=='close' else (1.2,.36)
        c.lens*=z;c.shift_y=ty-.5-z*(fy-.5);c.shift_x=(z*(fx-.5)-(.56 if A.view=='close' else .5)+.5)*1080/1920
    if f and not A.prop:c.dof.use_dof=True;c.dof.focus_distance=(Vector(focus or tgt)-Vector(loc)).length;c.dof.aperture_fstop=f*2.3
def room(wall=WALL,desk=DESK,wy=3.2):
    if A.prop:return
    if A.tone=='light':wall,desk=WALL,DESK
    elif A.tone=='navy':wall,desk=mat('tnw',PAL['navy_wall'],.9,.1,12),mat('tnd','#0F1D35',.4,.04,20)
    elif A.tone=='wine':wall,desk=mat('tww',PAL['wine_wall'],.9,.1,14),mat('twd','#390F1B',.4,.04,30)
    box(0,wy+.1,40,160,.2,100,wall);box(0,wy-60,-.1,160,120.4,.2,desk)
exec(compile(open(os.path.join(HERE,'scenes.py')).read(),'scenes.py','exec'))
if A.scene not in SC: sys.exit("səhnələr: "+" ".join(SC))
SC[A.scene]()
os.makedirs(A.out, exist_ok=True)
S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 96
if A.prop:
    S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"
    for l in [o for o in S.objects if o.type == "LIGHT"]: l.data.energy *= 1.15
S.render.filepath = os.path.join(os.path.abspath(A.out), (A.name or A.scene) + (".png" if A.prop else ".jpg"))
bpy.ops.render.render(write_still=True)
