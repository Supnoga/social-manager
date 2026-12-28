import bpy, math, numpy as np, sys, time, random
from mathutils import Vector, Euler, noise
import addon_utils
addon_utils.enable('cycles')
W,H,FPS=720,1280,24
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles')
S=bpy.context.scene; R=S.render
R.engine='CYCLES'; C=S.cycles; C.device='CPU'; C.samples=int(sys.argv[3]) if len(sys.argv)>3 else 24
C.use_adaptive_sampling=True; C.adaptive_threshold=.12; C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'
C.max_bounces=2; C.diffuse_bounces=1; C.glossy_bounces=2; C.transparent_max_bounces=28; C.use_fast_gi=True; C.fast_gi_method='REPLACE'; C.ao_bounces_render=1; w_ao=True; C.caustics_reflective=C.caustics_refractive=False
R.resolution_x,R.resolution_y=W,H; R.resolution_percentage=100; R.use_persistent_data=True
R.use_motion_blur=False; R.image_settings.file_format='JPEG'; R.image_settings.quality=95
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Punchy'; S.view_settings.exposure=.35
def col(h): 
    h=h.lstrip('#'); return tuple(((int(h[i:i+2],16)/255)**2.2) for i in (0,2,4))+(1,)
FOG=col('#0f6f93'); FOGUP=col('#2fb4d6')
def link(o): S.collection.objects.link(o); return o
def mat(name,build,fog=.07):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    N=lambda t,**k:[n:=nt.nodes.new(t),[setattr(n,a,b) for a,b in k.items()]][0]
    L=lambda a,b:nt.links.new(a,b)
    sh=build(N,L,nt); out=N('ShaderNodeOutputMaterial')
    if fog:
        cd=N('ShaderNodeCameraData'); mu=N('ShaderNodeMath',operation='MULTIPLY'); L(cd.outputs['View Distance'],mu.inputs[0]); mu.inputs[1].default_value=-fog
        ex=N('ShaderNodeMath',operation='EXPONENT'); L(mu.outputs[0],ex.inputs[0])
        lp=N('ShaderNodeLightPath'); inv=N('ShaderNodeMath',operation='SUBTRACT'); inv.inputs[0].default_value=1; L(ex.outputs[0],inv.inputs[1])
        ca=N('ShaderNodeMath',operation='MULTIPLY'); L(inv.outputs[0],ca.inputs[0]); L(lp.outputs['Is Camera Ray'],ca.inputs[1])
        em=N('ShaderNodeEmission'); em.inputs[0].default_value=FOG; em.inputs[1].default_value=.75
        mx=N('ShaderNodeMixShader'); L(ca.outputs[0],mx.inputs[0]); L(sh,mx.inputs[1]); L(em.outputs[0],mx.inputs[2]); sh=mx.outputs[0]
    L(sh,out.inputs[0]); return m
def pbr(N,c,rough=.5,metal=0,emit=None,es=0,coat=0):
    b=N('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value=c; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat
    if emit: b.inputs['Emission Color'].default_value=emit; b.inputs['Emission Strength'].default_value=es
    return b
def simple(name,c,**k):
    fog=k.pop('fog',.07); return mat(name,lambda N,L,nt:pbr(N,col(c),**k).outputs[0],fog)
caus=[]
def noisy(name,c1,c2,scale,rough,metal=0,bump=.3,caustic=False,fog=.07,bscale=None):
    def b(N,L,nt):
        g=N('ShaderNodeNewGeometry'); tc=N('ShaderNodeTexCoord'); src=g.outputs['Position'] if caustic else tc.outputs['Object']
        n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=8; L(src,n.inputs['Vector'])
        r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65; r.color_ramp.elements[0].color=col(c1); r.color_ramp.elements[1].color=col(c2); L(n.outputs['Fac'],r.inputs[0])
        p=pbr(N,(1,1,1,1),rough,metal); cc=r.outputs[0]
        if caustic:
            v=N('ShaderNodeTexVoronoi',voronoi_dimensions='4D',feature='SMOOTH_F1'); v.inputs['Scale'].default_value=1.1; caus.append(v.inputs['W'])
            wn=N('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value=1.2; L(src,wn.inputs['Vector'])
            ad=N('ShaderNodeVectorMath',operation='ADD'); L(src,ad.inputs[0]); L(wn.outputs['Color'],ad.inputs[1]); L(ad.outputs[0],v.inputs['Vector'])
            pw=N('ShaderNodeMath',operation='POWER'); L(v.outputs['Distance'],pw.inputs[0]); pw.inputs[1].default_value=3.2
            m1=N('ShaderNodeMath',operation='MULTIPLY_ADD'); L(pw.outputs[0],m1.inputs[0]); m1.inputs[1].default_value=2.6; m1.inputs[2].default_value=.62
            sc=N('ShaderNodeVectorMath',operation='SCALE'); L(cc,sc.inputs[0]); L(m1.outputs[0],sc.inputs['Scale']); cc=sc.outputs[0]
        L(cc,p.inputs['Base Color'])
        n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=bscale or scale*5; n2.inputs['Detail'].default_value=6; L(src,n2.inputs['Vector'])
        bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.03; L(n2.outputs['Fac'],bp.inputs['Height']); L(bp.outputs[0],p.inputs['Normal'])
        return p.outputs[0]
    return mat(name,b,fog)
SAND=noisy('sand','#b39a6b','#e2cf9f',1.3,.95,bump=.55,caustic=True,bscale=22)
ROCK=noisy('rock','#3d4a48','#7a8277',2.2,.9,bump=.8,caustic=True,bscale=9)
RUST=noisy('rust','#5d3a26','#b4622f',2.6,.72,metal=.35,bump=.7,fog=.05,bscale=14)
STEEL=simple('steel','#c9ced4',rough=.28,metal=1,fog=.03); COPPER=simple('copper','#e0793a',rough=.25,metal=1,fog=.03)
WHITE=simple('white','#eef2f2',rough=.4,fog=.03); GREEN=simple('hose','#2fae3e',rough=.38,coat=.4,fog=.03); BRASS=simple('brass','#e8b740',rough=.25,metal=1,fog=.03)
GLASS=simple('fibre','#7fe9ff',rough=.2,emit=col('#38d6ff'),es=9,fog=.0); DARK=simple('hole','#0c1a10',rough=.8,fog=.03)
pulse={}
def cabmat(N,L,nt):
    uv=N('ShaderNodeUVMap'); s=N('ShaderNodeSeparateXYZ'); L(uv.outputs[0],s.inputs[0])
    p=pbr(N,col('#15181c'),.42,coat=.35)
    m=N('ShaderNodeMath',operation='MULTIPLY_ADD'); L(s.outputs[0],m.inputs[0]); m.inputs[1].default_value=10; pulse['off']=m.inputs[2]
    f=N('ShaderNodeMath',operation='FRACT'); L(m.outputs[0],f.inputs[0])
    r=N('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.0; e[0].color=(0,0,0,1); e[1].position=1; e[1].color=(1,1,1,1); a=r.color_ramp.elements.new(.72); a.color=(0,0,0,1); L(f.outputs[0],r.inputs[0])
    mm=N('ShaderNodeMath',operation='MULTIPLY'); L(r.outputs[0],mm.inputs[0]); mm.inputs[1].default_value=5; pulse['amp']=mm.inputs[1]
    p.inputs['Emission Color'].default_value=col('#25c8ff'); L(mm.outputs[0],p.inputs['Emission Strength'])
    # yellow marker rings
    f2=N('ShaderNodeMath',operation='MULTIPLY'); L(s.outputs[0],f2.inputs[0]); f2.inputs[1].default_value=36
    f3=N('ShaderNodeMath',operation='FRACT'); L(f2.outputs[0],f3.inputs[0]); g=N('ShaderNodeMath',operation='GREATER_THAN'); L(f3.outputs[0],g.inputs[0]); g.inputs[1].default_value=.86
    mx=N('ShaderNodeMix',data_type='RGBA'); L(g.outputs[0],mx.inputs[0]); mx.inputs[6].default_value=col('#15181c'); mx.inputs[7].default_value=col('#f2c318'); L(mx.outputs[2],p.inputs['Base Color'])
    return p.outputs[0]
CAB=mat('cable',cabmat,.05)
# world + light
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background'] if 'Background' in nt.nodes else nt.nodes.new('ShaderNodeBackground')
tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); rp=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sx.inputs[0]); nt.links.new(sx.outputs[2],rp.inputs[0])
rp.color_ramp.elements[0].color=FOG; rp.color_ramp.elements[0].position=.03; rp.color_ramp.elements[1].color=col('#a5f0ff'); rp.color_ramp.elements[1].position=.95; q=rp.color_ramp.elements.new(.4); q.color=FOGUP
nt.links.new(rp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.75
def light(t,loc,e,c='#ffffff',size=1,rot=None):
    l=bpy.data.lights.new('l',t); l.energy=e; l.color=col(c)[:3]
    if t=='AREA': l.size=size
    if t=='SUN': l.angle=.12
    o=link(bpy.data.objects.new('l',l)); o.location=loc
    o.rotation_euler=rot or (Vector((0,0,.2))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
light('SUN',(0,0,9),4.2,'#fff3d6',rot=(.45,-.5,0))
rim=light('AREA',(-3,3,2.5),160,'#8fe6ff',2)
# ground
n=340; xs=np.sign(np.linspace(-1,1,n))*np.abs(np.linspace(-1,1,n))**1.8*22; X,Y=np.meshgrid(xs,xs,indexing='ij')
def hgt(x,y): return .035*math.sin(x*5+1.3*math.sin(y*.9)+.6*math.sin(x*1.3))+.16*noise.noise(Vector((x*.35,y*.35,3)))+.6*max(0,noise.noise(Vector((x*.13,y*.13,9)))-.05)*min(1,abs(x)/4)
Z0=np.array([[hgt(a,b) for b in xs] for a in xs])
me=bpy.data.meshes.new('g'); v=np.stack([X,Y,Z0],-1).reshape(-1,3); i=np.arange(n*n).reshape(n,n); F=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
me.from_pydata(v.tolist(),[],F.tolist()); me.polygons.foreach_set('use_smooth',[True]*len(F)); me.materials.append(SAND); G=link(bpy.data.objects.new('ground',me))
random.seed(4)
def rock(x,y,r):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=r,location=(x,y,hgt(x,y)+r*.15)); o=bpy.context.object; sd=random.random()*50
    for vv in o.data.vertices: vv.co*=1+.55*noise.noise(vv.co/r*1.1+Vector((sd,0,0)))+.12*noise.noise(vv.co/r*4+Vector((sd,0,0)))
    o.scale=(1,1.25,.62); bpy.ops.object.shade_smooth(); o.data.materials.append(ROCK); return o
for _ in range(34):
    x=random.choice([-1,1])*random.uniform(2.6,13); y=random.uniform(-3,16); rock(x,y,random.uniform(.12,.75))
for _ in range(40): rock(random.uniform(-3,3),random.uniform(-2,9),random.uniform(.02,.07))
# cables
def tube(name,m,r,res=8):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True; c.materials.append(m)
    o=link(bpy.data.objects.new(name,c)); return o
def setpts(o,P):
    c=o.data
    if not c.splines or len(c.splines[0].points)!=len(P):
        c.splines.clear(); s=c.splines.new('POLY'); s.points.add(len(P)-1); s.use_smooth=True
    c.splines[0].points.foreach_set('co',np.c_[np.array(P),np.ones(len(P))].ravel())
CR=.055
cA=tube('cA',CAB,CR); cB=tube('cB',CAB,CR)
YS=np.concatenate([np.linspace(-9,-2,40),np.linspace(-1.95,1.95,130),np.linspace(2,20,90)])
def rest(y): return np.array([.18*math.sin(y*.55)+.08*math.sin(y*1.4), y, hgt(.18*math.sin(y*.55),y)+CR*.75])
REST=np.array([rest(y) for y in YS])
# cable broken end strands
strA=[tube(f's{i}',STEEL if i%3 else GLASS,.007 if i%3 else .0045,3) for i in range(36)]
# anchor
def boxm(name,dims,loc,rot=(0,0,0),bev=.05,taper=None,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0)); o=bpy.context.object; o.name=name
    for vv in o.data.vertices:
        if taper and vv.co.z>0: vv.co.x*=taper[0]; vv.co.y*=taper[1]
        vv.co=Vector((vv.co.x*dims[0],vv.co.y*dims[1],vv.co.z*dims[2]))
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; o.data.materials.append(RUST); bpy.ops.object.shade_smooth()
    o.location=loc; o.rotation_euler=rot; o.parent=parent; return o
A=link(bpy.data.objects.new('anchor',None))
# local: drag direction -X. shank lies toward -X, flukes dig down
boxm('shank',(.2,.16,2.1),(-1.05,0,.0),(0,-math.pi/2,0),.05,(.72,.8),A)
boxm('crown',(.42,1.25,.36),(.05,0,0),(0,0,0),.12,None,A)
fl=link(bpy.data.objects.new('fl',None)); fl.parent=A
for s in(-1,1):
    boxm('arm',(.3,.24,.75),(-.22,s*.46,-.3),(0,math.radians(38),0),.07,(.8,.8),A)
    boxm('fluke',(.13,.46,.95),(-.52,s*.47,-.62),(0,math.radians(42),0),.05,(.6,.12),A).rotation_euler=(math.pi,-math.radians(42),0)
def torus(R1,r,loc,rot,parent,sc=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R1,minor_radius=r,major_segments=40,minor_segments=14); o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(RUST); o.location=loc; o.rotation_euler=rot; o.scale=sc; o.parent=parent; return o
torus(.2,.05,(-2.22,0,0),(math.pi/2,0,0),A)
ch=link(bpy.data.objects.new('chain',None)); links=[torus(.13,.04,(0,0,k*.25),(math.pi/2,0,math.pi/2*(k%2)),ch,(.72,1.15,1)) for k in range(60)]
# puffs of sand
def pf(N,L,nt):
    lw=N('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; inv=N('ShaderNodeMath',operation='SUBTRACT'); inv.inputs[0].default_value=1; L(lw.outputs['Facing'],inv.inputs[1])
    pw=N('ShaderNodeMath',operation='POWER'); L(inv.outputs[0],pw.inputs[0]); pw.inputs[1].default_value=2.4
    oi=N('ShaderNodeObjectInfo'); g=N('ShaderNodeNewGeometry'); nn=N('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=3.2; nn.inputs['Detail'].default_value=5; L(g.outputs['Position'],nn.inputs['Vector'])
    sep=N('ShaderNodeSeparateColor'); L(oi.outputs['Color'],sep.inputs[0])
    m1=N('ShaderNodeMath',operation='MULTIPLY'); L(pw.outputs[0],m1.inputs[0]); L(sep.outputs[0],m1.inputs[1]); m2=N('ShaderNodeMath',operation='MULTIPLY'); L(m1.outputs[0],m2.inputs[0]); L(nn.outputs['Fac'],m2.inputs[1])
    d=N('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=col('#d6c294'); e=N('ShaderNodeEmission'); e.inputs[0].default_value=col('#b9ab86'); e.inputs[1].default_value=.35; ad=N('ShaderNodeAddShader'); L(d.outputs[0],ad.inputs[0]); L(e.outputs[0],ad.inputs[1])
    t=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader'); L(m2.outputs[0],mx.inputs[0]); L(t.outputs[0],mx.inputs[1]); L(ad.outputs[0],mx.inputs[2]); return mx.outputs[0]
PUFF=mat('puff',pf,0)
puffs=[]
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14); base=bpy.context.object; bpy.ops.object.shade_smooth(); base.data.materials.append(PUFF); base.hide_render=True
for k in range(46): o=link(bpy.data.objects.new('p',base.data)); o.visible_shadow=False; puffs.append((o,random.random(),random.uniform(-1,1),random.uniform(-1,1),random.uniform(.6,1.3)))
# drifting specks
SP=simple('speck','#dff8ff',emit=col('#c8f4ff'),es=1.2,fog=.12); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.007); sb=bpy.context.object; sb.data.materials.append(SP); sb.hide_render=True
specks=[(link(bpy.data.objects.new('sp',sb.data)),Vector((random.uniform(-2.5,2.5),random.uniform(-3,6),random.uniform(.1,3)))) for _ in range(170)]
# light shafts
def sh(N,L,nt):
    tc=N('ShaderNodeTexCoord'); s=N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'],s.inputs[0]); mk=N('ShaderNodeMath',operation='PINGPONG'); L(s.outputs[0],mk.inputs[0]); mk.inputs[1].default_value=.5
    a=N('ShaderNodeMath',operation='MULTIPLY'); L(mk.outputs[0],a.inputs[0]); L(s.outputs[1],a.inputs[1]); a2=N('ShaderNodeMath',operation='MULTIPLY'); L(a.outputs[0],a2.inputs[0]); a2.inputs[1].default_value=.5
    e=N('ShaderNodeEmission'); e.inputs[0].default_value=col('#bff6ff'); L(a2.outputs[0],e.inputs[1]); t=N('ShaderNodeBsdfTransparent'); ad=N('ShaderNodeAddShader'); L(e.outputs[0],ad.inputs[0]); L(t.outputs[0],ad.inputs[1]); return ad.outputs[0]
SH=mat('shaft',sh,0); shafts=[]
for k in range(7):
    bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.object; o.data.materials.append(SH); o.scale=(random.uniform(.5,1.6),24,1); o.location=(-9+k*2.1,random.uniform(9,13),11); o.rotation_euler=(math.pi/2,0,0); o.rotation_euler=(math.pi/2,.28,0); o.visible_shadow=False; shafts.append((o,o.location.x))
# cutaway set (shot B) placed far away
B0=Vector((60,0,0)); cut=[]
def cyl(r,l,m,x0,y=0,z=0,cap=True,seg=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=l,vertices=seg); o=bpy.context.object; bpy.ops.object.shade_auto_smooth(); o.rotation_euler=(0,math.pi/2,0); o.location=B0+Vector((x0+l/2,y,z)); o.data.materials.append(m); cut.append(o); return o
BLK=simple('jacket','#17191d',rough=.4,coat=.4,fog=.03)
cyl(.5,6,BLK,-6.0)
for ring,(rr,wr,nw,xe) in enumerate([(.42,.062,40,.0),(.30,.062,28,.55)]):
    for k in range(nw):
        a=k/nw*2*math.pi; pts=[]
        o=tube('wire',STEEL,wr*.72,3)
        for q in np.linspace(-.6,xe+.55,26): aa=a+q*(.55 if ring==0 else -.55); pts.append((B0.x+q,rr*math.cos(aa),rr*math.sin(aa)))
        setpts(o,pts)
cyl(.225,2.2,COPPER,-.5); cyl(.15,2.65,WHITE,-.5)
for k in range(12):
    a=k*2.4; r=.03*math.sqrt(k); o=tube('fib',GLASS,.013,3); setpts(o,[(B0.x+2.0+q*1.0,(r+.17*q*q)*math.cos(a),(r+.17*q*q)*math.sin(a)-.05*q*q) for q in np.linspace(0,1,16)])
def ring(R0,R1,l,m,x0,y,z):
    o=cyl(R0,l,m,x0,y,z); o2=cyl(R1,.02,DARK,x0+l-.005,y,z); return o
HY,HZ=0,-1.32
ring(.5,.36,6,GREEN,-6,HY,HZ); cyl(.56,.55,BRASS,.0,HY,HZ,seg=48); cyl(.60,.12,BRASS,.2,HY,HZ); cyl(.45,.22,BRASS,.5,HY,HZ); cyl(.34,.02,DARK,.715,HY,HZ)
light('AREA',(63,-4,3),420,'#fff1dc',2.2).rotation_euler=(Vector((60.8,0,-.4))-Vector((63,-4,3))).to_track_quat('-Z','Y').to_euler()
light('AREA',(62,3.5,1.5),380,'#6fdcff',1.6).rotation_euler=(Vector((60.8,0,-.4))-Vector((62,3.5,1.5))).to_track_quat('-Z','Y').to_euler()
# camera
cd=bpy.data.cameras.new('c'); cam=link(bpy.data.objects.new('c',cd)); S.camera=cam; cd.sensor_fit='VERTICAL'; cd.clip_end=200
def aim(p,l,fov,roll=0):
    cam.location=p; cd.angle_y=math.radians(fov); q=(Vector(l)-Vector(p)).to_track_quat('-Z','Y'); cam.rotation_euler=(q.to_matrix().to_4x4()@Euler((0,0,roll)).to_matrix().to_4x4()).to_euler()
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a)))); lerp=lambda a,b,t:a+(b-a)*t
SNAP=6.42; TB,TC,TD,END=2.17,4.62,5.92,8.4
def anchor_x(t): return -.55-(t-SNAP)*1.35 if t<SNAP else -.55-.4*(1-math.exp(-(t-SNAP)*1.0))
def puffset(cx,cy,t0,t,amount,vx=0,spread=1):
    for k,(o,r1,a,b,s) in enumerate(puffs):
        if vx:  # continuous trail
            age=((t*1.0+r1*1.5)%1.5); x=cx+.1+vx*age*.9+a*.25; y=cy+b*(.55+age*.5); z=.05+age*.55*r1+.1*s; rad=(.16+age*.42)*s; al=min(1,age*5)*(1-age/1.5)
        else:
            age=t-t0
            if age<0: o.hide_render=True; continue
            e=1-math.exp(-age*2.6); an=k*2.4; x=cx+math.cos(an)*e*1.7*spread*(.4+r1); y=cy+math.sin(an)*e*1.7*spread*(.4+r1); z=.1+e*.8*r1; rad=(.15+e*.62)*s; al=math.exp(-age*.55)
        o.hide_render=al<.02; o.location=(x,y,z); o.scale=(rad,)*3; o.rotation_euler=(r1*6,a*3,b*3); o.color=(al*amount,)*3+(1,)
def setf(t):
    pulse['off'].default_value=-t*1.6 ; pulse['amp'].default_value=5
    for c in caus: c.default_value=t*.7
    for o,p in specks: o.location=p+(B0+Vector((-1,1.5,-2)) if TB<=t<TC else Vector((0,0,0)))+Vector((.12*math.sin(t*.6+p.y*3),-.1*t,.08*math.sin(t*.8+p.x*4)))
    for k,(o,x) in enumerate(shafts): o.location.x=x+.25*math.sin(t*.5+k)
    G.hide_render=False; Z=Z0
    PA=REST.copy(); PB=None
    for s in strA: s.hide_render=True
    A.rotation_euler=(0,0,0)
    if t<TB:   # anchor falls onto the seabed behind the cable
        land=1.55; h=max(0,(land-t))*2.0; A.location=(1.35,3.6,1.62+h) if t<land else (1.35,3.6,1.62)
        A.rotation_euler=(.06*math.sin(t*3),-math.pi/2+math.pi*1.0,.5) # shank up
        A.rotation_euler=(.05*math.sin(t*3)*(h>0),math.pi/2,.45)
        A.location.z=.62+h; ch.location=(1.35,3.6,2.9+h); ch.rotation_euler=(0,0,.45)
        puffset(1.35,3.6,land,t,1.6,spread=1.2); k=ss(0,TB,t); sk=.05*math.exp(-(t-land)*5)*math.sin(t*70) if t>land else 0
        aim((lerp(-.75,-.5,k),lerp(-2.3,-1.5,k),lerp(.42,.55,k)+sk),(lerp(.5,.72,k),3,lerp(1.75,1.3,k)),58)
    elif t<TC:
        for o,*_ in puffs: o.hide_render=True
        k=ss(TB,TC,t); a=lerp(-.98,-.55,k); r=lerp(4.9,5.3,k); G.hide_render=True
        aim((B0.x+1.3+r*math.cos(a),r*math.sin(a),lerp(.9,.6,k)),(B0.x+1.05,0,lerp(-1.0,-1.1,k)),50)
    else:
        ax=anchor_x(t); A.location=(ax+.6,.0,.74+.02*math.sin(t*23)); A.rotation_euler=(0,.16+.03*math.sin(t*9),0)
        ch.location=(ax+.6-2.3,0,1.17); ch.rotation_euler=(0,-1.05,0)
        # trench
        Z=Z0.copy(); m=(np.exp(-((np.abs(Y)-.47)/.17)**2)); beh=1/(1+np.exp(-(X-(ax+.05))*7)); Z-=m*.26*beh; Z+=np.exp(-((np.abs(Y)-.85)/.13)**2)*.1*beh+np.exp(-((X-ax+.12)/.2)**2-(Y/.75)**2)*.16
        puffset(ax,0,0,t,1.15,vx=1.35)
        hit=ax-.12  # leading edge of flukes
        if t<SNAP:
            dx=hit-0.0
            if hit<.05:
                pass
        catch=.13
        pull=max(0,catch-hit) if t<SNAP else max(0,catch-anchor_x(SNAP)+.12)+.0
        w_=np.exp(-np.abs(YS)/1.05); bend=np.zeros_like(REST); 
        bend[:,0]=-pull*1.0*w_; bend[:,2]=pull*.62*w_
        P=REST.copy(); P[:,0]+=catch*0; P=P+bend
        if t>=SNAP:
            u=t-SNAP; rec=1-math.exp(-u*5.5); wob=math.exp(-u*2.6)*math.sin(u*17)
            L_=P[YS<=-.06].copy(); R_=P[YS>=.06].copy(); yl=YS[YS<=-.06]; yr=YS[YS>=.06]
            for Q,y_,sg in((L_,yl,-1),(R_,yr,1)):
                f=np.exp(-np.abs(y_)/.9)[:,None]; tgt=np.array([.45*sg*0-.05,sg*1.05,.32+.0*u]); base_=REST[YS<=-.06] if sg<0 else REST[YS>=.06]
                Q[:]=lerp(Q,base_+f*np.array([-1.2,sg*.22,.5+.25*wob]),rec)+f*np.array([.12*wob,0,.0])
            PA=L_; PB=R_; pulse['amp'].default_value=5*max(0,1-u*3.2)*(1 if int(u*24)%3 else .3)
            for i,s in enumerate(strA):
                s.hide_render=False; Q=L_[-1] if i<18 else R_[0]; T=(L_[-1]-L_[-4]) if i<18 else (R_[0]-R_[3]); T=T/np.linalg.norm(T); an=i*2.4; e1=np.cross(T,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(T,e1); d=e1*math.cos(an)+e2*math.sin(an); ln=.13+.16*((i*37)%10)/10; op=min(1,u*7)
                setpts(s,[Q-T*.03+T*ln*q+d*(CR*.6*(.4+.6*((i*13)%7)/7)+op*.13*q*q) for q in np.linspace(0,1,8)])
        else: PA=P
        if t<TD:
            k=(t-TC)/(TD-TC); aim((lerp(-2.5,-2.15,k),lerp(-1.75,-1.55,k),lerp(.5,.42,k)),(ax*.5-.1,.0,.62),56,.03)
        else:
            u=max(0,t-SNAP); k=ss(TD,END,t); sk=.035*math.exp(-u*5)*math.sin(t*80) if t>SNAP else 0
            aim((lerp(-3.7,-4.5,k),lerp(-1.75,-1.35,k)+sk,lerp(1.0,1.25,k)+sk),(lerp(-.2,-.6,k),.05,lerp(.42,.55,k)),46)
    setpts(cA,PA); cB.hide_render=PB is None
    if PB is not None: setpts(cB,PB)
    if not G.hide_render: v[:,2]=Z.ravel(); me.vertices.foreach_set('co',v.ravel()); me.update()
def rend(t,path): setf(t); S.frame_set(int(round(t*FPS))+1); setf(t); R.filepath=path; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    mode,arg=sys.argv[1:3]; out=sys.argv[4]
    if len(sys.argv)>5: R.resolution_percentage=int(sys.argv[5])
    for f in ([round(float(x)*FPS) for x in arg.split(',')] if mode=='still' else range(*[int(x) for x in arg.split(':')])):
        t0=time.time(); rend(f/FPS,f'{out}/f{f:04d}.jpg'); print('T',f,round(time.time()-t0,1),flush=True)
