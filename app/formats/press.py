"""Formát „Hydraulic Press vs …“ (21.12.2026, Oliver: „jo sprav“). Bez AI, bez limitu Max.

Lis postupne rozdrví 4 veci (sliz, sklo, ovocie, vrstvy), ukazuje tony, na konci otázka „Which one was most satisfying?“.
Obraz aj zvuk skladá prehliadač (js/press.js). Veci v názve nápadu sa použijú, zvyšok vyberie semienko."""
import random
import zlib

from . import _canvas

THINGS = ["Jelly Cube", "Gummy Bear", "Pudding", "Blue Slime", "Marshmallow", "Glass Ball", "Crystal Orb", "Ice Ball",
          "Watermelon", "Orange", "Tomato", "Coconut", "Pumpkin", "10 Crayons", "Chocolate Bars", "Pancakes", "Lego Bricks"]
TEMPLATES = ["Hydraulic Press vs {a}", "Hydraulic Press vs {a} and {b}", "{a} vs 150 Ton Hydraulic Press",
             "Crushing {a} with a Hydraulic Press", "Hydraulic Press vs {a}, {b} and more"]


def ideas(project=None, n=10):
    out = []
    for _ in range(n):
        a, b = random.sample(THINGS, 2)
        out.append(random.choice(TEMPLATES).format(a=a, b=b))
    return out


SEED = ideas(None, 20)
# 28.12.2026: štyri rôzne stroje za sebou (Oliver: „veľa sa to opakuje“); stroj aj farby dielne určuje id nápadu
MODES = ["tough", "shred", "weights", "classic"]


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    n = int(idea.get("id") or zlib.crc32(title.encode()))
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode())
    try:
        info = _canvas.render("press", {"seed": seed, "title": title, "mode": MODES[n % 4], "world": (n + n // 4) % 7}, out, stage=True)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"],
            "hashtags": "#hydraulicpress #satisfying #crushing", "voiceover": "", "duration": info["duration"]}
