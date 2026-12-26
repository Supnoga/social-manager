"""Flag Drop Race: preteky guličiek s vlajkami krajín, v každom kole vypadnú posledné, na konci víťaz.
Fyzika aj obraz sa počítajú v prehliadači (každé video iná trať a iný víťaz podľa seedu), hlásateľ Kokoro, vlastná hudba.
AI netreba: nápad (názov) len vyberie skupinu krajín. Rešerš a plán: ukazky/tri-formaty-2026-12-21/PLAN-3-formaty.md"""
import json
import random
import re
import tempfile
from pathlib import Path

from . import _kit

HERE = Path(__file__).with_name("flagrace")
CODE = {"USA": "USA", "Brazil": "BRA", "Germany": "GER", "France": "FRA", "Italy": "ITA", "Ireland": "IRL", "Belgium": "BEL", "Romania": "ROU",
        "Mexico": "MEX", "Nigeria": "NGA", "Spain": "ESP", "Poland": "POL", "Indonesia": "INA", "Ukraine": "UKR", "Netherlands": "NED",
        "Austria": "AUT", "Hungary": "HUN", "Bulgaria": "BUL", "Lithuania": "LTU", "Estonia": "EST", "Latvia": "LAT", "Colombia": "COL",
        "Argentina": "ARG", "Japan": "JPN", "Bangladesh": "BAN", "Switzerland": "SUI", "Denmark": "DEN", "Sweden": "SWE", "Finland": "FIN",
        "Norway": "NOR", "Iceland": "ISL", "Greece": "GRE", "Czechia": "CZE", "Philippines": "PHI", "India": "IND", "Turkey": "TUR",
        "China": "CHN", "Vietnam": "VIE", "Portugal": "POR", "Croatia": "CRO", "UK": "GBR", "Canada": "CAN", "South Korea": "KOR",
        "Australia": "AUS", "Egypt": "EGY", "Slovakia": "SVK"}
SAY = {"UK": "the U K", "USA": "the U S A", "Czechia": "Czechia", "Philippines": "the Philippines", "Netherlands": "the Netherlands"}
EU = ["Germany", "France", "Italy", "Spain", "Poland", "Netherlands", "Belgium", "Austria", "Ireland", "Portugal", "Greece", "Czechia",
      "Slovakia", "Hungary", "Romania", "Bulgaria", "Croatia", "Denmark", "Sweden", "Finland", "Lithuania", "Latvia", "Estonia"]
GROUPS = [  # (kľúčové slová v názve, krajiny, ako ich volať)
    (r"\b(eu|european union)\b", EU, "EU countries"),
    (r"europe", ["Germany", "France", "Italy", "Spain", "Poland", "UK", "Netherlands", "Sweden", "Norway", "Ukraine", "Greece", "Portugal", "Slovakia", "Czechia"], "European countries"),
    (r"neighbo", ["Slovakia", "Czechia", "Poland", "Hungary", "Austria", "Ukraine", "Germany", "Croatia"], "neighbors"),
    (r"nordic|scandinav", ["Denmark", "Sweden", "Finland", "Norway", "Iceland", "Estonia"], "Nordic countries"),
    (r"south america|latin", ["Brazil", "Argentina", "Colombia", "Mexico", "Spain", "Portugal"], "countries"),
    (r"asia", ["Japan", "China", "India", "South Korea", "Vietnam", "Indonesia", "Philippines", "Bangladesh", "Turkey"], "Asian countries"),
    (r"tricolou?r|three stripe", ["Germany", "France", "Italy", "Ireland", "Belgium", "Romania", "Netherlands", "Austria", "Hungary", "Bulgaria", "Lithuania", "Estonia"], "tricolor flags"),
    (r"red.?(and|&).?white", ["Poland", "Indonesia", "Austria", "Japan", "Switzerland", "Denmark", "Canada", "Turkey", "Latvia"], "red and white flags"),
    (r"world cup|football|soccer", ["Brazil", "Argentina", "France", "Germany", "Spain", "Portugal", "Netherlands", "UK", "Croatia", "Belgium", "USA", "Mexico", "Japan", "South Korea"], "World Cup teams"),
    (r"superpower|biggest|g7|g20", ["USA", "China", "India", "Japan", "Germany", "UK", "France", "Brazil", "Canada", "Australia", "South Korea", "Indonesia"], "big countries"),
]
REPEAT = True   # názov dielu vznikne zo série, nápad je len poradové číslo
SEED = ["12 Countries Enter… Only 1 Survives", "Can Your Country Survive This Race?", "EU Elimination Race: Who Wins?",
        "Europe Marble Race: Only One Survives", "Neighbors Battle: Only One Survives", "Nordic Countries Marble Race",
        "Asia Elimination Race: Who Wins?", "Tricolor Flags Race: Who Survives?", "Red And White Flags Battle",
        "World Cup Teams Marble Race", "Biggest Countries vs. Gravity", "Find Your Country Before It's Too Late",
        "Which Flag Wins? Comment Before The End", "Did Your Country Make It?", "Last Country Standing Wins"]


def ideas(project, n):
    """Nové nápady bez AI: obmeny osvedčených názvov (každé video je aj tak iná simulácia)."""
    return [random.choice(SEED) for _ in range(n)]


def _pick(title, seed):
    rnd = random.Random(seed)
    t = (title or "").lower()
    for rx, pool, who in GROUPS:
        if re.search(rx, t):
            return rnd.sample(pool, min(12, len(pool))), who
    pool = list(CODE)
    return rnd.sample(pool, 12), "countries"


WORLD = [c["name"] for c in json.loads((HERE / "flags.json").read_text())]   # 195 krajín sveta (séria)
WIDX = {n: i for i, n in enumerate(WORLD)}


def _series_key(ctx):
    pid = ((ctx or {}).get("project") or {}).get("id")
    return f"flagrace_serie2_{pid}" if pid else ""   # 27.12.: nová séria od 1. dielu (v starej sa pri prerábaní prečíslovali diely)


def make(idea, out, ctx=None):
    """Séria (Oliver 21.12.): v 1. diele štartujú všetky krajiny, v každom ďalšom diele vypadne jedna, kto vypadol, už nejazdí.
    Prerobenie toho istého nápadu dá ten istý diel s tými istými krajinami (názov tak vždy sedí s videom).
    Stav série je v nastavení flagrace_series_<projekt>; keď ostane posledná, je víťaz a séria začne odznova."""
    ctx = ctx or {}
    seed = int(idea.get("id") or 0) * 7919 + 13
    key, st = _series_key(ctx), None
    if key:
        from .. import db
        st = db.get_setting(key, None)
        if not st or any(n not in WIDX for n in st["left"]):
            st = {"ep": 1, "left": list(WORLD), "run": (st or {}).get("run", 0) + 1, "out": [], "made": {}}
        redo = st["made"].get(str(idea.get("id")))
        if redo:   # nápad sa už raz vyrobil: ten istý diel, séria sa neposúva
            st = dict(st, ep=redo, left=[n for n in WORLD if n not in set(st["out"][:redo - 1])])
        names, who = list(st["left"]), "countries"
        random.Random(seed).shuffle(names)
    else:
        names, who = _pick(idea.get("title"), seed)
        if "Slovakia" not in names and random.Random(seed).random() < .3:   # Slovensko občas medzi pretekármi
            names[-1] = "Slovakia"
    data = {"seed": seed, "who": who, "countries": [{"n": n, "c": n[:3].upper(), "say": SAY.get(n, n), "f": WIDX[n]} for n in names] if st else
            [{"n": n, "c": CODE[n], "say": SAY.get(n, n)} for n in names]}
    if st:
        data.update(ep=st["ep"], plan=[1], long=True)
    tmp = Path(tempfile.mkdtemp())
    pg = _kit.Page(HERE, "flagrace.js", data)
    try:
        prep = pg.ev("()=>prepare()")
        lines = prep["lines"]
        clips = _kit.say([l["text"] for l in lines], ctx.get("voice_flagrace") or "am_michael", 1.12, tmp)
        durs = {l["id"]: c[1] for l, c in zip(lines, clips)}
        tl = pg.ev("v=>timeline(v)", durs)
        pg.film(tl["frames"], tmp / "v.mp4")
    finally:
        pg.close()
    spec = {"T": tl["T"], "music": {"style": "edm", "bpm": 128, "key": 57}, "fx": tl["fx"], "duck": .25, "music_gain": .55, "fx_gain": .35,
            "voice": [[c[0], tl["at"][l["id"]]] for l, c in zip(lines, clips)]}
    _kit.synth(spec, tmp / "a.wav")
    _kit.mux(tmp / "v.mp4", tmp / "a.wav", out, -11)
    win = prep["winner"]
    title = (idea.get("title") or SEED[0]).strip()
    if st:
        out_name = (prep.get("order") or [[None]])[0][0]
        n = len(names)
        title = (f"Episode {st['ep']}: {n} Countries Left. Who Gets Eliminated?" if n > 2
                 else f"Final Episode: {names[0]} vs {names[1]}. Who Wins It All?")
        left = [x for x in st["left"] if x != out_name]
        if not redo:
            if len(left) > 1:
                db.set_setting(key, dict(st, ep=st["ep"] + 1, left=left, out=st["out"] + [out_name], made={**st["made"], str(idea.get("id")): st["ep"]}))
            else:
                db.set_setting(key, {"ep": 1, "left": list(WORLD), "run": st["run"] + 1, "out": [], "made": {}})
        desc = (f"Episode {st['ep']} of the country elimination race. {n} countries race, the last one is out for good. "
                f"Out today: {out_name}. Is your country still in? Comment who you are rooting for!\n#marblerace #countryballs #flags")
        return {"ok": True, "why": [], "title": title, "description": desc, "hashtags": "#marblerace #countryballs #flags",
                "voiceover": " ".join(l["text"] for l in lines), "winner": win, "eliminated": out_name}
    tags = "#marblerace #countryballs #flags"
    desc = (f"{len(names)} {who}, 5 rounds, only one survives. Did your country make it? Comment who you were rooting for!\n\n"
            f"Countries: {', '.join(names)}.\n{tags}")
    return {"ok": True, "why": [], "title": title, "description": desc, "hashtags": tags,
            "voiceover": " ".join(l["text"] for l in lines), "winner": win}
