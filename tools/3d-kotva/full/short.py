import sys,json
from things import *
E=[(a,b) for _,a,b in json.load(open('sent.json'))]; s0=lambda i:E[i][0]
RC=rp.color_ramp.elements; UW=[tuple(e.color) for e in RC]; DAY=[col('#cfe6f2'),col('#8cc4ea'),col('#2f7fc4')]; LAB=[col('#10161c')]*3
def sky(c,st):
    for e,k in zip(RC,c): e.color=k
    bg.inputs[1].default_value=st
rope=lambda o,a,b,sag=0:setpts(o,[(a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q,a[2]+(b[2]-a[2])*q-sag*math.sin(q*math.pi)) for q in np.linspace(0,1,14)])
def base(t):   # morske dno v pokoji
    L.TB,L.TC,L.TD=-9,-9,99; L.SNAP=99; setf(t); setpts(cA,REST); cB.hide_render=True
    for o,*_ in puffs: o.hide_render=True
    A.location.z=ch.location.z=-60
def frame(t):
    sky(UW,.75); show(''); CUTB=(s0(1)+2.35)
    L.SNAP=6.42; L.TB,L.TC,L.TD=2.17,4.62,5.92
    if t<s0(1)-.05: setf(t*.98)                                    # kotva dopadne
    elif t<CUTB:                                                    # kabel s datami
        u=t-s0(1); base(t); k=u/2.4; aim((.75-.1*k,-3.4+2.6*k,.55),(.05,1.2+2.6*k,.12),52,.05)
    elif t<s0(2)-.08:                                               # rez kablom
        L.TB=CUTB; L.TC=s0(2)-.08; L.SNAP=99; setf(t); k=ss(CUTB,s0(2),t); aim((B0.x+lerp(3.6,4.6,k),lerp(-4.4,-3.7,k),lerp(.7,.35,k)),(B0.x+lerp(.55,.75,k),0,-.62),44)
    elif t<s0(4)-.1:                                                # tahanie a pretrhnutie
        sn=s0(3)+.33; o=t-sn+6.42; L.TB=-9; L.TC=s0(2)-.08-sn+6.42; L.TD=s0(3)-.1-sn+6.42; setf(o)
        if o<L.TD: ax=anchor_x(o); k=ss(L.TC,L.TD,o); aim((lerp(-1.2,-2.15,k),lerp(-2.1,-1.55,k),lerp(.62,.42,k)),(ax*.6-.1,0,.6),56,.03)
    elif t<s0(5)-.08:                                               # svetlo zhasne - detail konca
        u=t-s0(4)+.1; L.TB=-9; L.TC=5; L.TD=5; setf(6.42+1.3+u*.4); pulse['amp'].default_value=0; A.location.z=ch.location.z=-60
        for o_,*_ in puffs: o_.hide_render=True
        g=max(0,1-max(0,u-.55)/.5)*(1 if u<.55 or int(u*24)%3 else .15); fibem.default_value=5*g+.02
        c=cA.data.splines[0].points[-1].co; aim((c[0]-.55+.1*u,c[1]+1.0,c[2]+.32),(c[0]+.02,c[1]-.02,c[2]+.02),36)
    elif t<s0(6)-.06:                                               # lod spusta hak
        u=t-s0(5)+.08; base(t); [setattr(o,'hide_render',True) for o in under]; cA.hide_render=True; show('surf'); sky(DAY,1.0)
        z=wave(SX,SY,t); sv[:,2]=z.ravel(); sm.vertices.foreach_set('co',sv.ravel()); sm.update()
        ship.location=B1+V((0,0,.28*math.sin(t*1.3))); ship.rotation_euler=(.03*math.sin(t*1.1),.035*math.sin(t*1.3+1),0); bpy.context.view_layer.update()
        tip=ship.matrix_world@V((WX+.42,0,5.75)); hz=lerp(1.9,-2.6,ss(.35,2.6,u)); h1.location=(tip.x,tip.y,hz); h1.rotation_euler=(.05*math.sin(t*2),.06*math.sin(t*1.7),.4+u*.35); rope(rope1,(tip.x,tip.y,hz+3.2),tip)
        k=ss(0,2.7,u); aim(B1+V((lerp(19,22,k),lerp(-12,-15,k),lerp(3.0,4.6,k))),B1+V((lerp(5.6,4.0,k),0,lerp(3.1,3.0,k))),50)
    elif t<s0(8)-.1:                                                # hak zachyti a zdvihne kabel
        base(t); show('sub'); pulse['amp'].default_value=0; G.hide_render=False
        tc_=s0(7)-.55; u=t-s0(6); up=max(0,t-tc_); y0=-.35
        hx=lerp(3.6,.08,min(1,(t-s0(6)+.06)/(tc_-s0(6)+.06))); lift=.5*up**2.1 if up else 0
        h2.location=(hx+.17,.3,(.28 if not up else lerp(.28,.12,ss(0,.35,up)))+.02*math.sin(t*19)*(up==0)+lift); h2.rotation_euler=(0,lerp(.95,.0,ss(0,.7,up)),0); bpy.context.view_layer.update()
        top=h2.matrix_world@V((0,0,2.2)); rope(rope2,top,(top.x+(3.5 if not up else 3.5*(1-ss(0,.7,up))),.3,top.z+9),0)
        m=YS<=1.05; P=REST[m].copy(); yy=YS[m]; f=np.exp(-((yy-.3)/ (1.0+.35*lift))**2); P[:,2]+=lift*np.where(yy<.3,f,np.maximum(0,1-(yy-.3)*.9/(1+lift))); P[:,2]=np.where(yy>.3,np.maximum(P[:,2],REST[m][:,2]),P[:,2]); P[:,0]+=(h2.location.x-.1)*0
        setpts(cA,P); puffset(hx,.3,0,t,.75*(1-ss(0,.5,up)),vx=1.0)
        if up>.45: [setattr(o_,'hide_render',True) for o_,*_ in puffs]
        if up: lk=lift
        else: lk=0
        k=ss(0,2.2,u); aim((lerp(-2.7,-2.9,k),lerp(-2.3,-2.5,k),.75+.25*lk),(lerp(1.0,.15,k),.35,.55+.8*lk),50)
    elif t<s0(9)-.1:                                                # zvar vlakien
        u=t-s0(8)+.1; base(t); [setattr(o,'hide_render',True) for o in under]; cA.hide_render=True; show('lab'); sky(LAB,.6)
        for o,_ in specks: o.location.z=-90
        gap=.34*(1-ss(.1,1.45,u)); 
        for e,s,c in fibs: e.location=B2+V((s*(gap+.001),0,0))
        z=1.55<u<2.05; spark.hide_render=not z; spark.scale=(.12+.05*math.sin(u*160),)*3; glow.hide_render=u<2.0; setpts(glow,[(B2.x-2*ss(1.95,2.4,u)-.01,B2.y,0),(B2.x+2*ss(1.95,2.4,u)+.01,B2.y,0)])
        k=ss(0,2.9,u); aim(B2+V((lerp(-1.7,1.1,k),lerp(-4.0,-3.3,k),lerp(1.9,1.3,k))),B2+V((0,0,-.05)),46)
    elif t<s0(10)-.08:                                              # kabel znova svieti
        u=t-s0(9)+.1; k=ss(0,3.8,u); base(t); aim((lerp(-.9,-.3,k),lerp(-3.6,-1.4,k),lerp(.3,1.35,k)),(.05,lerp(-1.4,4.2,k),lerp(.12,.25,k)),54,-.04)
    else: setf(min(2.1,(t-s0(10)+.08)*1.0))
fibem=[n for n in GLASS.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0].inputs['Emission Strength']
def rnd(f,out):
    t=f/FPS; fibem.default_value=9; G.hide_render=False; cA.hide_render=False
    for o,_ in shafts: o.hide_render=False
    frame(t); S.frame_set(f+1); frame(t); R.filepath=f'{out}/f{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    mode,arg=sys.argv[1:3]; out=sys.argv[4]; R.resolution_percentage=int(sys.argv[5])
    if len(sys.argv)>6 and sys.argv[6]=='eevee':
        R.engine='BLENDER_EEVEE'; S.eevee.taa_render_samples=int(sys.argv[3])
        try: S.eevee.use_raytracing=True
        except Exception as e: print(e)
        for m in (PUFF,SH): m.surface_render_method='BLENDED'
    if len(sys.argv)>6 and sys.argv[6]=='metal':
        pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
        for d in pr.devices: d.use=d.type=='METAL'
        C.device='GPU'; print('DEV',[(d.name,d.use) for d in pr.devices],flush=True)
    for f in ([round(float(x)*FPS) for x in arg.split(',')] if mode=='still' else range(*[int(x) for x in arg.split(':')])):
        t0=time.time(); rnd(f,out); print('T',f,round(time.time()-t0,1),flush=True)
