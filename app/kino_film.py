"""Krátke videá zo spoločnej knižnice (22.12.2026, Oliver: „rýchlejšie, jednoduchšie a lacnejšie“).

Doteraj AI pre každé video nanovo písala kód všetkých záberov (~32 tisíc znakov). Tu napíše len krátky zoznam záberov (JSON: kto, kde,
čo robí, kamera, nápis) a kreslí hotová knižnica app/kino/film.js. Čo v knižnici chýba, dokreslí raz lacnejší model
a vec ostane v data/kino_things.json pre všetky ďalšie videá.
Zapína sa nastavením kino_ab {"on": true, "mode": "film"}. Keď čokoľvek zlyhá, video sa urobí doterajším postupom.
"""
import json
import re
import threading

from . import db, kino_lib

MARK = "/*FILM*/"
STORE = db.DATA_DIR / "kino_things.json"
_lock = threading.Lock()

SYSTEM = ("You are the director of a top animated explainer channel. You build every shot from a ready-made library by writing a compact shot list. "
          "Answer ONLY with JSON.")
DRAW_SYSTEM = ("You are an illustrator who writes compact JavaScript canvas drawing code in a flat, colourful, detailed vector style. "
               "Answer ONLY with JavaScript code. No markdown fences, no explanations.")

PLACES = ("city", "nature", "sea", "factory", "lab", "home", "storm", "stadium", "studio", "space", "sky", "desert", "snow", "underwater", "road", "kitchen",
          "shop", "office", "vault", "canal", "jungle", "seatop")
FRONTS = ("water", "ledge", "wood", "quay")
THINGS = {   # meno: popis pre AI (kotva a veľkosť pri s=1)
    "house": "600 wide", "bankbuilding": "700 wide, columns", "tower": "skyscraper 300x900", "factory": "700 wide, smoking", "car": "600 wide, col", "truck": "700 wide, col",
    "plane": "centre, 700 wide, side view", "ship": "800 wide", "rocket": "300x600, fire 0/1", "tree": "600 tall", "palm": "600 tall", "globe": "centre, 600 wide",
    "gear": "centre, 440 wide, turns, col", "chip": "600 wide", "phone": "400x800, col = screen", "battery": "300x560, v 0-1", "tank": "glass tank 460x600, v 0-1 full, col",
    "gauge": "centre, 520 wide dial, v 0-1", "dial": "centre, 800 wide brass weighing dial, v 0-1", "thermo": "120x640, v 0-1", "bulb": "380 wide, v 0/1 lit",
    "chart": "white board with a line drawn from at, 860x620, v=[numbers]", "bars": "bars growing from at, 800x640, v=[numbers], l=[labels max 6 chars]",
    "crowd": "ten cheering people, 1000x420, pose", "flag": "on a pole, 520x330, c=[stripe colours], vert:1 for vertical stripes (only for flags that are plain stripes)",
    "usflag": "420x260", "goldbar": "240 wide each, n bars stacked", "bigcoin": "centre, 460 wide, spin 0/1", "coin": "centre, 300 wide silver, v:2 copper", "bills": "banknote pile 400 wide, n",
    "crate": "320x300", "card": "centre, gift card 300x200, back:1 = back side with code", "papers": "centre, clipboard 180x240", "post": "pole, h height", "platform": "600 wide scale plate",
    "tape": "measuring tape, len, unrolls from at", "shipbow": "huge ship from the front, 960 wide, y = waterline", "steamer": "old steamship 830 wide",
    "containership": "container ship bow, 1000x1300", "tug": "350 wide", "sailboat": "500x600", "rowboat_top": "from above 200x400", "swimmer_top": "swimmer from above 300x900, rot",
    "swimmer_side": "floating swimmer 900 wide, who, mood", "gull": "200 wide"}
FX = ("splash", "burst", "boom", "smoke", "flame", "sparks", "rain", "drops", "lines", "gulls", "shine", "foam")
KINDS = ("who", "man", "thing", "pic", "model", "front", "fx", "text")

GUIDE = """Write the shot list of a vertical short video (canvas 1080x1920) as ONE JSON object. A library draws everything; you only say who or what is where, what it does and when. The engine adds captions (they cover y=1400-1620: nothing important there), cuts and the logo.

FORMAT
{"opening":"one line: the winning first picture","cast":{"a":{...}},"shots":[{"at":"PLACE","cam":"push","do":[ITEM,ITEM,...]}, ...],"need":[...]}
Exactly one shot per line of the SHOT LIST, same order. Items are drawn in order: first = furthest back, last = in front. 3-8 items per shot.

TIME: a number = seconds inside the shot, or "@word" = the moment the voice says that word in this shot ("@word+.3" later, "@word#2" second time). Prefer "@word".
MOVING VALUES: any of x,y,s,v,rot,look,mood,pose,arms may change over time: [[0,300],["@falls",900,0.5]] = 300, then from that word moves to 900 in 0.5 s.

ITEMS (x,y in px; s = scale)
["who","a",{x,y,s,mood,arms,look,talk,hold}] person in CLOSE-UP (head and shoulders). x,y = centre of the head; at s=1 the head is 400 wide and 600 tall, shoulders 500 below. Use s 0.8-1.3. mood: grin wink calm sly gasp shock worried sad angry. arms: none wave up head rest point thumb swim hold (with hold:["pic","name",{"size":300}] or hold:["thing","card",{"s":1.5}]). look -1..1. talk:1.
["man","a",{x,y,h,pose,mood,flip,n}] whole figure, y = feet, h = height (400-900), pose: stand walk run cheer point sit think; n:3 = group; name "crew" = workers in hard hats.
["thing","NAME",{x,y,s,mv,at,in,out,flip,...}] library drawing; x,y = bottom centre unless the list says centre.
["pic","NAME",{x,y,size,mv,at,...}] colour picture of a real thing, exact name from PICTURES; x,y = bottom centre, size = width in px (350-950).
["model","NAME",{x,y,w}] moving cutaway of a real machine, from MODELS; bottom centre, w 700-1000. Use it when the voice explains how that machine works.
["front","water|ledge|wood|quay",y] foreground from y to the bottom (sea surface, stone ledge, table/deck, concrete); y may move. People in water: put "water" after "who".
["fx","NAME",{x,y,r,at,d}] """ + " ".join(FX) + """; r = size, d = duration, loop:1.
["text","LABEL",{x,y,as,at,px}] as: tag (hanging price tag) sign red wood plain; "|" = new line; a counter: ["text","",{"from":0,"to":500,"pre":"€","suf":"","at":"@500","as":"tag"}]
mv (endless motion): bob shake spin pulse sway hop fly. at = appears then (pops up), in:"drop" = falls in, out = disappears.
cam: push pull left right hold; cx,cy = point it moves to (default 540,800). night:1 for city, sea, sky. y = ground line (default 1330). studio takes col.
cast: {"skin":0-3,"cut":"short|long|curly|bun|bald","hair":"#hex","top":"tee|suit|coat|vest|hoodie|apron|swim","col":"#hex","beard":1,"glasses":1,"old":1,"lash":1,"wet":1,"hat":"cap|hardhat|helmet|crown|top|beret|bicorne|hood","hatCol":"#hex"}. A real person of the story gets the hair, age, beard and clothes they are known for. Vary people between videos.

"need": at most 3 important things or places this video cannot do without and the library, PICTURES and MODELS do not have: {"name":"lowercase_name","kind":"thing|place","look":"exact shape, parts, colours, proportions in one or two sentences","size":"width x height in px"}. Use them as ["thing","name",...] or "at":"name". The hero of the video must be the real recognisable thing, so ask for it when nothing fits; do not ask for small extras.

WHAT MAKES IT GOOD
- Every shot shows LITERALLY what the voice says in that second, in a real place, with one big hero (60-100 % of the frame width). Nothing important above y=150, right of x=1000 or below y=1380.
- The object the voice names in that shot is IN the picture as itself, also in a comparison ("a tenth of a paperclip" = a big paperclip). A plain drop, star or cloud floating in front of things is not an illustration; a person riding or driving something is one "need" thing.
- Never an empty frame: the hero is already in view when the shot starts, or arrives within 0.3 s. Something moves at 0.0 s and something new happens on every key word (appears, falls, changes mood, value or place). The hero has mv or moving values.
- Nothing covers a face: no thing, picture, label or glass in front of the eyes, nose or mouth.
- A human face in close-up in 2-4 shots, with an emotion that changes on a word. Neighbouring shots differ in place, scale and subject; at least every third shot is a close-up.
- Bright daylight places. At most one label at a time, 1-3 words, never the words being spoken except a number; the number is exactly the spoken one. NO text in shot 1.
- Shot 1 is the hook: the thing or person of the first sentence, huge, already in the middle of its extreme moment. The last shot returns to it.
"""

DRAW = """Draw these missing pieces for an animated video library. Canvas context `g`, flat colourful vector style with 2-3 shade steps, a light edge and small details, bright colours, instantly recognisable, correct proportions, all parts connected.

{WANT}

Write for every piece exactly one statement:
 thing: NEW['name']=(o,t,lt)=>{ ... };   origin (0,0) = bottom centre of the thing, y goes up as negative; it stays inside the given size
 place: NEW['place_name']=(t,s)=>{ ... };   covers the whole frame from (-90,-90) to (1170,2010); s.y = ground line (1330); far, middle and ground layers, nothing important in the centre
t = global time in seconds: add small endless motion (turning, shimmering, swaying) where the real thing has it. Pure function of time: no Math.random (use rnd(i)), no while loops, no state.
READY HELPERS: el(x,y,rx,ry,color,rot) ellipse | pa([[x,y],...],fill,stroke,lineWidth) polygon | ln([[x,y],...],color,width) round line | rrf(x,y,w,h,color) rounded box (x,y = top left) | rr(x,y,w,h,r) path | vgrad(y0,y1,[[0,c],[1,c]]) | hgrad(x0,x1,[[0,c],[1,c]]) | glow(x,y,r,color,a) | txt(str,x,y,px,{c:color,max:width}) | sin cos PI lerp cl rnd wrap(v,m) W H
Keep each piece compact: 6-25 lines. Example:
""" + "NEW['crate']=(o,t)=>{rrf(-160,-300,320,300,'#B9793D');for(let i=0;i<4;i++)rrf(-146,-286+i*70,292,60,'#D59A5B');ln([[-140,-20],[140,-280]],'#8A5427',24);rrf(-160,-300,30,300,'#8A5427');rrf(130,-300,30,300,'#8A5427')};"

EXAMPLE = """EXAMPLE of two shots ("A man swam the Panama Canal and paid 36 cents." / "Big ships can pay more than 1 million dollars for that same crossing.")
{"at":"canal","cam":"push","do":[["thing","shipbow",{"x":540,"y":800,"s":[[0,0.8],[0.1,1.05,3]],"mv":"bob"}],["who","h",{"x":540,"y":760,"s":1.12,"mood":[[0,"gasp"],["@paid","grin"]],"arms":[[0,"swim"],["@paid","none"]]}],["front","water",[[0,1130],["@paid",2000,0.3]]],["fx","splash",{"x":800,"y":1130,"r":420,"d":0.8,"loop":1}],["front","ledge",[[0,2000],["@paid",1010,0.3]]],["thing","coin",{"x":330,"y":1190,"s":1.1,"at":"@36","in":"drop"}],["thing","coin",{"v":2,"x":720,"y":1190,"s":0.8,"at":"@cents","in":"drop"}]]}
{"at":"sea","y":1180,"cam":"pull","do":[["fx","gulls",{"y":250}],["thing","containership",{"x":[[0,700],[0.1,520,2.5]],"y":1290,"mv":"bob"}],["front","quay",1300],["man","crew",{"x":780,"y":1420,"h":330,"n":3,"pose":[[0,"walk"],["@million","cheer"]]}],["text","$1 MILLION+",{"as":"tag","at":"@1","x":540,"y":760,"px":128}],["thing","bills",{"x":250,"y":1420,"at":"@dollars","in":"drop"}]]}"""


# ---------- knižnica dokreslených vecí ----------
def saved():
    try:
        d = json.loads(STORE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def keep(new, sid=0):
    """Uloží nové veci {meno: {code, look, size, kind}} natrvalo; existujúcu neprepíše."""
    if not new:
        return
    with _lock:
        d = saved()
        for k, v in new.items():
            d.setdefault(k, dict(v, script=sid))
        tmp = STORE.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
        tmp.replace(STORE)


def _pic_names():
    skip = re.compile(r"^(man|men|woman|women|person|people|deaf|family|kiss|couple|old|older|pregnant|breast|flag|keycap|input|curly_loop|sign|button)_|_(clock|thirty|button|face|symbol|arrow|square|circle|diamond|moon|suit|heart|hand)$|"
                      r"_facing_right|_oclock|geometric|zodiac|_hair$|"
                      r"^(baby|boy|girl|child|cook|pilot|guard|detective|judge|singer|artist|farmer|astronaut|scientist|teacher|student|mechanic|firefighter|technologist|"
                      r"construction_worker|factory_worker|health_worker|office_worker|police_officer)$")   # ľudí kreslí knižnica; hotové obrázky ľudí majú iný štýl
    return [n for n in kino_lib._pics()["n"] if not skip.search(n)]


def guide():
    own = saved()
    extra = "; ".join(f"{k} ({v.get('size', '')}: {str(v.get('look', ''))[:60]})" for k, v in list(own.items())[-250:] if v.get("kind") != "place")
    pl = list(PLACES) + [k for k, v in own.items() if v.get("kind") == "place"]
    return (GUIDE + "\nPLACES: " + ", ".join(pl) + " (canal = lock walls with water, warm:1 sunset; seatop = sea with islands from above)"
            + "\nTHINGS: " + "; ".join(f"{k} ({v})" for k, v in THINGS.items()) + ("\nMORE THINGS: " + extra if extra else "")
            + "\nMODELS: " + ", ".join(kino_lib.model_names()) + "\nPICTURES: " + " ".join(_pic_names()) + "\n\n" + EXAMPLE)


# ---------- kontrola a skladanie ----------
def problems(film, n, extra=()):
    """Čo v zozname záberov nesedí (po anglicky, ide späť k AI)."""
    if not isinstance(film, dict) or not isinstance(film.get("shots"), list):
        return ["the answer is not a JSON object with shots"]
    out, own = [], saved()
    known = set(THINGS) | set(extra) | {k for k, v in own.items() if v.get("kind") != "place"}
    places = set(PLACES) | set(extra) | {k for k, v in own.items() if v.get("kind") == "place"}
    if len(film["shots"]) != n:
        out.append(f"shots has {len(film['shots'])} entries, it must have exactly {n}")
    cast = film.get("cast") if isinstance(film.get("cast"), dict) else {}
    models, pics = set(kino_lib.model_names()), set(_pic_names())
    for i, s in enumerate(film["shots"], 1):
        if not isinstance(s, dict) or not isinstance(s.get("do"), list) or not s["do"]:
            out.append(f"shot {i}: no items")
            continue
        if s.get("at") not in places:
            out.append(f"shot {i}: unknown place '{s.get('at')}'")
        for it in _items(s):
            k, nm = it[0], str(it[1])
            if k == "thing" and nm not in known:
                out.append(f"shot {i}: unknown thing '{nm}'")
            elif k == "pic" and not kino_lib.resolve(nm):
                out.append(f"shot {i}: unknown picture '{nm}'")
            elif k == "pic" and kino_lib.resolve(nm) not in pics:   # napr. person_biking: hlava prilepená na bicykli
                out.append(f"shot {i}: picture '{nm}' is a person or a symbol: draw people with who or man")
            elif k == "model" and nm not in models:
                out.append(f"shot {i}: unknown model '{nm}'")
            elif k in ("who", "man") and nm not in cast and nm != "crew":
                out.append(f"shot {i}: '{nm}' is not in cast")
            elif k == "fx" and nm not in FX or k == "front" and nm not in FRONTS or k not in KINDS:
                out.append(f"shot {i}: unknown item {k} '{nm}'")
    return out


def _items(shot):
    """Všetky položky záberu vrátane vecí v rukách."""
    for it in shot.get("do") or []:
        if isinstance(it, list) and len(it) >= 2:
            yield it
            h = it[2].get("hold") if len(it) > 2 and isinstance(it[2], dict) else None
            if isinstance(h, list) and len(h) >= 2:
                yield h


def tidy(film):
    """Drobnosti, ktoré netreba vracať AI: položky zlého tvaru preč, chýbajúce možnosti doplnené."""
    if isinstance(film, dict):
        for s in film.get("shots") or []:
            if isinstance(s, dict) and isinstance(s.get("do"), list):
                s["do"] = [it if len(it) > 2 else it + [{}] for it in s["do"] if isinstance(it, list) and len(it) >= 2 and isinstance(it[0], str)]
    return film


def build(film, new=None):
    """Kód videa: značka, potrebné dokreslené veci a zoznam záberov. Knižnicu film.js pred neho vloží kino.page()."""
    own = dict(saved(), **(new or {}))
    used, names = [], []
    for s in film["shots"]:
        used.append(str(s.get("at")))
        for it in _items(s):
            used.append(str(it[1]))
            if it[0] in ("pic", "model"):
                names.append(f"{it[0]}('{it[1]}')")
    code = [own[k]["code"] for k in dict.fromkeys(used) if k in own]
    data = json.dumps({"cast": film.get("cast") or {}, "shots": film["shots"]}, ensure_ascii=False).replace("</", "<\\/")
    return MARK + "\n" + "\n".join(code) + "\nconst SHOTS=play(" + data + ");\n// " + " ".join(sorted(set(names)))


def _split(code, need):
    """Z odpovede kresliara vyberie kód jednotlivých vecí {meno: {code,...}}."""
    out = {}
    marks = list(re.finditer(r"^\s*NEW\[['\"]([a-z0-9_]+)['\"]\]\s*=", code or "", re.M))
    for i, m in enumerate(marks):
        body = code[m.start():marks[i + 1].start() if i + 1 < len(marks) else len(code)].strip()
        nm = m.group(1)
        for q in need:
            if nm in (q["name"], "place_" + q["name"]):
                out[q["name"]] = {"code": body, "look": q["look"], "size": q["size"], "kind": q["kind"]}
    return out


def _needs(film):
    out = []
    for q in (film.get("need") or [])[:3] if isinstance(film.get("need"), list) else []:
        nm = re.sub(r"[^a-z0-9_]", "", str((q or {}).get("name", "")).lower().replace(" ", "_")) if isinstance(q, dict) else ""
        if nm and nm == q.get("name") and nm not in THINGS and nm not in PLACES and nm not in saved():
            out.append({"name": nm, "kind": "place" if q.get("kind") == "place" else "thing", "look": str(q.get("look", ""))[:400], "size": str(q.get("size", ""))[:30]})
    return out


def write(s, pl, words, total, acc, channel, ask, test, look, clean, static_errors, opening=""):
    """Celé video zo zoznamu záberov. Vráti kód, alebo None (potom nastúpi doterajší postup).
    ask(prompt, účel, system, raw) volá AI, test/look sú kontroly z kino.py."""
    from .kino import _shot_list
    n = len(pl)
    p = (guide() + opening + "\n\nNOW YOUR VIDEO\nChannel: " + (channel or "-") + "\nTitle: " + str(s.get("title") or "") + "\nLanguage of labels: " + str(s.get("lang") or "en")
         + f"\nSHOT LIST ({n} shots, word@time inside the shot)\n" + _shot_list(pl) + "\n\nWrite the JSON now.")
    film = tidy(ask(p, "kino-film", SYSTEM, False))
    need = _needs(film) if isinstance(film, dict) else []
    errs = problems(film, n, [q["name"] for q in need])
    if errs:
        print(f"kino-film: scenár {s['id']}, oprava zoznamu:", "; ".join(errs)[:300])
        film = tidy(ask(p + "\n\nYOUR PREVIOUS ANSWER\n" + json.dumps(film, ensure_ascii=False) + "\n\nProblems:\n- " + "\n- ".join(errs[:10]) + "\nReturn the complete corrected JSON.", "kino-film-fix", SYSTEM, False))
        need = _needs(film) if isinstance(film, dict) else []
        if problems(film, n, [q["name"] for q in need]):
            return None
    new = {}
    if need:
        want = "\n".join(f"- {q['kind']} '{q['name']}', {q['size']}: {q['look']}" for q in need)
        for _ in range(2):
            code = clean(ask(DRAW.replace("{WANT}", want), "kino", DRAW_SYSTEM, True))
            got = {k: v for k, v in _split(code, need).items() if not static_errors(v["code"] + "SHOTS")}
            if len(got) == len(need):
                new = got
                break
            want += "\n(Write every piece in the exact form NEW['name']=(o,t,lt)=>{...}; and no other statements.)"
        if len(new) != len(need):
            return None
    code = build(film, new)
    uses = lambda f, k: {str(f["shots"][k - 1].get("at"))} | {str(it[1]) for it in _items(f["shots"][k - 1])}
    in_bad, seen = set(), False
    for _round in range(2):   # druhé kolo len vtedy, keď prvé opravovalo chyby kódu a obraz ešte nikto nevidel (23.12.2026)
        bad, still = set(), {}
        errs = test(code, shots=bad, still=still)
        if errs and not bad:
            print(f"kino-film: scenár {s['id']}:", "; ".join(errs)[:300])
            return None
        why = {k: "; ".join(errs)[:300] for k in bad}
        for k, w in list(still.items())[:4]:
            why.setdefault(k, w)
        ugly = set()
        res = None if errs else look(code)
        seen = seen or isinstance(res, dict)
        for b in (res or {}).get("bad", [])[:4]:
            if isinstance(b, dict) and str(b.get("shot", "")).isdigit() and 1 <= int(b["shot"]) <= n:
                why[int(b["shot"])] = str(b.get("why", ""))[:300]
                ugly.add(int(b["shot"]))
        # dokreslená vec, ktorá je len v označených záberoch, sa do knižnice neuloží (vo videu ostane)
        fine = set().union(*[uses(film, k) for k in range(1, n + 1) if k not in ugly])
        in_bad |= {x for k in ugly for x in uses(film, k)} - fine
        if not why:
            break
        print(f"kino-film: scenár {s['id']}, meniam zábery", sorted(why))
        fix = ask(p + "\n\nYOUR PREVIOUS ANSWER\n" + json.dumps(film, ensure_ascii=False) + "\n\nThe rendered frames were checked. Change ONLY these shots:\n"
                  + "\n".join(f"- shot {k}: {w}" for k, w in sorted(why.items()))
                  + '\nReply JSON {"shots":{"<number>":{complete new shot}}}; no new "need", use what exists.', "kino-film-fix", SYSTEM, False)
        ch = (fix or {}).get("shots") if isinstance(fix, dict) else None
        ok = False
        if isinstance(ch, dict):
            f2 = tidy(dict(film, shots=[ch.get(str(i + 1)) if isinstance(ch.get(str(i + 1)), dict) and i + 1 in why else sh for i, sh in enumerate(film["shots"])]))
            if not problems(f2, n, list(new)):
                c2 = build(f2, new)
                if not test(c2):
                    film, code, errs, ok = f2, c2, [], True
        if seen or not ok:
            break
    if errs:
        return None
    keep({k: v for k, v in new.items() if k not in in_bad}, s["id"])
    return code
