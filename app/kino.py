"""Štýl „kino“ (3.12.2026): obraz krátkeho videa je kresba na mieru ku každej vete hlasu.

Prečo: staré videá (ikony, tabuľky, modely) končili na ~1 200 pozretiach; Oliver chce obraz, ktorý presne sleduje hlas,
s neustálou zmenou záberu a kamerou v pohybe. Ručná skúška (2.12.) to potvrdila, test 3.12. ukázal, že to zvládne aj Haiku,
keď dostane hotové diely (kino/engine.js), vzor (kino/example.js) a presné časy slov.

Postup: (1) appka sama rozdelí hlas na zábery podľa viet (najviac ~4 s), (2) AI napíše, čo každý záber kreslí (1 volanie, lacný model),
(3) kontrola bez AI: chyby v kóde a prázdne zábery; pri chybe jedna až dve opravy, (4) kód sa uloží k scenáru (scripts.kino),
takže ďalšie skladanie toho istého videa AI nestojí nič. Keď to nevyjde, video sa zloží po starom.
"""
import json
import os
import re
from pathlib import Path

from . import ai, db, kino_lib

DIR = Path(__file__).parent / "kino"
MAX_SHOT, MIN_SHOT = 4.2, 1.3
FILL_MIN = 0.12   # aspoň toľko stredu obrazu musí byť „svetlé“ (niečo tam je); tmavé prázdne zábery z 3.12. mali 3–12 %
CUTS = {}   # cesta videa -> časy strihov (pre zvuk prechodu)

SYSTEM = ("You are a motion designer who writes compact JavaScript canvas animation code. "
          "Answer ONLY with JavaScript code. No markdown fences, no explanations.")

RULES = """Write the picture for a {FORMAT} video (canvas {CW}x{CH}, 2D context `g`). A small engine already exists: it keeps the camera moving, cuts between shots, draws the word captions and the logo. You only write what each shot SHOWS.

GOAL: a viewer with zero patience must want to watch to the end. Every shot is a small SCENE from the real world that shows exactly what the voice says at that moment: a real place, real things in it, something happening (things drive in, fall, grow, fill, heat up, break, spin, count up).

BEFORE YOU CODE, plan every shot in a one-line comment above it: // PLACE: ... | THINGS: ... | ACTION (with word times): ... | LABEL: ...
A good plan names a concrete place (street, kitchen, factory hall, stadium, sea, lab, bank counter), 2-4 concrete things, and what moves when.

FORBIDDEN (these made earlier videos boring): a lone small object floating on a dark empty background; abstract circles, rings, dots, plain rectangles or lines standing in for real things; stick figures (use human()); a slide with only text; a bare bar chart when the things themselves can be shown; the same dark background in every shot; a picture that sits only in the top half of the frame.

OUTPUT (plain JavaScript, nothing else):
// helper functions for objects you draw yourself (function boot(x,y,s,t){...}) - define EVERY function you call that is not in the ENGINE API
const SHOTS=[
 {fx:{CX},fy:{CY},draw(lt,d,t){ ... }},   // shot 1
 ...
];
Exactly one entry per shot of the SHOT LIST, in the same order. The engine sets the times.{HOOKRULE}
- lt = seconds since this shot started, d = its length, t = global time (use t for endless motion: flicker, waves, spinning).
- fx,fy = the point the camera pushes towards (the most important thing in the shot). Optional z = extra zoom 1.0-1.3.

RULES
1. Everything is a pure function of time. No Math.random (use rnd(i)), no Date, no state kept between frames, no while loops, no DOM, no window, no network, no images except pic() and model().
2. Every draw() starts with a PLACE that covers the whole frame: one of the ready environments below (bgCity, bgNature, bgSea, bgFactory, bgLab, bgHome, bgStorm, bgStadium, bgStudio, bgSky, bgSpace, bgRoom) or your own. Choose the place that fits the sentence; use 2-4 different places per short video (a long video changes place with the story); at least 85 % of the shots must be bright and colourful (average brightness like daylight, never mostly black). Use bgStudio(t,color) with different colours for things with no natural place (money, numbers, comparisons).
3. FILL THE FRAME: {SUBJECT}. Things stand ON the ground line of the place (the y you pass to the environment, default {FLOOR}), they do not float. Captions occupy {CAPS}: draw nothing important there. Build depth: place, far things small, the main thing big in front, effects (glow, smoke, sparks) on top. The picture must still look full when paused at any moment.
4. Timing: the SHOT LIST gives every word with its lt time. A thing appears or changes at the moment its word is spoken: ph(lt,a,b) goes 0->1 between two times. Something big must already move at lt=0 of every shot (never start from a still picture that waits for the first word) and something new must happen at least every second; the hero itself keeps moving the whole shot (bobbing, turning, shaking, driving, breathing), not only the background. This is measured automatically: a shot whose picture stands still gets rejected. Things enter with motion (drop in, slide, grow with EB) instead of just being there.
5. On-screen words: {LABELS} Never write words the voice is saying right now (the captions already show them). A number the voice says appears big (counter or stamp) exactly on that word, and it is exactly that number: never show a number the voice does not say in this shot. Text is in the language of the voice.
6. {SUBCUT} Put the most important detail of the shot AT fx,fy and make sure the scene still looks good and full when zoomed in there. Two consecutive shots must look clearly different (other subject, scale or background). SCALE RHYTHM: at least every third shot is a CLOSE-UP where the hero or its key detail fills 80-100 % of the frame width (it may run past the frame edges on purpose); never three medium or wide shots in a row. When two shots continue one action, put the scene into a helper function scene(lt,t) and call it from the second shot with shifted time and other fx/fy/z (new camera angle), as the example does.
7. REAL THINGS, NOT SYMBOLS. For the hero use, in this order: model() when the voice explains how one of the MODELS machines works; pic() for any real animal, body part, food, vehicle, tool or object; the ready-made THINGS below; draw something yourself only when none of them fits. Combine them into a scene; draw anything else yourself with paths, gradients and glow (metal = hgrad of greys, glass = pale fill + white outline). Check proportions: parts must touch and line up.
8. People: when the topic involves people, show a person with a visible face (human() has eyes and a mouth) in about half of the shots, big enough to read the expression. Use ACC (channel colour) for highlights. Keep the code compact: about 60-130 lines, long lines are fine.

{QUALITY}
ENGINE API (globals, ready to use)
W={CW},H={CH},g (context), ACC
math: cl(x,a=0,b=1) clamp | lerp(a,b,p) | ph(t,a,b) 0..1 progress | E(p) ease-out | EI(p) ease-in-out | EB(p) overshoot pop | rnd(i) fixed pseudo-random 0..1 | tri(v,m) bounce v inside 0..m
drawing: rr(x,y,w,h,r) rounded-rect path (then g.fill()/g.stroke()) | vgrad(y0,y1,[[pos,color],...]) | hgrad(x0,x1,[[pos,color],...]) | glow(x,y,r,color,a=1) soft additive light | arrow(x0,y0,x1,y1,width,color) | shake(t,amp) (inside g.save/g.restore)
text: txt(str,x,y,px,{c:color,st:strokeWidth,max:maxWidth,al:'center'|'left'|'right',a:alpha}) auto-shrinks to fit | stamp(str,x,y,px,color,p,rot=-.04) boxed label that pops in while p goes 0->1 (p=ph(lt,a,a+.3); hide with *(1-ph(lt,b,b+.2))) | counter(lt,t0,t1,from,to,x,y,px,{pre,suf,dec,c,glow}) number counting up
PLACES (call first; y = ground line, default {FLOOR}): bgCity(t,y,night=0) skyline + street | bgNature(t,y) hills, trees, mountains | bgSea(t,y,night=0) sea with horizon at y | bgFactory(t,y) industrial hall | bgLab(t,y) bright laboratory | bgHome(t,y) room with window and wooden floor | bgStorm(t,y) storm clouds + rain | bgStadium(t,y) running track + crowd | bgStudio(t,color) coloured studio backdrop with spotlight | bgSky(t,night=1) open sky (night=0 day) | bgSpace(t) stars | bgRoom(t,y,warm=0) dark tiled room | bgGrid(t) technical grid (only for a true blueprint moment) | extra: ground(y,t,{heat,hx}) metal deck/road, water(y,t,h) water strip
effects: cloud(x,y,r,t,a=1,n=26,seed=0) soft white steam/cloud | smoke(x,y,t,n=18,spread=300,r=120,a=.22) | embers(x,y,width,t) | flame(x,y,w,h,t,blue=0) base at y | plume(x,y0,y1,w,t,hot=1) jet/exhaust beam | splash(x,y,r,t,a=1) sparks | burst(x,y,r,p,color) impact rays p 0->1 | explosion(x,y,r,p) p 0->1 | speedLines(t,a=.35,dir=0) | lightning(x0,y0,x1,y1,t,color) | rain(t,a=.5)
THINGS (x,y = bottom centre where the thing stands, s = scale, s=1 is about 300 px wide; use s=1.5-3 for the main subject):
human(x,y,h,t,{pose:'stand'|'walk'|'run'|'cheer'|'point'|'sit'|'think',col:shirt,mood:'calm'|'happy'|'surprised'|'worried'|'angry',hat:'bicorne'|'top'|'cap'|'hardhat'|'helmet'|'beret'|'crown'|'shako'|'hood',hatCol}) a person with a face, h = height (250-450 for a main character, 600+ for a close-up of the face); hats, helmets and crowns ONLY through the hat option, never draw them yourself (the head is NOT at y-h); after human() the global HEAD={x,y,r,top} is the real head position for anything else on the head and HAND={x,y} its right hand (put a held thing there; never draw extra arms, hands or legs for human()) | crowd(x,y,n,h,t) | house(x,y,s,wall,roof) | bank(x,y,s) building with columns | tower(x,y,w,h,t) skyscraper with lit windows | factory(x,y,s,t) | tree(x,y,h) | mountain(x,y,w,h)
REAL PICTURES AND MACHINES (they look far better than shapes you draw; prefer them for the hero):
pic(name,x,y,size,{rot,flip,a}) a detailed colour picture of a real everyday thing by its plain English name: animals ('shark','cheetah'->'leopard','eagle','ant','whale'), body ('brain','tooth','lungs','anatomical_heart','bone','eye','foot'), food ('bread','pizza','red_apple'), vehicles ('automobile','racing_car','ambulance','tractor','bicycle','helicopter','ship','airplane','rocket'), objects ('dollar_banknote','credit_card','light_bulb','oil_drum','magnet','battery','stopwatch','microscope','satellite'), places ('volcano','house','factory','castle'). x,y = bottom centre, size = width in px (350-900 for a hero, it may also be a big close-up). It is a still picture: make it move yourself (g.save, translate, rotate, scale, then pic, g.restore). Use one simple English noun; when unsure, draw it yourself.
model(name,x,y,w,t) a precise animated cutaway of a real machine that already moves correctly by itself (x,y = bottom centre, w = width in px, 650-1000 on a Short, 900-1400 on a long video). MODELS: {MODELS}. Put it on a bright place and let the camera push in on its working part.
car(x,y,s,color,t) | truck(x,y,s,color,t) | ship(x,y,s,t) | rocket(x,y,s,t,fire=1) | plane(x,y,s,rot) (x,y = its centre, side view flying right)
coin(x,y,r,t) spinning (x,y centre) | bill(x,y,w,rot) banknote (centre) | phone(x,y,h) | chip(x,y,s,t) | battery(x,y,w,h,v) v 0..1 | bulb(x,y,r,on) | gear(x,y,r,angle,teeth) (centre) | wheel(x,y,r,angle) (centre)
tank(x,y,w,h,v,color,t) glass container filled to v 0..1 | pipe(x0,y0,x1,y1,w,flow,t,color) | gauge(x,y,r,v,{label}) dial | thermo(x,y0,y1,v,{marks:[[v,'100 C']]}) | vbar(x,baseY,w,h,col0,col1,label,value) | lineChart(x,y,w,h,[values],p) line drawn as p goes 0->1 (x,y = bottom left)
globe(x,y,r,t) Earth (centre) | sun(x,y,r,t) (centre) | mol(x,y,r,color) ball | drop(x,y,r,color) | box3(x,y,w,h,color,depth) crate (x,y = top left) | mark(x,y,r,ok,p) green tick / red cross popping in
"""

FMT = {False: {"FORMAT": "vertical short", "CW": "1080", "CH": "1920", "CX": "540", "CY": "800", "FLOOR": "1330",
               "SUBJECT": "the hero fills at least 60 % of the frame width (650-950 px) in at least 60 % of the shots and the whole scene uses the area from y=200 down to y=1330 and from x=60 to x=1020 (the top third is never just empty sky: the hero, a second thing or a big label reaches into it)", "CAPS": "y=1380-1620",
               "HOOKRULE": "\nFIRST FRAME: no big text in shot 1 (no title, no question, no label before 1 s). At lt=0 the thing the first sentence names is already big (700+ px), bright, recognisable with the sound off and in motion.",
               "LABELS": "at most 1 label visible at a time and at most 8 labels per minute, each 1-3 words, at least 77 px tall, inside x=60-880 and y=290-1250 (never under the YouTube buttons on the right or the caption band), placed next to the thing it names.",
               "SUBCUT": "The engine makes the first cut of the video at 1.1 s and cuts every later shot longer than 3 s to a second, closer camera angle (zoom 1.1-1.4 towards fx,fy), so"},
       True: {"FORMAT": "landscape long-form", "CW": "1920", "CH": "1080", "CX": "960", "CY": "450", "FLOOR": "800",
              "SUBJECT": "the scene uses the full width from x=100 to x=1820 and from y=80 down to y=800, the main thing 500-700 px tall",
              "CAPS": "y=860-1040 (no burned-in captions in long videos, keep it calm)", "HOOKRULE": "\nFIRST SHOT: speech starts at once, so at lt=0 the hero of the title is already on screen, big and moving.",
              "LABELS": "only 1-2 word labels, at least 52 px tall, at most 1 at a time, next to the thing they name (no burned-in captions in long videos).",
              "SUBCUT": "The engine does not add extra cuts in long videos: each shot moves by itself, nothing stands still longer than 1.5 s, the mechanism is shown in close-up, so"}}


# Vzor kvality (5.12.2026): čo je dobrý a zlý záber. Ide do zadania kresliarovi aj kontrolórovi hotového obrazu.
QUALITY = """QUALITY BAR (a frame is judged when paused at 70 % of its shot)
GOOD frame: a bright, colourful real place fills the whole frame (daylight brightness); ONE big hero (the thing the voice names, at least 60 % of the frame width) stands on the ground in the middle third, clearly recognisable in half a second even as a tiny thumbnail; 2-3 depth layers; at most one short label or big number sits in free space next to the thing it describes; people have faces; strong contrast between hero and background; the frame differs clearly from its neighbours.
BAD frame (each of these got earlier videos rejected): mostly black, dark or one flat colour with a small object; a big text on the very first frame; the hero is tiny (under a third of the frame width) or hidden behind text, or the top third of the frame is empty; text cut off at the edge, overlapping another text or covering the hero; a shape nobody can name (blob, ring, rectangle) instead of the real thing; things floating in the air; a person drawn as sticks; a hat, helmet or hair drawn over the face instead of on top of the head; the picture does not show what the words of the shot say; two neighbouring frames that look the same; a slide that is only text or only a chart.
"""


def rules(wide=False):
    r = RULES.replace("{QUALITY}", QUALITY).replace("{MODELS}", ", ".join(kino_lib.model_names()))
    for k, v in FMT[bool(wide)].items():
        r = r.replace("{" + k + "}", v)
    return r


def opt(name, wide=False, default=None):
    """Nastavenie kina; pre dlhé videá (wide) má prednosť name_long, ak je vyplnené (21.12.: dlhé lacnejšie než krátke)."""
    if wide:
        v = db.get_setting(name + "_long", None)
        if v not in (None, ""):
            return v
    return db.get_setting(name, default)


# ---------- 22.12.2026: nový postup krátkych (Opus 5.6) a jeho porovnanie s doterajším ----------
NEW_MODEL = "claude-opus-5-6"


def _arm(s, wide=False):
    """'new' = nový postup (novší model, výber z 5 začiatkov, prísnejšia kontrola), 'old' = doterajší, '' = porovnanie vypnuté.
    Nastavenie kino_ab: {"on": true} strieda oba postupy na každom kanáli po jednom videu, {"all": true} = všetko novým postupom."""
    cfg = db.get_setting("kino_ab", {}) or {}
    if wide or not isinstance(cfg, dict) or not (cfg.get("on") or cfg.get("all")):
        return ""
    fresh = "film" if cfg.get("mode") == "film" else "new"   # film = spoločná knižnica kresieb (kino_film.py), new = Opus píše zadanie a lacnejší model kreslí
    if cfg.get("all"):
        return fresh
    pid = int(s.get("project_id") or 0)
    row = db.one("SELECT COUNT(*) c FROM scripts WHERE project_id=? AND kino LIKE '%\"ab\": \"%'", (pid,))
    return fresh if ((row["c"] if row else 0) + pid) % 2 else "old"


def _new(s):
    return s.get("_ab") in ("new", "film")


def _ask(s, *a, model=None, **k):
    """ai.ask, v novom postupe s novším modelom. Keď ho Claude na tomto počítači nepozná, video sa dokončí doterajším."""
    if _new(s):
        try:
            cfg = db.get_setting("kino_ab", {}) or {}
            m = cfg.get("model") or NEW_MODEL
            if a[1] in ("kino", "kino-fix", "kino-patch"):   # 22.12.2026: Opus píše zadanie, kreslí lacnejší model (draw_model)
                m = cfg.get("draw_model") or m
            return ai.ask(*a, model=m, **k)
        except ai.AIError as e:
            if "model" not in str(e).lower():
                raise
            print("kino: nový model nie je dostupný, kreslím doterajším:", str(e)[:160])
            s["_ab"] = "fallback"
    return ai.ask(*a, model=model, **k)


OPENING = """

THE OPENING DECIDES EVERYTHING: two of three viewers swipe away in the first second. Before writing, silently invent 5 clearly different pictures for shot 1 and pick the one that would stop a stranger's thumb with the sound off:
- a well-known physical thing or a human face / body part in extreme CLOSE-UP, caught in the middle of something going wrong, breaking, or being absurdly big, small, fast or heavy (the contradiction must be visible, not explained);
- recognisable in half a second, two strong contrasting colours, one subject, no text;
- it is the thing the first sentence names. For an abstract subject (money, law, data, statistics) show what it does to one everyday object at home or to one person's body or face, never symbols, charts or rows of generic objects.
Write one line "OPENING: ..." with the winner under VIDEO THREAD and build SHOT 1 from it. Real flags, uniforms, maps, logos of countries and machines must be the correct ones for the words; describe their exact colours and layout, or leave them out."""


def opening(s):
    """Zadanie prvého záberu. Od 26.12.2026 k nemu patrí aj prvá snímka vymyslená spolu s nápadom."""
    r = db.one("SELECT first_frame FROM ideas WHERE id=?", (s.get("idea_id") or 0,)) if s.get("idea_id") else None
    ff = ((r or {}).get("first_frame") or "").strip() if r else ""
    if not ff:
        return OPENING if _new(s) else ""
    return (OPENING if _new(s) else "") + ("\n\nPLANNED FIRST PICTURE (the idea was chosen because of it; one of your 5 must be this one, replace it only with a clearly "
            "stronger picture of the same thing): " + ff + "\nIt must already stand like this at time 0: nothing fades in, slides in or grows from nothing. "
            "A stranger who sees only this one frame, without the title, must be able to say what the video is about.")


BLIND = ("You scroll through YouTube Shorts with the sound off. This is the very first frame of a video; you do not know its title. "
         'Say only what a stranger sees in one second. Reply JSON: {"see":"the main thing, max 8 words","happens":"what is happening to it, max 10 words, or nothing",'
         '"about":"your guess what the video is about, max 12 words, or no idea"}')


def _blind(img):
    """Kontrola naslepo: lacný model vidí len prvú snímku a povie, o čom video asi je. Prázdne = nepodarilo sa."""
    from . import ai
    try:
        r = ai.ask(BLIND, "kino-first", kind="cheap", image=str(img), system=REVIEW_SYSTEM, effort="low", timeout=300,
                   model=db.get_setting("kino_blind_model", "") or None)
        return "; ".join(f"{k}: {str(r[k])[:120]}" for k in ("see", "happens", "about") if r.get(k)) if isinstance(r, dict) else ""
    except Exception as e:
        print("kino: kontrola prvej snímky zlyhala:", str(e)[:160])
        return ""


LOOK_NEW = """

Every shot is shown TWICE, side by side: number+"a" early in the shot, number+"b" late in it. Look closely at each picture and also list a shot as bad when: arms, legs, heads or parts of a machine are detached, merged or in the wrong place; a thing floats, or stands in front of what should cover it; a flag, map, uniform, number or object is factually wrong for the words; a label cannot be read at a glance or covers the hero; the hero is something a stranger could not name; an area of the frame is plainly unfinished."""


def enabled(wide=False):
    """kino = krátke videá (predvolene zapnuté), kino_long = dlhé videá (zapína sa nastavením; stoja ~20 volaní AI na video)."""
    return bool(db.get_setting("kino", True)) and (not wide or bool(db.get_setting("kino_long", False)))


# ---------- zábery podľa viet ----------
_SOFT = {"and", "but", "so", "because", "then", "which", "while", "when", "or", "a", "ale", "und", "aber", "et", "mais", "y", "pero", "e", "i"}


def plan(words, total):
    """Rozdelí hlas na zábery: jedna veta = jeden záber, dlhé vety sa delia pri čiarke či spojke. Vráti [(a, b, [slová])]."""
    ws = [w for w in (words or []) if str(w.get("w") or "").strip()]
    if not ws:
        return [(0.0, float(total), [])]
    groups, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        nx = ws[i + 1] if i + 1 < len(ws) else None
        if nx is None or re.search(r"[.?!…]['\"”)]?$", w["w"]) or nx["s"] - w["e"] > 0.6:
            groups.append(cur)
            cur = []

    def split(gr):
        dur = gr[-1]["e"] - gr[0]["s"]
        if dur <= MAX_SHOT or len(gr) < 4:
            return [gr]
        mid, best = gr[0]["s"] + dur / 2, None
        for k in range(1, len(gr)):   # delí sa PRED slovom k
            t = gr[k]["s"]
            if t - gr[0]["s"] < MIN_SHOT or gr[-1]["e"] - t < MIN_SHOT:
                continue
            soft = bool(re.search(r"[,;:–-]$", gr[k - 1]["w"])) or re.sub(r"\W", "", gr[k]["w"].lower()) in _SOFT
            if not soft and dur <= 5.6:   # vetu bez čiarky či spojky nesekáme v polovici myšlienky (kamera v nej aj tak skáče)
                continue
            score = abs(t - mid) - (1.2 if soft else 0) + (2 if re.search(r"\d", gr[k - 1]["w"] + gr[max(0, k - 2)]["w"]) else 0)   # číslo sa neodtrhne od jednotky
            if best is None or score < best[0]:
                best = (score, k)
        if not best:
            return [gr]
        return split(gr[:best[1]]) + split(gr[best[1]:])

    parts = [p for gr in groups for p in split(gr)]
    merged = []
    for p in parts:   # prikrátky záber sa spojí s predošlým
        if merged and p[-1]["e"] - p[0]["s"] < MIN_SHOT * .75:
            merged[-1] = merged[-1] + p
        else:
            merged.append(p)
    if len(merged) > 1 and merged[0][-1]["e"] - merged[0][0]["s"] < MIN_SHOT * .75:
        merged[1] = merged[0] + merged[1]
        merged = merged[1:]
    out = []
    for i, p in enumerate(merged):
        a = 0.0 if i == 0 else round(p[0]["s"] - .04, 2)
        b = round(merged[i + 1][0]["s"] - .04, 2) if i + 1 < len(merged) else round(float(total), 2)
        out.append((a, b, p))
    return out


def sub_cuts(a, b, wide=False, words=None, calm=False):
    """Časy strihov vnútri záberu: prvý strih videa do 1,2 s, dlhší záber sa prestrihne na iný uhol.
    Recept 9.12.2026: strihy nie rovnomerne (metronóm), ale nerovnaké a na začiatku silného slova (číslo, dlhé slovo),
    aby boli zábery rôzne dlhé; calm = pokojný záber bez strihu. Dlhé video bez umelých strihov (recept 6.12.).
    Rovnaké časy dostane engine.js (SUBC), takže obraz aj zvuk strihu sedia."""
    if wide:
        return []
    o, s = [], a
    if a < .05 and b - a > 1.8:
        o.append(1.1)
        s = 1.1
    d = b - s
    if calm or d <= 3.1:
        return o
    n = int(-(-d // 2.6))
    ws = [w for w in (words or []) if s + .7 < w["s"] < b - .7]
    strong = [w["s"] for w in ws if re.search(r"\d", w["w"]) or len(re.sub(r"\W", "", w["w"])) >= 6]
    last = s
    for k in range(1, n):
        tgt = s + k * d / n + (.22 if (k + int(a * 10)) % 2 else -.22) * d / n   # nerovnaké kúsky
        cand = [x for x in strong if abs(x - tgt) <= .6 and x - last >= .7] or [w["s"] for w in ws if abs(w["s"] - tgt) <= .4 and w["s"] - last >= .7]
        c = min(cand, key=lambda x: abs(x - tgt)) - .04 if cand else tgt
        if c - last < .7 or b - c < .7:
            continue
        o.append(round(c, 2))
        last = c
    return o


def cut_map(pl, words, total, wide=False):
    """Strihy vnútri každého záberu + jeden pokojný záber (bez strihu, kamera plynule letí) v strede videa. Vráti (zoznam, index pokojného)."""
    calm = None
    if not wide:
        mid = [(min(b, total) - a, i) for i, (a, b, _) in enumerate(pl) if .35 * total <= a <= .8 * total and min(b, total) - a > 3.1]
        calm = max(mid)[1] if mid else None
    return [sub_cuts(a, min(b, total), wide, words, i == calm) for i, (a, b, _) in enumerate(pl)], calm


def _shot_list(pl):
    return "\n".join(f"{i + 1}. length {b - a:.2f}s | " + " ".join(f"{w['w']}@{max(0, w['s'] - a):.2f}" for w in ws)
                     for i, (a, b, ws) in enumerate(pl))


def _example():
    ex = json.loads((DIR / "example.json").read_text())
    return ("EXAMPLE (another video, shows the expected quality and style)\nTitle: " + ex["title"] + "\nSHOT LIST\n"
            + _shot_list(plan(ex["words"], ex["total"])) + "\nCODE\n" + (DIR / "example.js").read_text().strip())


def prompt(s, pl, channel="", acc="#FF6B00", wide=False, part=None, board=""):
    """part = (poradie, počet, prvý záber) pri dlhom videu, ktoré sa kreslí po kapitolách."""
    hints = []
    scenes = json.loads(s.get("scenes") or "[]")
    if part and len(scenes) > 12:   # dlhé video: len nápady scén z tejto časti
        k0 = int(len(scenes) * part[0] / part[1])
        scenes = scenes[k0:k0 + max(3, len(scenes) // part[1] + 1)]
    for sc in scenes[:12]:
        h = " / ".join(x for x in (str(sc.get("visual") or "").strip(), str(sc.get("onscreen") or "").strip()) if x)
        if h:
            hints.append("- " + h[:160])
    ex = _example()
    if wide:
        ex += ("\n\nNOTE: the example was written for a vertical 1080x1920 canvas. YOUR canvas is landscape 1920x1080: "
               "centre things around x=960, y=450, spread the scene sideways, keep everything important between y=70 and y=820.")
    return (rules(wide) + "\n" + ex + "\n\nNOW YOUR VIDEO\nChannel: " + (channel or "-") + "\nTitle: " + str(s.get("title") or "")
            + (f"\nThis is part {part[0] + 1} of {part[1]} of a long video; write only the shots of this part." if part else "")
            + "\nLanguage of voice and on-screen words: " + str(s.get("lang") or "en") + "\nACC = " + acc
            + ("\nIdeas from the scriptwriter (only hints, make them bigger and more physical):\n" + "\n".join(hints) if hints else "")
            + f"\nSHOT LIST ({len(pl)} shots, word@time inside the shot)\n" + _shot_list(pl)
            + ("\n\nSTORYBOARD FROM THE DIRECTOR. This is your brief: draw EVERY line of it (place, background, hero with its exact look and size, "
               "details, every timeline event at its time, text, camera as fx/fy/z). Do not simplify it and do not replace things with simpler symbols. "
               "Ignore the 60-130 line limit of rule 8: write as much code as the storyboard needs (usually 25-60 lines per shot), "
               "with your own helper functions for every object that is not a ready-made THING."
               + "\n" + board if board else "")
            + (THUMB_CODE if wide and (not part or part[0] == 0) else "")
            + f"\n\nWrite the code now: helper functions, then const SHOTS=[...] with exactly {len(pl)} entries.")


THUMB_CODE = ("\n\nTHUMBNAIL: after the helper functions also write function THUMB(){...} that draws the YouTube thumbnail of this video on the same canvas "
              "(static, no time, no text: the engine adds the title words on the LEFT half). One huge, instantly readable hero object or scene on the RIGHT "
              "(x from 900 to 1880, 80-95 % of the frame height), the most dramatic picture of the video (the thing at its extreme: exploding, glowing, "
              "towering, overflowing), a bright saturated background that covers the whole frame, strong glow and contrast, 2-3 colours, nothing small. "
              "The left 45 % stays calm (only background) so the text is readable. Reuse your helper functions and the ready THINGS at a large scale.")
THUMB_PLAN = ("\nAfter the last SHOT block add one more block:\nTHUMBNAIL\nIDEA: the single most dramatic, curiosity-raising picture of the whole video, "
              "readable at the size of a postage stamp\nBACKGROUND: bright saturated colours (hex), covers the whole frame\n"
              "HERO: one huge thing on the right half (exact look, colours, what extreme state it is in), 80-95 % of the frame height\n"
              "The left 45 % stays calm for the title words. No text in the picture.")


# ---------- režisér: podrobné zadanie každého záberu (Oliver 4.12.: „potrebuje lepšie, dlhšie a detailnejšie zadania“) ----------
DIR_SYSTEM = ("You are the director and art director of a top animated explainer channel (the look of Kurzgesagt, Vox, Johnny Harris motion graphics). "
              "You write precise, vivid storyboards that an animator can execute without asking a single question. Reply with the storyboard only.")

DIRECTOR = """Write the STORYBOARD for a {FORMAT} video (canvas {CW}x{CH}). An animator will then draw every shot in code (2D vector shapes, gradients, glow, particles; no photos, no video, no 3D), so describe only what flat vector animation can show, but make it rich.

WHAT MAKES A SHOT GOOD
- It shows LITERALLY what the voice says in that second, as a physical scene in a real place: who or what is there, what it does, what happens to it. Never a symbol, an abstract shape, a text slide or a bare chart when the real thing can be shown.
- One clear HERO thing, big (55-80 % of the frame), standing on the ground of the place, with 3 depth layers: far background, middle, foreground detail passing in front.
- It is alive from the first frame: the hero is already moving at 0.0 s, something new happens on every key word, and small things keep living all the time (waves, steam, blinking lights, birds, people walking, dust, reflections).
- Numbers and names the voice says appear as big text exactly on that word, next to the thing they describe (measuring line, price tag, gauge, sign), never floating alone.
- Each shot has its own camera idea: push in on the hero, slow pan following a moving thing, pull back to reveal scale, low angle looking up, close-up of a detail, top-down map. Two neighbouring shots never share the same place, scale AND colour mood.
- The video has a visual thread: one recurring real OBJECT (the hero thing of the title) the viewer follows from the first shot to the last, and a colour arc (for example calm blue -> danger red -> relief green). Never invent a named character; people are real people or anonymous everyday people with visible faces.
- PLACES: 2-4 different real places in a Short, each kept for a few shots (a long video changes place with the story); at least 85 % of the shots bright (daylight).
- TEXT: at most one short label at a time, never the words the voice is saying; the first shot has NO text at all.
- The first shot shows exactly the thing the first sentence names, big and bright, readable in half a second with the sound off, and it starts IN the action: at 0.00 s the hero is already big, in fast motion and in its extreme state (no calm establishing view, no waiting for the first word). The last shot returns to that same thing and closes its situation.
- SCALE RHYTHM: wide, medium and close-up shots alternate. At least every third shot is a CLOSE-UP: the hero or its key detail fills 80-100 % of the frame width and may run past the frame edges. The hero fills at least 60 % of the frame width in at least 60 % of the shots. Never three medium or wide shots in a row, never a small hero in the middle with empty sky above it.
- NOTHING STANDS STILL: besides the events on key words, the hero itself moves during the whole shot (drives, spins, shakes, breathes, sways) and a new event happens at least every second. The TIMELINE of a 3 s shot has at least 4 entries.
- A number shown on screen is exactly the number the voice says in that shot.

READY-MADE ASSETS the animator has (prefer them, combine them, and describe anything else you need in shapes and colours)
Places: city skyline with street (day/night), nature with hills and mountains, sea with horizon (day/night), factory hall, bright laboratory, home room with window, storm sky with rain, stadium with crowd, coloured studio backdrop, open sky, space with stars, dark tiled room, technical blueprint grid.
Things: person (stand, walk, run, cheer, point, sit, think), crowd, house, bank, skyscraper, factory, tree, mountain, car, truck, ship, rocket, plane, coin, banknote, phone, chip, battery, light bulb, gear, wheel, glass tank that fills, pipe with flow, dial gauge, thermometer, bar, line chart, globe, sun, molecule ball, drop, crate, tick/cross mark.
Effects: clouds/steam, smoke, embers, flame, jet plume, sparks, impact rays, explosion, speed lines, lightning, rain, glow, camera shake.
Real colour pictures (pic) of almost any everyday animal, body part, food, vehicle, tool, building or object, and precise animated machine cutaways (model): {MODELS}.
Use them for the HERO whenever they fit (write "pic: <english noun>" or "model: <name>" in HERO); the viewer must recognise the real thing, never a blob, ring or stick figure.

OUTPUT FORMAT (plain text, exactly this block for EVERY shot of the shot list, in order, nothing skipped or merged)
VIDEO THREAD: recurring object, the 2-4 places, colour arc, overall look (3 lines, once at the top)
SHOT n | a.aa-b.bb s | "the words of the shot"
IDEA: the one picture that proves this sentence (one sentence)
PLACE: environment, time of day, 2-3 main colours (hex), light source
BACKGROUND: what is far away and how it moves
HERO: what it is, exact look (shape, colours, parts), size and position in the frame
FOREGROUND/DETAILS: 3-5 small living details
TIMELINE: 0.00 ... | word@time ... | word@time ...  (every key word of the shot gets an event: something enters, breaks, fills, counts, changes colour; give seconds inside the shot)
TEXT: on-screen words or number (1-3 words, in the voice language), where, on which word; or "none"
CAMERA: WIDE, MEDIUM or CLOSE-UP + start framing -> end framing, what it follows, zoom
CHANGE: how this shot differs from the previous one and what carries over

Be concrete and visual in every line (never "something relevant", "appropriate icon", "a graphic of"). Use the times of the SHOT LIST for the TIMELINE. Captions occupy {CAPS}, keep the hero out of that band.
"""


# ---------- 5.12.2026: štýl podľa kanála a recepty záberov pre režiséra ----------
# Vlastné krátke popisy (inšpirované katalógmi štýlov a receptov záberov na GitHube: lemomo-ai/lemo-opuscar = len nápady,
# jeho texty sú nekomerčné, preto nič neskopírované; Vincentwei1021/video-shotcraft, Apache-2.0). Stoja ~300 tokenov na video.
STYLES = (
    (("engine", "machine", "arsenal", "tool", "flight", "racing", "chip", "car", "rail", "ship"),
     "PRECISE MECHANISM: cutaway views of the real machine, every part in its true place and proportion, brushed-metal greys with ONE hot "
     "accent for the part that matters, parts move exactly as physics says (pistons, gears, airflow arrows), thin leader lines from parts to "
     "short labels, slow push-in to the working part, then pull back to show the whole machine."),
    (("medic", "body", "anatomy", "brain", "health", "food", "bio"),
     "MICROSCOPE: we fly inside the body; soft rounded organic shapes, translucent pinks, reds and teals on a deep wine ground, a round "
     "lens vignette when we go small, cells and molecules drawn big and alive (wobble, pulse, flow), scale jumps from person to organ to cell."),
    (("cosmos", "space", "atom", "physics", "science"),
     "SCALE ZOOM: flat solid shapes with one shade step on a deep night-blue ground, glows as two hard concentric rings, one continuous zoom "
     "through orders of magnitude, a small scale readout in a corner, sun-yellow marks the next point the camera dives into."),
    (("nation", "trade", "ocean", "climate", "empire", "border", "cities", "geo", "energy", "sea"),
     "MAP BRIEFING: top-down terrain and sea in natural colours, routes and currents drawn as animated glowing lines, pins and labels on "
     "real places, zoom from continent to city and back, ships, planes and trucks moving along the routes, borders and areas filling with colour."),
    (("cash", "coin", "wallet", "tax", "brand", "stock", "price", "scam", "money", "digital", "ai", "tech"),
     "PHYSICAL DATA: every number becomes a real pile of things (stacks of coins, bills, boxes, phones, barrels) that grows, falls or "
     "overflows on a bright coloured studio floor, comparisons stand side by side at true ratio, big counters pop on the spoken number."),
    (("sport", "olymp", "football", "athlet"),
     "STADIUM BROADCAST: bright arena light, speed lines and motion trails, freeze-frames at the key moment with telestrator circles and "
     "arrows drawn over the action, then the action continues."),
    (("battle", "history", "war"),
     "DARK DOCUMENTARY: dramatic silhouettes against fire-orange and smoke-grey skies, low warm light, drifting embers and dust, slow heavy "
     "camera moves, old-map textures for places and dates."),
)


def channel_style(channel):
    words = re.findall(r"[a-z]+", str(channel or "").lower())   # celé slová: „ai“ nesmie sadnúť na „xplAIned“
    for keys, txt in STYLES:
        if any(w.startswith(k) for w in words for k in keys):
            return txt
    return ""


SHOT_RECIPES = """CAMERA AND SHOT RECIPES (pick one per shot, vary them, write its name in CAMERA)
- PARALLAX SLIDE: 3 layers moving sideways at 0.35x / 0.7x / 1.4x speed (far blurred and paler, middle sharp = hero, near passes in front), the slide stops with the hero centred and the hero lifts slightly.
- CRASH ZOOM: a hard fast push (0.2 s) into the hero on the key word, tiny shake and white flash, then hold.
- CRANE REVEAL: start low on a detail, rise and pull back to reveal how huge the whole thing is.
- TOP-DOWN: camera straight above, things move across like on a map or game board.
- SPEED RAMP FREEZE: action runs fast, freezes on the key word (everything stops, one label pops), then continues.
- IMPACT: on a hit or big number: 3-frame squash of the hero, ring burst, short shake, numbers slam in with overshoot.
- FOLLOW: the camera travels with a moving thing (car, drop, ship) while the background scrolls.
- SPLIT COMPARE: two scenes side by side (or top/bottom) at true ratio, the winner grows.
- CUTAWAY: the outer shell of the hero slides or fades away to show the inside working.
- COUNT-UP FILL: a container, crowd or pile fills up while a counter runs to the spoken number.
- MATCH CUT: the last shape of this shot becomes the first shape of the next (wheel -> coin -> sun).
- PULL-BACK SURPRISE: start on what looks like one thing, pull back to show it is part of something much bigger."""


def storyboard(s, pl, channel="", wide=False, part=None, whole=""):
    """Podrobné režisérske zadanie záberov (text). Prázdne = nepodarilo sa, kreslí sa bez neho."""
    f = FMT[bool(wide)]
    txt = DIRECTOR.replace("{MODELS}", ", ".join(kino_lib.model_names()))
    for k in ("FORMAT", "CW", "CH", "CAPS"):
        txt = txt.replace("{" + k + "}", f[k])
    sty = channel_style(channel) if db.get_setting("kino_styles", True) else ""
    p = (txt + "\n" + SHOT_RECIPES + "\n"
         + ("\nHOUSE STYLE OF THIS CHANNEL (keep the whole video in it, inside the rules above):\n" + sty + "\n" if sty else "")
         + "\nNOW YOUR VIDEO\nChannel: " + (channel or "-") + "\nTitle: " + str(s.get("title") or "")
         + "\nLanguage of voice and on-screen words: " + str(s.get("lang") or "en")
         + (f"\nThis is part {part[0] + 1} of {part[1]} of a long video. Storyboard only the shots of this part, but keep the same recurring "
            "object and look through all parts. The whole voice-over, for context:\n" + whole[:6000] if part else "")
         + f"\nSHOT LIST ({len(pl)} shots, word@time inside the shot)\n" + _shot_list(pl)
         + (THUMB_PLAN if wide and (not part or part[0] == 0) else "")
         + (opening(s) if not wide else OPENING if _new(s) else "")
         + f"\n\nWrite the storyboard now: VIDEO THREAD, then exactly {len(pl)} SHOT blocks.")
    try:
        out = _ask(s, p, "kino-plan", kind="cheap", system=DIR_SYSTEM, raw=True, model=opt("kino_model", wide, "") or None,
                     effort=db.get_setting("kino_plan_effort", "medium") or "medium", timeout=900)
    except Exception as e:
        print("kino: režisér zlyhal:", e)
        return ""
    out = (out or "").strip()
    return out if out.count("SHOT ") >= len(pl) else ""



# ---------- kód od AI ----------
_BANNED = (("Math.random", "Math.random is not allowed, use rnd(i)"), ("fetch(", "no network"), ("XMLHttpRequest", "no network"), ("WebSocket", "no network"),
           ("import(", "no imports"), ("eval(", "no eval"), ("Function(", "no Function()"), ("document.", "no DOM"), ("window.", "no window"),
           ("localStorage", "no storage"), ("new Image", "no images"), ("Date.", "no Date"), ("new Date", "no Date"), ("while(", "no while loops"),
           ("while (", "no while loops"), ("setTimeout", "no timers"), ("setInterval", "no timers"), ("requestAnimationFrame", "no timers"), ("</script", "no HTML"))


def clean(code):
    code = str(code or "").strip()
    m = re.search(r"```(?:javascript|js)?\s*\n(.*?)```", code, re.S)
    if m:
        code = m.group(1).strip()
    return code


def static_errors(code):
    errs = [why for bad, why in _BANNED if bad in code]
    if "SHOTS" not in code:
        errs.append("const SHOTS=[...] is missing")
    return sorted(set(errs))


def parts(pl, wide=False):
    """Krátke video = jedna kapitola. Dlhé sa kreslí po kapitolách asi 10 záberov (jedno lacné volanie AI na kapitolu)."""
    if not wide or len(pl) <= 12:
        return [(0, len(pl))]
    n = -(-len(pl) // 10)
    size = -(-len(pl) // n)
    return [(i, min(len(pl), i + size)) for i in range(0, len(pl), size)]


def page(codes, pl, words, total, acc, logo=None, font=None, wide=False, cuts=None):
    """Stránka videa: jadro + kód záberov. Rozhranie rovnaké ako staré animované video (renderAt, READY, ovl).
    codes = kód každej kapitoly (None = kapitola bez kresby, zábery dostanú náhradný obraz)."""
    from . import explainer
    if isinstance(codes, str):
        codes = [codes]
    cuts = cuts or [(0, len(pl))]
    fcss = explainer._font_face("BrandF", font)
    js = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
    real = [c for c in codes if c]
    if any(c.startswith("/*FILM*/") for c in real):   # zoznam záberov zo spoločnej knižnice: knižnica sa vloží až tu (v databáze ostane len krátky zoznam)
        film = (DIR / "film.js").read_text(encoding="utf-8")
        codes = [film + "\n" + c if c and c.startswith("/*FILM*/") else c for c in codes]
    boot = ("const CODES=" + js([None if c is None else c + "\n;if(typeof THUMB=='function')SHOTS.thumb=THUMB;if(typeof HOOK=='string')SHOTS.hook=HOOK;return SHOTS;" for c in codes]) + ",CUTS=" + js([list(c) for c in cuts]) + ",P=PLAN;"
            "CODES.forEach((c,k)=>{const [i0,i1]=CUTS[k];let S=[];if(c!=null){try{S=new Function(c)();"
            "if(S&&S.thumb&&!THUMBFN)THUMBFN=S.thumb;if(k==0&&S&&S.hook&&!HOOKTXT)HOOKTXT=String(S.hook).toUpperCase().slice(0,30);if(!Array.isArray(S)||S.length<i1-i0){ERRS.push('expected '+(i1-i0)+' shots in SHOTS, got '+(S&&S.length));S=Array.isArray(S)?S:[]}}"
            "catch(e){ERRS.push('code does not run: '+e.message);S=[]}}"
            "for(let i=i0;i<i1;i++){const s=S[i-i0]||{fb:1};SHOTS.push(Object.assign({},s,{a:P[i][0],b:P[i][1],"
            "draw:s.fb?(lt,d,t)=>fallback(i,lt,d,t):typeof s.draw=='function'?s.draw:()=>{throw new Error('draw() missing')}}))}});"
            "if(SHOTS.length)SHOTS[SHOTS.length-1].b=TOTAL+1")
    cw, ch = (1920, 1080) if wide else (1080, 1920)
    subc, calm = cut_map(pl, words, total, wide)
    assets = ("const SUBC=" + js(subc) + ",CALMI=" + js(calm) + ",PICSRC=" + js(kino_lib.pic_src(real)) + ";"
              + ("const MODELDOC=" + js(kino_lib.model_doc(acc)) + ";" if kino_lib.uses_model(real) else ""))
    return ("<!doctype html><html><head><meta charset='utf-8'><style>" + fcss + "html,body{margin:0;background:#000;overflow:hidden}canvas{display:block}</style></head>"
            f"<body><canvas id='c' width='{cw}' height='{ch}'></canvas><div id='cap' hidden></div><div id='bar' hidden></div><script>"
            + ("window.FONT='BrandF';" if fcss else "")
            + f"const WORDS={js([{'w': w['w'], 's': round(w['s'], 3), 'e': round(w['e'], 3)} for w in words])},TOTAL={float(total):.3f},PLAN={js([[a, b] for a, b, _ in pl])};\n"
            + (DIR / "engine.js").read_text() + "\n" + (DIR / "parts.js").read_text() + "\nACC=" + js(acc) + ";\n" + assets + "\n" + boot
            + ";\n(async()=>{try{await document.fonts.ready}catch(e){}try{await kinoAssets()}catch(e){}"
            + ("await new Promise(r=>{const im=new Image();im.onload=()=>{LOGO=im;r()};im.onerror=r;im.src=" + js(logo) + "});" if logo else "")
            + "frame(0);window.READY=true})();</script></body></html>")


def _job(html, pl, total, fps, cmd=None, thumb="", thumb_text="", wide=False, only=None, thumb_i=0, tail=.4):
    """only = (prvý, posledný+1) záber: kontrola len jednej kapitoly."""
    n = int((total + tail) * fps)
    probe, probe2 = {}, {}
    for k, (a, b, _) in enumerate(pl):
        if only and not (only[0] <= k < only[1]):
            continue
        b = min(b, total)
        probe[min(n - 1, int((a + (b - a) * .7) * fps))] = k
        for f in ((.08, .3, .5, .92) if not cmd else (.3,)):
            probe2.setdefault(min(n - 1, int((a + (b - a) * f) * fps)), k)
    return {"html": html, "vw": 1920 if wide else 1080, "vh": 1080 if wide else 1920, "cmd": cmd or ["-"], "n": n, "fps": fps, "check_only": not cmd, "wide": bool(wide),
            "probe": probe, "probe2": probe2, "zo0": 1e9, "thumb": thumb, "thumb_only": False, "thumb_text": thumb_text,
            "thumb_i": thumb_i if thumb else None, "thumb_t": 1.0}


def _problems(pl, cover, over):
    """Čo je na kóde zlé (po anglicky, ide späť k AI). Prázdne = v poriadku."""
    from . import explainer
    out = []
    for k, bad in sorted((over or {}).items()):
        out += sorted(bad)
    out = sorted(set(out))
    empty = [k + 1 for k, c in sorted((cover or {}).items()) if c < FILL_MIN]
    if empty:
        out.append("the picture is too empty or too dark in shots " + ", ".join(map(str, empty))
                   + ": use a bright ready-made place (bgCity, bgNature, bgHome, bgLab, bgStudio...) and make the main things 2x bigger so the scene fills the frame")
    return out


def test(code, pl, words, total, acc, wide=False, cut=None, sheet=None, shots=None, still=None, twice=False, first=None):
    """Skúška kódu jednej kapitoly bez skladania videa (pár snímok z každého záberu). Vráti zoznam chýb.
    sheet = cesta, kam uložiť prehľad snímok (jedna z každého záberu) pre kontrolu obrazu AI.
    shots = množina, do ktorej sa doplnia čísla záberov s chybou (od 1 v rámci kapitoly); pri chybe celého kódu ostane prázdna.
    still = slovník, do ktorého sa doplnia zábery, kde obraz stojí (meranie pohybu bez AI, 5.12.2026)."""
    from . import explainer
    errs = static_errors(code)
    if errs:
        return errs
    lib = ["pic('" + n + "') is not in the picture library: use another plain English noun for it or draw it yourself" for n in kino_lib.unknown_pics(code)[:4]]
    lib += ["model('" + n + "') does not exist: use only a name from MODELS or draw the machine yourself" for n in kino_lib.unknown_models(code)[:3]]
    cut = cut or (0, len(pl))
    html = page([code], pl, words, total, acc, wide=wide, cuts=[cut])
    job = _job(html, pl, total, 30, wide=wide, only=cut)
    if sheet:
        job.update(sheet=str(sheet), sheet_from=cut[0])
        if twice:   # nový postup: z každého záberu dve väčšie snímky (začiatok a koniec)
            job["sheet2"] = {i: k for i, k in job["probe2"].items() if i == min(job["n"] - 1, int((pl[k][0] + (min(pl[k][1], total) - pl[k][0]) * .3) * 30))}
    if not wide and cut[0] == 0:   # prvá snímka krátkeho videa: vždy sa zmeria, či nie je prázdna (first = kam ju uložiť pre AI)
        job["first"] = str(first) if first else os.devnull
    if still is not None:
        job["motion"] = [cut[0], cut[1]]
    with explainer._probe:
        cover, over = explainer.capture_job(job)
    mot = (over or {}).pop("motion", None) or {}   # {číslo záberu v kapitole: prečo obraz stojí}; nie je to chyba, len podnet na prekreslenie
    if still is not None:
        still.update({int(k): str(v) for k, v in mot.items()})
    f0 = (over or {}).pop("first", None)
    errs = _problems(pl, cover, over) + lib
    empty0 = f0 is not None and f0 < FILL_MIN
    if empty0:
        errs.append("the very first frame of the video (shot 1 at lt=0) is almost empty or dark: the hero must already stand there big and bright at lt=0, nothing may fade or slide in")
    if shots is not None and errs:
        broken = any("code does not run" in e or "expected " in e or "draw() missing" in e for e in errs) or not (cover or over)
        if not broken:
            shots.update(k - cut[0] + 1 for k, c in (cover or {}).items() if c < FILL_MIN)
            shots.update(k - cut[0] + 1 for k, bad in (over or {}).items() if bad)
            if empty0:
                shots.add(1)
    return errs


def _film(s, pl, words, total, acc, channel, cut):
    """Krátke video zo spoločnej knižnice (kino_film.py): AI píše len zoznam záberov. None = použije sa doterajší postup."""
    from . import ai, kino_film
    ask = lambda p, why, system, raw: _ask(s, p, why, kind="cheap", system=system, raw=raw, effort=db.get_setting("kino_plan_effort", "medium") or "medium" if why == "kino-film" else "low", timeout=900)
    try:
        return kino_film.write(s, pl, words, total, acc, channel, ask,
                               lambda code, **k: test(code, pl, words, total, acc, False, cut, **k),
                               lambda code: _look(code, s, pl, pl, words, total, acc, False, cut), clean, static_errors, opening(s).replace(OPENING, OPENING.split("Write one line")[0]))
    except ai.AIError as e:
        if "limit" in str(e).lower():   # vyčerpaný limit: nemá zmysel skúšať drahší postup
            raise
        print("kino-film zlyhal:", str(e)[:200])
    except Exception as e:
        print("kino-film zlyhal:", type(e).__name__, str(e)[:200])
    return None


def _write(s, pl, words, total, acc, channel, wide, cut, part):
    """Jedna kapitola: kód od AI s kontrolou a najviac 2 opravami. None = nepodarilo sa."""
    if s.get("_ab") == "film" and not wide:
        code = _film(s, pl, words, total, acc, channel, cut)
        if code:
            return code
        s["_ab"] = "fallback"
    # 5.12.: kreslenie zjedlo ~70 % limitu; kino_draw_model = lacnejší model len na kreslenie (režisér ostáva na kino_model)
    model = opt("kino_draw_model", wide, "") or opt("kino_model", wide, "") or None
    effort = opt("kino_effort", wide, "low") or "low"   # 3.12.: pri „medium“ išlo 80 % výstupu na premýšľanie
    want_motion = bool(db.get_setting("kino_motion", True))
    sub = pl[cut[0]:cut[1]]
    board = ""
    only = db.get_setting("kino_storyboard_projects", []) or []   # prázdne = režisér pre všetky kanály
    if opt("kino_storyboard", wide, True) and (not only or s.get("project_id") in only):
        board = storyboard(s, sub, channel, wide, part, " ".join(w["w"] for w in words))
    p0 = prompt(s, sub, channel, acc, wide, part, board)
    tmo = 2400 if board else 900
    ask = lambda txt, why: clean(_ask(s, txt, why, kind="cheap", system=SYSTEM, raw=True, model=model, effort=effort, timeout=tmo))
    code = ask(p0, "kino")
    for attempt in range(3):
        bad, still = set(), ({} if want_motion else None)
        errs = test(code, pl, words, total, acc, wide, cut, shots=bad, still=still)
        if not errs:
            return _review(code, s, pl, sub, words, total, acc, wide, cut, p0, ask, still or {})
        print(f"kino: scenár {s['id']}, zábery {cut[0] + 1}-{cut[1]}, pokus {attempt + 1}:", "; ".join(errs)[:300])
        if attempt == 2:
            break
        if bad and len(bad) <= max(3, len(sub) // 3):   # 5.12.: chyba len v pár záberoch = prekreslia sa len tie (lacnejšie než celé video)
            fixed = _patch(code, p0, sorted(bad), errs, ask, attempt + 1)
            if fixed and not test(fixed, pl, words, total, acc, wide, cut):
                return _review(fixed, s, pl, sub, words, total, acc, wide, cut, p0, ask)
            if fixed:
                code = fixed
                continue
        fix = (p0 + "\n\nYOUR PREVIOUS CODE\n" + code + "\n\nIt has these problems:\n- " + "\n- ".join(e[:200] for e in errs[:8])
               + "\nReturn the complete corrected code (all helper functions and all shots).")
        code = ask(fix, "kino-fix")
    return None


# ---------- 5.12.2026: oprava len zlých záberov a kontrola hotového obrazu (AI pozrie prehľad snímok) ----------
PATCH = """

YOUR CODE (it runs, keep it as it is)
{CODE}

Shots {NUMS} must be redrawn. Problems:
- {WHY}

Write ONLY an addition that is appended after your code:
// new helper functions, every name starts with {PFX}_ (never redefine or redeclare an existing name)
const {PFX}_FIX={{n:{{fx:..,fy:..,draw(lt,d,t){{...}}}}, ...}};   // keys = shot numbers {NUMS}
for(const k in {PFX}_FIX)SHOTS[k-1]={PFX}_FIX[k];
Each new shot follows all RULES and the QUALITY BAR, keeps the meaning and timing of its words, and may reuse your existing helper functions. Return only this addition."""


def _patch(code, p0, nums, why, ask, round_=1):
    """Prekreslí len vybrané zábery: AI napíše doplnok, ktorý sa pripojí za pôvodný kód. None = nepodarilo sa."""
    pfx = f"fx{round_}"
    nums_txt = ", ".join(map(str, nums))
    txt = PATCH.replace("{{", "\x00").replace("}}", "\x01")
    txt = (txt.replace("{CODE}", code).replace("{NUMS}", nums_txt).replace("{PFX}", pfx)
           .replace("{WHY}", "\n- ".join(w[:240] for w in why[:8])).replace("\x00", "{").replace("\x01", "}"))
    try:
        add = ask(p0 + txt, "kino-patch")
    except Exception as e:
        print("kino: oprava záberov zlyhala:", e)
        return None
    if not add or f"{pfx}_FIX" not in add or static_errors(add + "\nSHOTS"):
        return None
    return code + "\n// oprava záberov " + nums_txt + "\n" + add


REVIEW_SYSTEM = ("You are a strict art director checking frames of an animated explainer before it is published. "
                 "Answer ONLY with JSON.")


def _review(code, s, pl, sub, words, total, acc, wide, cut, p0, ask, still=None):
    """AI pozrie jednu snímku z každého záberu (jeden obrázok) a zlé zábery sa prekreslia (najviac kino_review_max).
    still = zábery, kde obraz stojí (zmerané bez AI): prekreslia sa v tej istej oprave, aj keď je kontrola AI vypnutá.
    Keď čokoľvek zlyhá, ostane pôvodný kód, ktorý už prešiel kontrolou."""
    # recept 6.12.: pri dlhom videu sa vždy kontroluje prvá kapitola (prvá minúta rozhoduje o udržaní), ostatné len s kino_review_long
    look = not wide or db.get_setting("kino_review_long", False) or (cut[0] == 0 and db.get_setting("kino_review_long_first", True))
    still = dict(sorted((still or {}).items())[:int(db.get_setting("kino_motion_max", 4) or 4)]) if look else {}
    res = None
    if db.get_setting("kino_review", True) and look:
        res = _look(code, s, pl, sub, words, total, acc, wide, cut)
    bad = [b for b in (res or {}).get("bad", []) if isinstance(b, dict) and str(b.get("shot", "")).isdigit() and 1 <= int(b["shot"]) <= len(sub)]
    bad = [b for b in bad[:int(db.get_setting("kino_review_max", 4) or 4)] if int(b["shot"]) not in still]
    if not bad and not still:
        return code
    nums = sorted({int(b["shot"]) for b in bad} | set(still))
    print(f"kino: scenár {s['id']}, prekresľujem zábery", nums, "(stojaci obraz:", sorted(still), ")")
    why = [f"shot {k}: {w}" for k, w in still.items()] + [f"shot {b['shot']}: {b.get('why', '')}" for b in bad]
    fixed = _patch(code, p0, nums, why, ask, 9)
    if fixed and not test(fixed, pl, words, total, acc, wide, cut):
        return fixed
    return code


def _look(code, s, pl, sub, words, total, acc, wide, cut):
    """Kontrola hotového obrazu AI: vráti {"bad": [...]} alebo None."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        sheet, first = Path(d) / "zabery.jpg", Path(d) / "prva.jpg"
        try:
            if test(code, pl, words, total, acc, wide, cut, sheet=sheet, twice=_new(s), first=first) or not sheet.exists():
                return None
            seen = _blind(first) if first.exists() and db.get_setting("kino_blind", True) else ""
            ask_txt = (QUALITY + "\nThe image shows one frame of every shot of a " + ("landscape" if wide else "vertical")
                       + " video, numbered in the yellow corner. The word captions near the bottom belong to the video and are fine. "
                       "The words the voice says during each shot:\n"
                       + "\n".join(f"{i + 1}. " + " ".join(w["w"] for w in ws) for i, (_, _, ws) in enumerate(sub))
                       + ('' if wide else '\n\nSHOT 1 IS THE HOOK, judge it hardest: a stranger scrolling past must stop. It fails (list it as bad, '
                          'with the fix) when the thing the first words name is not the biggest object in the frame, is not recognisable in half '
                          'a second with the sound off, shows big text, or looks like a calm establishing view, a diagram or a title card.'
                          + ('\nA stranger saw ONLY the very first frame, without title and sound, and said: "' + seen + '". The video is called "'
                             + str(s.get("title") or "") + '". When the stranger did not recognise the main thing, or guessed a clearly different subject, '
                             'shot 1 is BAD: say what must be visible at time 0 so that anyone gets it.' if seen else '') +
                          '\nTHE LAST SHOT must show the same thing as shot 1 again (it closes the story); list it as bad if it shows something unrelated.')
                       + (LOOK_NEW if _new(s) else "")
                       + '\n\nList the shots that are clearly BAD by the QUALITY BAR, worst first. Be strict but fair: only real problems '
                       'a viewer would notice. Reply JSON: {"bad":[{"shot":n,"why":"short concrete problem and how to fix it"}]} (empty list if all are fine).')
            res = _ask(s, ask_txt, "kino-review", kind="cheap", image=str(sheet), system=REVIEW_SYSTEM,
                         model=opt("kino_review_model", wide, "") or opt("kino_model", wide, "") or None, effort="low", timeout=600)
        except Exception as e:
            print("kino: kontrola obrazu zlyhala:", e)
            return None
    return res if isinstance(res, dict) else None


def codes_for(s, pl, words, total, acc, channel="", wide=False):
    """Kód záberov k scenáru (zoznam kapitol): uložený, alebo nový od AI. None = nepodarilo sa.
    Pri dlhom videu smie až štvrtina kapitol ostať bez kresby (dostanú náhradný obraz), aby jedna chyba nezahodila celé video."""
    cuts = parts(pl, wide)
    key = json.dumps([[a, b] for a, b, _ in pl]) + ("w" if wide else "")
    try:
        saved = json.loads(s.get("kino") or "{}")
    except Exception:
        saved = {}
    if saved.get("plan") == key and len(saved.get("codes") or []) == len(cuts):
        return saved["codes"], cuts
    s = dict(s)
    s["_ab"] = _arm(s, wide)
    if len(cuts) == 1:
        codes = [_write(s, pl, words, total, acc, channel, wide, cuts[0], None)]
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex:
            codes = list(ex.map(lambda kc: _write(s, pl, words, total, acc, channel, wide, kc[1], (kc[0], len(cuts))), enumerate(cuts)))
    miss = sum(1 for c in codes if c is None)
    if miss and (len(cuts) == 1 or miss > len(cuts) / 4):
        return None, cuts
    db.run("UPDATE scripts SET kino=? WHERE id=?", (json.dumps(dict({"codes": codes, "plan": key}, **({"ab": s["_ab"]} if s["_ab"] else {})), ensure_ascii=False), s["id"]))
    return codes, cuts


def make(s, out, acc, channel="", logo=None, font=None, thumb=None, thumb_text="", wide=False):
    """Zloží video v štýle kino (obraz + hlas; hudbu a zvuky pridá audio.finish). Vráti výsledok kontroly alebo None, keď sa to nedá."""
    from . import explainer, media
    voice = s["voice_path"]
    total = media.duration(voice) or 0
    words = media.word_times(voice, s["voiceover"])
    if total < 3 or not words:
        return None
    pl = plan(words, total)
    codes, cuts = codes_for(s, pl, words, total, acc, channel, wide)
    if not codes:
        return None
    # recept 6.12.: Short končí 0,15 s po hlase (hudba hrá do konca, žiadne ticho); dlhé má 10 s hudby na koncovú obrazovku
    fps, length = (25 if total > 90 else 30), total + (10.0 if wide else .15)
    cmd = [media.ffmpeg(), "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", "-i", str(voice),
           "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{length:.2f}", *media.h264(20), "-pix_fmt", "yuv420p", "-r", str(fps),
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    ti = cuts[0][0] if codes[0] is not None else next((c[0] for c, k in zip(cuts, codes) if k is not None), 0)
    job = _job(page(codes, pl, words, total, acc, logo, font, wide, cuts), pl, total, fps, cmd, str(thumb) if thumb else "",
               (thumb_text or "").strip(), wide, thumb_i=min(len(pl) - 1, ti + 1), tail=length - total)
    with explainer.slot(first=not wide):
        cover, over = explainer.capture_job(job)
    if explainer._all_black(out, length):
        raise RuntimeError("Video vyšlo celé čierne")
    errs = _problems(pl, cover, over)
    CUTS[str(out)] = sorted([a for a, _, _ in pl][1:] + [x for c in cut_map(pl, words, total, wide)[0] for x in c])
    # zvuk čísla presne vtedy, keď hlas číslo povie (na obraze vtedy naskočí)
    explainer.EVENTS[str(out)] = [("num", w["s"]) for w in words if re.search(r"\d", w["w"])][:40]
    bad = len(errs) > (0 if not wide else max(1, len(pl) // 12))   # dlhé video: pár záberov s náhradným obrazom ho nezadrží
    return {"ok": not bad, "why": ["Chyba v obraze: " + e[:120] for e in errs[:4]] if bad else [], "scenes": len(pl), "weak": sum(1 for c in codes if c is None),
            "precise": len(pl), "style": "kino"}
