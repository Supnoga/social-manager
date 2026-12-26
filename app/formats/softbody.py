"""Formát „Čo sa stane, keď…“: 0 % vs 100 % mäkkosti (21.12.2026). Bez AI, bez limitu Max.

Analýza (21.12.): „0% vs 100% softness“ simulácie majú 15–39 mil. pozretí na video na viacerých kanáloch.
Tri telesá (tvrdé, mäkké, super mäkké) padajú cez diery menšie ako ony; mäkkosť sa doladí sama, aby príbeh vyšiel
(tvrdé uviazne, mäkké prejde prvou dierou, super mäkké všetkými). Obraz aj zvuk skladá prehliadač (js/softbody.js).
Obmeny: tvar (guľa, kocka, hviezda), 2 alebo 3 diery, farby, pozadie. Názov nápadu určuje tvar, zvyšok semienko.
"""
import random
import zlib

from . import _canvas

SHAPES = {"ball": "Ball", "cube": "Cube", "star": "Star"}
TEMPLATES = ["What happens if a {s} is 0% vs 100% soft?", "0% vs 100% Soft {S} Through Tiny Holes",
             "Rigid vs Soft vs Super Soft {S}", "Can a 100% Soft {S} Squeeze Through?", "Which {s} makes it to the bottom?"]
REPEAT = True
SEED = [t.format(s=s.lower(), S=s) for s in ("Ball", "Cube", "Star") for t in TEMPLATES[:3]]


def ideas(project=None, n=10):
    """Nové nápady bez AI: názov z vyskúšaných šablón (tvar v názve určí tvar vo videu)."""
    out = []
    for _ in range(n):
        s = random.choice(list(SHAPES.values()))
        out.append(random.choice(TEMPLATES).format(s=s.lower(), S=s))
    return out


def _shape(title):
    t = (title or "").lower()
    return next((k for k in SHAPES if k in t), "ball")


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode())
    try:
        info = _canvas.render("softbody", {"seed": seed, "shape": _shape(title), "title": title}, out)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": title[:95], "description": info["description"],
            "hashtags": "#satisfying #softbody #physics", "voiceover": "", "duration": info["duration"]}
