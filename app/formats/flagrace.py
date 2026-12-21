"""Flag Drop Race: preteky guličiek s vlajkami krajín, v každom kole vypadnú posledné, na konci víťaz.
Fyzika aj obraz sa počítajú v prehliadači (každé video iná trať a iný víťaz podľa seedu), hlásateľ Kokoro, vlastná hudba.
AI netreba: nápad (názov) len vyberie skupinu krajín. Rešerš a plán: ukazky/tri-formaty-2026-12-21/PLAN-3-formaty.md"""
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


def make(idea, out, ctx=None):
    ctx = ctx or {}
    seed = int(idea.get("id") or 0) * 7919 + 13
    names, who = _pick(idea.get("title"), seed)
    if "Slovakia" not in names and random.Random(seed).random() < .3:   # Slovensko občas medzi pretekármi
        names[-1] = "Slovakia"
    data = {"seed": seed, "who": who, "countries": [{"n": n, "c": CODE[n], "say": SAY.get(n, n)} for n in names]}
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
    tags = "#marblerace #countryballs #flags"
    desc = (f"{len(names)} {who}, 5 rounds, only one survives. Did your country make it? Comment who you were rooting for!\n\n"
            f"Countries: {', '.join(names)}.\n{tags}")
    return {"ok": True, "why": [], "title": title, "description": desc, "hashtags": tags,
            "voiceover": " ".join(l["text"] for l in lines), "winner": win}
