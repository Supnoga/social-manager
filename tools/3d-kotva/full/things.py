# nove veci pre druhu polovicu videa: more + lod, hak, zvaranie vlakna
import sys; sys.path.insert(0,'..'); import sceneB as L
from sceneB import *
V=Vector
# --- more a lod (daleko od dna)
B1=V((0,200,0)); surf=[]
def seam(N,Lk,nt):
    p=pbr(N,col('#0b5c80'),.12); g=N('ShaderNodeNewGeometry'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.4; n.inputs['Detail'].default_value=7; Lk(g.outputs['Position'],n.inputs['Vector'])
    b=N('ShaderNodeBump'); b.inputs['Strength'].default_value=.55; b.inputs['Distance'].default_value=.25; Lk(n.outputs['Fac'],b.inputs['Height']); Lk(b.outputs[0],p.inputs['Normal'])
    s=N('ShaderNodeSeparateXYZ'); Lk(g.outputs['Position'],s.inputs[0]); a=N('ShaderNodeMath',operation='MULTIPLY_ADD'); Lk(s.outputs[2],a.inputs[0]); a.inputs[1].default_value=.55; a.inputs[2].default_value=.35
    m=N('ShaderNodeMix',data_type='RGBA'); Lk(a.outputs[0],m.inputs[0]); m.inputs[6].default_value=col('#07405f'); m.inputs[7].default_value=col('#2f9dbb'); Lk(m.outputs[2],p.inputs['Base Color']); return p.outputs[0]
SEA=mat('sea',seam,0)
ns=260; sx_=np.sign(np.linspace(-1,1,ns))*np.abs(np.linspace(-1,1,ns))**2*150; SX,SY=np.meshgrid(sx_,sx_,indexing='ij'); sm=bpy.data.meshes.new('sea')
sv=np.stack([SX,SY,SX*0],-1).reshape(-1,3); ii=np.arange(ns*ns).reshape(ns,ns); sF=np.stack([ii[:-1,:-1],ii[1:,:-1],ii[1:,1:],ii[:-1,1:]],-1).reshape(-1,4)
sm.from_pydata(sv.tolist(),[],sF.tolist()); sm.polygons.foreach_set('use_smooth',[True]*len(sF)); sm.materials.append(SEA); sea=link(bpy.data.objects.new('sea',sm)); sea.location=B1; surf.append(sea)
def wave(x,y,t): return .32*np.sin(x*.42+y*.2+t*1.2)+.2*np.sin(-x*.35+y*.7+t*1.6)+.1*np.sin(x*1.3+y*1.1-t*2.1)
PR=lambda n,c,**k:simple(n,c,fog=0,**k)
RED=PR('sred','#c23326',rough=.45); WHT=PR('swht','#f3f4f1',rough=.45); DECK=PR('sdeck','#3f7a5c',rough=.8); YEL=PR('syel','#f2b21c',rough=.4); WIN=PR('swin','#10202c',rough=.08); GRY=PR('sgry','#8c969c',rough=.4,metal=.6); ORG=PR('sorg','#ff6b00',rough=.4)
ship=link(bpy.data.objects.new('ship',None)); ship.location=B1
def mesh(name,vs,fs,m,parent,smooth=False):
    q=bpy.data.meshes.new(name); q.from_pydata(vs,[],fs); q.materials.append(m); q.update(); o=link(bpy.data.objects.new(name,q)); o.parent=parent
    if smooth: q.polygons.foreach_set('use_smooth',[True]*len(q.polygons))
    surf.append(o); return o
def hull(z0,z1,m,name,inset=0):
    us=np.linspace(0,1,40); vs=[]
    for z in (z0,z1):
        f=(z+1.5)/4.0
        for s in(-1,1):
            for u in us:
                w=1.9*(1-max(0,(u-.62)/.38)**2.2)*(.72+.28*f)-inset; vs.append((-9+u*(17.5+1.7*f),s*max(0,w),z+.7*max(0,u-.7)*2*(z>1)))
    n=40; fs=[]
    for a in range(n-1): fs+=[(a,a+1,2*n+a+1,2*n+a),(n+a+1,n+a,3*n+a,3*n+a+1),(2*n+a,2*n+a+1,3*n+a+1,3*n+a)]
    fs+=[(0,2*n,3*n,n)]; return mesh(name,vs,fs,m,ship)
hull(-1.5,.55,RED,'h1'); hull(.55,.75,WHT,'h2'); hull(.75,2.3,PR('sblu','#143a5a',rough=.4),'h3'); hull(2.3,2.36,DECK,'h4',.06)
def bx(dims,loc,m,bev=.06,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=dims; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; o.location=loc; o.rotation_euler=rot; o.data.materials.append(m); o.parent=ship; surf.append(o); return o
def cy(r,l,loc,m,rot=(0,0,0),r2=None,parent=ship):
    bpy.ops.mesh.primitive_cone_add(radius1=r,radius2=r if r2 is None else r2,depth=l,vertices=40); o=bpy.context.object; bpy.ops.object.shade_auto_smooth(); o.location=loc; o.rotation_euler=rot; o.data.materials.append(m); o.parent=parent; surf.append(o); return o
bx((4.2,3.1,1.5),(-5.6,0,3.1),WHT); bx((3.4,2.9,1.2),(-5.4,0,4.4),WHT); bx((2.4,3.6,1.1),(-4.9,0,5.5),WHT)
for z,x,wd in((5.6,-3.68,3.3),(4.5,-3.68,2.6),(3.2,-3.48,2.7)): bx((.06,wd,.42),(x,0,z),WIN,.01)
for s in(-1,1): bx((2.0,.06,.42),(-4.9,s*1.81,5.6),WIN,.01); [bx((.34,.06,.34),(-7.2+k*.62,s*1.56,3.2),WIN,.01) for k in range(6)]; bx((1.6,.5,.5),(-6.9,s*1.75,4.35),ORG,.2)
cy(.5,1.6,(-6.6,0,5.8),ORG,r2=.42); cy(.06,2.2,(-4.9,0,7),GRY)
for x in(-1.2,1.6): cy(1.05,1.5,(x,0,3.2),YEL,(math.pi/2,0,0)); [cy(1.3,.12,(x,s*.8,3.25),GRY,(math.pi/2,0,0)) for s in(-1,1)]
bx((.5,.5,2.6),(4.6,-.9,3.6),YEL); bx((.5,.5,2.6),(4.6,.9,3.6),YEL); bx((6.4,.42,.42),(7.2,0,5.5),YEL,.05,(0,-.12,0)); bx((.5,2.3,.4),(4.6,0,4.9),YEL)
WX=10.3; cy(.42,.28,(WX,0,5.75),GRY,(math.pi/2,0,0))
# --- hak (grapnel): styri ramena, ocel
HK=PR('hk','#d9a21b',rough=.38,metal=.35); HKF=simple('hkf','#d9a21b',rough=.38,metal=.35,fog=.05)
def hook(m,sc,reg):
    h=link(bpy.data.objects.new('hook',None)); h.scale=(sc,)*3; h['t']=1
    o=tube('sh',m,.09,6); o.parent=h; setpts(o,[(0,0,z) for z in np.linspace(0,2.0,5)]); reg.append(o)
    for k in range(4):
        a=k*math.pi/2+math.pi/4; o=tube('ar',m,.075,6); o.parent=h; q=np.linspace(0,1,22); r=.62*np.sin(q*2.1)/math.sin(1.55)+0*q; z=.12-.42*np.sin(q*math.pi*.62)+.95*q**2.2; setpts(o,[(math.cos(a)*x,math.sin(a)*x,y) for x,y in zip(r,z)]); reg.append(o)
        bpy.ops.mesh.primitive_cone_add(radius1=.13,radius2=.0,depth=.34,vertices=20); c=bpy.context.object; c.data.materials.append(m); c.parent=h; c.location=(math.cos(a)*r[-1],math.sin(a)*r[-1],z[-1]+.13); reg.append(c)
    bpy.ops.mesh.primitive_torus_add(major_radius=.17,minor_radius=.05); c=bpy.context.object; c.data.materials.append(m); c.parent=h; c.location=(0,0,2.12); c.rotation_euler=(math.pi/2,0,0); reg.append(c); return h
h1=hook(HK,1.5,surf); rope1=tube('rope1',GRY,.05,4); surf.append(rope1)
sub=[]; h2=hook(HKF,.62,sub); rope2=tube('rope2',simple('ropeu','#aeb6ba',rough=.5,metal=.5,fog=.05),.025,4); sub.append(rope2)
# --- zvaranie vlakna
B2=V((0,-200,0)); lab=[]
def lb(o): lab.append(o); return o
def fb(name,m,r,p): o=tube(name,m,r,8); setpts(o,p); return lb(o)
PL=PR('lab','#2a3138',rough=.35,metal=.7); GOLD=PR('gold','#e8b740',rough=.25,metal=1); CLR=PR('clad','#cfefff',rough=.08); CORE=PR('core','#7fe9ff',rough=.2,emit=col('#38d6ff'),es=2.2); JK=[PR('j%d'%i,c,rough=.4) for i,c in enumerate(('#ff6b00','#1f8fff'))]
def lbx(d,l,m,bev=.03,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=d; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; o.location=B2+V(l); o.rotation_euler=rot; o.data.materials.append(m); return lb(o)
lbx((9,5,.3),(0,0,-1.45),PL); lbx((9,.3,4),(0,2.4,0),PL)
for s in(-1,1): lbx((1.5,1.5,.75),(s*1.75,0,-.6),GRY,.06); lbx((.9,.7,.3),(s*1.9,0,.27),GOLD,.05)
elec=[]
for s in(-1,1):
    bpy.ops.mesh.primitive_cone_add(radius1=.16,radius2=.012,depth=1.3,vertices=32); o=bpy.context.object; bpy.ops.object.shade_auto_smooth(); o.data.materials.append(STEEL); o.location=B2+V((0,.12*0,s*.86)); o.rotation_euler=(math.pi if s>0 else 0,0,0); lb(o)
fibs=[]
for s,j in((-1,0),(1,1)):
    e=link(bpy.data.objects.new('fe',None)); parts=[tube('cl',CLR,.085,10),tube('co',CORE,.0862,10),tube('jk',JK[j],.15,10)]
    setpts(parts[0],[(s*x,0,0) for x in np.linspace(0,2,4)]); setpts(parts[1],[(s*x,0,0) for x in np.linspace(.0,.02,2)]); setpts(parts[2],[(s*x,0,-.12*max(0,x-2.6)**2) for x in np.linspace(1.35,6,20)])
    for p in parts: p.parent=e; lb(p)
    fibs.append((e,s,parts[1]))
glow=fb('gl',CORE,.088,[(B2.x-2,B2.y,0),(B2.x+2,B2.y,0)])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1); spark=bpy.context.object; spark.data.materials.append(PR('spk','#ffffff',emit=col('#bfe8ff'),es=40)); spark.location=B2; lb(spark)
labl=[light('AREA',B2+V(p),e,c,sz) for p,e,c,sz in(((-3,-3,4),700,'#fff1dc',2),((3,1.6,2.5),500,'#59c8ff',1.6),((0,-4,.6),200,'#ffffff',1))]
for l,p in zip(labl,((-3,-3,4),(3,3,2.5),(0,-4,.6))): l.rotation_euler=(-V(p)).to_track_quat('-Z','Y').to_euler(); lab.append(l)
def show(which):
    for g,n in((surf,'surf'),(sub,'sub'),(lab,'lab')):
        for o in g: o.hide_render=(n!=which)
under=[G,*[o for o,_ in shafts]]
