"""Formát „Porovnanie veľkostí“ (21.12.2026). Bez AI, bez limitu Max.

Analýza (21.12.): Megalodon Size Comparison 41 mil., Biggest Black Hole 24 mil., Universe in 60 s 22 mil., Ant vs Universe 12 mil.
Kamera sa plynule odďaľuje, každá vec v skutočnej mierke s menom a veľkosťou, basový úder pri každom skoku.
Témy: universe (mravec až vesmír), planets (planéty a Slnko), stars (Zem a najväčšie hviezdy). Téma sa určí z názvu nápadu.
"""
import random
import zlib

from . import _canvas

TITLES = {
    "universe": ["Ant vs Universe Size Comparison", "From an Ant to the Universe", "How Small Are We Really?"],
    "planets": ["Planets vs the Sun: Real Size", "Planet Size Comparison", "How Big Is the Sun Really?"],
    "stars": ["Earth vs the Biggest Stars", "Biggest Stars Size Comparison", "Wait for the Last Star..."],
}
SEED = [t for v in TITLES.values() for t in v[:2]]


def ideas(project=None, n=10):
    return [random.choice(random.choice(list(TITLES.values()))) for _ in range(n)]


def _theme(title):
    t = (title or "").lower()
    if "star" in t:
        return "stars"
    if "planet" in t or "sun" in t:
        return "planets"
    if "ant" in t or "universe" in t or "small" in t:
        return "universe"
    return ""


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode())
    try:
        info = _canvas.render("sizecomp", {"seed": seed, "theme": _theme(title), "title": title}, out)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": title[:95], "description": info["description"],
            "hashtags": "#sizecomparison #space #universe", "voiceover": "", "duration": info["duration"]}
