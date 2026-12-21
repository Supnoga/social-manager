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
    seed = zlib.crc32(f"{idea.get('id', '')}|{title}".encode())
    try:
        info = _canvas.render("colormix", {"seed": seed, "colors": _colors(title)}, out)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": title[:95], "description": info["description"],
            "hashtags": "#colormixing #satisfying #guessthecolor", "voiceover": "", "duration": info["duration"]}
