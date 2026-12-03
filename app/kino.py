"""Štýl „kino“ (3.12.2026): obraz krátkeho videa je kresba na mieru ku každej vete hlasu.

Prečo: staré videá (ikony, tabuľky, modely) končili na ~1 200 pozretiach; Oliver chce obraz, ktorý presne sleduje hlas,
s neustálou zmenou záberu a kamerou v pohybe. Ručná skúška (2.12.) to potvrdila, test 3.12. ukázal, že to zvládne aj Haiku,
keď dostane hotové diely (kino/engine.js), vzor (kino/example.js) a presné časy slov.

Postup: (1) appka sama rozdelí hlas na zábery podľa viet (najviac ~4 s), (2) AI napíše, čo každý záber kreslí (1 volanie, lacný model),
(3) kontrola bez AI: chyby v kóde a prázdne zábery; pri chybe jedna až dve opravy, (4) kód sa uloží k scenáru (scripts.kino),
takže ďalšie skladanie toho istého videa AI nestojí nič. Keď to nevyjde, video sa zloží po starom.
"""
import json
import re
from pathlib import Path

from . import ai, db

DIR = Path(__file__).parent / "kino"
MAX_SHOT, MIN_SHOT = 4.2, 1.3
CUTS = {}   # cesta videa -> časy strihov (pre zvuk prechodu)

SYSTEM = ("You are a motion designer who writes compact JavaScript canvas animation code. "
          "Answer ONLY with JavaScript code. No markdown fences, no explanations.")

RULES = """Write the picture for a vertical short video (canvas 1080x1920, 2D context `g`). A small engine already exists: it keeps the camera moving, cuts between shots, draws the word-by-word captions, the progress bar and the logo. You only write what each shot SHOWS.

GOAL: a viewer with zero patience must want to watch to the end. Every shot shows exactly what the voice says at that moment, as ONE big, simple, physical picture that MOVES (things fall, grow, fill, heat up, break, spin, count up). Never a slide with text, never icons in a row, never an abstract diagram when a real object can be shown.

OUTPUT (plain JavaScript, nothing else):
// helper functions for objects you draw (function car(x,y,s,t){...})
const SHOTS=[
 {fx:540,fy:800,draw(lt,d,t){ ... }},   // shot 1
 ...
];
Exactly one entry per shot of the SHOT LIST, in the same order. The engine sets the times.
- lt = seconds since this shot started, d = its length, t = global time (use t for endless motion: flicker, waves, spinning).
- fx,fy = the point the camera pushes towards (the most important thing in the shot). Optional z = extra zoom 1.0-1.3.

RULES
1. Everything is a pure function of time. No Math.random (use rnd(i)), no Date, no state kept between frames, no while loops, no DOM, no window, no network, no images.
2. Every draw() starts with a background that covers the whole frame (bgRoom / bgDark / bgSky / bgGrid / bgSpace, or your own that overdraws the edges by 200 px).
3. The subject is BIG: at least 600 px, centred around x=540, between y=180 and y=1320. Captions occupy y=1380-1620: draw no text there. Under it only ground/background.
4. Timing: the SHOT LIST gives every word with its lt time. A thing appears or changes at the moment its word is spoken: ph(lt,a,b) goes 0->1 between two times. Something must already move in the first 0.3 s of every shot and something new must happen at least every 1.5 s.
5. On-screen words: stamps of 1-3 short words, at most 2 visible at once, placed in free space (not over the subject). A number the voice says appears big (counter or stamp) exactly on that word. Text is in the language of the voice.
6. Two consecutive shots must look clearly different (other subject, scale or background). When two shots continue one action, put the scene into a helper function scene(lt,t) and call it from the second shot with shifted time and other fx/fy/z (new camera angle), as the example does.
7. Draw real things with paths, gradients and glow (metal = hgrad of greys, fire = flame/glow, glass = pale fill + white outline). Check proportions: parts must touch and line up.
8. Use ACC (channel colour) for highlights. Keep the code compact: about 60-120 lines, long lines are fine.

ENGINE API (globals, ready to use)
W=1080,H=1920,g (context), ACC
math: cl(x,a=0,b=1) clamp | lerp(a,b,p) | ph(t,a,b) 0..1 progress | E(p) ease-out | EI(p) ease-in-out | EB(p) overshoot pop | rnd(i) fixed pseudo-random 0..1 | tri(v,m) bounce v inside 0..m
drawing: rr(x,y,w,h,r) rounded-rect path (then g.fill()/g.stroke()) | vgrad(y0,y1,[[pos,color],...]) | hgrad(x0,x1,[[pos,color],...]) | glow(x,y,r,color,a=1) soft additive light | arrow(x0,y0,x1,y1,width,color) | shake(t,amp) (inside g.save/g.restore)
text: txt(str,x,y,px,{c:color,st:strokeWidth,max:maxWidth,al:'center'|'left'|'right',a:alpha}) auto-shrinks to fit | stamp(str,x,y,px,color,p,rot=-.04) boxed label that pops in while p goes 0->1 (p=ph(lt,a,a+.3); hide with *(1-ph(lt,b,b+.2))) | counter(lt,t0,t1,from,to,x,y,px,{pre,suf,dec,c,glow}) number counting up
backgrounds: bgRoom(t,floorY=1330,warm=0) tiled wall + floor | bgDark(t,tint='#0f1a28') | bgSky(t,night=1) (night=0 day with clouds) | bgGrid(t) technical grid | bgSpace(t) stars | ground(y,t,{heat,hx}) floor/deck in perspective | water(y,t,h) sea surface
effects: cloud(x,y,r,t,a=1,n=26,seed=0) steam/cloud | smoke(x,y,t,n=18,spread=300,r=120,a=.22) | embers(x,y,width,t) | flame(x,y,w,h,t,blue=0) base at y | plume(x,y0,y1,w,t,hot=1) jet/exhaust beam | splash(x,y,r,t,a=1) sparks | burst(x,y,r,p,color) impact rays p 0->1 | speedLines(t,a=.35,dir=0) | lightning(x0,y0,x1,y1,t,color)
parts: mol(x,y,r,color) molecule/ball | drop(x,y,r,color) water drop | person(x,y,h,t,color) small human for scale (feet at y) | gauge(x,y,r,v,{label}) dial v 0..1 | thermo(x,y0,y1,v,{marks:[[v,'100 C']]}) | vbar(x,baseY,w,h,col0,col1,label,value) | box3(x,y,w,h,color,depth) crate/building | wheel(x,y,r,angle,color)
"""


def enabled():
    return bool(db.get_setting("kino", True))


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


def _shot_list(pl):
    return "\n".join(f"{i + 1}. length {b - a:.2f}s | " + " ".join(f"{w['w']}@{max(0, w['s'] - a):.2f}" for w in ws)
                     for i, (a, b, ws) in enumerate(pl))


def _example():
    ex = json.loads((DIR / "example.json").read_text())
    return ("EXAMPLE (another video, shows the expected quality and style)\nTitle: " + ex["title"] + "\nSHOT LIST\n"
            + _shot_list(plan(ex["words"], ex["total"])) + "\nCODE\n" + (DIR / "example.js").read_text().strip())


def prompt(s, pl, channel="", acc="#FF6B00"):
    hints = []
    for sc in json.loads(s.get("scenes") or "[]")[:12]:
        h = " / ".join(x for x in (str(sc.get("visual") or "").strip(), str(sc.get("onscreen") or "").strip()) if x)
        if h:
            hints.append("- " + h[:160])
    return (RULES + "\n" + _example() + "\n\nNOW YOUR VIDEO\nChannel: " + (channel or "-") + "\nTitle: " + str(s.get("title") or "")
            + "\nLanguage of voice and on-screen words: " + str(s.get("lang") or "en") + "\nACC = " + acc
            + ("\nIdeas from the scriptwriter (only hints, make them bigger and more physical):\n" + "\n".join(hints) if hints else "")
            + f"\nSHOT LIST ({len(pl)} shots, word@time inside the shot)\n" + _shot_list(pl)
            + f"\n\nWrite the code now: helper functions, then const SHOTS=[...] with exactly {len(pl)} entries.")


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


def page(code, pl, words, total, acc, logo=None, font=None, title=""):
    """Stránka videa: jadro + kód záberov. Rozhranie rovnaké ako staré animované video (renderAt, READY, ovl)."""
    from . import explainer
    fcss = explainer._font_face("BrandF", font)
    js = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
    boot = ("try{const S=new Function(" + js(code + "\n;return SHOTS;") + ")();const P=PLAN;"
            "if(!Array.isArray(S)||S.length<P.length)ERRS.push('expected '+P.length+' shots in SHOTS, got '+(S&&S.length));"
            "SHOTS=(S||[]).slice(0,P.length).map((s,i)=>Object.assign({},s,{a:P[i][0],b:P[i][1],draw:typeof s.draw=='function'?s.draw:()=>{throw new Error('draw() missing')}}));"
            "if(SHOTS.length)SHOTS[SHOTS.length-1].b=TOTAL+1}catch(e){ERRS.push('code does not run: '+e.message)}")
    return ("<!doctype html><html><head><meta charset='utf-8'><style>" + fcss + "html,body{margin:0;background:#000;overflow:hidden}canvas{display:block}</style></head>"
            "<body><canvas id='c' width='1080' height='1920'></canvas><div id='cap' hidden></div><div id='bar' hidden></div><script>"
            + ("window.FONT='BrandF';" if fcss else "")
            + f"const WORDS={js([{'w': w['w'], 's': round(w['s'], 3), 'e': round(w['e'], 3)} for w in words])},TOTAL={float(total):.3f},PLAN={js([[a, b] for a, b, _ in pl])};\n"
            + (DIR / "engine.js").read_text() + "\nACC=" + js(acc) + ";\n" + boot
            + ";\n(async()=>{try{await document.fonts.ready}catch(e){}"
            + ("await new Promise(r=>{const im=new Image();im.onload=()=>{LOGO=im;r()};im.onerror=r;im.src=" + js(logo) + "});" if logo else "")
            + "frame(0);window.READY=true})();</script></body></html>")


def _job(html, pl, total, fps, cmd=None, thumb="", thumb_text=""):
    n = int((total + .4) * fps)
    probe, probe2 = {}, {}
    for k, (a, b, _) in enumerate(pl):
        b = min(b, total)
        probe[min(n - 1, int((a + (b - a) * .7) * fps))] = k
        for f in (.08, .3, .5, .92):
            probe2.setdefault(min(n - 1, int((a + (b - a) * f) * fps)), k)
    return {"html": html, "vw": 1080, "vh": 1920, "cmd": cmd or ["-"], "n": n, "fps": fps, "check_only": not cmd, "wide": False,
            "probe": probe, "probe2": probe2, "zo0": 1e9, "thumb": thumb, "thumb_only": False, "thumb_text": thumb_text,
            "thumb_i": 0 if thumb else None, "thumb_t": 1.0}


def _problems(pl, cover, over):
    """Čo je na kóde zlé (po anglicky, ide späť k AI). Prázdne = v poriadku."""
    from . import explainer
    out = []
    for k, bad in sorted((over or {}).items()):
        out += sorted(bad)
    out = sorted(set(out))
    empty = [k + 1 for k, c in sorted((cover or {}).items()) if c < explainer.EMPTY_MIN * 2]
    if empty:
        out.append("shots that draw almost nothing in the main area (y 560-1290): " + ", ".join(map(str, empty)))
    return out


def test(code, pl, words, total, acc):
    """Skúška kódu bez skladania videa (pár snímok z každého záberu). Vráti zoznam chýb."""
    from . import explainer
    errs = static_errors(code)
    if errs:
        return errs
    with explainer._lock:
        cover, over = explainer.capture_job(_job(page(code, pl, words, total, acc), pl, total, 30))
    return _problems(pl, cover, over)


def code_for(s, pl, words, total, acc, channel=""):
    """Kód záberov k scenáru: uložený, alebo nový od AI (s kontrolou a najviac 2 opravami). None = nepodarilo sa."""
    key = json.dumps([[a, b] for a, b, _ in pl])
    try:
        saved = json.loads(s.get("kino") or "{}")
    except Exception:
        saved = {}
    if saved.get("code") and saved.get("plan") == key:
        return saved["code"]
    model = db.get_setting("kino_model", "") or None
    effort = db.get_setting("kino_effort", "medium") or "medium"
    p0 = prompt(s, pl, channel, acc)
    code = clean(ai.ask(p0, "kino", kind="cheap", system=SYSTEM, raw=True, model=model, effort=effort, timeout=900))
    for attempt in range(3):
        errs = test(code, pl, words, total, acc)
        if not errs:
            db.run("UPDATE scripts SET kino=? WHERE id=?", (json.dumps({"code": code, "plan": key}, ensure_ascii=False), s["id"]))
            return code
        print(f"kino: scenár {s['id']}, pokus {attempt + 1}:", "; ".join(errs)[:300])
        if attempt == 2:
            break
        fix = (p0 + "\n\nYOUR PREVIOUS CODE\n" + code + "\n\nIt has these problems:\n- " + "\n- ".join(e[:200] for e in errs[:8])
               + "\nReturn the complete corrected code (all helper functions and all shots).")
        code = clean(ai.ask(fix, "kino-fix", kind="cheap", system=SYSTEM, raw=True, model=model, effort=effort, timeout=900))
    return None


def make(s, out, acc, channel="", logo=None, font=None, thumb=None, thumb_text=""):
    """Zloží krátke video v štýle kino (obraz + hlas; hudbu a zvuky pridá audio.finish). Vráti výsledok kontroly alebo None, keď sa to nedá."""
    from . import explainer, media
    voice = s["voice_path"]
    total = media.duration(voice) or 0
    words = media.word_times(voice, s["voiceover"])
    if total < 3 or not words:
        return None
    pl = plan(words, total)
    code = code_for(s, pl, words, total, acc, channel)
    if not code:
        return None
    fps, length = 30, total + .4
    cmd = [media.ffmpeg(), "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", "-i", str(voice),
           "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", f"{length:.2f}", *media.h264(20), "-pix_fmt", "yuv420p", "-r", str(fps),
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    job = _job(page(code, pl, words, total, acc, logo, font), pl, total, fps, cmd, str(thumb) if thumb else "", (thumb_text or "").strip())
    with explainer._lock:
        cover, over = explainer.capture_job(job)
    if explainer._all_black(out, length):
        raise RuntimeError("Video vyšlo celé čierne")
    errs = _problems(pl, cover, over)
    CUTS[str(out)] = [a for a, _, _ in pl][1:]
    # zvuk čísla presne vtedy, keď hlas číslo povie (na obraze vtedy naskočí)
    explainer.EVENTS[str(out)] = [("num", w["s"]) for w in words if re.search(r"\d", w["w"])][:12]
    return {"ok": not errs, "why": ["Chyba v obraze: " + e[:120] for e in errs[:4]], "scenes": len(pl), "weak": 0, "precise": len(pl), "style": "kino"}
