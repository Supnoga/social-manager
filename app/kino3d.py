"""Krátke videá v skutočnom 3D (28.12.2026, Oliver kartou „Áno, skúsiť týždeň“ pre Ocean Xplained).

AI píše len ÚDAJE (zoznam záberov v JSON: ktorá vec, kde, čo robí, kam pozerá kamera), nikdy program. Veci a prostredia sú v knižnici
app/stage3d/things.json a skladá ich app/stage3d/stage.py v Blenderi (modul bpy, zadarmo, vlastný Python). Čo chýba, AI opíše z dielov
a vec ostane v data/kino3d_things.json pre ďalšie videá.

Postup: zoznam záberov -> kontrola údajov -> kontrola geometrie bez vykresľovania -> náhľady záberov pozrie AI -> najviac jedna oprava ->
vykreslenie (ukladá sa po snímkach, po reštarte appky pokračuje) -> titulky a logo. Keď čokoľvek zlyhá, make() vráti None a video sa urobí
kresleným štýlom ako doteraz.
Nastavenie kino3d: {"projects": [id], "python": "cesta"}. Prázdne = vypnuté. "google": true = pomáha grafika od Googlu (app/cloud3d.py).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import cloud3d, db

DIR = Path(__file__).parent / "stage3d"
WORK = db.DATA_DIR / "kino3d"
STORE = db.DATA_DIR / "kino3d_things.json"
VENV = db.DATA_DIR / "blender"
FPS, SAMPLES = 24, 8   # 8 vzoriek: na vyťaženom Macu 0,92 s na snímku namiesto 1,36 a rozdiel takmer nevidno (merané 29.12.)
_one = threading.Lock()     # naraz vykresľuje len jeden Blender
_lock = threading.Lock()
TEST = {"running": False, "step": "", "error": "", "file": "", "script": 0}

PLACES = {"surface": "sunny sea, waterline z=0", "sunset": "orange evening sea, z=0", "storm": "grey sea with high waves, z=0", "seabed": "sandy sea floor at z=0 with light rays",
          "reef": "bright shallow reef, floor z=0", "deep": "open blue water, no floor", "abyss": "dark deep sea floor z=0 (dim: at most one shot)", "ice": "snow and ice field, z=0",
          "beach": "sand z=0, the sea starts at y=6 behind", "land": "green meadow, z=0", "studio": "plain bright colour backdrop, floor z=0; give col", "space": "black space with stars"}
MVS = ("bob", "swim", "sway", "spin", "roll", "shake", "drift", "beat", "none")
FX = ("dust", "splash", "bubbles", "smoke", "steam", "sparks", "debris", "ice_chips", "foam", "ink")
EASES = ("smooth", "linear", "fall", "out", "snap")
SHAPES = ("box", "ball", "cyl", "lathe", "ring", "tube", "loft", "plate", "lump")
MATS = ("steel dark_steel rust iron white black grey red orange yellow green blue navy wood gold copper glass window rubber rock sand snow ice coral leaf belly skin silver pink jelly concrete "
        "lamp cyan_light red_light eye lava skin_grey skin_blue").split()
SOUND = {"dust": "bang", "debris": "bang", "splash": "air", "smoke": "air", "steam": "hiss", "sparks": "hiss", "ice_chips": "bang"}

SYSTEM = ("You are the director of a top 3D animated explainer channel (the look of Zack D. Films, but with things instead of faces). "
          "You build every shot from a 3D library by writing a compact shot list. Answer ONLY with JSON.")

GUIDE = """Write the shot list of a vertical 3D short video as ONE JSON object. A 3D engine renders it; you only say which thing is where, what it does and when, and what the camera looks at. The engine frames the camera by itself from the real size of the thing, adds captions (bottom third), extra cuts and the logo.

FORMAT
{"shots":[{"place":"seabed","do":[ITEM,...],"cam":{...}}, ...],"things":{...only when needed...}}
Exactly one shot per line of the SHOT LIST, same order. 1-5 items per shot.

SPACE: x = right, y = away from the camera, z = up, units as given in THINGS (they are not to one scale: use "size" to make a comparison right). Things look towards +x and stand on z=0 (swimming animals: at = centre of the body). The camera stands at negative y.
TIME: seconds inside the shot, or "@word" = the moment the voice says that word in this shot ("@word+.3", "@word#2" = second time). Prefer "@word".

ITEMS
{"t":"THING","id":"a","at":[x,y,z],"rot":degrees or [rx,ry,rz],"size":1,"mv":"...","go":[{"at":TIME,"to":[x,y,z],"rot":..,"size":..,"d":seconds,"ease":"smooth|linear|fall|out|snap"}],"in":TIME,"out":TIME,"bury":0.5,"n":count,"gap":[x,y,z],"swarm":radius}
  go = moves one after another (fall = drops with gravity, snap = sudden). in/out = appears / disappears. bury = share of its height that is sunk in the sand or snow (half buried = 0.5). n + gap = a row (gap [0,0,1] = a tower), n + swarm = a school or loose cloud (spilling cargo: a swarm with go ease fall from above the ship down to z=0, beside the ship, never through it). Something that floats is at z=0 from its first frame unless it is falling in. mv = endless motion: """ + " ".join(MVS) + """ (ships on water: bob; animals: swim; things that sink or float: sway; a heart: beat, with "rate":[beats per second at the start, at the end], it can slow down).
{"rope":[[x,y,z],["id",dx,dy,dz],...],"r":0.06,"mat":"black|chain|steel|orange","go":[{"at":TIME,"pts":[...],"d":..}]}  cable, rope or chain through points ("pulse":1 = light pulses run along it); ["id",dx,dy,dz] = a point fixed on a thing (it follows the thing).
{"fx":"NAME","at":[x,y,z] or "id","t":TIME,"size":1,"d":seconds,"loop":1}  """ + " ".join(FX) + """; "at":"id" = trail behind a moving thing.
cam: {"on":"id" or ["id1","id2"],"fill":0.9,"yaw":[from,to],"pitch":[from,to],"part":[dx,dy,dz],"shake":TIME}
  fill = share of the frame the target takes (0.8-1.05, the whole thing stays in the picture; for a close-up use part). yaw 0 = straight from the front side, -40 = from its back left, 40 = from its front right, 180 = from behind; the two values make the camera travel slowly (10-25 degrees). pitch 0-15 normal, 40-80 from above, negative from below. part = look closer at a part of it, -1..1 on each axis ([1,0,0] = its nose, [0,0,1] = its top). shake = camera hit at the moment of impact.

NEW THINGS: at most 2 that the video cannot do without and the library does not have (the hero must be the real recognisable thing). "things":{"lower_name":{"d":"what it is, size","parts":[PART,...],"real":real length in metres,"flex":1 only for swimming animals}}; 6-30 parts, all touching, right proportions, standing on z=0, nose to +x:
box size,[taper],[bevel] | ball size | cyl r,[r2 top],h | lathe prof [[r,z],..] | ring R,r | tube pts,r,[r2] | loft secs [[x,half_width,half_height,z_centre],..],[sq 2-9 = squarer] (bodies, hulls, fuselages) | plate pts [[x,z],..],thick (flat outline: fins, sails, wings) | lump size,seed,rough (rocks, ice)
Every part must overlap the part it is attached to (eyes half sunk into the head, a neck between body and head); this is measured. Every part: "s" shape, "at":[x,y,z] centre, "rot":[rx,ry,rz], "mat", optional "n"+"step":[x,y,z] repeat, "around":1 with n = around the z axis, "mirror":"y", "spin":["x|y|z",turns per second]. A cylinder stands upright; rot [0,90,0] lays it along x.
mat: one of """ + " ".join(MATS) + """ or "#hex" or {"base":"rock","c":"#hex","rough":0.5,"metal":0,"glow":0}.

WHAT MAKES IT GOOD
- One physical event drives the video: something heavy falls, snaps, sinks, collides, gets pulled or crushed. Show cause and effect, not a tour of objects.
- Every shot shows LITERALLY what the voice says in that second. ONE hero per shot, and cam.on is that hero. An object named in a comparison is in the picture as itself.
- Something moves at 0.0 s and something new happens on the key word (hits, breaks, appears, lights up). The hero has go or mv in every shot.
- SHOT 1 is the hook: the thing the first sentence names, huge, already in the middle of its extreme moment at 0.0 (nothing fades in or arrives later). The last shot shows the same thing again; when it is longer than 3.5 s something new happens in its second half.
- Neighbouring shots differ in place, angle or scale. Every third shot is a close-up (part). 2-4 places, bright ones for most shots.
- Do not let things pass through each other (measured): keep their sizes in mind and leave a gap, a rope stands beside the hero, not behind it. Two things that are compared stand side by side, close together, and fill the frame. A named time or place looks like it (1886 = old_sailing_ship, not a yacht). Water effects only on water. Nothing stands between the camera (negative y) and the hero.
- Swimming animals and divers point their nose where they go: rot [0,60,0] = head first down, [0,-60,0] = up. A standing animal (penguin) is only for ice and land.
- DEPTH: place deep, the hero falls 8-14 units with its nose down and a depth_line 1.4 beside it (x), cam.on = the hero alone: the bands and specks rush past and it gets darker. Two depths compared (a human 200 m, a whale 500 m): one depth_line at x 0, the two heroes at x -1 and 1 sink to z -2 and z -5 (the true ratio), both in cam.on, the first stops, the second goes on. Not with cubes, not in the studio.
- "As tall / as deep as 2 towers" = one item with n 2 and gap [0,0,its height], everything beside it in the same frame. Never a second copy hanging in the air.
- A thing named by the voice is in the picture at the moment its word is said, not only before it.
- A small hero against a huge thing (penguin and tower): the hero stands in the foreground (y -3 or nearer) and fills the picture (cam.on = the hero, fill 0.6), the huge thing is whole behind it (y 6-10, smaller size). Never frame the huge thing with the hero as a dot.
- Heart, breath, muscle, brain: show it ALONE and huge as the hero of its own shot (heart with mv beat), or beside the animal, never over its body or face.
- When the sentence names two things (a ship and its cargo), both are in view and neither covers the other: the big one behind (larger y) or beside. A thing that stands on another gets z = its top.
- People ONLY as the toy figures from THINGS (person, woman, old_man, sailor, scientist, worker, baby), never a new thing, small in the scene, never the hero in close-up. Next to a person every thing has its real size (a person is 1.75 m = 2 units; a bottle that is "really 0.3 m" and 1.3 units long gets size 0.28); held in the hand = 0.45 in front of the person at z 0.9, it never rises above the chest. No text, no numbers written in the picture, no charts. Say a number with things (a row of 5 buses, a stack of coins). Two amounts or times (132 years against a human life) = two towers of cubes side by side, blue_cube and orange_cube with n and gap [0,0,1], one clearly taller, growing with go or in, both in cam.on, the thing itself on top.
"""

EXAMPLE = """EXAMPLE ("A ship's anchor just ripped through the cable that carries your internet." / "The cable is as thin as a garden hose." / "A robot dives down and pulls up the broken end.")
{"shots":[{"place":"seabed","do":[{"t":"anchor","id":"a","at":[-3,0,0],"rot":[0,-12,0],"mv":"shake","go":[{"at":0,"to":[4,0,0],"d":2.6,"ease":"linear"}]},{"rope":[["a",0,0,2.95],[-7,0,9]],"mat":"chain","r":0.12},{"rope":[[1.4,-9,0.15],[1.4,0,0.2],[1.4,9,0.15]],"r":0.12,"mat":"black","go":[{"at":"@ripped","pts":[[1.4,-9,0.15],[4.2,0,0.9],[1.4,9,0.15]],"d":0.8}]},{"fx":"dust","at":"a","t":0,"size":1.6,"loop":1}],"cam":{"on":"a","fill":1,"yaw":[25,10],"pitch":[8,5],"shake":"@ripped"}},
{"place":"studio","col":"#3fa7d6","do":[{"t":"cable_cutaway","id":"c","at":[0,1.2,0],"mv":"bob"},{"t":"garden_hose","id":"h","at":[-9,-1.2,0],"go":[{"at":"@garden","to":[0,-1.2,0],"d":0.5,"ease":"out"}]}],"cam":{"on":["c","h"],"fill":1.1,"yaw":[40,25],"pitch":[24,16]}},
{"place":"abyss","do":[{"t":"rov","id":"r","at":[-1,0,5],"mv":"bob","go":[{"at":0,"to":[0,0,0.3],"d":1.6},{"at":"@pulls","to":[0,0,5],"d":1.8}]},{"rope":[["r",1.9,-0.2,0.45],[4,0,0.1],[12,2,0.1]],"r":0.1,"mat":"black"},{"fx":"bubbles","at":"r","t":0,"loop":1}],"cam":{"on":"r","fill":0.9,"yaw":[-35,-15],"pitch":[8,4]}}]}"""


# ---------- nastavenie a Blender ----------
def cfg():
    c = db.get_setting("kino3d", {}) or {}
    return c if isinstance(c, dict) else {}


def python():
    """Python s Blenderom, alebo None."""
    for p in (cfg().get("python"), VENV / "bin" / "python"):
        if p and Path(p).exists():
            return str(p)
    return None


def enabled(pid, wide=False):
    return not wide and int(pid or 0) in [int(x) for x in cfg().get("projects") or []] and bool(python())


def install():
    """Stiahne Blender ako modul (zadarmo, asi 760 MB) do data/blender. Potrebuje Python 3.13."""
    if python():
        return True
    for p in ("python3.13", "/opt/homebrew/bin/python3.13", "/usr/local/bin/python3.13", "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13"):
        exe = shutil.which(p)
        if exe:
            subprocess.run([exe, "-m", "venv", str(VENV)], check=True, timeout=300)
            subprocess.run([str(VENV / "bin" / "pip"), "install", "-q", "bpy==5.3.1", "numpy"], check=True, timeout=3600)
            return True
    return False


def _run(args, timeout):
    """Spustí scénu v Blenderi s nízkou prioritou, aby nebrzdila výrobu. Vráti výstup."""
    cmd = [python(), "-W", "ignore", str(DIR / "stage.py"), *map(str, args)]
    if shutil.which("nice"):
        cmd = ["nice", "-n", "19"] + cmd
    r = subprocess.run(cmd, capture_output=True, text=True, errors="ignore", timeout=timeout, stdin=subprocess.DEVNULL, cwd=str(WORK))
    if r.returncode:
        raise RuntimeError("3D: " + ((r.stderr or r.stdout or "").strip().splitlines() or ["?"])[-1][:300])
    return r.stdout


# ---------- knižnica ----------
def saved():
    try:
        d = json.loads(STORE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def library():
    return json.loads((DIR / "things.json").read_text(encoding="utf-8"))


def keep(new, sid=0):
    """Nové veci ostanú pre ďalšie videá; existujúca sa neprepíše."""
    if not new:
        return
    with _lock:
        d = saved()
        for k, v in new.items():
            d.setdefault(k, dict(v, script=sid))
        tmp = STORE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STORE)


def guide():
    own = list(saved().items())[-150:]
    size = lambda v: "" if not v.get("box") else " [" + ", ".join(f"{c} {a:g}..{b:g}" for c, a, b in zip("xyz", *v["box"])) + "]"
    metres = lambda v: f"; really {v['real']:g} m" if v.get("real") else ""
    return (GUIDE + "\nPLACES: " + "; ".join(f"{k} ({v})" for k, v in PLACES.items())
            + "\nTHINGS (in brackets the real extent at size 1; use it to put things ON or beside each other): " + "; ".join(f"{k} ({v['d']}{metres(v)}){size(v)}" for k, v in library().items())
            + ("\nMORE THINGS: " + "; ".join(f"{k} ({str(v.get('d', ''))[:80]})" for k, v in own) if own else "") + "\n\n" + EXAMPLE)


# ---------- kontrola údajov ----------
def _word(w):
    return re.sub(r"[^\w]", "", str(w).lower())


def when(v, a, ws):
    """Čas v zábere: číslo, alebo "@slovo", "@slovo#2", "@slovo+.3". ValueError, keď slovo v zábere nie je."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = re.fullmatch(r"@(.+?)(?:#(\d+))?([+-]\d*\.?\d+)?", str(v).strip())
    if not m:
        return float(v)
    hits = [w["s"] - a for w in ws if _word(w["w"]) == _word(m[1])] or [w["s"] - a for w in ws if _word(m[1]) and _word(w["w"]).startswith(_word(m[1]))]
    k = int(m[2] or 1) - 1
    if len(hits) <= k:
        raise ValueError(f"the word {m[0]} is not spoken in this shot")
    return round(max(0.0, hits[k] + float(m[3] or 0)), 3)


def _num(v, n=None):
    ok = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1000
    return ok(v) if n is None else isinstance(v, (list, tuple)) and len(v) == n and all(ok(x) for x in v)


def bad_part(p):
    """Čo je zlé na jednom diele novej veci ('' = v poriadku)."""
    if not isinstance(p, dict) or p.get("s", "box") not in SHAPES:
        return f"unknown shape {str(p)[:60]}"
    s = p.get("s", "box")
    pts = lambda k, n, lo: isinstance(p.get(k), list) and len(p[k]) >= lo and len(p[k]) <= 80 and all(_num(q, n) for q in p[k])
    need = {"box": _num(p.get("size"), 3), "ball": _num(p.get("size"), 3), "lump": _num(p.get("size"), 3), "cyl": _num(p.get("r")) and _num(p.get("h")), "lathe": pts("prof", 2, 2),
            "ring": _num(p.get("R")) and _num(p.get("r")), "tube": pts("pts", 3, 2) and _num(p.get("r")), "loft": pts("secs", 4, 2), "plate": pts("pts", 2, 3)}[s]
    if not need:
        return f"part {s} has wrong or missing measures"
    for k, n in (("at", 3), ("rot", 3), ("step", 3)):
        if p.get(k) is not None and not _num(p[k], n):
            return f"part {s}: {k} must be 3 numbers"
    if p.get("n") is not None and not (isinstance(p["n"], int) and 1 <= p["n"] <= 60):
        return f"part {s}: n must be 1-60"
    m = p.get("mat", "grey")
    if isinstance(m, dict):
        m = m.get("base") or m.get("c") or "grey"
    if not isinstance(m, str) or not (m in MATS or re.fullmatch(r"#[0-9a-fA-F]{6}", m)):
        return f"unknown mat {str(m)[:30]}"
    return ""


def compile_film(film, pl, cuts, total):
    """Zoznam od AI -> údaje pre stage.py. Vráti (film3d, [chyby po anglicky], nové veci)."""
    errs = []
    if not isinstance(film, dict) or not isinstance(film.get("shots"), list):
        return None, ["the answer is not a JSON object with shots"], {}
    if len(film["shots"]) != len(pl):
        return None, [f"shots has {len(film['shots'])} entries, it must have exactly {len(pl)}"], {}
    lib, new = dict(saved()), {}
    lib.update(library())
    for k, v in (film.get("things") if isinstance(film.get("things"), dict) else {}).items():
        k = str(k)
        if k in lib:
            continue
        ps = v.get("parts") if isinstance(v, dict) else None
        for q in ps if isinstance(ps, list) else []:   # guľa jedným číslom je v poriadku
            if isinstance(q, dict) and q.get("s", "box") in ("box", "ball", "lump") and _num(q.get("size")):
                q["size"] = [q["size"]] * 3
        why = "no parts" if not isinstance(ps, list) or not ps or len(ps) > 60 else next((w for w in map(bad_part, ps) if w), "")
        if re.search(r"(^|_)(wo)?m[ae]n($|_)|(^|_)(person|people|girl|boy|lady|guy|child|kid|human|sailor|captain|fisher(man|woman)?|scientist|worker|tourist|finder|figure)($|_)", k):   # ľudí AI kreslí zle, sú v knižnici
            why = "people must come from THINGS: person, woman, old_man, sailor, scientist, worker, baby"
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", k) or why:
            errs.append(f"new thing '{k}': {why or 'bad name'}")
            continue
        new[k] = {"d": str(v.get("d") or k)[:120], "parts": ps, **{x: v[x] for x in ("flex", "real") if _num(v.get(x))}}
    known, shots, used = set(lib) | set(new), [], set()
    for i, (sh, (a, b, ws)) in enumerate(zip(film["shots"], pl)):
        e0 = len(errs)
        say = lambda w: errs.append(f"shot {i + 1}: {w}")
        if not isinstance(sh, dict) or not isinstance(sh.get("do"), list) or not sh["do"]:
            say("no items")
            continue
        if sh.get("place") not in PLACES:
            say(f"unknown place '{sh.get('place')}'")
        do, ids = [], set()
        if len(sh["do"]) > 20:
            say("more than 20 items: use n + gap for rows, 1-5 items are enough")
        for it in sh["do"][:20]:
            if not isinstance(it, dict):
                say("an item is not an object")
                continue
            it = json.loads(json.dumps(it))
            try:
                for k in ("in", "out"):
                    if it.get(k) is not None:
                        it[k] = when(it[k], a, ws)
                if it.get("fx"):
                    it["t"] = when(it.get("t") or 0, a, ws)
                go = it.get("go")
                it["go"] = [go] if isinstance(go, dict) else list(go or [])
                for g in it["go"]:
                    g["at"] = when(g.get("at", 0), a, ws)
                    g["d"] = float(g.get("d", .8))
                    if g.get("ease") not in EASES:
                        g.pop("ease", None)
                    if g.get("to") is not None and not _num(g["to"], 3):
                        raise ValueError("go.to must be [x,y,z]")
                    if g.get("rot") is not None and not (_num(g["rot"]) or _num(g["rot"], 3)):
                        raise ValueError("go.rot must be a number or 3 numbers")
            except (ValueError, TypeError, AttributeError) as e:
                say(str(e)[:120])
                continue
            if it.get("rope"):
                pts = [it["rope"]] + [g.get("pts") for g in it["go"] if g.get("pts") is not None]
                if not all(isinstance(P, list) and len(P) >= 2 and all(_num(p, 3) or isinstance(p, list) and p and isinstance(p[0], str) and _num(p[1:], len(p) - 1) for p in P) for P in pts):
                    say("rope points must be [x,y,z] or [\"id\",dx,dy,dz]")
            elif it.get("fx"):
                if it["fx"] not in FX:
                    say(f"unknown fx '{it['fx']}'")
                if not (isinstance(it.get("at"), str) or _num(it.get("at"), 3)):
                    say("fx needs at: [x,y,z] or a thing id")
            else:
                if it.get("t") not in known:
                    say(f"unknown thing '{it.get('t')}'")
                it["id"] = str(it.get("id") or it.get("t"))
                ids.add(it["id"])
                used.add(it.get("t"))
                if it.get("mv") not in MVS:
                    it.pop("mv", None)
                if not _num(it.get("at", [0, 0, 0]), 3):
                    say("at must be [x,y,z]")
                if it.get("rot") is not None and not (_num(it["rot"]) or _num(it["rot"], 3)):
                    say("rot must be a number or 3 numbers")
                if it.get("rate") is not None and not (_num(it["rate"]) or _num(it["rate"], 2)):
                    it.pop("rate")
                for k in ("size", "n", "swarm", "bury"):
                    if it.get(k) is not None and not _num(it[k]):
                        say(f"{k} must be a number")
                if it.get("gap") is not None and not _num(it["gap"], 3):
                    say("gap must be [x,y,z]")
            do.append(it)
        for it in do:
            for ref in [it["at"]] if it.get("fx") and isinstance(it.get("at"), str) else [p[0] for P in [it.get("rope") or []] + [g.get("pts") or [] for g in it["go"]] for p in P if p and isinstance(p[0], str)]:
                if ref not in ids:
                    say(f"'{ref}' is not the id of a thing in this shot")
        cam = dict(sh["cam"]) if isinstance(sh.get("cam"), dict) else {}
        on = cam.get("on")
        if isinstance(on, list) and not _num(on, 3) and any(isinstance(x, str) and x in ids for x in on):   # neznáma vec v zozname sa vynechá
            on = cam["on"] = [x for x in on if isinstance(x, str) and x in ids]
        on = on if isinstance(on, list) else [on]
        if not _num(cam.get("on"), 3) and not (on and all(isinstance(x, str) and x in ids for x in on)):
            say("cam.on must be the id of a thing in this shot")
        try:
            if cam.get("shake") is not None:
                cam["shake"] = when(cam["shake"], a, ws)
        except (ValueError, TypeError) as e:
            say(str(e)[:120])
        for k in ("yaw", "pitch", "fill"):
            if cam.get(k) is not None and not (_num(cam[k]) or _num(cam[k], 2)):
                cam.pop(k)
        if cam.get("part") is not None and not _num(cam["part"], 3):
            cam.pop("part")
        col = sh.get("col")
        if len(errs) == e0:
            shots.append({"a": a, "b": min(b, total), "cuts": cuts[i], "place": sh["place"], "do": do, "cam": cam,
                          **({"col": col} if isinstance(col, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", col) else {})})
    if errs:
        return None, errs, new
    own = saved()
    things = dict({k: {x: v[x] for x in ("parts", "flex", "flat", "draft", "real") if x in v} for k, v in own.items() if k in used}, **{k: v for k, v in new.items() if k in used})
    return {"fps": FPS, "samples": SAMPLES, "total": total, "shots": shots, "things": things}, [], {k: v for k, v in new.items() if k in used}


def _folder(sid, f3):
    h = hashlib.sha256((json.dumps(f3, sort_keys=True) + (DIR / "stage.py").read_text() + (DIR / "things.json").read_text()).encode()).hexdigest()[:10]
    d = WORK / f"{sid}_{h}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "film.json").write_text(json.dumps(f3), encoding="utf-8")
    return d


def geometry(d):
    """Kontrola bez vykresľovania: {číslo záberu: čo je zlé}; text od "small: " je drobnosť, ktorá video sama nezamietne."""
    m = re.search(r"^CHECK (.*)$", _run([d / "film.json", "check"], 300), re.M)
    if not m:
        raise RuntimeError("3D: kontrola nedala výsledok")
    out = {}
    for x in sorted(json.loads(m[1]), key=lambda x: bool(x.get("soft"))):   # vážne najprv
        k = int(x["shot"])
        out[k] = out[k] + "; " + x["why"] if k in out else ("small: " if x.get("soft") else "") + x["why"]
    return out


def stills(d, f3):
    """Náhľady: úplne prvá snímka vo väčšom a z každého záberu dve (skoro, neskoro). Vráti (prvá, prehľad, {záber: jas})."""
    from PIL import Image, ImageDraw, ImageStat
    from . import media
    ts = [0.0] + [round(s["a"] + (s["b"] - s["a"]) * u, 2) for s in f3["shots"] for u in (.18, .82)]
    o = d / "nahlad"
    shutil.rmtree(o, ignore_errors=True)
    _run([d / "film.json", "stills", ",".join(map(str, ts)), o, 45], 1500)
    im = [Image.open(o / f"s{i:03d}.jpg").convert("RGB") for i in range(len(ts))]
    n, w, h = len(f3["shots"]), 210, 373
    cols = 4 if n > 6 else 3
    sheet = Image.new("RGB", (cols * (2 * w + 14), -(-n // cols) * (h + 10)), "#101010")
    f, br = media._font(30), {}
    for i in range(n):
        x, y = i % cols * (2 * w + 14), i // cols * (h + 10)
        for k in (0, 1):
            t = im[1 + 2 * i + k].resize((w, h), Image.LANCZOS)
            dr = ImageDraw.Draw(t)
            dr.rectangle([0, 0, 58, 38], fill="#FFD60A")
            dr.text((6, 1), f"{i + 1}{'ab'[k]}", font=f, fill="black")
            sheet.paste(t, (x + k * w, y))
        br[i + 1] = sum(ImageStat.Stat(im[1 + 2 * i + k].convert("L")).mean[0] for k in (0, 1)) / 2
    first = d / "prva.jpg"
    im[0].save(first, quality=92)
    sheet.save(d / "zabery.jpg", quality=88)
    return first, d / "zabery.jpg", br


LOOK = """The image shows a vertical 3D animated short before it is rendered in full: every shot twice, "a" early and "b" late in the shot, numbered in the yellow corner. Captions are added later in the bottom third, so that part may be calm.
The words the voice says during each shot:
{WORDS}

{SEEN}List the shots that are clearly BAD, worst first. A shot is bad when: the thing the words name is missing, tiny, cut off so that nobody can tell what it is, or hidden behind something; things pass through each other or float where they should stand; a new object looks like a random heap of parts; a thing has an absurd size beside a person (a bottle as big as a man) or sits on a head; a person has no face or a strange skin colour; something hangs above the water it should float on; the thing the words name (a note, a tool) cannot be made out; the picture says something else than the words; nothing changes between a and b although the words describe an action; it looks the same as the shot before it. SHOT 1 is the hook: at first glance a stranger must see one big known thing in the middle of something extreme. The last shot must show the thing of shot 1 again.
The pictures cannot hold text, numbers, gauges, icons or counters: never ask for them, a number is only spoken. In the fix name things, their place, size and motion. A fast dive or flight is shown by the background rushing past, so the hero itself may stay in the middle in a and b.
Simple shapes and toy-like materials are the style, that is fine. A heart alone in the picture, or half sunk in the chest of an animal, is fine. Two shots with the same hero and place are bad only when the angle and size are the same too. Only real problems a viewer would notice.
serious = true when a viewer would not understand the shot or would laugh at it (hero missing, empty picture, wrong thing, broken object); false for something that could just be nicer.
Reply JSON: {"bad":[{"shot":n,"serious":true,"why":"short concrete problem and how to fix it"}]} (empty list if all are fine)."""


def _look(s, pl, first, sheet, ask):
    from . import kino
    seen = kino._blind(first) if db.get_setting("kino_blind", True) else ""
    txt = LOOK.replace("{WORDS}", "\n".join(f"{i + 1}. " + " ".join(w["w"] for w in ws) for i, (_, _, ws) in enumerate(pl))).replace(
        "{SEEN}", f'A stranger saw ONLY the very first frame, without title and sound, and said: "{seen}". The video is called "{s.get("title") or ""}". If the stranger did not recognise the main thing, shot 1 is bad.\n\n' if seen else "")
    r = ask(txt, "kino3d-review", kino.REVIEW_SYSTEM, str(sheet))
    if not isinstance(r, dict):   # bez kontroly obrazu sa 3D video nevydá
        raise RuntimeError("3D: kontrola obrazu nedala výsledok")
    return {int(b["shot"]): (str(b.get("why", ""))[:300], b.get("serious") is not False) for b in (r.get("bad") or [])[:5] if isinstance(b, dict) and str(b.get("shot", "")).isdigit() and 1 <= int(b["shot"]) <= len(pl)}


def film_for(s, pl, words, total, channel=""):
    """Skontrolovaný film k scenáru: uložený, alebo nový od AI (2 až 5 volaní). None = nepodarilo sa."""
    from . import ai, kino
    key = json.dumps([[a, b] for a, b, _ in pl]) + "3d"
    try:
        old = json.loads((WORK / f"{s['id']}.json").read_text(encoding="utf-8"))
        if old.get("plan") == key:
            return old["film"]
    except Exception:
        pass
    model = cfg().get("model") or kino.opt("kino_model") or "sonnet"   # skúška 28.12.: najlacnejší model skladal zlé zábery a po opravách nebol lacnejší
    ask = lambda p, why, system=SYSTEM, image=None: ai.ask(p, why, kind="cheap", system=system, image=image, model=model, timeout=900,
                                                           effort="low" if image or why.endswith("fix") else cfg().get("effort") or "medium")
    cuts, n = kino.cut_map(pl, words, total)[0], len(pl)
    p = (guide() + kino.opening(s) + "\n\nNOW YOUR VIDEO\nChannel: " + (channel or "-") + "\nTitle: " + str(s.get("title") or "")
         + f"\nSHOT LIST ({n} shots, word@time inside the shot)\n" + kino._shot_list(pl) + "\n\nWrite the JSON now.")
    film = ask(p, "kino3d")
    f3, errs, new = compile_film(film, pl, cuts, total)
    if errs:
        print(f"kino3d: scenár {s['id']}, oprava zoznamu:", "; ".join(errs)[:400])
        film = ask(p + "\n\nYOUR PREVIOUS ANSWER\n" + json.dumps(film, ensure_ascii=False) + "\n\nProblems:\n- " + "\n- ".join(errs[:12]) + "\nReturn the complete corrected JSON.", "kino3d-fix")
        f3, errs, new = compile_film(film, pl, cuts, total)
        if errs:
            print("kino3d: ani oprava nesedí:", "; ".join(errs)[:300])
            return None
    ugly, best = set(), None
    for round_ in range(3):   # náhľady -> oprava -> náhľady -> oprava -> posledná kontrola rozhodne
        d = _folder(s["id"], f3)
        why = geometry(d)
        first, sheet, br = stills(d, f3)
        hard = {k for k, w in why.items() if not w.startswith("small: ")}
        for k, (w, bad) in _look(s, pl, first, sheet, ask).items():
            hard |= {k} if bad else set()
            why[k] = (why[k] + "; " if k in why else "") + w
            ugly |= {it.get("t") for it in f3["shots"][k - 1]["do"]}
        rank = (1 in hard, len(hard), len(why))
        if best is None or rank < best[0]:   # oprava môže záber aj zhoršiť: platí najlepšia verzia
            best = (rank, f3, new, why)
        if not hard or round_ == 2:   # drobnosti ďalšiu opravu nestoja
            break
        print(f"kino3d: scenár {s['id']}, meniam zábery", why)
        fix = ask(p + "\n\nYOUR PREVIOUS ANSWER\n" + json.dumps(film, ensure_ascii=False) + "\n\nThe rendered frames were checked. Change ONLY these shots:\n"
                  + "\n".join(f"- shot {k}: {w}" for k, w in sorted(why.items()))
                  + '\nReply JSON {"shots":{"<number>":{complete new shot}},"things":{only corrected or new things}}', "kino3d-fix")
        ch = fix.get("shots") if isinstance(fix, dict) else None
        if not isinstance(ch, dict):
            break
        f2 = dict(film, shots=[ch[str(i + 1)] if i + 1 in why and isinstance(ch.get(str(i + 1)), dict) else sh for i, sh in enumerate(film["shots"])],
                  things=dict(film.get("things") or {}, **(fix.get("things") if isinstance(fix.get("things"), dict) else {})))
        c, errs, nw = compile_film(f2, pl, cuts, total)
        worse = {int(m[1]) for m in (re.match(r"shot (\d+): ", e) for e in errs) if m}
        if errs and worse and len(worse) < len(why):   # chybný záber ostane pôvodný, ostatné opravy platia
            print("kino3d: neprijaté opravy:", "; ".join(errs)[:300])
            f2["shots"] = [film["shots"][i] if i + 1 in worse else sh for i, sh in enumerate(f2["shots"])]
            c, errs, nw = compile_film(f2, pl, cuts, total)
        if errs:
            print("kino3d: oprava záberov nesedí:", "; ".join(errs)[:300])
            break
        film, f3, new = f2, c, nw
    (first_bad, hards, _), f3, new, why = best
    if first_bad or hards > 1:   # zlý prvý záber alebo veľa zlých záberov ani po oprave: radšej kreslené video
        print(f"kino3d: scenár {s['id']} neprešiel kontrolou:", why)
        return None
    keep({k: v for k, v in new.items() if k not in ugly}, s["id"])
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / f"{s['id']}.json").write_text(json.dumps({"plan": key, "film": f3}), encoding="utf-8")
    return f3


# ---------- vykreslenie a zloženie ----------
def frames(d, n):
    """Vykreslí snímky, ktoré ešte nie sú hotové. Naraz beží len jeden Blender."""
    o = d / "snimky"
    if _one.locked():   # Mac práve kreslí iné 3D video: skúsi pomôcť grafika od Googlu, čo nestihne, dorobí Mac
        cloud3d.render(d, o, n)
    with _one:
        left = lambda: [i for i in range(n) if not (o / f"f{i:04d}.jpg").exists()]
        todo = left()
        while todo:   # po kúskoch: keď Blender spadne, pokračuje sa od poslednej hotovej snímky
            try:
                _run([d / "film.json", "frames", f"{todo[0]}:{min(n, todo[0] + 200)}", o], 2 * 3600)
            except RuntimeError as e:
                print("kino3d:", str(e)[:200])
            now = left()
            if len(now) > len(todo) - min(5, len(todo)):   # nepribudlo nič: ďalšie pokusy nemajú zmysel
                break
            todo = now
    if not all((o / f"f{i:04d}.jpg").exists() for i in range(n)):
        raise RuntimeError("3D: chýbajú snímky")
    return o


def _cap_color(acc):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", acc or "")
    if not m:
        return "#FFD60A"
    v = [int(m[1][k:k + 2], 16) / 255 for k in (0, 2, 4)]
    if v[2] >= max(v[:2]):   # modré slovo sa na vode a oblohe stratí
        return "#FFD60A"
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return "#" + m[1] if (.2126 * v[0] + .7152 * v[1] + .0722 * v[2] + .05) / .05 >= 4.5 else "#FFD60A"


def captions(words):
    """Dvojice slov; nová dvojica aj po bodke a čiarke."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 2 or re.search(r"[.,?!;:…]$", w["w"]):
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def _caption(chunk, active, color):
    from PIL import Image, ImageDraw
    from . import media
    im = Image.new("RGBA", (1080, 340), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(340):   # jemný tmavý pás, aby sa text čítal aj na svetlom piesku
        d.line([(0, y), (1080, y)], fill=(0, 0, 0, int(105 * (1 - abs(y - 170) / 170))))
    ws, size = [re.sub(r"[.,;:]$", "", w["w"]).upper() for w in chunk], 76
    f = media._font(size)
    while d.textlength(" ".join(ws), font=f) > 780 and size > 40:
        size -= 4
        f = media._font(size)
    sp = d.textlength(" ", font=f)
    x = 540 - (sum(d.textlength(w, font=f) for w in ws) + sp * (len(ws) - 1)) / 2
    for i, w in enumerate(ws):
        d.text((x, 170), w, font=f, fill=color if i == active else "white", anchor="lm", stroke_width=7, stroke_fill="black")
        x += d.textlength(w, font=f) + sp
    return im


def assemble(o, n, f3, words, voice, out, acc, logo=None):
    """Snímky -> mp4 1080x1920 s titulkami, logom a hlasom."""
    import base64
    import io
    from PIL import Image, ImageFilter, ImageStat
    from . import media
    lg = None
    if logo:
        lg = Image.open(io.BytesIO(base64.b64decode(logo.split(",", 1)[1]))).convert("RGBA")
        lg = lg.resize((max(1, round(lg.width * 96 / lg.height)), 96), Image.LANCZOS)
    lut = []   # tmavé zábery sa zosvetlia (recept: jas 85-130), svetlé ostanú
    for sh in f3["shots"]:
        im = Image.open(o / f"f{min(n - 1, int((sh['a'] + sh['b']) / 2 * FPS)):04d}.jpg").convert("L")
        m = max(8.0, ImageStat.Stat(im).mean[0])
        g = max(.68, min(1.0, __import__("math").log(92 / 255) / __import__("math").log(m / 255))) if m < 92 else 1.0
        lut.append(None if g == 1 else [round(255 * (i / 255) ** g) for i in range(256)] * 3)
    ch, cache, color = captions(words), {}, _cap_color(acc)
    cmd = [media.ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", str(voice), "-map", "0:v", "-map", "1:a",
           "-af", "apad", "-t", f"{n / FPS:.3f}", *media.h264(18), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    k = c = 0
    try:
        for i in range(n):
            t = i / FPS
            while k + 1 < len(f3["shots"]) and t >= f3["shots"][k + 1]["a"]:
                k += 1
            im = Image.open(o / f"f{i:04d}.jpg").convert("RGB")
            if lut[k]:
                im = im.point(lut[k])
            im = im.resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
            while c + 1 < len(ch) and t >= ch[c + 1][0]["s"] - .03:
                c += 1
            if ch and t >= ch[c][0]["s"] - .03 and t < ch[c][-1]["e"] + .35:
                act = max([j for j, w in enumerate(ch[c]) if t >= w["s"] - .03], default=0)
                if (c, act) not in cache:
                    cache = {(c, act): _caption(ch[c], act, color)}
                im.paste(cache[c, act], (0, 1330), cache[c, act])
            if lg:
                im.paste(lg, (36, 60), lg)
            p.stdin.write(im.tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode(errors="ignore")
    if p.wait():
        raise RuntimeError("3D video sa nezložilo: " + err[-300:])


def events(f3, words):
    """Zvuky presne vtedy, keď sa to deje na obraze (náraz, voda, iskry) a pri číslach."""
    ev = [("num", w["s"]) for w in words if re.search(r"\d", w["w"])]
    for s in f3["shots"]:
        ev += [("bang", s["a"] + s["cam"]["shake"])] if s["cam"].get("shake") is not None else []
        ev += [(SOUND[i["fx"]], s["a"] + i["t"]) for i in s["do"] if i.get("fx") in SOUND and not i.get("loop")]
    out = []
    for k, t in sorted(ev, key=lambda x: x[1]):
        if not out or t - out[-1][1] > .25:
            out.append((k, round(t, 2)))
    return out[:40]


def make(s, out, acc, channel="", logo=None, step=lambda x: None):
    """Celé 3D krátke video. None = nevyšlo, použije sa kreslený štýl. Pri vyčerpanom limite AI chybu pustí ďalej."""
    from . import ai, explainer, kino, media
    WORK.mkdir(parents=True, exist_ok=True)
    try:
        total = media.duration(s["voice_path"]) or 0
        words = media.word_times(s["voice_path"], s["voiceover"])
        if not 3 < total < 60 or not words:
            return None
        pl = kino.plan(words, total)
        step("AI vymýšľa zábery a kontrolujem ich")
        f3 = film_for(s, pl, words, total, channel)
        if not f3:
            return None
        d, n = _folder(s["id"], f3), int(round((total + .15) * FPS))
        step("vykresľujem")
        o = frames(d, n)
        step("skladám")
        assemble(o, n, f3, words, s["voice_path"], out, acc, logo)
    except ai.AIError as e:
        if "limit" in str(e).lower():
            raise
        print("kino3d:", str(e)[:300])
        return None
    except Exception as e:
        print("kino3d:", type(e).__name__, str(e)[:300])
        return None
    db.run("UPDATE scripts SET kino=? WHERE id=?", (json.dumps({"ab": "3d", "shots": len(pl)}), s["id"]))
    kino.CUTS[str(out)] = sorted([a for a, _, _ in pl][1:] + [x for q in f3["shots"] for x in q["cuts"]])
    explainer.EVENTS[str(out)] = events(f3, words)
    tidy()
    return {"ok": True, "why": [], "scenes": len(pl), "weak": 0, "precise": len(pl), "style": "kino", "look": "3d"}


def tidy(days=4):
    """Snímky starých videí sa mažú (jedno video má asi 150 MB), zoznamy záberov ostávajú."""
    for d in WORK.iterdir():
        if d.is_dir() and time.time() - d.stat().st_mtime > days * 86400:
            shutil.rmtree(d, ignore_errors=True)


def test_file(sid):
    return WORK / f"ukazka_{int(sid)}.mp4"
