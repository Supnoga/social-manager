"""Crunchy Sand: satisfying 3D rezanie kinetického piesku (Three.js), vnútri skrytý tvar („What's inside?“).
Bez hlasu (tak to robia úspešné kanály), chrumkavý zvuk + jemná hudba. AI netreba: názov vyberie tvar a farby."""
import random
import re
import tempfile
from pathlib import Path

from . import _kit

HERE = Path(__file__).with_name("sand")
PALETTES = {"rainbow": ['#ff5c9a', '#ffc233', '#33d1a0', '#3aa8ff', '#9b6bff', '#ff7a3d'],
            "pastel": ['#f7a1c4', '#fbd38d', '#a7e8d0', '#a3d3ff', '#cdb8ff', '#ffc2a8'],
            "ocean": ['#0b3d91', '#1565c0', '#1e88e5', '#42a5f5', '#80d8ff', '#e0f7fa'],
            "lava": ['#5d0f0f', '#b71c1c', '#e53935', '#ff7043', '#ffa726', '#ffd54f'],
            "mint": ['#1b5e20', '#2e7d32', '#43a047', '#81c784', '#b9f6ca', '#e8f5e9'],
            "galaxy": ['#1a0533', '#3d1a78', '#6a1b9a', '#8e24aa', '#ce93d8', '#f3e5f5'],
            "candy": ['#ff4081', '#ffffff', '#ff4081', '#ffffff', '#ff4081', '#ffffff'],
            "gold": ['#fff8e1', '#ffe082', '#ffca28', '#ffb300', '#ff8f00', '#fff8e1']}
SHAPES = {"heart": ('#e8153c', '#ff4d6d'), "star": ('#ffb300', '#ffe14a'), "circle": ('#111111', '#333333'),
          "diamond": ('#00b8d4', '#84ffff')}
# 28.12.2026 (Oliver: „veľa sa to opakuje“): tvar bochníka, vzor vnútri, kamera aj prostredie sa menia podľa id nápadu
LOAVES = ["heart", "block", "log", "star", "house", "dome", "hexagon"]
PATTERNS = ["rings", "layers", "swirl", "stripes", "check"]
WORLDS = [("#8fd8ff", "#4aa8e0"), ("#2a1f3d", "#3a2d52"), ("#ffd0e4", "#f48fb8"), ("#ffe6a8", "#f2b04a"), ("#c9f2c4", "#6fbf73"),
          ("#101a35", "#22355f"), ("#f1ecff", "#b5a4ee"), ("#ff9d7a", "#c94a4a")]
LETTERS = "ABCDEFGHJKLMNOPRSTUVWXZ"
SEED = ["What's Inside? Satisfying Sand Cutting", "Crunchy Rainbow Sand ASMR", "Wait For The Last Slice",
        "Hidden Heart Inside Kinetic Sand", "Can You Guess What's Inside?", "The Most Satisfying Slice",
        "Hidden Star Inside Ocean Sand", "Lava Sand Cutting ASMR", "Galaxy Sand: What's Inside?", "Candy Stripe Sand Slicing",
        "Golden Sand Cutting ASMR", "Mint Sand: Hidden Diamond Inside", "Pastel Sand Cutting ASMR", "Secret Letter Inside The Sand"]


COMBOS = ["Hidden {s} Inside {p} Sand", "{p} Sand Cutting: Find the {s}", "{p} Kinetic Sand ASMR: Secret {s}"]
REPEAT = True


def ideas(project, n):
    """Bez AI: farba piesku × tvar × šablóna, k tomu skryté písmená (názov určuje, čo je vo videu)."""
    out = [c.format(p=p.title(), s=s.title()) for c in COMBOS for p in PALETTES for s in SHAPES]
    out += [f"Secret Letter {x} Inside {p.title()} Sand" for x in LETTERS for p in PALETTES]
    random.shuffle(out)
    return out   # brainrot vezme len tie, ktoré ešte nemá


def make(idea, out, ctx=None):
    title = (idea.get("title") or SEED[0]).strip()
    t = title.lower()
    rnd = random.Random(int(idea.get("id") or 0) * 104729 + 7)
    pal = next((k for k in PALETTES if k in t), None) or rnd.choice(list(PALETTES))
    shape = next((k for k in SHAPES if k in t), None)
    if not shape:
        m = re.search(r"[Ll]etter ([A-Z])\b", title)
        shape = m.group(1) if m else rnd.choice(list(SHAPES)) if "letter" not in t else rnd.choice(LETTERS)
    n = int(idea.get("id") or 0)
    hc = SHAPES.get(shape, ('#111111', '#ffffff'))
    data = {"seed": rnd.randrange(1, 2 ** 30), "layers": PALETTES[pal], "shape": shape, "hcol": hc[0], "hcol2": hc[1],
            "slices": rnd.choice([7, 8, 8, 9]), "hook": "What's inside?",
            "loaf": LOAVES[n % 7], "pat": PATTERNS[n % 5], "cam": (n + n // 4) % 4, "world": WORLDS[n % 8]}
    tmp = Path(tempfile.mkdtemp())
    pg = _kit.Page(HERE, "sand.js", data, webgl=True, module=True)
    try:
        frames, T, ev = pg.ev("()=>[window.TOTAL,window.T||window.TOTAL/30,window.EVENTS]")
        pg.film(frames, tmp / "v.mp4")
    finally:
        pg.close()
    fx = []
    for e in ev:
        if e["k"] == "cut":
            fx.append(["crunch", e["t"], 1.0, e["d"]])
        elif e["k"] == "tock":
            fx.append(["tock", e["t"], .5])
        elif e["k"] == "fall":
            fx += [["thud", e["t"], .8], ["crunch", e["t"], .6, .35]]
    _kit.synth({"T": frames / _kit.FPS, "music": {"style": "calm", "bpm": 88, "key": 62}, "fx": fx, "music_gain": .45, "fx_gain": 1.0}, tmp / "a.wav")
    _kit.mux(tmp / "v.mp4", tmp / "a.wav", out, -12)
    tags = "#asmr #kineticsand #satisfying"
    return {"ok": True, "why": [], "title": title, "hashtags": tags, "voiceover": "",
            "description": f"Satisfying 3D kinetic sand cutting with crunchy sounds. Guess what's hidden inside before the last slice!\n{tags}"}
