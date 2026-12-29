"""Voľné 3D modely (CC0, modely3d/zoznam.json) -> malé súbory pre knižnicu app/stage3d/models/*.npz (body, plochy, farba plochy).

BLENDER_PYTHON tools/modely3d.py convert          prevedie všetky GLB
BLENDER_PYTHON tools/modely3d.py sheet a,b,c x.jpg   obrázok modelov vedľa seba na kontrolu
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "modely3d", ROOT / "app" / "stage3d" / "models"
hexa = lambda c: "#%02x%02x%02x" % tuple(int(round(255 * min(1, max(0, x)))) for x in c)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - .055)


def colors(me):
    """Farba každej plochy (materiál krát textúra v strede plochy), v sRGB."""
    base, tex = [], []
    for m in me.materials:
        c, img = (.7, .7, .7), None
        for n in (m.node_tree.nodes if m and m.node_tree else []):
            if n.type == "BSDF_PRINCIPLED":
                c = tuple(n.inputs["Base Color"].default_value[:3])
            if n.type == "TEX_IMAGE" and n.image:
                img = np.array(n.image.pixels[:]).reshape(n.image.size[1], n.image.size[0], -1)[:, :, :3]
        base.append(srgb(np.array(c)))
        tex.append(img)
    out = np.zeros((len(me.polygons), 3))
    uv = me.uv_layers.active
    for p in me.polygons:
        k = min(p.material_index, len(base) - 1)
        if tex and tex[k] is not None and uv:
            u = np.mean([uv.data[i].uv for i in p.loop_indices], axis=0)
            h, w, _ = tex[k].shape
            out[p.index] = tex[k][int(u[1] % 1 * h) % h, int(u[0] % 1 * w) % w]
        else:
            out[p.index] = base[k] if base else .7
    return out


def convert(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    V, F, C, off = [], [], [], 0
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        me = o.data
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
        c = colors(me)
        for p in me.polygons:
            q = list(p.vertices)
            for i in range(1, len(q) - 1):
                F.append([q[0] + off, q[i] + off, q[i + 1] + off]); C.append(c[p.index])
        V.append(v); off += len(v)
    V, F, C = np.vstack(V), np.array(F), np.array(C)
    V *= 6 / np.ptp(V, axis=0).max()   # najdlhšia strana 6 jednotiek
    # body na tom istom mieste sa spoja, aby boli plochy hladké
    _, first, inv = np.unique(np.round(V, 3), axis=0, return_index=True, return_inverse=True)
    V, F = V[first], inv.reshape(-1)[F]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, C = F[ok], C[ok]
    pal, idx = [], []
    for c in C:   # podobné farby sa zlúčia
        k = next((i for i, p in enumerate(pal) if np.abs(p - c).max() < .045), None)
        if k is None:
            k = len(pal); pal.append(c)
        idx.append(k)
    return np.float32(V).round(3), np.uint16(F), np.uint8(idx), [hexa(p) for p in pal[:255]]


def main():
    if sys.argv[1] == "convert":
        OUT.mkdir(exist_ok=True)
        d = json.loads((SRC / "zoznam.json").read_text(encoding="utf-8"))
        n = 0
        for x in d if isinstance(d, list) else d["modely"]:
            to = OUT / f"{x['nazov']}.npz"
            if to.exists():
                continue
            V, F, M, pal = convert(SRC / x["subor"] if (SRC / x["subor"]).exists() else next(SRC.rglob(Path(x["subor"]).name)))
            np.savez_compressed(to, v=V, f=F, m=M, p=np.array(pal))
            n += 1
        print(n, "modelov", sum(p.stat().st_size for p in OUT.glob("*.npz")) // 1024, "kB")
        return
    sys.path.insert(0, str(ROOT / "app" / "stage3d"))
    sys.argv, names, out = ["x"], sys.argv[2].split(","), sys.argv[3]
    import stage as st
    from mathutils import Vector
    st.world()
    st.THINGS.update(json.loads((ROOT / "app/stage3d/things.json").read_text()))
    st.set_place({"place": "studio", "col": "#8fb4c4"})
    cols = 11
    for i, n in enumerate(names):
        if (OUT / f"{n}.npz").exists():
            st.THINGS[n] = {"model": n}
        d = st.thing_data(n)
        o = st.link(bpy.data.objects.new("o", d["me"]))
        z = 1.6 / float((d["hi"] - d["lo"]).max())
        o.scale, o.rotation_euler = (z,) * 3, (0, 0, -.6)
        c = Vector((d["lo"] + d["hi"]) / 2) * z
        c.rotate(o.rotation_euler)
        o.location = Vector((i % cols * 1.75, 0, -(i // cols) * 1.75)) - c
    for o in st.SETS.get("backdrop", []):
        o.hide_render = True
    rows = -(-len(names) // cols)
    cam = st.WORLD["cam"]
    cam.data.type, cam.data.sensor_fit, cam.data.ortho_scale = "ORTHO", "HORIZONTAL", cols * 1.75
    cam.location, cam.rotation_euler = ((cols - 1) * .875, -30, -(rows - 1) * .875 + 6), (1.3734, 0, 0)
    st.R.resolution_x, st.R.resolution_y = 1760, 160 * rows
    st.S.eevee.taa_render_samples = 6
    st.R.filepath = out
    bpy.ops.render.render(write_still=True)


main()
