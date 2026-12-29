"""Formát „Porovnanie veľkostí“ (21.12.2026). Bez AI, bez limitu Max.

Analýza (21.12.): Megalodon Size Comparison 41 mil., Biggest Black Hole 24 mil., Universe in 60 s 22 mil., Ant vs Universe 12 mil.
Kamera sa plynule odďaľuje, každá vec v skutočnej mierke s menom a veľkosťou, basový úder pri každom skoku.
Témy: universe, planets, stars, moons (mesiace), mountains (hory), buildings (budovy), blackholes (čierne diery). Téma sa určí z názvu nápadu.
"""
import zlib

from . import _canvas

TITLES = {
    "universe": ["Ant vs Universe Size Comparison", "From an Ant to the Universe", "How Small Are We Really? Ant to Universe"],
    "planets": ["Planets vs the Sun: Real Size", "Planet Size Comparison", "How Big Is the Sun Really?"],
    "stars": ["Earth vs the Biggest Stars", "Biggest Stars Size Comparison", "Wait for the Last Star..."],
    "moons": ["Every Big Moon vs Earth: Real Size", "Moon Size Comparison", "Is Our Moon Actually Big? Moons Compared"],
    "mountains": ["Mountain Size Comparison: Wait for Mars", "Everest Is Not the Biggest Mountain", "Tallest Mountains Compared"],
    "buildings": ["Tallest Buildings Size Comparison", "Eiffel Tower vs the Tallest Buildings", "Buildings Compared: Wait for the Last One"],
    "blackholes": ["Black Hole Size Comparison", "Sun vs the Biggest Black Hole", "This Black Hole Is Bigger Than the Solar System"],
}
SEED = [v[i] for i in range(3) for v in TITLES.values()]   # témy sa striedajú
REPEAT = True   # výber objektov sa mení podľa id nápadu


def ideas(project=None, n=10):
    return list(SEED)


def _theme(title):
    t = (title or "").lower()
    for k, words in (("blackholes", ("black hole",)), ("moons", ("moon",)), ("mountains", ("mountain", "everest")),
                     ("buildings", ("building", "eiffel")), ("stars", ("star",)), ("planets", ("planet", "sun")),
                     ("universe", ("ant", "universe", "small"))):
        if any(w in t for w in words):
            return k
    return ""


PICS = ("snail turtle mouse crocodile elephant hippopotamus person_running cat bear giraffe camel kangaroo lion horse lobster "
        "person_swimming penguin octopus dolphin shark spouting_whale bicycle tractor bus sailboat motorcycle bullet_train racing_car "
        "helicopter airplane whale t_rex rhinoceros polar_bear gorilla person_standing dog hamster").split()


def _versus(mode, nid, seed, out):
    """Preteky v skutočnom pomere rýchlostí a „koľko malých váži ako jedno veľké“. Názov dáva stránka podľa toho, čo je vo videu."""
    from .. import kino_lib
    lib = kino_lib._pics()["n"]
    data = {"seed": seed, "mode": mode, "set": ("land", "machines", "sea", "mixed")[nid // 3 % 4], "world": nid // 3 + (mode == "howmany") * 2,
            "pics": {k: lib[k] for k in PICS}}
    try:
        info = _canvas.render("versus", data, out)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"],
            "hashtags": "#comparison #speed #shorts" if mode == "speed" else "#comparison #animals #shorts", "voiceover": "", "duration": info["duration"]}


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    nid = int(idea.get("id") or 0)
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode())
    mode = ("size", "speed", "howmany")[nid % 3]   # 28.12.2026: tri rôzne porovnania, susedné videá sa líšia
    if mode != "size":
        return _versus(mode, nid, seed, out)
    try:
        info = _canvas.render("sizecomp", {"seed": seed, "theme": _theme(title), "title": title}, out, stage=True)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": title[:95], "description": info["description"],
            "hashtags": "#sizecomparison #comparison #shorts", "voiceover": "", "duration": info["duration"]}
