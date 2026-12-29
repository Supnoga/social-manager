"""Squish Meter: skúšky mäkkosti 0–100 %. Bez AI, bez limitu Max.

28.12.2026 (Oliver: „furt to je jedno video“): namiesto jedného lievika rôzne skúšky, 12 postavičiek a 8 svetov. Skúšku, tvar aj svet určuje id nápadu,
takže po sebe idúce videá sa nikdy nepodobajú. Názov videa vracia obraz (js/softbody.js), aby vždy sedel.
"""
import random
import zlib

from . import _canvas

# 29.12.2026 (Oliver: „je to iste video len iný tvar, treba alternovať“): 12 rôznych dejov. Porovnanie 0/50/100 % v troch
# dráhach (funnel, crusher, gears, drop, spinner) nejde nikdy dvakrát po sebe, medzi ním je vždy iný príbeh.
TESTS = ["merge", "funnel", "race", "crusher", "dial", "gears", "fill", "cannon", "drop", "chase", "spinner", "grow"]
SHAPES = ["cat", "ball", "bear", "star", "duck", "heart", "ghost", "cube", "pumpkin", "flower", "melon", "egg"]
NAMES = {"cat": "Cat", "ball": "Ball", "bear": "Gummy Bear", "star": "Star", "duck": "Duck", "heart": "Heart", "ghost": "Ghost",
         "cube": "Cube", "pumpkin": "Pumpkin", "flower": "Flower", "melon": "Watermelon", "egg": "Egg"}
TEMPLATES = ["Merging Until the Giant {s}", "Soft {s} vs Tiny Holes", "Softness Race: {s}", "Giant Press vs Soft {s}",
             "How Soft Must a {s} Be to Fit?", "Gears vs Soft {s}", "How Many Soft {s}s Fit?", "Shooting a Soft {s} at a Tiny Hole",
             "Dropping a Soft {s}", "Spiked Ceiling vs {s}", "Spinning Blades vs Soft {s}", "A {s} That Never Stops Growing"]
REPEAT = True
SEED = [TEMPLATES[i % 12].format(s=NAMES[SHAPES[i % 12]]) for i in range(24)]


def ideas(project=None, n=10):
    return [random.choice(TEMPLATES).format(s=random.choice(list(NAMES.values()))) for _ in range(n)]


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    n = int(idea.get("id") or zlib.crc32(title.encode()))
    data = {"seed": zlib.crc32(f"{n}|{title}".encode()), "test": TESTS[n % 12], "shape": SHAPES[(n * 5 + n // 12) % 12],
            "world": (n * 3 + n // 8) % 8, "cols": n % 5}
    try:
        info = _canvas.render("softbody", data, out, stage=True)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"],
            "hashtags": "#softbody #satisfying #simulation", "voiceover": "", "duration": info["duration"]}
