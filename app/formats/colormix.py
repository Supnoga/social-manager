"""Formát „Uhádni výslednú farbu“: miešanie farieb v slime (21.12.2026). Bez AI, bez limitu Max.

Analýza (21.12.): „Guess the mixed colors“ Shorts majú 37–149 mil. pozretí, miešanie farieb s postavičkami 34–195 mil.
Video = 3 kolá: farby sa vlejú, lopatka ich lesklo premieša (vlastná simulácia kvapaliny), na konci odhalenie a meno farby.
Farby v prvom kole sa dajú zadať názvom nápadu („Mixing Red + Blue + White = ?“), inak ich vyberie semienko.
"""
import random
import re
import zlib

from . import _canvas

COLORS = ["RED", "BLUE", "YELLOW", "WHITE", "GREEN", "PINK", "ORANGE", "PURPLE", "CYAN"]
TEMPLATES = ["Guess the Final Color!", "Can You Guess the Mixed Color?", "What Color Do These Make?", "Mixing {a} + {b} + {c} = ?", "{a} + {b} = ? Guess the Color"]
SEED = ["Guess the Final Color!", "Mixing Red + Blue + White = ?", "Can You Guess the Mixed Color?", "Yellow + Blue = ? Guess the Color",
        "What Color Do These Make?", "Mixing Pink + Yellow + Cyan = ?"]


# 28.12.2026: tri rôzne hry za sebou, rôzne nádoby, svety aj miešanie (Oliver: „veľa sa to opakuje“); určuje to id nápadu
MODES = ["mix", "reverse", "shade"]
VESSELS = ["heart", "circle", "flower", "square"]


def ideas(project=None, n=10):
    out = []
    for _ in range(n):
        a, b, c = random.sample(COLORS, 3)
        out.append(random.choice(TEMPLATES).format(a=a.title(), b=b.title(), c=c.title()))
    return out


def _colors(title):
    return [w.upper() for w in re.findall(r"[A-Za-z]+", title or "") if w.upper() in COLORS][:3]


def make(idea, out, ctx=None):
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    n = int(idea.get("id") or zlib.crc32(title.encode()))
    data = {"mode": MODES[n % 3], "vessel": VESSELS[(n // 3) % 4], "stir": (n // 3) % 3, "world": n % 8, "colors": _colors(title)}
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode())
    try:
        info = _canvas.render("colormix", {"seed": seed, **data}, out, stage=True)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"],
            "hashtags": "#colormixing #satisfying #guessthecolor", "voiceover": "", "duration": info["duration"]}
