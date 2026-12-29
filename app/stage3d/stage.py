"""3D javisko pre krátke videá (28.12.2026). Beží v samostatnom Pythone s Blenderom (modul bpy), appka ho volá cez app/kino3d.py.

python stage.py film.json check                      geometrická kontrola záberov (bez vykresľovania), výsledok JSON na poslednom riadku
python stage.py film.json frames 0:600 priečinok     vykreslí snímky f0000.jpg... (hotové preskočí, takže sa dá pokračovať)
python stage.py film.json stills 0.5,2.1 priečinok   malé skúšobné snímky

film.json sú LEN ÚDAJE (AI nepíše žiadny program): {"fps","total","shots":[{a,b,cuts,place,col,do,cam}],"things":{meno: diely}}.
Osi: x doprava, y od kamery, z hore. Veci stoja na z=0 a pozerajú smerom +x.
"""
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import bpy  # noqa: must come before bmesh
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, str(Path(__file__).parent))
import shots  # noqa: E402

TAU = math.tau
S = R = None


def col(h):
    h = str(h).lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)


def cl(x, a=0., b=1.):
    return max(a, min(b, x))


def ss(x):
    x = cl(x)
    return x * x * (3 - 2 * x)


EASE = {"smooth": ss, "linear": cl, "fall": lambda x: cl(x) ** 2, "out": lambda x: 1 - (1 - cl(x)) ** 3,
        "snap": lambda x: 1 - (1 - cl(x)) ** 5}


def link(o):
    S.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- materiály
MATS = {   # meno: farba, drsnosť, kov, ďalšie
    "steel": ("#b9c0c7", .32, 1, {}), "dark_steel": ("#4c555e", .4, .9, {}), "rust": ("#a4572b", .75, .3, {"c2": "#5d3a26", "bump": .6}), "iron": ("#55616c", .55, .7, {"bump": .3}),
    "red": ("#c93125", .42, 0, {}), "white": ("#f1f3f1", .42, 0, {}), "navy": ("#153d63", .4, 0, {}), "blue": ("#1e78c8", .4, 0, {}), "yellow": ("#f4b51e", .4, 0, {}),
    "orange": ("#ff6b00", .42, 0, {}), "green": ("#2f9e55", .45, 0, {}), "black": ("#16191d", .45, 0, {}), "grey": ("#8b959c", .5, 0, {}), "rubber": ("#1d2024", .8, 0, {}),
    "wood": ("#9a6536", .7, 0, {"c2": "#6b4220", "bump": .5}), "gold": ("#ffab1a", .3, .3, {}), "copper": ("#e0793a", .25, 1, {}), "glass": ("#bfe9ff", .05, 0, {"clear": .75}),
    "window": ("#0f2230", .08, 0, {}), "ice": ("#bfe6f5", .18, 0, {"c2": "#eefaff", "bump": .35, "glow": .12}), "snow": ("#f4f9fc", .8, 0, {"bump": .3}),
    "rock": ("#7d857c", .9, 0, {"c2": "#434d4b", "bump": .8}), "sand": ("#e2cf9f", .95, 0, {"c2": "#b89f6e", "bump": .5}), "coral": ("#ff6f61", .7, 0, {"c2": "#e0406a", "bump": .5}),
    "leaf": ("#2f8f4a", .6, 0, {"c2": "#1c6a3a"}), "skin_grey": ("#6f8796", .42, 0, {"c2": "#5a7080", "bump": .12}), "skin_blue": ("#2f6f9f", .4, 0, {"c2": "#245880", "bump": .12}),
    "belly": ("#e9eef0", .5, 0, {}), "silver": ("#d3dde3", .25, .6, {}), "pink": ("#ff9fb8", .5, 0, {"glow": .15}), "jelly": ("#c9a7ff", .2, 0, {"clear": .45, "glow": .9}), "concrete": ("#b4b3ad", .85, 0, {"bump": .3}),
    "lamp": ("#fff3c4", .3, 0, {"glow": 6}), "cyan_light": ("#38d6ff", .3, 0, {"glow": 5}), "red_light": ("#ff2a18", .3, 0, {"glow": 1.6}), "eye": ("#0a0c0e", .08, 0, {}),
    "earth": ("#4f9a45", .45, 0, {"c2": "#1c6db4", "hard": 1, "scale": .42}), "lava": ("#ff6a10", .5, 0, {"c2": "#ffc23a", "glow": 4}), "skin": ("#e2a882", .55, 0, {}), "cable": ("#15181c", .42, 0, {}), "oil": ("#0b0907", .08, 0, {})}
_mat, FOG = {}, {}


def fog_group():
    g = bpy.data.node_groups.new("fog", "ShaderNodeTree")
    g.interface.new_socket("in", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("out", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = g.nodes.new, g.links.new
    i, o, cd, lp = N("NodeGroupInput"), N("NodeGroupOutput"), N("ShaderNodeCameraData"), N("ShaderNodeLightPath")
    mu, ex, inv, ca = (N("ShaderNodeMath") for _ in range(4))
    mu.operation, ex.operation, inv.operation, ca.operation = "MULTIPLY", "EXPONENT", "SUBTRACT", "MULTIPLY"
    L(cd.outputs["View Distance"], mu.inputs[0]); L(mu.outputs[0], ex.inputs[0]); inv.inputs[0].default_value = 1; L(ex.outputs[0], inv.inputs[1])
    L(inv.outputs[0], ca.inputs[0]); L(lp.outputs["Is Camera Ray"], ca.inputs[1])
    em, mx = N("ShaderNodeEmission"), N("ShaderNodeMixShader")
    L(ca.outputs[0], mx.inputs[0]); L(i.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    FOG.update(group=g, dens=mu.inputs[1], col=em.inputs[0], pow=em.inputs[1])


def finish_mat(m, sh, fog=True):
    nt = m.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if fog:
        f = nt.nodes.new("ShaderNodeGroup")
        f.node_tree = FOG["group"]
        nt.links.new(sh, f.inputs[0])
        sh = f.outputs[0]
    nt.links.new(sh, out.inputs[0])
    return m


def mat(spec):
    """Meno z MATS, #farba, alebo {"c","rough","metal","glow","clear","c2","bump"}."""
    key = json.dumps(spec, sort_keys=True)
    if key in _mat:
        return _mat[key]
    if isinstance(spec, str) and spec in MATS:
        c, ro, me, ex = MATS[spec]
    elif isinstance(spec, dict):
        b = MATS.get(spec.get("base"), ("#8b959c", .5, 0, {}))
        c, ro, me, ex = spec.get("c", b[0]), float(spec.get("rough", b[1])), float(spec.get("metal", b[2])), dict(b[3], **{k: spec[k] for k in ("glow", "clear", "c2", "bump", "hard", "scale") if k in spec})
    else:
        c, ro, me, ex = (spec if str(spec).startswith("#") else "#8b959c"), .5, 0, {}
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    p = N("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = col(c); p.inputs["Roughness"].default_value = ro; p.inputs["Metallic"].default_value = me
    if ro < .45 and not me:
        p.inputs["Coat Weight"].default_value = .3
    if ex.get("glow"):
        p.inputs["Emission Color"].default_value = col(c); p.inputs["Emission Strength"].default_value = float(ex["glow"])
    if ex.get("c2") or ex.get("bump"):
        tc = N("ShaderNodeTexCoord")
        if ex.get("c2"):
            n, r = N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB")
            n.inputs["Scale"].default_value = float(ex.get("scale", 2.2)); n.inputs["Detail"].default_value = 7; L(tc.outputs["Object"], n.inputs["Vector"])
            e = r.color_ramp.elements
            e[0].position, e[1].position, e[0].color, e[1].color = .5 if ex.get("hard") else .36, .515 if ex.get("hard") else .64, col(ex["c2"]), col(c)
            L(n.outputs["Fac"], r.inputs[0]); L(r.outputs[0], p.inputs["Base Color"])
        if ex.get("bump"):
            n, b = N("ShaderNodeTexNoise"), N("ShaderNodeBump")
            n.inputs["Scale"].default_value = 11; n.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], n.inputs["Vector"])
            b.inputs["Strength"].default_value = float(ex["bump"]); b.inputs["Distance"].default_value = .04
            L(n.outputs["Fac"], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    sh = p.outputs[0]
    if ex.get("clear"):
        t, mx, lw = N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeLayerWeight")
        lw.inputs[0].default_value = .35
        a = N("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = float(ex["clear"]); a.inputs[2].default_value = 1 - float(ex["clear"])
        L(lw.outputs["Facing"], a.inputs[0]); L(a.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(sh, mx.inputs[2])
        sh = mx.outputs[0]
        m.surface_render_method = "BLENDED"
    _mat[key] = finish_mat(m, sh)
    return m


# ---------------------------------------------------------------- diely -> sieť
def V3(v, d=(0, 0, 0)):
    return [float(x) for x in v] if isinstance(v, (list, tuple)) and len(v) == 3 else list(d)


def grid_faces(n, m, wrap=True):
    """Plášť z n prierezov po m bodov."""
    return [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m if wrap else m - 1)]


def curve(P, n):
    """Hladká krivka cez body."""
    P = np.array(P, float)
    if len(P) < 3:
        return P[0] + (P[-1] - P[0]) * np.linspace(0, 1, n)[:, None]
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for u in np.linspace(0, len(P) - 1, n):
        i = min(int(u), len(P) - 2)
        t = u - i
        a, b, c, d = Q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def sweep(P, r0, r1=None, seg=10):
    """Trubica okolo krivky."""
    P = np.asarray(P, float)
    r1 = r0 if r1 is None else r1
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0])
    V = []
    for i, (p, t) in enumerate(zip(P, T)):
        a = np.cross(t, up); a /= np.linalg.norm(a) + 1e-9
        b = np.cross(t, a)
        up = -b if np.dot(-b, up) > 0 else b
        r = r0 + (r1 - r0) * i / max(1, len(P) - 1)
        V += [p + r * (a * math.cos(k * TAU / seg) + b * math.sin(k * TAU / seg)) for k in range(seg)]
    n = len(P)
    F = grid_faces(n, seg) + [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]
    return np.array(V), F


def part_mesh(q):
    """Jeden diel -> (vrcholy, plochy)."""
    k = q.get("s", "box")
    if k == "box":
        sx, sy, sz = V3(q.get("size"), (1, 1, 1))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        tp = q.get("taper") or [1, 1]
        tp = [tp, tp] if isinstance(tp, (int, float)) else tp
        for v in bm.verts:
            f = (tp[0], tp[1]) if v.co.z > 0 else (1, 1)
            v.co = Vector((v.co.x * sx * f[0], v.co.y * sy * f[1], v.co.z * sz))
        b = min(float(q.get("bevel", .06 * min(sx, sy, sz))), .45 * min(sx, sy, sz) * min(1, *tp))
        if b > .001:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect="EDGES", profile=.5)
        bm.verts.index_update()
        r = np.array([v.co[:] for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        return r
    if k == "ball":
        sx, sy, sz = V3(q.get("size"), (1, 1, 1))
        n, m = 18, 28
        secs = [(math.sin(math.pi * (i + .02) / (n - .96)), -math.cos(math.pi * (i + .02) / (n - .96))) for i in range(n)]
        V = np.array([(r * math.cos(j * TAU / m) * sx / 2, r * math.sin(j * TAU / m) * sy / 2, z * sz / 2) for r, z in secs for j in range(m)])
        return V, grid_faces(n, m) + [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    if k in ("cyl", "lathe"):
        m = int(cl(int(q.get("seg", 36)), 3, 64))
        if k == "cyl":
            r, r2, h = float(q.get("r", .5)), float(q.get("r2", q.get("r", .5))), float(q.get("h", 1))
            b = min(.04 * h, .12 * max(r, r2))
            pr = [(max(r - b, .001), -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (max(r2 - b, .001), h / 2)]
        else:
            pr = [(max(.001, float(a)), float(z)) for a, z in q["prof"]]
        V = np.array([(r * math.cos(j * TAU / m), r * math.sin(j * TAU / m), z) for r, z in pr for j in range(m)])
        n = len(pr)
        F = grid_faces(n, m)
        if not q.get("open"):
            F += [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
        return V, F
    if k == "ring":
        a, b = float(q.get("R", .5)), float(q.get("r", .08))
        n, m = 36, 12
        V = np.array([((a + b * math.cos(j * TAU / m)) * math.cos(i * TAU / n), (a + b * math.cos(j * TAU / m)) * math.sin(i * TAU / n), b * math.sin(j * TAU / m)) for i in range(n) for j in range(m)])
        return V, [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    if k == "tube":
        P = q["pts"]
        return sweep(curve(P, max(2, 8 * (len(P) - 1)) if len(P) > 2 else 2), float(q.get("r", .05)), q.get("r2"), 12)
    if k == "loft":   # prierezy pozdĺž x: [x, polovica šírky, polovica výšky, stred z]
        sec = np.array([(list(map(float, c)) + [0, 0])[:4] for c in q["secs"]])
        n, m, sq = max(16, 6 * len(sec)), 28, float(q.get("sq", 2))
        C = curve(sec, n)
        V = []
        for x, w, h, z in C:
            for j in range(m):
                c, s = math.cos(j * TAU / m), math.sin(j * TAU / m)
                V.append((x, max(w, .004) * math.copysign(abs(c) ** (2 / sq), c), z + max(h, .004) * math.copysign(abs(s) ** (2 / sq), s)))
        return np.array(V), grid_faces(n, m) + [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    if k == "plate":   # obrys v rovine x,z s hrúbkou v y (plutvy, listy, vlajky)
        P = [(float(a), float(b)) for a, b in q["pts"]]
        if len(P) > 3 and q.get("round", 1):
            C = curve([(a, b, 0) for a, b in P + P[:1]], 6 * len(P))[:-1]
            P = [(a, b) for a, b, _ in C]
        h, n = float(q.get("thick", .06)) / 2, len(P)
        cx, cz = np.mean(P, axis=0)
        V = [(a, y, b) for y in (-h * .4, h * .4) for a, b in P] + [(cx + (a - cx) * .9, y, cz + (b - cz) * .9) for y in (-h, h) for a, b in P]
        F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        F += [(2 * n + i, 2 * n + (i + 1) % n, (i + 1) % n, i) for i in range(n)] + [(n + i, n + (i + 1) % n, 3 * n + (i + 1) % n, 3 * n + i) for i in range(n)]
        return np.array(V), F + [tuple(range(2 * n, 3 * n))[::-1], tuple(range(3 * n, 4 * n))]
    if k == "lump":   # skala, ľad, kopa: guľa s hrboľmi; facet = hranatá
        sx, sy, sz = V3(q.get("size"), (1, 1, 1))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3 if q.get("facet") else 5, radius=1)
        sd, am = float(q.get("seed", 1)) * 7.3, float(q.get("rough", .5))
        for v in bm.verts:
            u = v.co.copy()
            f = 1 + am * noise.noise(u * 1.1 + Vector((sd, 0, 0))) + am * .35 * noise.noise(u * 2.9 + Vector((0, sd, 0))) + am * .12 * noise.noise(u * 8 + Vector((0, 0, sd)))
            v.co = Vector((u.x * f * sx / 2, u.y * f * sy / 2, u.z * f * sz / 2))
        bm.verts.index_update()
        r = np.array([v.co[:] for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        return r
    raise ValueError("neznámy tvar " + str(k))


_thing, THINGS = {}, {}


def bake(parts):
    """Diely -> jedna sieť na materiálové skupiny; diely so „spin“ ostanú samostatné (vrtuľa, koleso)."""
    V, F, M, mats, solo, sm = [], [], [], [], [], []
    off = 0

    def add(v, f, mi):
        nonlocal off
        V.append(v); F.extend(tuple(i + off for i in q) for q in f); M.extend([mi] * len(f)); off += len(v)

    for q in parts:
        v, f = part_mesh(q)
        mk = q.get("mat", "grey")
        if mk not in mats:
            mats.append(mk)
        base = np.array(Euler([math.radians(a) for a in V3(q.get("rot"))]).to_matrix()) if q.get("rot") else np.eye(3)
        at, st = np.array(V3(q.get("at"))), np.array(V3(q.get("step")))
        v = v @ base.T
        if q.get("spin"):
            solo.append((v, f, mk, at, q["spin"]))
            continue
        for i in range(int(cl(int(q.get("n", 1)), 1, 80))):
            w = v + at + st * i
            if q.get("around"):
                a = TAU * i / int(q["n"]) if int(q.get("n", 1)) > 1 else 0
                c, s = math.cos(a), math.sin(a)
                w = w @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
            add(w, f, mats.index(mk))
            if q.get("mirror"):
                add(w * np.array([1, -1, 1]), [t[::-1] for t in f], mats.index(mk))
    if not V:
        V, F = [np.zeros((1, 3))], []
    return np.vstack(V), F, M, mats, solo


def to_mesh(V, F, M, mats, flat=False):
    me = bpy.data.meshes.new("x")
    me.from_pydata(V.tolist(), [], F)
    for m in mats:
        me.materials.append(mat(m))
    if F:
        me.polygons.foreach_set("material_index", M)
        me.polygons.foreach_set("use_smooth", [not flat] * len(F))
        me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if not flat:
            me.set_sharp_from_angle(angle=math.radians(38))
    return me


def loose(parts):
    """Diely, ktoré sa nedotýkajú zvyšku veci (oko vedľa hlavy, visiaca noha). Vráti ich poradia od 1."""
    pc = []   # (poradie dielu, vrcholy, strom)
    for k, q in enumerate(parts):
        for i in range(int(cl(int(q.get("n", 1)), 1, 12))):
            one = dict(q, at=list(np.array(V3(q.get("at"))) + np.array(V3(q.get("step"))) * i), n=1, spin=None, mirror=None)
            V, F, *_ = bake([one])
            if q.get("around") and i:
                a = TAU * i / int(q["n"]); c, s = math.cos(a), math.sin(a)
                V = V @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
            for W in [V] + ([V * np.array([1, -1, 1])] if q.get("mirror") else []):
                pc.append((k, W, BVHTree.FromPolygons(W.tolist(), F)))
    big = max(float(np.ptp(np.vstack([w for _, w, _ in pc]), axis=0).max()), 1e-6)

    def touch(a, b):
        (_, V, T), (_, W, U) = a, b
        la, ha, lb, hb = V.min(0), V.max(0), W.min(0), W.max(0)
        if (la > hb + .035 * big).any() or (lb > ha + .035 * big).any():
            return False
        if T.overlap(U) or ((la >= lb).all() and (ha <= hb).all()) or ((lb >= la).all() and (hb <= ha).all()):
            return True
        return any((U.find_nearest(Vector(v), .035 * big)[0] is not None) for v in V[::max(1, len(V) // 60)])
    seen = [0]
    left = set(range(1, len(pc)))
    for i in seen:
        for j in [j for j in left if touch(pc[i], pc[j])]:
            seen.append(j); left.discard(j)
    if len(left) > len(pc) / 2:   # prvý diel je sám odtrhnutý: zle je menšia časť
        left = set(seen)
    return sorted({pc[j][0] + 1 for j in left})


def thing_data(name):
    if name not in _thing:
        sp = THINGS[name]
        if sp.get("model"):   # voľný model zvonku (tools/modely3d.py); mid = stred tela v z = 0 (plávajúce zvieratá), draft posúva ponor
            z = np.load(Path(__file__).parent / "models" / f"{sp['model']}.npz")
            V, F, M, solo = z["v"].astype(float), [tuple(map(int, f)) for f in z["f"]], [int(i) for i in z["m"]], []
            mats = [{"c": str(c), "rough": .55} for c in z["p"]]
            if sp.get("glow"):   # farby, ktoré svietia (lampa čerta morského)
                mats = [dict(m, glow=7) if m["c"] in sp["glow"] else m for m in mats]
            if sp.get("glowall"):
                mats = [{"c": "#6dffb0", "glow": float(sp["glowall"]), "rough": .4} for _ in mats]
            if sp.get("mid"):
                V = V - [0, 0, (V[:, 2].min() + V[:, 2].max()) / 2]
        else:
            V, F, M, mats, solo = bake(sp["parts"])
        allv = np.vstack([V] + [s[0] + s[3] for s in solo]) if solo else V
        _thing[name] = {"me": to_mesh(V, F, M, mats, sp.get("flat")), "V": V, "solo": [(to_mesh(v, f, [0] * len(f), [m]), at, sp_) for v, f, m, at, sp_ in solo],
                        "lo": allv.min(0), "hi": allv.max(0), "flex": float(sp.get("flex", 0)), "draft": float(sp.get("draft", 0)), "eye": eye_of(sp, V, F, M, mats)}
    return _thing[name]


def eye_of(sp, V, F, M, mats):
    """Stred a polomer oka na strane kamery (diely z materiálu eye), alebo None. Pri modeloch zvonku je zapísané v údajoch."""
    if sp.get("eye"):
        return sp["eye"]
    k = [i for i, m in enumerate(mats) if m == "eye"]
    P = np.array([V[j] for f, m in zip(F, M) if m in k for j in f]) if k else np.zeros((0, 3))
    if len(P) and P[:, 1].min() < -.01 and P[:, 1].max() > .01:
        P = P[P[:, 1] < 0]
    return None if not len(P) else [[float(x) for x in (P.min(0) + P.max(0)) / 2], float(np.ptp(P, axis=0).max() / 2)]


def info(name):
    """Rozmery veci pre hotové zábery (shots.py)."""
    d, sp = thing_data(name), THINGS[name]
    return {"lo": d["lo"].tolist(), "hi": d["hi"].tolist(), "flex": d["flex"], "real": sp.get("real"), "spots": {"eye": d["eye"]} if d["eye"] else {}, "go": sp.get("go")}


# ---------------------------------------------------------------- prostredia
WORLD, SETS, ANIM = {}, {}, {}
SKY = {   # hmla: farba, hustota; obloha dole/stred/hore; sila sveta z okolia, slnko (sila, farba, smer)
    "seabed": ("#0f6f93", .045, ("#0f6f93", "#2fb4d6", "#a5f0ff"), .85, 4.2, "#fff3d6", (.45, -.5)),
    "reef": ("#1593ad", .03, ("#1593ad", "#45c9dc", "#c6f8ff"), 1.0, 4.8, "#fff6dc", (.35, -.35)),
    "deep": ("#0f6496", .02, ("#0b5284", "#1c8fc4", "#a5eaff"), 1.7, 5.2, "#dff6ff", (.3, -.4)),
    "abyss": ("#0d4a6d", .035, ("#0d4a6d", "#146c94", "#3aa0c0"), 1.4, 3.4, "#b9e6ff", (.4, -.6)),
    "surface": ("#8fd0f0", .0022, ("#a9dcf5", "#4fa9e6", "#1b66b8"), .75, 3.6, "#fff3d6", (.75, -.6)),
    "sunset": ("#ff9d5c", .0022, ("#ffb066", "#ff7f50", "#4a5fae"), .7, 3.4, "#ffc27a", (1.15, -.8)),
    "storm": ("#6f8c9c", .007, ("#86a4b4", "#5b7a8c", "#33505f"), 1.05, 3.0, "#e2ecf2", (.5, -.4)),
    "ice": ("#b5dcf2", .003, ("#bfe3f6", "#69b6ea", "#1f6fc0"), .7, 2.6, "#fff6e2", (.9, -.6)),
    "beach": ("#9ed6f2", .002, ("#aee0f7", "#55afe9", "#1c6cbf"), .7, 3.2, "#fff1d0", (.7, -.6)),
    "land": ("#a0d6f2", .0025, ("#aedff7", "#55afe9", "#1c6cbf"), .7, 3.2, "#fff1d0", (.7, -.6)),
    "studio": ("#ffffff", 0, ("#ffffff", "#ffffff", "#ffffff"), .8, 3.0, "#fff4e2", (.55, -.6)),
    "space": ("#000005", 0, ("#0a0f22", "#101a38", "#0a0f22"), 1.6, 4.2, "#ffffff", (.9, -.9))}
WATER = ("surface", "sunset", "storm")
UNDER = ("seabed", "reef", "deep", "abyss")


def warp(n, reach, p=1.9):
    a = np.linspace(-1, 1, n)
    x = np.sign(a) * np.abs(a) ** p * reach
    return np.meshgrid(x, x, indexing="ij")


def sheet(name, X, Y, Z, m):
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(X.size).reshape(X.shape)
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], F.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.materials.append(m)
    o = link(bpy.data.objects.new(name, me))
    return o, me, v


def wave(x, y, t, big=1.):
    return big * (.30 * np.sin(x * .42 + y * .2 + t * 1.2) + .18 * np.sin(-x * .35 + y * .7 + t * 1.6) + .08 * np.sin(x * 1.3 + y * 1.1 - t * 2.1))


def sea_mat():
    m = bpy.data.materials.new("sea"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    p, g, n, b = N("ShaderNodeBsdfPrincipled"), N("ShaderNodeNewGeometry"), N("ShaderNodeTexNoise"), N("ShaderNodeBump")
    p.inputs["Roughness"].default_value = .14
    n.inputs["Scale"].default_value = 1.4; n.inputs["Detail"].default_value = 7; L(g.outputs["Position"], n.inputs["Vector"])
    b.inputs["Strength"].default_value = .55; b.inputs["Distance"].default_value = .25; L(n.outputs["Fac"], b.inputs["Height"]); L(b.outputs[0], p.inputs["Normal"])
    s, a, r = N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeValToRGB")
    L(g.outputs["Position"], s.inputs[0]); a.operation = "MULTIPLY_ADD"; L(s.outputs[2], a.inputs[0]); a.inputs[1].default_value = .4; a.inputs[2].default_value = .4
    e = r.color_ramp.elements
    e[0].color, e[1].color = col("#07476a"), col("#46b3c9")
    e[0].position, e[1].position = .1, .95
    L(a.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs["Base Color"])
    ANIM["sea_ramp"] = e
    return finish_mat(m, p.outputs[0])


def sand_mat():
    """Dno s hrou svetla (kaustika)."""
    m = bpy.data.materials.new("bed"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    g, n, r, p = N("ShaderNodeNewGeometry"), N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB"), N("ShaderNodeBsdfPrincipled")
    n.inputs["Scale"].default_value = 1.3; n.inputs["Detail"].default_value = 8; L(g.outputs["Position"], n.inputs["Vector"])
    e = r.color_ramp.elements
    e[0].position, e[1].position, e[0].color, e[1].color = .35, .65, col("#b39a6b"), col("#e2cf9f")
    L(n.outputs["Fac"], r.inputs[0])
    v, wn, ad = N("ShaderNodeTexVoronoi"), N("ShaderNodeTexNoise"), N("ShaderNodeVectorMath")
    v.voronoi_dimensions, v.feature = "4D", "SMOOTH_F1"; v.inputs["Scale"].default_value = 1.1; ANIM["caus"] = v.inputs["W"]
    wn.inputs["Scale"].default_value = 1.2; L(g.outputs["Position"], wn.inputs["Vector"]); L(g.outputs["Position"], ad.inputs[0]); L(wn.outputs["Color"], ad.inputs[1]); L(ad.outputs[0], v.inputs["Vector"])
    pw, ma, sc = N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeVectorMath")
    pw.operation, ma.operation, sc.operation = "POWER", "MULTIPLY_ADD", "SCALE"
    L(v.outputs["Distance"], pw.inputs[0]); pw.inputs[1].default_value = 3.2; L(pw.outputs[0], ma.inputs[0]); ma.inputs[1].default_value = 2.6; ma.inputs[2].default_value = .62
    ANIM["caus_amp"] = ma.inputs[1]
    L(r.outputs[0], sc.inputs[0]); L(ma.outputs[0], sc.inputs["Scale"]); L(sc.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .95
    n2, bp = N("ShaderNodeTexNoise"), N("ShaderNodeBump")
    n2.inputs["Scale"].default_value = 22; n2.inputs["Detail"].default_value = 6; L(g.outputs["Position"], n2.inputs["Vector"]); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .03
    L(n2.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], p.inputs["Normal"])
    return finish_mat(m, p.outputs[0])


def glow_mat(kind):
    """puff = mäkký oblak (farba z objektu, R = krytie), shaft = pás svetla."""
    m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    t, e = N("ShaderNodeBsdfTransparent"), N("ShaderNodeEmission")
    if kind == "shaft":
        tc, s, pp, a, b, ad = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeMath"), N("ShaderNodeAddShader")
        pp.operation, a.operation, b.operation = "PINGPONG", "MULTIPLY", "MULTIPLY"
        L(tc.outputs["UV"], s.inputs[0]); L(s.outputs[0], pp.inputs[0]); pp.inputs[1].default_value = .5; L(pp.outputs[0], a.inputs[0]); L(s.outputs[1], a.inputs[1]); L(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = .5
        e.inputs[0].default_value = col("#bff6ff"); L(b.outputs[0], e.inputs[1]); L(e.outputs[0], ad.inputs[0]); L(t.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
    else:
        lw, inv, pw, oi, g, nn, m1, m2 = (N("ShaderNode" + x) for x in ("LayerWeight", "Math", "Math", "ObjectInfo", "NewGeometry", "TexNoise", "Math", "Math"))
        inv.operation, pw.operation, m1.operation, m2.operation = "SUBTRACT", "POWER", "MULTIPLY", "MULTIPLY"
        lw.inputs[0].default_value = .5; inv.inputs[0].default_value = 1; L(lw.outputs["Facing"], inv.inputs[1]); L(inv.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 2.4
        nn.inputs["Scale"].default_value = 3.2; nn.inputs["Detail"].default_value = 5; L(g.outputs["Position"], nn.inputs["Vector"])
        L(pw.outputs[0], m1.inputs[0]); L(oi.outputs["Alpha"], m1.inputs[1]); L(m1.outputs[0], m2.inputs[0]); L(nn.outputs["Fac"], m2.inputs[1])
        d, mxe, mx = N("ShaderNodeBsdfDiffuse"), N("ShaderNodeMixShader"), N("ShaderNodeMixShader")
        L(oi.outputs["Color"], d.inputs[0]); L(oi.outputs["Color"], e.inputs[0]); e.inputs[1].default_value = .8; mxe.inputs[0].default_value = .5; L(d.outputs[0], mxe.inputs[1]); L(e.outputs[0], mxe.inputs[2])
        L(m2.outputs[0], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(mxe.outputs[0], mx.inputs[2]); sh = mx.outputs[0]
    m.surface_render_method = "BLENDED"
    return finish_mat(m, sh, False)


def sun_light(t, loc, e, c, size=1.):
    l = bpy.data.lights.new("l", t)
    l.energy, l.color = e, col(c)[:3]
    if t == "AREA":
        l.size = size
    else:
        l.angle = .12
    o = link(bpy.data.objects.new("l", l))
    o.location = loc
    if t == "AREA":
        o.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def bed_z(x, y):
    return .035 * math.sin(x * 5 + 1.3 * math.sin(y * .9)) + .1 * noise.noise(Vector((x * .35, y * .35, 3))) - .02


def shore(x):
    """Zvlnený okraj pláže."""
    return .9 * np.sin(x * .23) + .45 * np.sin(x * .61 + 1.3)


def build_set(kind):
    """Objekty prostredia (postavia sa raz, keď ich prvý záber potrebuje)."""
    if kind in SETS:
        return SETS[kind]
    o = []
    rnd = random.Random(4)
    if kind == "bed":
        X, Y = warp(240, 45, 2.1)
        Z = np.array([[bed_z(x, y) + 1.6 * max(0, noise.noise(Vector((x * .09, y * .09, 9))) - .05) * cl((math.hypot(x, y) - 7) / 8) for y in Y[0]] for x in X[:, 0]])
        o.append(sheet("bed", X, Y, Z, sand_mat())[0])
        rk = [to_mesh(*bake([{"s": "lump", "size": [1, 1.2, .7], "seed": i, "mat": "rock"}])[:4]) for i in range(4)]
        for i in range(30):
            a, d = rnd.uniform(0, TAU), rnd.uniform(9, 26)
            r = link(bpy.data.objects.new("rk", rk[i % 4]))
            x, y, s = d * math.cos(a), d * math.sin(a), rnd.uniform(.3, 2.2)
            r.location, r.scale, r.rotation_euler = (x, y, bed_z(x, y) + s * .1), (s,) * 3, (0, 0, a * 3)
            o.append(r)
    elif kind == "reefset":
        kinds = [k for k in ("coral_branch", "coral_ball", "seaweed") if k in THINGS]
        for i in range(34):
            a, d, k = rnd.uniform(0, TAU), rnd.uniform(6, 20), kinds[i % len(kinds)]
            r = link(bpy.data.objects.new("co", thing_data(k)["me"]))
            r.location, r.scale, r.rotation_euler = (d * math.cos(a), d * math.sin(a), 0), (rnd.uniform(.8, 2),) * 3, (0, 0, a * 5)
            o.append(r)
    elif kind == "motes":
        sm = to_mesh(*bake([{"s": "ball", "size": [.02, .02, .02], "mat": {"c": "#dff8ff", "glow": 1.2}}])[:4])
        for _ in range(150):
            r = link(bpy.data.objects.new("sp", sm))
            r["p"] = (rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))
            o.append(r)
    elif kind == "shafts":
        m = glow_mat("shaft")
        me = bpy.data.meshes.new("sh")
        me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[i].uv = c
        me.materials.append(m)
        for k in range(7):
            r = link(bpy.data.objects.new("sh", me))
            r.scale, r.location, r.rotation_euler, r.visible_shadow = (rnd.uniform(.8, 2.6), 34, 1), (-15 + k * 5, rnd.uniform(15, 20), 15), (math.pi / 2, .28, 0), False
            r["x"] = r.location.x
            o.append(r)
    elif kind == "sea":
        X, Y = warp(230, 170, 2.1)
        ob, me, v = sheet("sea", X, Y, X * 0, sea_mat())
        ANIM["sea"] = (me, v, X, Y)
        o.append(ob)
    elif kind in ("sandland", "iceland", "grassland"):
        X, Y = warp(170, 160, 2.2)
        amp = {"sandland": .5, "iceland": .7, "grassland": 1.}[kind]
        Z = np.array([[amp * noise.noise(Vector((x * .12, y * .12, 5))) * cl((math.hypot(x, y) - 5) / 9) + 6 * amp * max(0, noise.noise(Vector((x * .03, y * .03, 8)))) * cl((math.hypot(x, y) - 22) / 30) for y in Y[0]] for x in X[:, 0]])
        if kind == "sandland":   # pláž: piesok klesá do mora, ktoré sa začína asi pri y=6
            sh = 4 + shore(X)
            Z = np.where(Y > sh, np.minimum(Z, .1 * Z * np.clip((sh + 3 - Y) / 3, 0, 1) - .06 * (Y - sh)), Z)
            x = np.linspace(-60, 60, 400)
            for a, b, h in ((1.55, 2.05, .012), (2.7, 2.85, .02), (4.3, 4.42, .02)):   # pena na okraji a dva hrebienky vĺn
                y = 4 + shore(x)
                wob = .16 * np.sin(x * 2.3) + .1 * np.sin(x * 5.1 + 1)
                o.append(sheet("pena", np.stack([x, x], 1), np.stack([y + a + wob, y + b + wob * .5], 1), np.full((400, 2), -.11 + h), mat({"c": "#f4fbff", "rough": .9}))[0])
        o.append(sheet(kind, X, Y, Z, mat({"sandland": "sand", "iceland": "snow", "grassland": {"c": "#6cbf45", "c2": "#3f9a34", "rough": .95, "bump": .5}}[kind]))[0])
    elif kind == "farsea":
        X, Y = warp(60, 160, 1.)
        ob = sheet("farsea", X, Y + 164.5, X * 0 - .11, mat({"c": "#2c94b8", "rough": .15, "c2": "#1c7aa0"}))[0]
        o.append(ob)
    elif kind == "backdrop":
        m = bpy.data.materials.new("bd"); m.use_nodes = True
        nt = m.node_tree
        p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Roughness"].default_value = .75
        ANIM["backdrop"] = p.inputs["Base Color"]
        P = [(y, 0) for y in np.linspace(-60, 26, 8)] + [(26 + 12 * math.sin(a), 12 - 12 * math.cos(a)) for a in np.linspace(.15, math.pi / 2, 12)] + [(38, 60)]
        V = [(x, y, z) for y, z in P for x in (-90, 90)]
        me = bpy.data.meshes.new("bd")
        me.from_pydata(V, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)])
        me.polygons.foreach_set("use_smooth", [True] * (len(P) - 1)); me.materials.append(m)
        o.append(link(bpy.data.objects.new("bd", me)))
    elif kind == "stars":
        sm = to_mesh(*bake([{"s": "ball", "size": [.3, .3, .3], "mat": {"c": "#ffffff", "glow": 6}}])[:4])
        for _ in range(260):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * 140
            r = link(bpy.data.objects.new("st", sm)); r.location = d; r.scale = (rnd.uniform(.4, 1.5),) * 3
            o.append(r)
    SETS[kind] = o
    return o


PLACE_SETS = {"seabed": ("bed", "motes", "shafts"), "reef": ("bed", "reefset", "motes", "shafts"), "deep": ("motes", "shafts"), "abyss": ("bed", "motes"), "surface": ("sea",), "sunset": ("sea",), "storm": ("sea",),
              "ice": ("iceland",), "beach": ("sandland", "farsea"), "land": ("grassland",), "studio": ("backdrop",), "space": ("stars",)}


def world():
    global S, R
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    R = S.render
    R.engine = "BLENDER_EEVEE"
    R.resolution_x, R.resolution_y, R.resolution_percentage = 720, 1280, 100
    R.image_settings.file_format, R.image_settings.quality = "JPEG", 95
    R.use_motion_blur = False
    S.eevee.use_raytracing = True
    S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure = "AgX", "AgX - Punchy", .35
    fog_group()
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None) or nt.nodes.new("ShaderNodeBackground")
    if not any(n.type == "OUTPUT_WORLD" for n in nt.nodes):
        nt.links.new(bg.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
    tc, sx, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[2], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[1].position = .03, .95
    e.new(.4)
    WORLD.update(ramp=e, power=bg.inputs[1], sun=sun_light("SUN", (0, 0, 9), 4, "#ffffff"), key=sun_light("AREA", (-6, -7, 8), 0, "#fff1dc", 5), rim=sun_light("AREA", (6, 7, 6), 0, "#9fe0ff", 4))
    for k in ("key", "rim"):   # tiene pomocných svetiel nevidno, no stoja tretinu času vykresľovania
        WORLD[k].data.use_shadow = False
    c = bpy.data.cameras.new("c")
    c.sensor_fit, c.clip_end, c.clip_start = "VERTICAL", 400, .02
    WORLD["cam"] = link(bpy.data.objects.new("c", c))
    S.camera = WORLD["cam"]
    WORLD["puff"] = glow_mat("puff")


def set_place(sh):
    p = sh["place"]
    fogc, dens, sky, power, sun, sc, rot = SKY[p]
    if p == "studio":
        c = sh.get("col") or "#3fa7d6"
        sky = (c, c, "#ffffff")
    FOG["dens"].default_value, FOG["col"].default_value, FOG["pow"].default_value = -dens, col(fogc), .8 if p in UNDER else 1.
    if p in UNDER or p == "space":
        S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure = "AgX", "AgX - Punchy", .5
    else:   # denné svetlo: tento prevod nechá farby sýte
        S.view_settings.view_transform, S.view_settings.look, S.view_settings.exposure = "Khronos PBR Neutral", "None", 0
    e = WORLD["ramp"]
    for i, k in ((0, 0), (1, 1), (2, 2)):
        e[i].color = col(sky[k])
    dark = float(sh.get("dark") or 0)   # tma v hĺbke: slabé okolie a úzky lúč na hrdinu
    if dark:
        for q in (e[0], e[1], e[2]):
            q.color = [x * dark * .5 for x in list(q.color)[:3]] + [1]
        FOG["col"].default_value = [x * dark * .5 for x in list(FOG["col"].default_value)[:3]] + [1]
        power, sun = power * .8, sun * 1.6
    WORLD["power"].default_value = power
    WORLD["dark"] = dark
    s = WORLD["sun"]
    s.data.energy, s.data.color, s.rotation_euler = sun, col(sc)[:3], (rot[0], rot[1], 0)
    WORLD["rim"].data.energy = 0 if p in ("studio", "space") else 0
    use = PLACE_SETS[p]
    for k in use:
        build_set(k)
    for k, obs in SETS.items():
        for o in obs:
            o.hide_render = bool(k not in use or k == "shafts" and sh.get("dark"))
    if "caus" in ANIM:
        ANIM["caus_amp"].default_value = .8 if p == "abyss" else 2.6
    if "backdrop" in ANIM:
        ANIM["backdrop"].default_value = col(sh.get("col") or "#3fa7d6")
    if "sea_ramp" in ANIM:
        a, b = {"storm": ("#21404d", "#7fa3ab"), "sunset": ("#1c3f6b", "#e08a6a")}.get(p, ("#07476a", "#46b3c9"))
        ANIM["sea_ramp"][0].color, ANIM["sea_ramp"][1].color = col(a), col(b)


# ---------------------------------------------------------------- veci v zábere
GROUND = ("seabed", "reef", "abyss", "beach", "land", "studio")


class Actor:
    """Vec v zábere: poloha, otočenie a veľkosť v čase (funkcia času, nič sa nepamätá)."""

    def __init__(self, it, k):
        self.it, self.id = it, str(it.get("id") or it["t"])
        d = thing_data(it["t"])
        self.d, self.flex = d, d["flex"]
        self.rt = link(bpy.data.objects.new("a", None))
        self.obs, self.solo = [], []
        n = int(cl(int(it.get("n", 1)), 1, 40))
        gap, rnd = V3(it.get("gap"), (d["hi"][0] - d["lo"][0]) * np.array((1.3, 0, 0))), random.Random(k + 3)
        for i in range(n):
            me = d["me"].copy() if self.flex and n <= 12 else d["me"]
            o = link(bpy.data.objects.new("o", me))
            o.parent = self.rt
            j = (i - (n - 1) / 2)
            if it.get("swarm"):   # húf: náhodne rozhodené
                q = float(it["swarm"])
                big = float((d["hi"] - d["lo"]).max())
                for w in range(60):   # veci v húfe sa nedotýkajú; keď sa nezmestia, húf sa rozšíri
                    q *= 1.03
                    v = Vector((rnd.uniform(-q, q), rnd.uniform(-q, q) * .7, rnd.uniform(-q, q) * .6))
                    if all((v - x.location).length > big * .95 for x, _, _ in self.obs):
                        break
                o.location = v
                if not self.flex:
                    o.rotation_euler = (rnd.uniform(-.5, .5), rnd.uniform(-.5, .5), rnd.uniform(0, TAU))
                o.scale = (rnd.uniform(.75, 1.2),) * 3
            else:
                o.location = [j * g for g in gap]
            o.visible_shadow = not it.get("noshadow")   # nesmie zatieniť vec, s ktorou sa porovnáva
            self.obs.append((o, me, rnd.uniform(0, 6)))
            for me2, at, sp in d["solo"]:
                q = link(bpy.data.objects.new("s", me2)); q.parent = o; q.location = at
                self.solo.append((q, sp))
        ex = np.array([(o.location + Vector(c)) for o, _, _ in self.obs for c in (d["lo"], d["hi"])])
        self.lo, self.hi = ex.min(0), ex.max(0)
        self.keys = sorted(it.get("go") or [], key=lambda g: g["at"])

    def base(self, t):
        p, r, z = np.array(V3(self.it.get("at"))), np.array(self.rot(self.it.get("rot"))), float(self.it.get("size", 1))
        for g in self.keys:
            f = EASE.get(g.get("ease"), ss)((t - g["at"]) / max(.04, float(g.get("d", .8))))
            if t < g["at"]:
                break
            if g.get("to") is not None:
                p = p + (np.array(V3(g["to"])) - p) * f
            if g.get("rot") is not None:
                r = r + (np.array(self.rot(g["rot"])) - r) * f
            if g.get("size") is not None:
                z = z + (float(g["size"]) - z) * f
        return p, r, z

    @staticmethod
    def rot(v):
        return [0, 0, float(v)] if isinstance(v, (int, float)) else V3(v)

    def at(self, t, place):
        p, r, z = self.base(t)
        mv, h = self.it.get("mv"), max(.3, float(self.hi[2] - self.lo[2]) * z)
        lies = 0.
        if self.it.get("bury") and place not in WATER:   # zasypaná časť výšky (aj pri naklonenej veci)
            m = Euler([math.radians(x) for x in r]).to_matrix()
            zs = [(m @ Vector((x, y, q)))[2] * z for x in (self.lo[0], self.hi[0]) for y in (self.lo[1], self.hi[1]) for q in (self.lo[2], self.hi[2])]
            p = np.array([p[0], p[1], -min(zs) - cl(float(self.it["bury"]), 0, .8) * (max(zs) - min(zs))])
        if place in WATER and not self.flex and (self.d["draft"] or self.d["lo"][2] > -.06):   # plávajúca vec je kúsok ponorená a drží sa vlny, nevisí nad hladinou
            lies = ss((.6 * h - abs(p[2])) / (.35 * h))
            p = p - [0, 0, (self.d["draft"] * z or .28 * float(self.d["hi"][2] - self.d["lo"][2]) * z) * lies]
        if lies and mv != "bob":
            p = p + [0, 0, cl(1.1 - .12 * h, .75, 1.) * lies * float(wave(p[0], p[1], t, 2.6 if place == "storm" else 1.))]
        elif place in WATER and mv in ("bob", None) and self.it.get("float", mv == "bob"):
            big = 2.6 if place == "storm" else 1.
            p = p + [0, 0, cl(1.1 - .12 * h, .75, 1.) * float(wave(p[0], p[1], t, big))]   # malá vec kopíruje vlnu, inak ju more zakryje
            r = r + [2.2 * big * math.sin(t * 1.1), 2.4 * big * math.sin(t * 1.3 + 1), 0]
        elif mv == "bob":
            p = p + [0, 0, .05 * h * math.sin(t * 1.9)]
        if self.flex and place in GROUND:   # plávajúce zviera nesmie byť zapustené v dne
            p = p + [0, 0, max(0., (.25 * h - float(self.lo[2]) * z) - p[2])]
        if mv == "swim":
            p = p + [0, 0, .04 * h * math.sin(t * 1.7)]
            r = r + [2 * math.sin(t * 1.3), 1.5 * math.sin(t * 1.6), 2.5 * math.sin(t * 1.9)]
        elif mv == "sway":
            r = r + [3 * math.sin(t * 1.4), 4 * math.sin(t * 1.8), 0]
        elif mv == "spin":
            r = r + [0, 0, 70 * t]
        elif mv == "roll":
            r = r + [140 * t, 0, 0]
            c = Vector([float(x) for x in (self.lo + self.hi) / 2]) * z   # valí sa okolo svojho stredu, nie cez zem
            a, b = (Euler([math.radians(x) for x in q]).to_matrix() @ c for q in (r - [140 * t, 0, 0], r))
            p = p + np.array(a - b)
        elif mv == "beat":   # tlkot srdca; rate = [údery za sekundu na začiatku, na konci], fáza je spojitá aj pri spomaľovaní
            q = self.it.get("rate") or 1.1
            a, b = (float(q[0]), float(q[-1])) if isinstance(q, (list, tuple)) else (float(q), float(q))
            T = max(.5, float(self.it.get("_d", 3)))
            u = (a * t + (b - a) * t * t / (2 * T)) % 1
            z = z * (1 + .2 * math.exp(-((u - .12) / .06) ** 2) + .11 * math.exp(-((u - .34) / .07) ** 2))
        elif mv == "shake":
            p = p + np.array([math.sin(t * 61), math.sin(t * 73 + 1), math.sin(t * 67 + 2)]) * .012 * h
        elif mv == "walk":   # chôdza: kolísanie a drobné poskoky
            p = p + [0, 0, .035 * h * abs(math.sin(t * 7))]
            r = r + [2.2 * math.sin(t * 7), 2.5 * math.sin(t * 7 + 1), 0]
        elif mv == "drift":
            p = p + [.25 * t, 0, .03 * h * math.sin(t * 1.2)]
        return p, r, z

    def seen(self, t):
        a, b = self.it.get("in"), self.it.get("out")
        return (a is None or t >= a) and (b is None or t < b)

    def pose(self, t, place, gt):
        p, r, z = self.at(t, place)
        pop = ss((t - self.it["in"]) / .16) if self.it.get("in") else 1
        self.rt.location, self.rt.rotation_euler, self.rt.scale = p, [math.radians(a) for a in r], (max(.001, z * pop),) * 3
        show = self.seen(t)
        for o, me, ph in self.obs:
            o.hide_render = bool(not show)
            if show and self.flex and me is not self.d["me"]:
                V = self.d["V"].copy()
                L = self.d["hi"][0] - self.d["lo"][0]
                f = cl(1) * ((self.d["hi"][0] - V[:, 0]) / L) ** 1.6
                axis = 2 if self.flex < 0 else 1   # záporná hodnota = chvost hore-dole (veľryba, delfín)
                V[:, axis] += abs(self.flex) * L * .12 * f * np.sin(V[:, 0] * 4.2 / L + gt * 6.5 / max(.8, L ** .5) + ph)
                me.vertices.foreach_set("co", V.ravel()); me.update()
        for q, sp in self.solo:
            q.hide_render = bool(not show)
            ax = {"x": 0, "y": 1, "z": 2}.get(str(sp[0]) if isinstance(sp, list) else "x", 0)
            e = [0, 0, 0]; e[ax] = TAU * float(sp[1] if isinstance(sp, list) else sp) * gt
            q.rotation_euler = e

    def box(self, t, place):
        p, r, z = self.at(t, place)
        M = Matrix.LocRotScale(Vector(p), Euler([math.radians(a) for a in r]), Vector((z,) * 3))
        return [M @ Vector((a, b, c)) for a in (self.lo[0], self.hi[0]) for b in (self.lo[1], self.hi[1]) for c in (self.lo[2], self.hi[2])]


class Rope:
    """Lano, kábel, reťaz: body sú súradnice, alebo ["id",dx,dy,dz] = bod na veci."""

    def __init__(self, it, k):
        self.it, self.id = it, str(it.get("id") or "rope%d" % k)
        self.r = float(it.get("r", .06))
        self.chain = it.get("mat") == "chain"
        self.keys = sorted(it.get("go") or [], key=lambda g: g["at"])
        self.pts = None
        if self.chain:
            lk = to_mesh(*bake([{"s": "ring", "R": 1, "r": .3, "mat": "rust"}])[:4])
            self.links = [link(bpy.data.objects.new("ln", lk)) for _ in range(90)]
        else:
            self.me = None
            self.o = link(bpy.data.objects.new("rp", bpy.data.meshes.new("rp")))

    def raw(self, P, t, sc):
        out = []
        for p in P:
            if isinstance(p[0], str):
                a = sc.actors.get(p[0])
                if a is None:
                    continue
                q, r, z = a.at(t, sc.place)
                out.append(Matrix.LocRotScale(Vector(q), Euler([math.radians(x) for x in r]), Vector((z,) * 3)) @ Vector([float(x) for x in (list(p[1:]) + [0, 0, 0])[:3]]))
            else:
                out.append(Vector([float(x) for x in p[:3]]))
        return np.array([list(v) for v in out])

    def points(self, t, sc):
        P = self.raw(self.it["rope"], t, sc)
        for g in self.keys:
            if t < g["at"]:
                break
            Q = self.raw(g["pts"], t, sc)
            if len(Q) == len(P):
                P = P + (Q - P) * EASE.get(g.get("ease"), ss)((t - g["at"]) / max(.04, float(g.get("d", .8))))
        return P

    def pose(self, t, sc, gt):
        a, b = self.it.get("in"), self.it.get("out")
        show = (a is None or t >= a) and (b is None or t < b)
        P = self.points(t, sc)
        self.pts = P
        if self.chain:
            C = curve(P, 200)
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
            st = max(self.r * 3.1, d[-1] / 89)
            for i, o in enumerate(self.links):
                s = i * st
                o.hide_render = bool(not show or s > d[-1])
                if not o.hide_render:
                    p = np.array([np.interp(s, d, C[:, j]) for j in range(3)]); q = np.array([np.interp(min(d[-1], s + .05), d, C[:, j]) - np.interp(max(0, s - .05), d, C[:, j]) for j in range(3)])
                    o.location, o.scale = p, (st * .72, st * .5, st * .6)
                    o.rotation_euler = (Vector(q).to_track_quat("X", "Z").to_matrix() @ Matrix.Rotation(math.pi / 2 * (i % 2), 3, "X")).to_euler()
            return
        self.o.hide_render = bool(not show)
        if show:
            V, F = sweep(curve(P, 70), self.r, self.it.get("r2"), 14)
            m = self.it.get("mat", "cable")
            if self.me is None:
                self.me = to_mesh(V, F, [0] * len(F), [m]); self.o.data = self.me
                if self.it.get("pulse"):   # svetelné impulzy (dáta v kábli)
                    pm = to_mesh(*bake([{"s": "ball", "size": [2.6, 2.16, 2.16], "mat": {"c": "#22b8ff", "glow": 1.6}}])[:4])
                    self.pl = [link(bpy.data.objects.new("pl", pm)) for _ in range(8)]
            else:
                self.me.vertices.foreach_set("co", V.ravel()); self.me.update()
        if self.it.get("pulse") and self.me is not None:
            C = curve(P, 200)
            for i, o in enumerate(self.pl):
                o.hide_render = bool(not show)
                u = ((i + gt * 1.3) % 8) / 8 * 198
                o.location, o.scale = C[int(u)], (self.r,) * 3
                o.rotation_euler = Vector(C[int(u) + 1] - C[int(u)]).to_track_quat("X", "Z").to_euler()

    def box(self, t, sc):
        P = self.points(t, sc)
        return [Vector((a, b, c)) for a in (P[:, 0].min(), P[:, 0].max()) for b in (P[:, 1].min(), P[:, 1].max()) for c in (P[:, 2].min(), P[:, 2].max())]


PEOPLE = ("person", "woman", "old_man", "sailor", "scientist", "worker", "baby")
WET = ("splash", "foam", "bubbles")


FXS = {   # počet, farba, smer (hore, do strán), pád, veľkosť, trvanie
    "dust": (22, "#cdb888", .5, 1.2, 0, .55, 2.6), "splash": (90, "#eafaff", 4.6, 1.7, 6., .032, 1.2), "bubbles": (40, "#e6fbff", 1.6, .4, 0, .09, 3.), "smoke": (20, "#5d646b", 1.3, .5, 0, .6, 3.2),
    "steam": (20, "#f6fbff", 1.4, .5, 0, .6, 3.), "sparks": (40, "#ffc24a", 2.6, 2.6, 5., .05, .9), "debris": (26, "#8b8378", 2.8, 2.2, 6., .16, 1.6), "ice_chips": (30, "#e6f7ff", 2.8, 2.4, 6., .2, 1.8), "foam": (24, "#ffffff", .06, 1.3, 0, .26, 2.), "ink": (18, "#0b0907", .5, .8, 0, .6, 4.)}


class Fx:
    def __init__(self, it, k):
        self.it = it
        n, c, *_ = FXS[it["fx"]]
        rnd = random.Random(k * 7 + 1)
        hard = it["fx"] in ("sparks", "debris", "ice_chips", "bubbles", "splash")
        if hard:
            sp = {"sparks": {"s": "ball", "size": [2, 2, 2], "mat": {"c": c, "glow": 9}}, "bubbles": {"s": "ball", "size": [2, 2, 2], "mat": {"c": c, "rough": .05, "clear": .8, "glow": .25}},
                  "splash": {"s": "ball", "size": [2, 2, 2.6], "mat": {"c": "#e6f7ff", "rough": .08, "clear": .55, "glow": .25}},   # kvapky
                  "debris": {"s": "lump", "facet": 1, "size": [2, 2, 1.6], "mat": it.get("mat", "rock")}, "ice_chips": {"s": "lump", "facet": 1, "size": [2, 2, 1.6], "mat": "ice"}}[it["fx"]]
        else:
            sp = {"s": "ball", "size": [2, 2, 2], "mat": "grey"}
        me = to_mesh(*bake([sp])[:4])
        if not hard:
            me.materials.clear(); me.materials.append(WORLD["puff"])
        self.hard, self.ps = hard, []
        for i in range(n):
            o = link(bpy.data.objects.new("fx", me)); o.visible_shadow = hard and it["fx"] != "bubbles"
            self.ps.append((o, rnd.uniform(0, TAU), rnd.uniform(.25, 1), rnd.uniform(.4, 1), rnd.uniform(.6, 1.35), rnd.random()))

    def pose(self, t, sc, gt):
        n, c, up, side, fall, size, life = FXS[self.it["fx"]]
        p = self.it.get("at")
        k, d, t0, loop = float(self.it.get("size", 1)), float(self.it.get("d", life)), float(self.it.get("t", 0) or 0), self.it.get("loop")
        trail = None
        if isinstance(p, str):
            trail = sc.actors.get(p)
            base = np.zeros(3)
        else:
            base = np.array(V3(p))
        off = np.array(V3(self.it.get("off")))
        cc = col(self.it.get("col") or c)
        for o, a, sd, uu, sz, ph in self.ps:
            age = ((t - t0) / d + ph) % 1 * d if loop else t - t0 - ph * .12 * d
            if t < t0 or age < 0 or age > d or (loop and t - t0 < age):
                o.hide_render = True
                continue
            if trail is not None:   # stopa za pohybujúcou sa vecou
                q, _, _ = trail.at(max(t - age, 0) if loop else t0, sc.place)
                base = q
            u = age / d
            e = 1 - math.exp(-age * 2.4)
            spread = side * sd * k * (e if not fall else age * .9)
            z = up * uu * k * (age * .55 if not fall else age) - fall * age * age / 2 * k ** .5 if fall else up * uu * k * age * .5
            pos = base + off + [math.cos(a) * spread, math.sin(a) * spread, z]
            al = (1 - u) ** .8 * min(1, age * 7)
            r = size * k * sz * ((1 - .5 * u) if self.hard else (.35 + 1.2 * e))
            floor = bed_z(pos[0], pos[1]) if sc.place in ("seabed", "abyss", "reef") else -9e9 if sc.place in ("deep", "space") else 0
            if self.hard and pos[2] < floor + r * .4 and fall:
                pos[2] = floor + r * .4
            o.hide_render = bool(al < .02)
            o.location, o.scale, o.rotation_euler = pos, (r,) * 3, (a * 3 + age * 3 * self.hard, a, 0)
            if self.it["fx"] == "foam":   # pena leží na hladine, nie je to obláčik
                o.scale, o.rotation_euler = (r, r, r * .15), (0, 0, a)
            o.color = cc[:3] + (al * float(self.it.get("a", 1)) * ({"foam": .45, "steam": .8}.get(self.it["fx"], 1.5)),)


class Shot:
    def __init__(self, sh, k):
        self.sh, self.place, self.a, self.b = sh, sh["place"], sh["a"], sh["b"]
        self.actors, self.ropes, self.fx, self.wide = {}, {}, [], None
        for i, it in enumerate(sh["do"]):
            if "rope" in it:
                r = Rope(it, i); self.ropes[r.id] = r
            elif "fx" in it:
                p = it.get("at")
                if it["fx"] in WET and (sh["place"] in ("land", "ice", "studio") or sh["place"] == "beach" and not (isinstance(p, list) and p[1] > 4)):   # na suchu nestrieka voda
                    if it["fx"] != "splash":
                        continue
                    it = dict(it, fx="dust", size=.4 * float(it.get("size", 1)))
                self.fx.append(Fx(it, i))
            else:
                a = Actor(dict(it, _d=self.b - self.a), i)
                while a.id in self.actors:
                    a.id += "_"
                self.actors[a.id] = a

    def objs(self):
        for a in self.actors.values():
            yield a.rt
            for o, *_ in a.obs:
                yield o
            for q, _ in a.solo:
                yield q
        for r in self.ropes.values():
            yield from (r.links if r.chain else [r.o] + list(getattr(r, "pl", [])))
        for f in self.fx:
            for o, *_ in f.ps:
                yield o

    def close(self):
        for o in list(self.objs()):
            bpy.data.objects.remove(o)

    def pierced(self, t):
        """Dvojice vecí, ktoré idú cez seba (dotyk nevadí: prvá vec sa pri skúške o štvrtinu zmenší)."""
        T, out = {}, []
        for i, a in self.actors.items():
            if a.seen(t) and not a.it.get("swarm") and len(a.obs) <= 6:
                p, r, z = a.at(t, self.place)
                M = Matrix.LocRotScale(Vector(p), Euler([math.radians(x) for x in r]), Vector((z,) * 3))
                V, F = [], []
                for o, _, _ in a.obs:
                    V0 = (np.c_[a.d["V"], np.ones(len(a.d["V"]))] @ np.array(M @ Matrix.Translation(o.location)).T)[:, :3]
                    F += [tuple(j + sum(map(len, V)) for j in q.vertices) for q in a.d["me"].polygons]
                    V.append(V0)
                V = np.vstack(V)
                T[i] = V, F, BVHTree.FromPolygons(V.tolist(), F), V.min(0), V.max(0)
        K = list(T)
        for i in K:
            V, F, _, lo, hi = T[i]
            c = (lo + hi) / 2
            small = None
            for j in K:
                if j == i or (np.ptp(T[j][0], axis=0).max(), j) < (np.ptp(V, axis=0).max(), i) or (T[j][3] > hi).any() or (T[j][4] < lo).any():
                    continue
                small = small or BVHTree.FromPolygons((c + (V - c) * .75).tolist(), F)
                if small.overlap(T[j][2]):
                    out.append((i, j))
            for n, q in self.ropes.items():
                if any(isinstance(x[0], str) for x in q.it["rope"]):   # lano priviazané k veci
                    continue
                small = small or BVHTree.FromPolygons((c + (V - c) * .75).tolist(), F)
                C = curve(q.points(t, self), 60)
                if any(small.ray_cast(Vector(a), Vector(b - a).normalized(), float(np.linalg.norm(b - a)))[0] for a, b in zip(C, C[1:])):
                    out.append((n, i))
        return out

    def target(self, t):
        on = self.sh["cam"].get("on")
        if isinstance(on, list) and len(on) == 3 and all(isinstance(x, (int, float)) for x in on):
            z = float(self.sh["cam"].get("span", 3)) / 2
            return [Vector(on) + Vector((a * z, b * z, c * z)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        c = self.sh["cam"].get("spot")   # časť veci: stred v jej súradniciach a polomer, kamera ide s ňou
        if c and on in self.actors and t >= float(self.sh["cam"].get("zoom_at", 0)):
            p, r, z = self.actors[on].at(t, self.place)
            m = Matrix.LocRotScale(Vector(p), Euler([math.radians(x) for x in r]), Vector((z,) * 3)) @ Vector(c[:3])
            return [m + Vector((x, y, q)) * c[3] * z for x in (-1, 1) for y in (-1, 1) for q in (-1, 1)]
        ids = on if isinstance(on, list) else [on]
        pts = []
        for i in ids:
            if i in self.actors:
                pts += self.actors[i].box(t, self.place)
            elif i in self.ropes:
                pts += self.ropes[i].box(t, self)
        return pts or [Vector((x, y, z)) for x in (-1, 1) for y in (-1, 1) for z in (0, 2)]

    def camera(self, t):
        """Kamera sa zarámuje sama podľa skutočnej veľkosti hlavnej veci; part = bližší pohľad na časť veci."""
        c, d = self.sh["cam"], self.b - self.a
        u = cl(t / d)
        two = lambda v, df: (df if v is None else [v, v] if isinstance(v, (int, float)) else [float(v[0]), float(v[-1])])
        yaw, pitch, fill = two(c.get("yaw"), [-25, -5]), two(c.get("pitch"), [10, 7]), two(c.get("fill"), [.8, .95])
        k = sum(1 for x in self.sh.get("cuts") or [] if t >= x - self.a)   # strih na iný uhol v tom istom zábere
        y, p, f = (a + (b - a) * u for a, b in (yaw, pitch, fill))
        if c.get("part") is None:   # celá vec v obraze; detail sa robí cez part
            f = min(f, 1.06)
        if k and self.sh.get("made"):   # hotový záber je zostavený pre jeden uhol: strih ho len trochu priblíži
            y, f = y + (7 if k % 2 else -5), f * (1.12 if k % 2 and not isinstance(c.get("on"), list) else 1)
        elif k:
            y, p, f = y + (38 if k % 2 else -20), p + (5 if k % 2 else 0), min(max(f, 1.02), f * ((1.15 if isinstance(c.get("on"), list) else 1.4) if k % 2 else 1.1))   # strih na detail nesmie vec odrezať
        fov = math.radians(cl(float(c.get("fov", 42)), 18, 75))
        tv, th = math.tan(fov / 2), math.tan(fov / 2) * 720 / 1280
        ya, pa = math.radians(y), math.radians(cl(p, -60, 85))
        dirv = Vector((math.sin(ya) * math.cos(pa), -math.cos(ya) * math.cos(pa), math.sin(pa)))   # od cieľa ku kamere
        q = (-dirv).to_track_quat("-Z", "Y")
        rx, uz = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))

        def frame(tt):
            P = self.target(tt)
            xs, zs = [v.dot(rx) for v in P], [v.dot(uz) for v in P]
            cen = sum(P, Vector()) / len(P)
            cen = cen + rx * ((min(xs) + max(xs)) / 2 - cen.dot(rx)) + uz * ((min(zs) + max(zs)) / 2 - cen.dot(uz))
            return cen, max(xs) - min(xs), max(zs) - min(zs)

        za = c.get("zoom_at")
        lo_t, hi_t = (0, d) if za is None else (0, za - .02) if t < za else (za, d)   # pred skokom na detail a po ňom sa rámuje zvlášť
        mid = [frame(lo_t + (hi_t - lo_t) * x) for x in (.15, .5, .85)]
        W, H = max(.3, sorted(m[1] for m in mid)[1]), max(.3, sorted(m[2] for m in mid)[1])
        if any(g.get("size") is not None for i in self.sh["do"] if i.get("id") == c.get("on") for g in i.get("go") or []):   # vec rastie: rámuje sa najväčšia
            W, H = max(m[1] for m in mid + [frame(d)]), max(m[2] for m in mid + [frame(d)])
        if isinstance(c.get("on"), list):   # viac vecí, ktoré sa k sebe približujú: rámuje sa výsledok, nie cesta
            W, H = max(.3, mid[2][1]), max(.3, mid[2][2])
        dist = max(W / (2 * th * f), H / (2 * tv * min(1.3, f) * .74))
        if c.get("part") is not None:   # [dx,dy,dz] v podiele rozmerov veci, napr. [1,0,0] = predok
            dist *= .5
        # sleduje pohyb veci mäkko, s malým oneskorením
        foll = float(c.get("follow", 1))
        ts = [cl(t - .28 + .14 * i, lo_t, hi_t) for i in range(4)]
        now, home = sum((frame(x)[0] for x in ts), Vector()) / 4, frame(float(c.get("aim_t", 0) or 0))[0]
        cen = home.lerp(now, foll)
        if c.get("part") is not None:
            pt = V3(c["part"])
            P = self.target(t)
            lo, hi = [min(v[i] for v in P) for i in range(3)], [max(v[i] for v in P) for i in range(3)]
            cen = cen + Vector([pt[i] * (hi[i] - lo[i]) / 2 for i in range(3)])
        if c.get("aim") is not None:   # vec odchádza z obrazu (potápa sa): kamera ostane pri hladine
            cen = V3(c["aim"])
            cen = Vector([float(x) for x in cen])
        near = max((v - cen).dot(dirv) for v in self.target(t)) if c.get("part") is None else 0
        dist = max(dist + near * .35, near * 1.1 + .25)   # nikdy nie dovnútra veci
        pos = cen + dirv * dist
        lift = -uz * (dist * tv * .17)   # hlavná vec je nad titulkami
        if c.get("shake") is not None and t >= c["shake"]:
            a = math.exp(-(t - c["shake"]) * 4.5) * dist * .02
            pos = pos + rx * a * math.sin(t * 77) + uz * a * math.sin(t * 91)
        lo = {"surface": 1., "sunset": 1., "storm": 2.6, "seabed": .3, "reef": .3, "abyss": .3, "deep": -9e9, "space": -9e9}.get(self.place, .25)
        look = cen + lift
        if pos.z < lo + (bed_z(pos.x, pos.y) if self.place in ("seabed", "reef", "abyss") else 0):
            pos.z = lo + (bed_z(pos.x, pos.y) if self.place in ("seabed", "reef", "abyss") else 0)
        cam = WORLD["cam"]
        cam.location, cam.data.angle_y = pos, fov
        cam.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
        return pos, cen, dist

    def pose(self, t, gt):
        for a in self.actors.values():
            a.pose(t, self.place, gt)
        for r in self.ropes.values():
            r.pose(t, self, gt)
        for f in self.fx:
            f.pose(t, self, gt)
        pos, cen, dist = self.camera(t)
        if "caus" in ANIM:
            ANIM["caus"].default_value = gt * .7
        if "sea" in ANIM and self.place in WATER:
            me, v, X, Y = ANIM["sea"]
            v[:, 2] = wave(X, Y, gt - (self.a if False else 0), 2.6 if self.place == "storm" else 1.).ravel()
            me.vertices.foreach_set("co", v.ravel()); me.update()
        if self.wide is None:
            self.wide = cl(dist * .9, 2, 14)
        if self.place == "deep":   # hlbšie = tmavšie
            WORLD["power"].default_value = SKY["deep"][3] * cl(1 + min(0., cen.z) / 22, .45, 1) * (.55 if WORLD.get("dark") else 1)
        if self.place == "reef":   # koraly nestoja medzi kamerou a hrdinom
            for o in SETS.get("reefset", []):
                o.hide_render = bool(o.location.y < cen.y - .4 and (o.location - pos).length < dist * 1.6)
        for o in SETS.get("motes", []):
            q = o["p"]
            w = self.wide
            f = Vector([(q[i] * w - cen[i] + w) % (2 * w) - w for i in range(3)])   # častice stoja vo vode a okolo hrdinu ubiehajú, inak klesanie nevidno
            o.location = cen + f + Vector((.1 * math.sin(gt * .6 + q[1] * 9), 0, .08 * math.sin(gt * .8 + q[0] * 9)))
            o.scale = (cl(w / 5, .6, 2.4),) * 3
        for i, o in enumerate(SETS.get("shafts", [])):
            o.location.x = o["x"] + cen.x + .4 * math.sin(gt * .5 + i)
            o.location.z = 15 if self.place != "deep" else cen.z + 9


class Film:
    def __init__(self, film):
        THINGS.update(json.loads((Path(__file__).parent / "things.json").read_text()))
        THINGS.update(film.get("things") or {})
        world()
        self.f, self.cur, self.k = shots.fill_in(film, info), None, -1

    def shot_at(self, gt):
        sh = self.f["shots"]
        return max([i for i, s in enumerate(sh) if s["a"] <= gt + 1e-6] or [0])

    def set(self, gt):
        k = self.shot_at(gt)
        if k != self.k:
            if self.cur:
                self.cur.close()
            self.cur, self.k = Shot(self.f["shots"][k], k), k
            set_place(self.f["shots"][k])
        self.cur.pose(gt - self.cur.a, gt)
        bpy.context.view_layer.update()
        return self.cur

    def render(self, gt, path):
        self.set(gt)
        S.frame_set(int(gt * 24) + 1)
        self.cur.pose(gt - self.cur.a, gt)
        tmp = str(path) + ".tmp.jpg"
        R.filepath = tmp
        bpy.ops.render.render(write_still=True)
        Path(tmp).replace(path)

    def check(self):
        """Geometria bez vykresľovania: je hlavná vec veľká, celá v obraze, nezakrytá a hýbe sa niečo?"""
        out = []
        for n, v in (self.f.get("things") or {}).items():
            bad = loose(v["parts"]) if v.get("parts") else []
            if bad:
                k = next(i for i, s in enumerate(self.f["shots"], 1) if any(it.get("t") == n for it in s["do"]))
                out.append({"shot": k, "why": f"new thing '{n}': parts number {', '.join(map(str, bad[:12]))} do not touch the rest, they hang in the air: return the corrected thing in things", "soft": 1})
        for k, s in enumerate(self.f["shots"]):
            d, why, prev, moved = s["b"] - s["a"], set(), None, 0
            small = off = hid = 0
            cut = tiny = 0
            shown, through = {}, {}
            for u in (.03, .35, .65, .95):
                sc = self.set(s["a"] + d * u)
                cam = WORLD["cam"]
                P = [world_to_camera_view(S, cam, v) for v in sc.target(d * u)]
                x0, x1, y0, y1 = min(p.x for p in P), max(p.x for p in P), min(p.y for p in P), max(p.y for p in P)
                vis = max(0, min(1, x1) - max(0, x0)) * max(0, min(1, y1) - max(0, y0))
                w = max(min(1, x1) - max(0, x0), .7 * (min(1, y1) - max(0, y0)))
                if any(p.z <= 0 for p in P) and s["cam"].get("part") is None:
                    why.add("the camera is inside the hero: lower fill or move things apart")
                if vis < (.02 if not s.get("made") else .004):
                    off += 1
                elif w < (.3 if not s.get("made") else .16):
                    small += 1
                near = s["cam"].get("part") is None and not s["cam"].get("free") and not s["cam"].get("spot")
                for i, a in sc.actors.items():   # aká časť veci je v obraze
                    if a.seen(d * u) and "n" not in a.it and not THINGS[a.it["t"]].get("line"):
                        Q = [world_to_camera_view(S, cam, v) for v in a.box(d * u, sc.place)]
                        w0, w1, h0, h1 = min(q.x for q in Q), max(q.x for q in Q), min(q.y for q in Q), max(q.y for q in Q)
                        ar = max(1e-6, (w1 - w0) * (h1 - h0))
                        shown[i] = max(shown.get(i, 0), 0 if any(q.z <= 0 for q in Q) else max(0, min(1, w1) - max(0, w0)) * max(0, min(1, h1) - max(0, h0)) / min(ar, .8))
                for a, b in sc.pierced(d * u):
                    through[a, b] = through.get((a, b), 0) + 1
                area = max(1e-6, (x1 - x0) * (y1 - y0))
                cut += bool(near and vis >= .02 and vis / area < (.72 if max(np.atleast_1d(s["cam"].get("fill") or 1)) < 1.25 else .55))
                on = s["cam"].get("on")
                hero = [i for i in (on if isinstance(on, list) else [on]) if i in sc.actors]
                if hero:
                    hero.sort(key=lambda h: not sc.actors[h].seen(d * u))   # stačí, že je vidno jednu z nich (premena jednej veci na druhú)
                    a = sc.actors[hero[0]]
                    if not a.seen(d * u):
                        off += 1
                    big = flat = 0
                    for h in hero:   # aspoň jedna z hlavných vecí musí byť naozaj veľká
                        Q = [world_to_camera_view(S, cam, v) for v in sc.actors[h].box(d * u, sc.place)]
                        qw, qh = (max(0, min(1, max(v)) - max(0, min(v))) for v in ([q.x for q in Q], [q.y for q in Q]))
                        big, flat = max(big, qw, .8 * qh), max(flat, qw * qh)
                    tiny += not s.get("made") and (big < .24 or flat < .05)
                    dg = bpy.context.evaluated_depsgraph_get()
                    own = {o.name for h in hero for o, *_ in sc.actors[h].obs} | {q.name for h in hero for q, _ in sc.actors[h].solo}
                    bx = a.box(d * u, sc.place)
                    c = sum(bx, Vector()) / 8
                    blocked = 0
                    for e in (Vector(), *(0.55 * (v - c) for v in bx[::3])):
                        dv = (c + e) - cam.location
                        ok, hit, _, _, ob, _ = S.ray_cast(dg, cam.location, dv.normalized(), distance=dv.length)
                        if ok and ob.name not in own and not ob.hide_render and not ob.name.startswith(("sp", "sh", "fx", "pl", "rp", "ln")):
                            blocked += 1
                    hid += blocked >= 3 and s.get("made") != "reveal"
                now = np.array([list(o.matrix_world.translation) + [4 * o.matrix_world.median_scale] for o in list(sc.objs())[:60]] or [[0, 0, 0, 0]])
                if prev is not None and prev.shape == now.shape and np.abs(now - prev).max() > .02:
                    moved += 1
                prev = now
            if off >= 2:
                why.add("the hero (cam.on) is out of the frame or not visible for a large part of the shot")
            if small >= 3:
                why.add("the hero is too small: raise fill or aim the camera at the one main thing")
            soft = set()   # vedľajšie veci: posúdi ich kontrola obrazu, samy video nezamietnu
            low = [i for i, v in shown.items() if v < .5] if s["cam"].get("part") is None and not s.get("made") else []   # hotové zábery sú odskúšané
            on = s["cam"].get("on")
            on = on if isinstance(on, list) else [on]
            lost = [sc.actors[i].it["t"] for i in low]
            if lost:
                (why if any(i in on for i in low) else soft).add(f"{', '.join(lost)}: never properly in the picture (cut off or outside): move it close to the hero, make it smaller, put it in cam.on, or leave it out")
            for (a, b), q in through.items():
                if q >= 2 and s["cam"].get("shake") is None and "heart" not in (sc.actors[x].it["t"] for x in (a, b) if x in sc.actors):   # pri zrážke sa veci prenikať smú, srdce patrí do tela
                    soft.add(f"'{a}' goes through '{b}': move them at least their own width apart")
            if cut >= 2:
                why.add("the edge of the picture cuts the hero off: fill 0.8-1.0, a smaller go, or a different yaw")
            if tiny >= 2 and small < 3:
                why.add("the main thing is tiny or a thin strip in an empty picture: show something bigger or bulkier, move them closer together (compare them side by side, at most 1.5 widths apart) or aim cam.on at one")
            men = [a for a in sc.actors.values() if a.it["t"] in PEOPLE]
            if men:   # skutočná veľkosť vecí vedľa človeka
                m = max(men, key=lambda a: a.base(d)[2])
                tall = float(m.d["hi"][2] - m.d["lo"][2]) * m.base(d)[2] / (.7 if m.it["t"] == "baby" else 1.75)   # jednotiek na meter
                for a in sc.actors.values():
                    real = float(THINGS[a.it["t"]].get("real") or 0)
                    if real:
                        L = float((a.d["hi"] - a.d["lo"]).max())
                        z = max(a.base(x * d)[2] for x in (.05, .5, .95))
                        if L * z > 2.2 * real * tall and L * z > .5 * tall:
                            why.add(f"'{a.it['t']}' is {L * z / (real * tall):.0f} times too big beside the {m.it['t']}: size {real * tall / L * 1.3:.2f}, held in the hand at about {.45 * tall * 1.75:.1f} high, or show it alone")
            if k == len(self.f["shots"]) - 1 and d > 3:   # posledné sekundy videa nesmú stáť
                ends = [g["at"] + float(g.get("d", .8)) for it in s["do"] for g in it.get("go") or []] + [(it.get("in") or 0) + .3 for it in s["do"]] + [it.get("t", 0) + 1 for it in s["do"] if "fx" in it and not it.get("loop")]
                if max(ends) < d - 1.4:
                    why.add(f"nothing happens in the last {d - max(ends):.1f} seconds of the video: the hero gets one more visible go (sinks, opens, rolls away, is lifted) that lasts until about {d - .4:.1f} s")
            if hid >= 2:
                why.add("something else stands between the camera and the hero: move it or change yaw")
            if not moved and not sc.fx and len(s["do"]) and not any(a.flex for a in sc.actors.values()):
                why.add("nothing moves in the shot: give the hero go or mv")
            if why:
                out.append({"shot": k + 1, "why": "; ".join(sorted(why))})
            if soft:
                out.append({"shot": k + 1, "why": "; ".join(sorted(soft)), "soft": 1})
        return out


def main():
    if sys.argv[1] == "sizes":   # rozmery vecí v knižnici (pre tools/kniznica3d.py)
        world()
        THINGS.update(json.loads((Path(__file__).parent / "things.json").read_text()))
        print("SIZES " + json.dumps({n: [[round(float(x), 1) for x in thing_data(n)[k]] for k in ("lo", "hi")] for n in THINGS}))
        print("LOOSE " + json.dumps({n: b for n, b in ((n, loose(v["parts"])) for n, v in THINGS.items() if v.get("parts")) if b}))
        return
    film = json.loads(Path(sys.argv[1]).read_text())
    mode = sys.argv[2]
    F = Film(film)
    if mode == "fill":   # hotové zábery rozpísané na veci a kameru
        print("FILM " + json.dumps(F.f), flush=True)
        return
    if mode == "check":
        print("CHECK " + json.dumps(F.check()), flush=True)
        return
    out = Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    if mode == "stills":
        R.resolution_percentage, S.eevee.taa_render_samples = int(sys.argv[5]) if len(sys.argv) > 5 else 45, 12
        for i, x in enumerate(sys.argv[3].split(",")):
            F.render(float(x), out / f"s{i:03d}.jpg")
            print("S", i, flush=True)
        return
    S.eevee.taa_render_samples = int(film.get("samples", 32))
    R.resolution_percentage = int(film.get("pct", 100))
    a, b = map(int, sys.argv[3].split(":"))
    boss = os.getppid()
    for i in range(a, b):
        if os.getppid() != boss:   # appka sa medzitým vypla: po štarte bude pokračovať od tejto snímky
            return
        p = out / f"f{i:04d}.jpg"
        if not p.exists():
            t0 = time.time()
            F.render(i / film["fps"], p)
            print("F", i, round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
