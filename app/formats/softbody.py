"""Squish Meter: skúšky mäkkosti 0–100 %. Bez AI, bez limitu Max.

28.12.2026 (Oliver: „furt to je jedno video“): namiesto jedného lievika osem rôznych skúšok (diery, ozubené kolesá, kolíky,
vrtule, lis, pád z výšky, preteky, koľko sa zmestí), 12 postavičiek a 8 svetov. Skúšku, tvar aj svet určuje id nápadu,
takže po sebe idúce videá sa nikdy nepodobajú. Názov videa vracia obraz (js/softbody.js), aby vždy sedel.
"""
import random
import zlib

from . import _canvas

TESTS = ["race", "crusher", "funnel", "fill", "gears", "drop", "pegs", "spinner"]
SHAPES = ["cat", "ball", "bear", "star", "duck", "heart", "ghost", "cube", "pumpkin", "flower", "melon", "egg"]
NAMES = {"cat": "Cat", "ball": "Ball", "bear": "Gummy Bear", "star": "Star", "duck": "Duck", "heart": "Heart", "ghost": "Ghost",
         "cube": "Cube", "pumpkin": "Pumpkin", "flower": "Flower", "melon": "Watermelon", "egg": "Egg"}
TEMPLATES = ["Softness Race: {s}", "Giant Press vs Soft {s}", "Soft {s} vs Tiny Holes", "How Many Soft {s}s Fit?",
             "Gears vs Soft {s}", "Dropping a Soft {s}", "Soft {s} vs Peg Wall", "Spinning Blades vs Soft {s}"]
REPEAT = True
SEED = [TEMPLATES[i % 8].format(s=NAMES[SHAPES[i % 12]]) for i in range(24)]


def ideas(project=None, n=10):
    return [random.choice(TEMPLATES).format(s=random.choice(list(NAMES.values()))) for _ in range(n)]


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    n = int(idea.get("id") or zlib.crc32(title.encode()))
    data = {"seed": zlib.crc32(f"{n}|{title}".encode()), "test": TESTS[n % 8], "shape": SHAPES[(n * 5 + n // 8) % 12],
            "world": (n * 3 + n // 8) % 8, "cols": n % 5}
    try:
        info = _canvas.render("softbody", data, out, stage=True)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"],
            "hashtags": "#softbody #satisfying #simulation", "voiceover": "", "duration": info["duration"]}
