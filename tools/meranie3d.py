"""Zmeria, čo pri vykresľovaní 3D videa stojí čas. Nič nemení, len vykreslí pár snímok s rôznym nastavením.

BLENDER_PYTHON tools/meranie3d.py FILM.json PRIECINOK [názov,názov...] [snímok na záber] [každý n-tý záber]
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app" / "stage3d"))
import stage  # noqa: E402

BASE = dict(n=16, pct=100, rt=True, sea=True, res=1.0, rays=None, steps=None, persist=False, soft=True)
VAR = {
    "teraz": {}, "8vzoriek": dict(n=8), "bez_odrazov": dict(rt=False), "more_bez_tiena": dict(sea=False), "tiene_polovica": dict(res=.5),
    "tiene_hrube": dict(res=.25), "bez_luca_tiena": dict(rays=1, steps=1), "pamat": dict(persist=True), "540p": dict(pct=75), "bez_plosnych_svetiel": dict(soft=False),
    "navrh": dict(n=8, soft=False), "navrh_plus": dict(n=8, soft=False, sea=False, persist=True), "navrh_plus_540": dict(n=8, soft=False, sea=False, persist=True, pct=75),
    "rychle": dict(n=16, rt=False, sea=False, res=.5, rays=1, steps=2, persist=True),
    "rychle8": dict(n=8, rt=False, sea=False, res=.5, rays=1, steps=2, persist=True),
    "rychle8_540": dict(n=8, rt=False, sea=False, res=.5, rays=1, steps=2, persist=True, pct=75),
    "rychle8_odrazy": dict(n=8, sea=False, res=.5, rays=1, steps=2, persist=True),
}


def put(v):
    S, R, e = stage.S, stage.R, stage.S.eevee
    e.taa_render_samples, R.resolution_percentage, e.use_raytracing, R.use_persistent_data = v["n"], v["pct"], v["rt"], v["persist"]
    for a, k, d in (("shadow_ray_count", "rays", RAYS), ("shadow_step_count", "steps", STEPS)):
        if hasattr(e, a):
            setattr(e, a, v[k] or d)
    e.shadow_resolution_scale = v["res"]
    for k in ("key", "rim"):
        stage.WORLD[k].data.use_shadow = v["soft"]
    for o in stage.bpy.data.objects:
        if any(m and m.name.startswith(("sea", "water")) for m in getattr(o.data, "materials", []) or []):
            o.visible_shadow = v["sea"]


film, out = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
names = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else list(VAR)
per, nth = int(sys.argv[4]) if len(sys.argv) > 4 else 5, int(sys.argv[5]) if len(sys.argv) > 5 else 1
out.mkdir(parents=True, exist_ok=True)
F = stage.Film(film)
RAYS, STEPS = getattr(stage.S.eevee, "shadow_ray_count", 1), getattr(stage.S.eevee, "shadow_step_count", 6)
print("zaklad", stage.S.eevee.shadow_resolution_scale, RAYS, STEPS, "GPU", getattr(stage.bpy.context.preferences.system, "gpu_backend", "?"), flush=True)
res = {}
for k, sh in list(enumerate(film["shots"]))[::nth]:
    mid = (sh["a"] + sh["b"]) / 2
    F.set(mid)
    for n in names:
        put({**BASE, **VAR[n]})
        F.render(mid, out / "zahriatie.jpg")
        for i in range(per):
            gt = mid + i / film["fps"]
            t0 = time.time(); F.set(gt); t1 = time.time()
            F.render(gt, out / f"{n}_z{k + 1}.jpg" if not i else out / "x.jpg")
            res.setdefault(n, {}).setdefault(k + 1, []).append((time.time() - t1, t1 - t0))
    print("zaber", k + 1, sh["place"], {n: round(sum(x[0] for x in res[n][k + 1]) / per, 2) for n in names}, flush=True)
for n in names:
    a = [x for v in res[n].values() for x in v]
    print(f"{n:22} {sum(x[0] for x in a) / len(a):.2f} s na snimku, z toho priprava asi {2 * sum(x[1] for x in a) / len(a):.2f}", flush=True)
