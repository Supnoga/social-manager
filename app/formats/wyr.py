"""Formát „Would you rather… but there's a catch“: dve možnosti, odpočet, potom vtipný háčik pri každej.
3 otázky na video, obrázky z knižnice kina (Fluent Emoji, MIT), hlas Kokoro af_heart, kvízová hudba.
Zásoba: wyr/questions.json (100 dvojíc) + doplnené Haiku dávkou po 30, keď dôjdu (nastavenie wyr_extra)."""
import gzip
import json
import random
import tempfile
from pathlib import Path

from app.formats import _kit

HERE = Path(__file__).with_name("wyr")
PICS = Path(__file__).resolve().parent.parent / "kino" / "pics.json.gz"
PER_VIDEO = 3
REPEAT = True   # názov videa vznikne z otázok, nápad je len poradové číslo
SEED = ["Would You Rather... But There's a Catch",
        "Would You Rather? (Every Choice Has a Catch)",
        "Pick One... But There's a Catch",
        "Would You Rather? Hardest Catch Edition",
        "Red or Blue? Both Have a Catch"]


def _pics():
    return json.load(gzip.open(PICS))["n"]


def _stock():
    from app import db
    base = json.loads((HERE / "questions.json").read_text())
    return base + (db.get_setting("wyr_extra", []) or [])


def _key(q):
    return (q["a"] + "|" + q["b"]).lower()


def _refill(names):
    """Haiku vymyslí 30 nových dvojíc s háčikom (jedno volanie na ~10 videí)."""
    from app import ai, db
    have = [_key(q) for q in _stock()]
    objs = [n for n in names if not any(w in n for w in ("person", "man_", "woman_", "flag", "o_clock", "thirty", "keycap"))]
    prompt = ("Write 30 NEW funny 'Would you rather... but there's a catch' pairs for kids/teens YouTube Shorts. "
              "Each option max 5 words, each catch max 7 words, clean, surprising, visual. Not these: "
              + "; ".join(h.split("|")[0] for h in have[-60:]) +
              ". For each option pick ONE picture name from this list that shows it best: " + " ".join(objs) +
              '. Answer only JSON: [{"a":"Fly","ca":"only 1 meter high","b":"Be invisible","cb":"clothes stay visible","pa":"name","pb":"name"}]')
    rows = ai.extract_json(ai.ask(prompt, "Would you rather – nové otázky", kind="cheap", raw=True, use_cache=False)) or []
    ok = [r for r in rows if isinstance(r, dict) and all(r.get(k) for k in ("a", "ca", "b", "cb")) and _key(r) not in have]
    for r in ok:
        r["pa"] = r.get("pa") if r.get("pa") in names else None
        r["pb"] = r.get("pb") if r.get("pb") in names else None
    db.set_setting("wyr_extra", (db.get_setting("wyr_extra", []) or []) + ok)
    return len(ok)


def ideas(project, n):
    return [random.choice(SEED) for _ in range(n)]


def _title(a, b, n):
    """„Have a clone or Have a time pause button“ -> „a Clone or a Time Pause Button“, tri tvary názvu dokola."""
    wa, wb = a.split(), b.split()
    if len(wa) > 1 and len(wb) > 1 and wa[0].lower() == wb[0].lower() and wa[0].lower() in ("have", "be", "never", "infinite", "super", "win", "own", "live", "eat"):
        b = " ".join(wb[1:])
    b = b[:1].lower() + b[1:] if not b[:2].isupper() else b
    return [f"Would You Rather: {a} or {b}? (There's a Catch)", f"{a} or {b}? Both Have a Catch", f"Would You Rather {a[:1].lower() + a[1:]} or {b}?"][n % 3]


def _pick(seed, names, idea_id=0):
    from app import db
    made = db.get_setting("wyr_made", {}) or {}   # prerobenie toho istého nápadu = tie isté otázky, aby sedel názov
    if str(idea_id) in made:
        byk = {_key(q): q for q in _stock()}
        old = [byk[k] for k in made[str(idea_id)] if k in byk]
        if len(old) == PER_VIDEO:
            return old
    used = set(db.get_setting("wyr_used", []) or [])
    free = [q for q in _stock() if _key(q) not in used]
    if len(free) < PER_VIDEO:
        try:
            _refill(names)
        except Exception:
            pass
        free = [q for q in _stock() if _key(q) not in used]
    if len(free) < PER_VIDEO:            # zásoba aj AI zlyhali: začni odznova
        used, free = set(), _stock()
    qs = random.Random(seed).sample(free, PER_VIDEO)
    db.set_setting("wyr_used", sorted(used | {_key(q) for q in qs}))
    if idea_id:
        db.set_setting("wyr_made", {**made, str(idea_id): [_key(q) for q in qs]})
    return qs


def make(idea, out, ctx=None):
    ctx = ctx or {}
    seed = int(idea.get("id") or 0) * 7919 + 29
    names = _pics()
    qs = _pick(seed, names, idea.get("id") or 0)
    data = {"seed": seed, "qs": [dict(q, sa=names.get(q.get("pa") or ""), sb=names.get(q.get("pb") or "")) for q in qs]}
    tmp = Path(tempfile.mkdtemp())
    pg = _kit.Page(HERE, "wyr.js", data)
    try:
        lines = pg.ev("()=>prepare()")["lines"]
        clips = _kit.say([l["text"] for l in lines], ctx.get("voice_wyr") or "af_heart", 1.08, tmp)
        durs = {l["id"]: c[1] for l, c in zip(lines, clips)}
        tl = pg.ev("v=>timeline(v)", durs)
        pg.film(tl["frames"], tmp / "v.mp4")
    finally:
        pg.close()
    spec = {"T": tl["T"], "music": {"style": "edm", "bpm": 112, "key": 60, "prog": [0, 5, -3, 7], "mood": "major"}, "fx": tl["fx"], "duck": .3,
            "music_gain": .5, "fx_gain": .45, "voice": [[c[0], tl["at"][l["id"]]] for l, c in zip(lines, clips)]}
    _kit.synth(spec, tmp / "a.wav")
    _kit.mux(tmp / "v.mp4", tmp / "a.wav", out, -11)
    q = qs[0]
    title = _title(q["a"], q["b"], int(idea.get("id") or 0))
    if len(title) > 95:
        title = (idea.get("title") or SEED[0]).split(" #")[0].strip()
    tags = "#wouldyourather #thisorthat #quiz"
    desc = "Pick red or blue before the timer ends. " + " ".join(f"{x['a']} or {x['b']}?" for x in qs) + "\n" + tags
    return {"ok": True, "why": [], "title": title, "description": desc, "hashtags": tags,
            "voiceover": " ".join(l["text"] for l in lines)}
