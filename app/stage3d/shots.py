"""Hotové odskúšané zábery pre 3D videá (29.12.2026).

AI len povie, ktorý druh záberu chce a ktoré veci v ňom sú ({"shot": "compare", "a": "whale", "b": "bus"}). Kde čo stojí, aké je veľké,
ako sa hýbe a kde je kamera, vypočíta tento súbor zo skutočných rozmerov vecí. Nepotrebuje Blender, preto sa dá skúšať samostatne.
info(meno) vráti {"lo": [x,y,z], "hi": [x,y,z], "flex": číslo, "real": metre, "spots": {"eye": [[x,y,z], polomer]}}.
"""
import math

UNDER, WATER, DRY = ("deep", "abyss", "seabed", "reef"), ("surface", "sunset", "storm"), ("land", "beach", "ice", "studio")
TWIN = {"penguin": "penguin_swim", "person": "freediver", "woman": "freediver", "sailor": "diver", "man": "freediver", "explorer": "diver"}   # čo sa pod vodou vymení za plávajúcu podobu
CLOUDS = ("glow_plankton",)
PEOPLE = ("person", "woman", "old_man", "sailor", "scientist", "worker", "baby")
# druh: (povinné veci, dovolené miesta - prvé je náhradné, opis pre AI)
KINDS = {
    "hero": ("a", None, "a alone, huge, moving its own way (swims, floats, stands). do: fall | rise | grow | shake | spin | pass"),
    "detail": ("a of", None, "close-up of one part of a: of = eye | head | tail | top | bottom | middle. The camera slides over it. With at the camera first shows the whole a and jumps in on the word"),
    "compare": ("a b", None, "a and b side by side at their TRUE sizes (from the real metres). of = eye compares only the eye of a with b (ratio = how many times it is bigger than b, 1 = same)"),
    "stack": ("a b n", None, "a beside a row or tower of n copies of b (\"as long as 3 buses\"), they appear one by one from at"),
    "amounts": ("n n2", ("studio",), "two towers of cubes that grow, heights n : n2 (times, prices, shares). a and b optional: the things standing on top"),
    "giant": ("a b", None, "small a in front, huge b rising behind it: shows how enormous b is"),
    "dive": ("a", ("deep",), "a rushes head first into the deep, water gets darker, depth marks fly past"),
    "depths": ("a b ratio", ("deep",), "a and b sink side by side, a stops, b goes on ratio times deeper"),
    "sink": ("a", WATER, "a (ship, car, box) tips over and goes under the waves"),
    "leap": ("a", WATER, "a jumps out of the water and splashes back"),
    "drop": ("a", None, "a falls from above and lands on at: splash on water, dust on ground. b optional = the thing it lands on, which jumps"),
    "crash": ("a b", None, "a races into b, on at they hit, b is thrown back"),
    "chase": ("a b", None, "b hunts a, both at full speed, b gets closer"),
    "pull": ("a", None, "a hangs on a rope and is pulled up out of the picture's depth. do: down = lowered"),
    "swarm": ("a n", None, "a cloud or school of n copies of a. b optional = the hero in the middle of it"),
    "reveal": ("a b", None, "b hides a, on at b moves away and a is there"),
    "swap": ("a b", None, "a turns into b on at (before and after, whole and broken)"),
    "distance": ("a b", None, "a in front, b far away and tiny behind it, a light signal flies from b to a on at (a spots b from 100 metres away, a glow in the distance)"),
    "across": ("a b", None, "a at one end of b, a light runs along the whole length of b: shows how FAR something is (\"farther than a football pitch\": b football_pitch)"),
    "dark": ("a", ("deep",), "black deep sea, only glowing specks, a drifts out of the dark into a beam of light"),
    "beat": ("a", ("studio", "deep"), "a (heart, lungs, brain) alone and huge, pulsing. rate = [beats per second at the start, at the end]"),
    "meet": ("a b", None, "a (often a person) stands next to b at true size and turns to it"),
}
YAW = [(-28, -10), (24, 6), (-12, 14), (34, 16)]


def r2(v):
    return [round(float(x), 3) for x in v]


class Thing:
    def __init__(self, name, info, size=None, long=None):
        d = info(name)
        self.name, self.lo, self.hi, self.flex = name, list(d["lo"]), list(d["hi"]), d.get("flex") or 0
        self.w = [b - a for a, b in zip(self.lo, self.hi)]
        self.max = max(self.w)
        self.go = d.get("go") if not self.flex else None   # walk = zviera, drive = vozidlo
        self.real, self.spots = float(d.get("real") or 0), d.get("spots") or {}
        self.s = size or (long / self.max if long else 1)

    def ext(self, k):
        return self.w[k] * self.s

    def low(self):   # výška, v ktorej vec stojí na zemi
        return -self.lo[2] * self.s

    def mid(self):   # posun, aby bol stred veci v z = 0
        return -(self.lo[2] + self.hi[2]) / 2 * self.s

    def item(self, i, at, **k):
        return {"t": self.name, "id": i, "at": r2(at), "size": round(self.s, 4), **{a: b for a, b in k.items() if b is not None}}


def level(t, place, up=0.):
    """Výška veci na danom mieste: na zemi stojí, vo vode pláva v strede."""
    if place in ("deep", "space"):
        return t.mid() + up
    if place in WATER:
        return (-t.lo[2] * t.s - .55 * t.ext(2) if t.flex else 0) + up
    if t.flex:   # stage.py plávajúce zviera na zemi vždy zdvihne aspoň o štvrtinu jeho výšky, tu preto o trochu viac
        return t.low() + .35 * max(.3, t.ext(2)) + (.5 if place in UNDER else .05) + up
    return t.low() + up


def life(t, place):
    if t.flex:
        return "swim"
    if t.go == "walk" and place in DRY:
        return "walk"
    return "bob" if place in WATER else "sway" if place in ("deep", "space") else None


def expand(sh, info, i=0):
    """Záber od AI (časy sú už v sekundách) -> {"do": [...], "cam": {...}, "place": ...} pre stage.py."""
    sh = dict(sh, **{x: "glow_fish" for x in ("a", "b") if sh.get(x) in ("light_dot", "glow_specks", "depth_line")})   # pomocné veci nehrajú
    kind, T = sh["shot"], max(.6, sh["b_"] - sh["a_"])
    need, places, _ = KINDS[kind]
    place = sh.get("place")
    night = place == "midnight"   # čierna hĺbka: všetko ako v deep, len po tme a so svietiacimi bodkami
    place = "deep" if night else place
    place = place if not places or place in places else places[0]
    K = sh.get("at")
    K = min(max(.05, float(K)), T - .25) if K is not None else None
    yaw, n = list(YAW[i % 4]), int(min(30, max(1, sh.get("n") or 5)))
    wet = lambda x: TWIN.get(x, x) if place in UNDER else x
    a, b = wet(sh.get("a")), wet(sh.get("b"))
    out = {"place": place}
    lin = lambda to, d=T, at=0., **k: {"at": round(at, 3), "to": r2(to), "d": round(max(.05, d), 3), "ease": k.pop("ease", "linear"), **k}
    bub = lambda i_, s=.7: [{"fx": "bubbles", "at": i_, "t": 0, "loop": 1, "size": s}] if place in UNDER else []
    big = lambda x: place in WATER and float(info(x).get("real") or 0) >= 10   # lode sú na mori väčšie ako vlny
    mk = lambda name, long: Thing(name, info, long=long * (2.6 if big(name) else 1))
    do, cam = [], {}
    snow = {"col": "#f2f8ff"} if place == "ice" else {}
    calm = {"follow": 0, "aim_t": round(T, 3)}   # kamera od začiatku mieri tam, kde veci skončia
    slim = lambda t: t.w[0] > 2.4 * max(t.w[1], t.w[2])   # dlhú vec vidno na výšku najlepšie šikmo
    if a and slim(Thing(a, info)):
        yaw = [44, 54] if i % 2 else [-52, -40]

    if kind == "hero":
        A = mk(a, 5)
        z, mv, go, act = level(A, place), life(A, place), [], sh.get("do")
        k0 = K if K is not None else 0
        at = [0, 0, z]
        if act == "fall":
            at = [0, 0, z + 5]
            go = [lin([0, 0, z], min(.8, T * .4), k0, ease="fall")]
        elif act == "rise":
            at = [0, 0, z - (4 if place in UNDER or place in WATER else 0)]
            go = [lin([0, 0, z + 1], T * .8, k0, ease="out")]
        elif act == "grow":
            go = [{"at": round(k0, 3), "size": round(A.s * 1.3, 4), "d": round(max(.4, min(1.2, T - k0)), 3)}]
        elif act in ("shake", "spin"):
            mv = act
        elif act == "pass" or A.flex or A.go and place in DRY:   # zviera pláva dopredu, nestojí na mieste
            at, go = [-A.ext(0) * .3, 0, z], [lin([A.ext(0) * .3, 0, z])]
        do = [A.item("a", at, mv=mv, go=go)] + (bub("a") if A.flex else [])
        if act == "fall" and place not in ("deep", "space"):
            do.append({"fx": "splash" if place in WATER else "dust", "at": [0, 0, .1], "t": round(k0 + min(.8, T * .4), 3), "size": 1.1, **snow})
        cam = {"on": "a", "fill": [.86, .98], "yaw": yaw, "pitch": [8, 4]}

    elif kind == "detail":
        A = mk(a, 6)
        z = level(A, place)
        c, r = spot(A, sh.get("of"))
        go = [lin([.5, 0, z])] if A.flex else []
        do = [A.item("a", [0, 0, z], mv="sway" if A.flex else life(A, place), go=go)] + bub("a", .5)
        end = A.flex and sh.get("of") in ("eye", "head")
        y = [38, 24] if end else [-40, -26] if sh.get("of") == "tail" else [yaw[0], yaw[1]]
        do += [{"fx": "bubbles", "at": r2([c[0] * A.s, -A.ext(1), z - A.ext(2)]), "t": 0, "loop": 1, "size": .4}] if place in UNDER else []
        cam = {"on": "a", "spot": [*c, r], "fill": [.8, 1.0], "yaw": y, "pitch": [58, 40] if sh.get("of") == "top" and not A.flex else [6, 3]}
        if K is not None and K > .5 and i:   # prvý záber videa začína rovno pri detaile
            cam["zoom_at"] = round(K, 3)

    elif kind in ("compare", "meet") and sh.get("of") and not mk(a, 5).flex and place in DRY:   # stojaca vec: druhá visí vedľa hlavy, nič sa nedvíha zo zeme
        A = mk(a, 6)
        z = level(A, place)
        c, r = spot(A, sh["of"])
        q = float(sh.get("ratio") or 0) or 1
        B = Thing(b, info, long=2 * r * A.s / min(6, max(.15, q)))
        x, y, zz = A.hi[0] * A.s + B.ext(0) / 2 + .4 * r * A.s, c[1] * A.s, z + c[2] * A.s
        off = [-(B.lo[k] + B.hi[k]) / 2 * B.s for k in range(3)]
        do = [A.item("a", [0, 0, z], mv=None), B.item("b", [x + off[0], y + off[1], zz + off[2]], mv="bob", go=[lin([x + off[0] - .06 * r * A.s, y + off[1], zz + off[2]])])]
        lo, hi = c[0] * A.s - r * A.s, x + B.ext(0) / 2
        cam = {"on": [(lo + hi) / 2, y, zz], "span": max(hi - lo, 2.4 * r * A.s), "fill": .95, "yaw": [-8, 6], "pitch": [5, 3]}

    elif kind in ("compare", "meet") and sh.get("of"):   # časť veci oproti inej veci
        A = mk(a, 7)
        z = level(A, place)
        c, r = spot(A, sh["of"])
        q = float(sh.get("ratio") or 0) or (r * 2 * A.real / A.max / Thing(b, info).real if A.real and Thing(b, info).real else 1)
        B = Thing(b, info, long=2 * r * A.s / min(6, max(.15, q)))
        gap = .45 * r * A.s   # vec visí presne pod okom, mimo obrysu tela: obraz je na výšku a nevyzerá to ako druhé oko
        drop = max(r, min(1.8 * r, c[2] - A.lo[2])) * A.s + gap + B.ext(2) / 2
        if place not in ("deep", "space"):   # nad zemou musí byť miesto
            z += max(0, drop + B.ext(2) / 2 + .3 - z - c[2] * A.s)
        zz, x, y = z + c[2] * A.s, c[0] * A.s, c[1] * A.s
        off = [-(B.lo[k] + B.hi[k]) / 2 * B.s for k in range(3)]
        do = [A.item("a", [0, 0, z], mv=None, noshadow=1), B.item("b", [x + off[0], y + off[1], zz - drop + off[2]], mv="bob", go=[lin([x + off[0] + .06 * r * A.s, y + off[1], zz - drop + off[2]])])] + bub("a", .4)
        lo, hi = zz - drop - B.ext(2) / 2, zz + r * A.s
        cam = {"on": [x, y, (lo + hi) / 2], "span": max((hi - lo) * 1.12, 2.9 * r * A.s, B.ext(0) * 1.4), "fill": .95, "yaw": [-8, 6], "pitch": [4, 2]}

    elif kind in ("compare", "meet"):
        A, B = Thing(a, info), Thing(b, info)
        q = min(12., max(1 / 12, float(sh.get("ratio") or 0) or (A.real / B.real if A.real and B.real else 1.)))
        A.s, B.s = (6 / A.max, 6 / q / B.max) if q >= 1 else (6 * q / A.max, 6 / B.max)
        go = lambda p, s: [lin(p, .5, max(0, min(K - .3, .3 * T)), ease="out")] if K is not None and K > .4 else []
        high = lambda t: t.w[2] > 1.15 * max(t.w[0], t.w[1] * .8)
        if high(A) or high(B) or place in WATER:   # vysoké veci: vedľa seba
            ra, rb = (0 if A.w[0] < 2 * A.w[1] or place in WATER else 25 if kind == "compare" else 0), (0 if B.w[0] < 2 * B.w[1] else 25)
            g = .12 * max(A.ext(0), B.ext(0), 1.5)
            xa, xb = -A.ext(0) - g / 2 - A.lo[0] * A.s, g / 2 - B.lo[0] * B.s
            pa, pb = [xa, 0, level(A, place)], [xb, 0, level(B, place)]
            if place in ("deep", "space"):   # spodky v jednej výške
                pa[2], pb[2] = A.low(), B.low()
            st = [xb + 7, 0, pb[2]]
            pitch, y = [8, 5], [14, -4]
        elif place in ("deep", "space"):   # dlhé veci: pod sebou, oba začínajú na ľavom kraji
            g = .35 * max(min(A.ext(2), B.ext(2)), .5)
            pa = [-A.lo[0] * A.s - 3, 0, g / 2 + A.low()]
            pb = [-B.lo[0] * B.s - 3, 0, -g / 2 - B.hi[2] * B.s]
            st, ra, rb, pitch, y = [pb[0] + 8, 0, pb[2]], 0, 0, [8, 4], [32, 42]
        else:   # dlhé veci na zemi: menšia vpredu, pohľad zhora
            f = A if A.max * A.s <= B.max * B.s else B
            e = B if f is A else A
            y0 = -(e.ext(1) + f.ext(1)) / 2 - .4 - .75 * f.ext(2)   # vysoká vec vpredu nesmie zakryť zadnú
            pos = {id(e): [-e.lo[0] * e.s - 3, 0, level(e, place)], id(f): [-f.lo[0] * f.s - 3, y0, level(f, place)]}
            pa, pb = pos[id(A)], pos[id(B)]
            st, ra, rb, pitch, y = [pb[0] + 8, pb[1], pb[2]], 0, 0, [34, 26], [26, 36]
        gb = go(pb, 1)
        do = [A.item("a", pa, mv=life(A, place) if A.flex or A.go or place in WATER else None, rot=ra or None), B.item("b", st if gb else pb, mv=life(B, place) if B.flex or B.go or place in WATER else None, rot=rb or None, go=gb or None)]
        if not gb and not A.flex and not B.flex and place not in WATER:   # aspoň niečo sa pohne: druhá vec dosadne
            do[1]["at"] = r2([pb[0], pb[1], pb[2] + 1.2])
            do[1]["go"] = [lin(pb, .4, .1, ease="fall")]
        cam = {"on": ["a", "b"], "fill": [.9, 1.0], "yaw": y, "pitch": pitch, **calm}

    elif kind == "stack":
        A, B = mk(a, 6), Thing(b, info)
        up = A.w[2] > A.w[0]
        k = 2 if up else 0
        n = min(12, n)
        B.s = A.ext(k) / n / B.w[k] * .97
        step = A.ext(k) / n
        g = .15 * A.ext(0 if up else 2) + .3
        for j in range(n):
            if up:
                p = [g + (A.ext(0) + B.ext(0)) / 2, 0, j * step - B.lo[2] * B.s]
            else:
                front = -(A.ext(1) + B.ext(1)) / 2 - .3 - .75 * B.ext(2)
                p = [-A.ext(0) / 2 + j * step - B.lo[0] * B.s, 0 if place in ("deep", "space") else front, -g - A.ext(2) / 2 - B.hi[2] * B.s if place in ("deep", "space") else level(B, place)]
            do.append(B.item(f"b{j}", p, **{"in": round((K or .2) + j * min(.35, max(.1, (T - (K or .2) - .5) / n)), 3)}))
        pa = [-(A.lo[0] + A.hi[0]) / 2 * A.s, 0, A.low() if up else level(A, place)]
        do.insert(0, A.item("a", pa, mv=life(A, place) if A.flex else None))
        cam = {"on": ["a", f"b{n - 1}", "b0"], "fill": [.92, 1.0], "yaw": [16, 4] if up or place in ("deep", "space") else [18, 30], "pitch": [8, 5] if up or place in ("deep", "space") else [36, 28]}
        if place in ("deep", "space") and not up:
            cam["yaw"] = [28, 38]
        cam.update(calm)

    elif kind == "amounts":
        p, q = float(sh.get("n") or 1), float(sh.get("n2") or 1)
        m = max(p, q)
        h = [max(.35, 6 * v / m) for v in (p, q)]
        for j, (cube, name) in enumerate((("blue_cube", a), ("orange_cube", b))):
            C = Thing(cube, info)
            cnt = max(1, round(h[j] / .75))
            C.s = min(1.3, h[j] / cnt / C.w[2])
            x = -1 if j == 0 else 1
            for u in range(cnt):
                do.append(C.item(f"{cube[0]}{u}", [x, 0, u * C.ext(2) + C.low()], **{"in": round(.08 + (j * .35 if K is None else j * K) + u * .09, 3)}))
            if name:
                N = mk(name, 1.7)
                z = cnt * C.ext(2)
                do.append(N.item("top%d" % j, [x, 0, .75 * z + N.low() + 1.5], go=[lin([x, 0, z + N.low()], .45, .25 + (j * .35 if K is None else j * K) + cnt * .09, ease="fall")]))
        big = "b" if p >= q else "o"
        top = max(int(d["id"][1:]) for d in do if d["id"][0] == big and d["id"][1:].isdigit())
        cam = {"on": ["b0", "o0", f"{big}{top}"] + [d["id"] for d in do if d["id"].startswith("top")], "fill": [.9, .98], "yaw": [16, 2], "pitch": [10, 6], **calm}

    elif kind == "giant":
        A, B = mk(a, 2), mk(b, 13)
        if B.w[2] < .5 * B.max:   # dlhá obrovská vec ide naprieč cez celý obraz
            B.s *= 1.3
        za = level(A, place)
        zb = level(B, place) if place not in ("deep", "space") else B.mid() + 2
        y = max(4, (B.ext(2) - 1) / .3 - 6) + B.ext(1) / 2   # vysoká vec stojí ďalej, aby bola v obraze celá
        xb = 3.4 - B.hi[0] * B.s if B.w[0] > 1.3 * B.w[1] and B.max == B.w[0] else 1   # nad hrdinom je hlava, nie chvost
        ga = [lin([.7, -1, za])] if A.flex or A.go or a in PEOPLE else []
        do = [A.item("a", [-.7 if ga else 0, -1, za], mv=life(A, place), go=ga, rot=None if ga else -20), B.item("b", [xb, y, zb], mv=life(B, place) if B.flex or B.go else None, go=[lin([xb + (.8 if B.flex else -.8), y, zb])] if B.flex or place in WATER else None)]
        if place == "studio":   # v štúdiu je hneď za hrdinom stena
            out["place"] = "land"
        cam = {"on": "a", "fill": [.8, .62] if slim(A) and A.flex else [.46, .36], "yaw": [6, -4], "pitch": [1, -3], "free": 1}

    elif kind == "dive":
        A = mk(a, 3.2)
        D = min(14, max(7, 3.6 * T))
        head = [0, 62, 0] if A.flex else None
        L = 1.5 + (A.ext(2) / 2 if A.flex else A.ext(0) / 2)
        do = [A.item("a", [0, 0, 4], rot=head, mv="swim" if A.flex else "sway", go=[lin([0, 0, 4 - D])]), {"t": "depth_line", "id": "line", "at": r2([L if not A.flex else L + .6, .5, 0])}] + bub("a", .9)
        cam = {"on": "a", "fill": [.85, .75], "yaw": [-30, -12] if i % 2 else [8, -6], "pitch": [22, 14]}

    elif kind == "depths":
        A, B = mk(a, 3), mk(b, 3.4)
        q = min(4., max(1.3, float(sh.get("ratio") or 2)))
        deep = 6.5
        ha, hb = ([0, 60, 0] if t.flex else None for t in (A, B))
        do = [{"t": "depth_line", "id": "line", "at": [0, .6, 0]},
              A.item("a", [-1.2, 0, 1], rot=ha, mv=life(A, place), go=[lin([-1.2, 0, 1 - deep / q], T * .75 / q)]),
              B.item("b", [1.2, 0, 1], rot=hb, mv=life(B, place), go=[lin([1.2, 0, 1 - deep], T * .75)])] + bub("b", .7)
        cam = {"on": ["a", "b"], "fill": [.92, .95], "yaw": [10, -8], "pitch": [6, 8]}

    elif kind == "sink":
        A = mk(a, 6)
        tilt = -28 if A.w[0] > A.w[2] * .9 else 20
        h = A.ext(2)
        do = [A.item("a", [0, 0, 0], mv="sway", go=[lin([.4, 0, -.25 * h], T * .45, K or 0, rot=[4, tilt, 0], ease="smooth"), lin([.8, 0, -.62 * h], T, (K or 0) + T * .45, rot=[6, tilt * 1.4, 0], ease="smooth")]),
              {"fx": "foam", "at": [0, 0, .05], "t": 0, "loop": 1, "size": 2.2}, {"fx": "splash", "at": [A.ext(0) * .35, -.6, 0], "t": round((K or 0) + .3, 3), "size": 1.2}]
        cam = {"on": "a", "fill": [.92, .85], "yaw": [-24, -8], "pitch": [9, 12], "aim": [0, 0, .2 * h], "free": 1}

    elif kind == "leap":
        A = mk(a, 5.5)
        t0 = max(0, (K or .45) - .45)
        up = max(1.3, 1.1 * A.ext(2))
        x = A.ext(0) * .55
        f = min(3., max(1., T - t0 - .2))   # skok spomalene vyplní celý záber
        low = -A.max * A.s * .4
        do = [A.item("a", [-x, 0, low], rot=[0, -60, 0], mv="swim", go=[lin([0, 0, up], f * .5, t0, rot=[0, 0, 0], ease="out"), lin([x, 0, low], f * .5, t0 + f * .5, rot=[0, 60, 0], ease="fall")]),
              {"fx": "splash", "at": [-x * .8, 0, 0], "t": round(t0 + .08, 3), "size": 1.4}, {"fx": "splash", "at": [x * .8, 0, 0], "t": round(t0 + f * .85, 3), "size": 1.7}, {"fx": "foam", "at": [0, 0, .05], "t": 0, "loop": 1, "size": 1.6}]
        cam = {"on": [0, 0, up * .45], "span": A.ext(0) * .92, "fill": .95, "yaw": [-14, 6], "pitch": [7, 9], "shake": round(t0 + f * .9, 3)}

    elif kind == "drop":
        A = mk(a, 4.6 if place in WATER and not b else 3.4)
        hit = K if K is not None else min(.7, T * .35)
        B = mk(b, 3.8) if b else None
        zb = level(B, place) if B else 0
        top = zb + B.hi[2] * B.s if B else 0
        z = top + (A.low() if B or place not in WATER else .12 * A.ext(2)) if place not in ("deep", "space") or B else A.mid()
        d = min(.75, max(.25, hit))
        go = [lin([0, 0, z], d, hit - d, ease="fall")]
        water = place in WATER and not B
        if not water:   # odskok
            go += [lin([.15, 0, z + .35], .16, hit, ease="out"), lin([.3, 0, z], .2, hit + .16, ease="fall")]
        do = [A.item("a", [0, 0, z + 6], go=go, mv="bob" if water else None), {"fx": "splash" if water else "dust", "at": [0, -.3, top + .1], "t": round(hit, 3), "size": 1.0 if B else 1.6, **({} if water else snow)}]
        if B:
            do.insert(1, B.item("b", [0, 0, zb], mv="bob" if place in WATER else None, go=None if place in WATER else [lin([0, 0, zb + .25], .12, hit, ease="out"), lin([0, 0, zb], .16, hit + .12, ease="fall")]))
            do.append({"fx": "debris", "at": [0, -.3, top], "t": round(hit, 3), "size": .7})
        H = top + A.ext(2) * 1.15
        cam = {"on": [0, 0, (zb + (B.lo[2] * B.s if B else 0) + H) / 2], "span": max(H * .95, A.ext(0) * 1.15, B.ext(0) * 1.1 if B else 0), "fill": .95, "yaw": yaw, "pitch": [10, 6], "shake": round(hit, 3)}

    elif kind == "crash":
        A, B = mk(a, 4), mk(b, 4)
        if A.real and B.real:   # skutočný pomer, ale nikto nie je maličký
            q = min(2.4, max(1 / 2.4, A.real / B.real))
            A.s, B.s = A.s * min(1.25, q ** .5 * 1.1), B.s * min(1.25, q ** -.5 * 1.1)
        hit = K if K is not None else T * .4
        za, zb = level(A, place), level(B, place)
        if place in ("deep", "space") or A.flex or B.flex:
            zb = za + (A.lo[2] + A.hi[2]) / 2 * A.s - (B.lo[2] + B.hi[2]) / 2 * B.s
            if place not in ("deep", "space"):
                zb = max(zb, level(B, place))
        gap = A.hi[0] * A.s - B.lo[0] * B.s
        run = min(9., 7 * hit + 1.5)
        rest = max(.4, T - hit)
        do = [A.item("a", [-gap * .5 - run, 0, za], mv=life(A, place) if A.flex or A.go else None, go=[lin([-gap * .5, 0, za], hit), lin([-gap * .5 + .25, 0, za], rest, hit, rot=[0, 0, 6], ease="out")]),
              B.item("b", [gap * .5, 0, zb], mv=life(B, place) if B.flex or place in WATER else None, go=[lin([gap * .5 + 1.3, 0, zb], min(.9, rest), hit, rot=[0, 7, -16], ease="out")]),
              {"fx": "debris", "at": r2([0, -.4, za + (A.lo[2] + A.hi[2]) / 2 * A.s]), "t": round(hit, 3), "size": 1.1}, {"fx": "splash" if place in WATER else "bubbles" if place in UNDER else "dust", "at": [0, -.3, .2], "t": round(hit, 3), "size": 1.4}]
        cam = {"on": [.1, 0, max(za + (A.lo[2] + A.hi[2]) / 2 * A.s, .3)], "span": (A.ext(0) + B.ext(0)) * .72, "fill": .95, "yaw": [-32, -18], "pitch": [12, 8], "shake": round(hit, 3)}

    elif kind == "chase":
        A, B = mk(a, 2.4), mk(b, 5)
        if A.real and B.real:
            A.s = max(.42, min(1.2, A.real / B.real)) * 5 / A.max
        za, zb = level(A, place, .3), level(B, place)
        if place in ("deep", "space"):
            za, zb = A.mid(), B.mid()
        g0, g1 = B.hi[0] * B.s - A.lo[0] * A.s + 1.6, B.hi[0] * B.s - A.lo[0] * A.s + .25
        go = 1.7 * T
        do = [A.item("a", [g0, 0, za], mv=life(A, place), go=[lin([g1 + go, 0, za])]), B.item("b", [0, 0, zb], mv=life(B, place), go=[lin([go, 0, zb])])] + bub("b", 1)
        cam = {"on": ["a", "b"], "fill": [.86, .96], "yaw": [40, 30], "pitch": [8, 5]}
        out["place"] = "seabed" if place == "reef" else place   # pred koralmi sa nedá plávať rýchlo

    elif kind == "pull":
        A = mk(a, 3.6)
        down = sh.get("do") == "down"
        z = level(A, place) if place not in WATER else -.3 * A.ext(2)
        go = [lin([0, 0, z], T * .8, K or 0, ease="smooth")] if down else [lin([0, 0, z + 4.5], T - (K or 0), K or 0, ease="smooth")]
        x, y = (A.lo[0] + A.hi[0]) / 2, (A.lo[1] + A.hi[1]) / 2
        do = [A.item("a", [0, 0, z + (4.5 if down else 0)], mv="sway", go=go), {"rope": [["a", round(x * A.s, 3), round(y * A.s, 3), round((A.hi[2] - .06 * A.w[2]) * A.s, 3)], [0, 0, 26]], "mat": "steel", "r": .07}]
        do += bub("a", .9) or [{"fx": "splash" if place in WATER else "dust", "at": [0, -.2, .1], "t": round((K or 0) + (T * .7 if down else .1), 3), "size": 1.1}]
        cam = {"on": "a", "fill": [.8, .9], "yaw": yaw, "pitch": [5, -4], "follow": .85}

    elif kind == "swarm":
        A = mk(a, 9 if a in CLOUDS else 1.15 if b else 1.5)
        B = mk(b, 4.2) if b else None
        n = max(6, min(24, n))
        z = 0 if place in ("deep", "space") else 3.2
        do = [A.item("a", [-1.2, 1.6 + B.ext(1) / 2 if B else 0, z], mv="swim" if A.flex else "bob", n=n, swarm=2.4 if not B else 2.9, go=[lin([1.2, 1.6 + B.ext(1) / 2 if B else 0, z + .3])])]
        if a in CLOUDS:   # žiariaci planktón: niekoľko oblakov okolo hrdinu
            t0 = min(K if K is not None else 0, .35 * T)
            do = [A.item(f"a{j}", [x, y, z + q], mv="drift", **({"in": round(t0 + (j - 1) * .3, 3)} if j else {})) for j, (x, y, q) in enumerate(((0, 3, .6), (0, -.9, 0), (.6, .4, -.5), (-.5, .8, .5)))]
        elif place in WATER and not A.flex:   # plávajúce veci ležia na hladine v rade za sebou
            m = max(3, min(7, round(n ** .5)))
            do = [A.item(f"a{j}", [(j % m - (m - 1) / 2) * 2.0 + (j // m % 2) * .9 - .5, (j // m) * 2.1, 0], mv="bob", rot=(j * 77) % 360, go=[lin([(j % m - (m - 1) / 2) * 2.0 + (j // m % 2) * .9 + .5, (j // m) * 2.1, 0])]) for j in range(min(18, n))]
        elif place in DRY:
            m = max(3, min(6, round(n ** .5)))
            do = [A.item(f"a{j}", [(j % m - (m - 1) / 2) * 1.75 + (j // m % 2) * .8, (j // m) * 1.8, A.low() + 5], go=[lin([(j % m - (m - 1) / 2) * 1.75 + (j // m % 2) * .8, (j // m) * 1.8, A.low()], .5, .06 * j, ease="fall")]) for j in range(min(18, n))]
        if B:
            do.insert(0, B.item("b", [-.5 if B.flex else 0, -1.4 if place in DRY or place in WATER else 0, level(B, place) if place not in ("deep", "space", "seabed", "reef", "abyss") else z + B.mid()], mv=life(B, place), go=[lin([.5, 0, z + B.mid() - (.9 if a in CLOUDS else 0)])] if B.flex and place in UNDER else None, rot=[0, 16, 0] if a in CLOUDS and B.flex else None))
            cam = {"on": "b", "fill": [.72, .8], "yaw": yaw, "pitch": [10, 6]}
        elif place in UNDER or place == "space":
            cam = {"on": [0, 0, z], "span": 4.6, "fill": 1, "yaw": yaw, "pitch": [6, 3]}
        else:
            cam = {"on": [0, 1.5, .5], "span": 5, "fill": 1, "yaw": yaw, "pitch": [30, 20]}

    elif kind == "reveal":
        A, B = mk(a, 4), mk(b, 4)
        k0 = K if K is not None else T * .3
        za, zb = level(A, place), level(B, place)
        yb = -(A.ext(1) + B.ext(1)) / 2 - .5
        do = [A.item("a", [0, 0, za], mv=life(A, place) or "shake"), B.item("b", [0, yb, zb], mv=life(B, place), go=[lin([9, yb, zb], .8, k0, ease="smooth")])]
        cam = {"on": "a", "fill": [.56, .95], "yaw": [-3, 8], "pitch": [5, 7], "free": 1}

    elif kind == "swap":
        A, B = mk(a, 4.5), mk(b, 4.5)
        k0 = K if K is not None else T * .5
        mv = "sway" if place in ("deep", "space") else "bob" if place in WATER else None
        do = [A.item("a", [0, 0, level(A, place)], mv="shake" if k0 < 1.6 or not mv else mv, out=round(k0, 3)),
              B.item("b", [0, 0, level(B, place)], mv=mv, go=[{"at": round(k0 + .1, 3), "size": round(B.s * 1.12, 4), "d": round(max(.4, T - k0 - .1), 3)}], **{"in": round(k0, 3)}),
              {"fx": "bubbles" if place in UNDER else "steam" if place not in WATER else "splash", "at": [0, -1.2, 1], "t": round(max(0, k0 - .15), 3), "d": .8, "size": 1.3}]
        cam = {"on": ["a", "b"], "fill": [.86, .96], "yaw": yaw, "pitch": [9, 5], "shake": round(k0, 3)}

    elif kind == "dark":
        A = mk(a, 5)
        z = level(A, place) + (1.2 if place == "abyss" else 0)
        x = A.ext(0) * .45
        do = [A.item("a", [-x, 1.5, z], mv="swim" if A.flex else "sway", go=[lin([x * .2, 0, z], T)]), {"t": "glow_specks", "id": "g", "at": r2([0, 2.5, z + .3]), "size": 1, "mv": "drift"}]
        cam = {"on": "a", "fill": [.8, .95], "yaw": yaw, "pitch": [5, 2]}
        out["dark"] = .5

    elif kind == "distance":
        A, B = mk(a, 3.4), mk(b, 6)
        up = 5.6 if place in ("deep", "space") else 0
        za, zb = level(A, place), level(B, place) + up
        P, Q = [.6, -.6, za + (A.lo[2] + A.hi[2]) / 2 * A.s], [1.6, 29, zb + (B.lo[2] + B.hi[2]) / 2 * B.s]
        do = [A.item("a", [-.9, 0, za], mv=life(A, place), go=[lin([-.4, 0, za])], rot=35 if A.w[0] > A.w[1] else None), B.item("b", [2.6, 30, zb], mv=life(B, place), go=[lin([1.4, 30, zb])])]
        t0 = K if K is not None else .3
        t0 = min(t0, .4 * T)
        for j in range(5):   # svetelný signál letí od b k a
            t1 = t0 + j * .28
            do.append({"t": "light_dot", "id": f"d{j}", "at": r2(Q), "size": round(.6 - .06 * j, 3), "in": round(t1, 3), "go": [{"at": round(t1, 3), "to": r2(P), "size": .1, "d": round(max(.5, min(1.6, T - t1 - .2)), 3), "ease": "linear"}], "out": round(t1 + max(.5, min(1.6, T - t1 - .2)), 3)})
        if night:
            do.append({"t": "glow_plankton", "id": "h", "at": r2([Q[0] + .4, Q[1] - 1, Q[2]]), "size": .9, "mv": "drift"})   # žiara okolo vzdialeného tvora
        cam = {"on": "a", "fill": [.98, .9], "yaw": [-9, -4], "pitch": [4, 3], "free": 1}

    elif kind == "across":
        B = mk(b, 9)
        A = mk(a, 2.6)
        place = out["place"] = "studio" if A.flex else "land"
        night = False
        zb, x = level(B, place), B.ext(0) / 2
        top = zb + B.hi[2] * B.s
        za = max(level(A, place), top + A.low() + (.3 if A.flex else 0))
        t0 = min(K if K is not None else .3, .4 * T)
        d = max(.6, min(1.8, T - t0 - .3))
        do = [B.item("b", [0, 0, zb]), A.item("a", [-x + .3, 0, za], mv=life(A, place)),
              {"t": "light_dot", "id": "d", "at": r2([-x + .3 + A.ext(0) / 2, 0, za + (A.lo[2] + A.hi[2]) / 2 * A.s]), "size": .32, "in": round(t0, 3), "go": [lin([x, 0, za + (A.lo[2] + A.hi[2]) / 2 * A.s], d, t0)]}]
        for j in range(8):
            do.append({"t": "light_dot", "id": f"d{j}", "at": r2([-x + .3 + A.ext(0) / 2 + (2 * x - .3 - A.ext(0) / 2) * (j + 1) / 8, 0, za + (A.lo[2] + A.hi[2]) / 2 * A.s]), "size": .16, "in": round(t0 + d * (j + 1) / 8, 3)})
        cam = {"on": "b", "fill": [1., 1.05], "yaw": [-64, -56], "pitch": [36, 30]}
        if A.flex:   # morské zviera: pokojné tmavomodré štúdio
            sh["col"] = "#0f3f63"

    elif kind == "beat":
        A = mk(a, 4)
        do = [A.item("a", [0, 0, level(A, place)], mv="beat", rate=sh.get("rate") or 1.2)]
        cam = {"on": "a", "fill": [.72, .84], "yaw": [-20, 14], "pitch": [6, 4]}

    if night and "dark" not in out and place in UNDER:
        out["dark"] = .5
        o = do[0].get("at", [0, 0, 0])
        do.append({"t": "glow_specks", "id": "g", "at": r2([0, 3, o[2]]), "size": 1.2, "mv": "drift", **({"go": [lin([0, 3, do[0]["go"][-1]["to"][2]])]} if kind == "dive" else {})})
    if sh.get("col"):
        out["col"] = sh["col"]
    for it in do:   # nič prázdne
        for k in ("go", "rot", "mv"):
            if k in it and not it[k]:
                del it[k]
    return dict(out, do=do, cam=cam)


def spot(t, of):
    """Miesto na veci (v jej vlastných súradniciach) a polomer výrezu: oko z modelu, ostatné z rozmerov."""
    if of in t.spots:
        c, r = t.spots[of]
        return list(c), max(float(r) * 1.7, t.max * .02)
    m = [(a + b) / 2 for a, b in zip(t.lo, t.hi)]
    k, s = {"head": (0, 1), "eye": (0, 1), "tail": (0, -1), "top": (2, 1), "bottom": (2, -1)}.get(of, (0, 0))
    if of in ("head", "eye", "tail") and t.w[2] > t.w[0] * 1.2:   # stojaca vec má hlavu hore
        k = 2
    r = max(.2 * t.max, min(.5 * sorted(t.w)[1], .3 * t.max))
    m[k] += s * max(0, t.w[k] / 2 - r * .8)
    return m, r


def fill_in(film, info):
    """Všetky hotové zábery vo filme rozpíše na veci a kameru; ostatné nechá tak."""
    out = []
    for i, s in enumerate(film["shots"]):
        if s.get("kind"):
            x = expand(dict(s["kind"], a_=s["a"], b_=s["b"], place=s["place"]), info, i)
            s = dict({k: v for k, v in s.items() if k != "kind"}, made=s["kind"]["shot"], **x)
        out.append(s)
    return dict(film, shots=out)
