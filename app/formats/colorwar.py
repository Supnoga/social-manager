"""Formát „Which color wins?“ súboj farieb (21.12.2026). Bez AI, bez limitu Max.
4 farby sa prefarbujú na hracej ploche, víťaz je prvý na 80 %. Simulácia sa vyberie podľa semienka tak, aby bola napínavá
(30–44 s, vedenie sa strieda). Farby v názve nápadu sa použijú, ostatné vyberie semienko. Obraz aj zvuk: js/colorwar.js."""
import random
import zlib

from . import _canvas

COLORS = ["Red", "Blue", "Yellow", "Green", "Purple", "Orange", "Pink", "Cyan"]
TEMPLATES = ["Which Color Wins? {a} vs {b} vs {c} vs {d}", "Color Wars: {a} vs {b} vs {c} vs {d}", "Pick Your Color! {a}, {b}, {c} or {d}?",
             "4 Colors Fight For The Board", "Only 1 Color Can Win"]


def ideas(project=None, n=10):
    out = []
    for _ in range(n):
        a, b, c, d = random.sample(COLORS, 4)
        out.append(random.choice(TEMPLATES).format(a=a, b=b, c=c, d=d))
    return out


SEED = ideas(None, 20)
# 28.12.2026: päť rôznych hier za sebou (Oliver: „veľa sa to opakuje“); hru, tvar mapy aj svet určuje id nápadu
MODES = ["brawl", "map", "ring", "virus", "climb"]
SHAPES = ["HEART", "", "STAR", "DONUT", "CIRCLE", "DIAMOND", "CROSS"]


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    n = int(idea.get("id") or zlib.crc32(title.encode()))
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode()) % 100000
    try:
        info = _canvas.render("colorwar", {"seed": seed, "mode": MODES[n % 5], "shape": SHAPES[(n // 5) % 7], "world": n % 8}, out, stage=True)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"],
            "hashtags": "#colorwars #satisfying #simulation", "voiceover": "", "duration": info["duration"]}
