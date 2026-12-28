# pouzitie: python run2.py modul sekundy,sekundy vzorky vystup percento eevee
import sys,importlib; mod=sys.argv[1]; sys.argv=[sys.argv[0],'still']+sys.argv[2:]
import short; from short import *
M=importlib.import_module(mod); short.frame=M.frame
import time
if len(sys.argv)>6 and sys.argv[6]=='eevee':
    R.engine='BLENDER_EEVEE'; S.eevee.taa_render_samples=int(sys.argv[3])
    try: S.eevee.use_raytracing=True
    except Exception as e: print(e)
    for m in (PUFF,SH): m.surface_render_method='BLENDED'
R.resolution_percentage=int(sys.argv[5]); print('TOTAL',sum(d for _,d in M.LINES))
for x in sys.argv[2].split(','): t0=time.time(); short.rnd(round(float(x)*FPS),sys.argv[4]); print('T',x,round(time.time()-t0,1),flush=True)
