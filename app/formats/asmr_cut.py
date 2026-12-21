"""ASMR rezanie mydla v 3D (kanál „Cubed Calm“, Oliver 21.12.2026).

Mydlo s tajným tvarom vo vnútri sa krája na plátky (každý plátok ukáže prierez), potom na kocky a na konci
sa kocky vysypú, padnú do pohára alebo sa poskladajú späť (slučka). Bez hlasu a bez hudby, len chrumkanie
(zvuk vyrobí stránka sama, -11 LUFS). Žiadna AI: všetko sa skladá zo stavebnice podľa názvu nápadu.

Stavebnica: 12 mydiel × 8 tvarov vo vnútri × 3 nástroje na plátky × 2 nástroje na kocky × 3 finále × 3 vzory.
Plán a rozbor: /mnt/project-files/app/ukazky/asmr-rezanie-2026-12-21/plan-asmr-rezanie.md"""
import base64
import hashlib
import json
import random
import tempfile
from pathlib import Path

from . import render as _render, _render_lock

HERE = Path(__file__).parent / "asmr_cut"

SOAPS = ["Rainbow", "Lavender", "Mint", "Peach", "Ocean", "Sunset", "Candy", "Galaxy", "Cherry Blossom", "Lemon", "Matcha", "Berry"]
SHAPES = {"heart": "Heart", "star": "Star", "planet": "Planet", "smiley": "Smiley", "diamond": "Diamond", "flower": "Flower",
          "moon": "Moon", "donut": "Donut"}
TOOLS_A = {"cleaver": "Cleaver", "wire": "Wire", "saw": "Spinning Saw"}
TOOLS_B = {"cleaver": "Cleaver", "grid": "Wire Grid"}
FINALES = ["mound", "jar", "reassemble"]
PATTERNS = ["bands", "swirl", "terrazzo"]
EMOJI = {"heart": "💗", "star": "⭐", "planet": "🪐", "smiley": "😊", "diamond": "💎", "flower": "🌸", "moon": "🌙", "donut": "🍩"}


def _h(s):
    return int(hashlib.sha1(s.encode()).hexdigest()[:8], 16)


def _catalog():
    """Všetky názvy -> nastavenie scény. Názov je jedinečný; čo názov nehovorí (finále, vzor), určí náhoda z názvu."""
    out = {}

    def add(title, soap, shape, ta, tb):
        if title in out or len(title.rsplit(" ", 1)[0]) > 40:
            return
        h = _h(title)
        out[title] = {"palette": SOAPS.index(soap), "shape": shape, "toolA": ta, "toolB": tb,
                      "finale": FINALES[h % 3], "pattern": PATTERNS[(h // 3) % 3], "seed": h % 100000 + 1}
    rng = random.Random(21122026)
    for soap in SOAPS:
        for shape, sn in SHAPES.items():
            e = EMOJI[shape]
            for ta, an in TOOLS_A.items():
                tb = "grid" if (_h(soap + shape + ta) % 2) else "cleaver"
                add(f"{soap} {sn} Soap vs {an} {e}", soap, shape, ta, tb)
            add(f"{sn} Hidden in {soap} Soap 🔪", soap, shape, rng.choice(list(TOOLS_A)), "grid")
            add(f"{sn} {soap} Soap vs Wire Grid {e}", soap, shape, rng.choice(list(TOOLS_A)), "grid")
        sh = list(SHAPES)[_h(soap) % len(SHAPES)]
        add(f"What's Inside This {soap} Soap? 🫧", soap, sh, rng.choice(list(TOOLS_A)), rng.choice(list(TOOLS_B)))
        add(f"Cutting {soap} Soap Into 360 Cubes 🔪", soap, list(SHAPES)[_h(soap + "c") % len(SHAPES)], rng.choice(list(TOOLS_A)), rng.choice(list(TOOLS_B)))
    return out


CATALOG = _catalog()
# poradie zásoby: premiešané tak, aby sa za sebou neopakovalo rovnaké mydlo ani tvar
_order = sorted(CATALOG, key=lambda t: _h("order" + t))
SEED = []
_last = []
while _order:
    pick = next((t for t in _order if not any(CATALOG[t]["palette"] == CATALOG[x]["palette"] or CATALOG[t]["shape"] == CATALOG[x]["shape"] for x in _last)), _order[0])
    _order.remove(pick)
    SEED.append(pick)
    _last = (_last + [pick])[-3:]
SEED = SEED[:150]   # prvá zásoba (30 dní po 5); zvyšok dopĺňa ideas()


def ideas(project, n):
    """Ďalšie názvy zo stavebnice (bez AI). Keď sa minie katalóg, pokračuje séria s číslom."""
    from .. import db
    have = {r["title"].strip().lower() for r in db.q("SELECT title FROM ideas WHERE project_id=?", (project["id"],))}
    free = [t for t in sorted(CATALOG, key=lambda t: _h("more" + t)) if t.lower() not in have]
    k = 2
    while len(free) < n and k < 50:
        free += [f"{t} #{k}" for t in sorted(CATALOG, key=lambda t: _h(f"{k}" + t)) if f"{t} #{k}".lower() not in have][:n]
        k += 1
    return free[:n]


def params(title):
    """Nastavenie scény z názvu nápadu (aj z názvu, ktorý nie je v katalógu)."""
    t = (title or "").strip()
    base = t.rsplit(" #", 1)[0] if " #" in t else t
    if base in CATALOG:
        p = dict(CATALOG[base])
        if base != t:   # pokračovanie série: iné finále a vzor
            h = _h(t)
            p.update(finale=FINALES[h % 3], pattern=PATTERNS[(h // 3) % 3], seed=h % 100000 + 1)
        return p
    low, h = t.lower(), _h(t)
    soap = next((i for i, s in enumerate(SOAPS) if s.lower() in low), h % len(SOAPS))
    shape = next((k for k, v in SHAPES.items() if v.lower() in low), list(SHAPES)[(h // 7) % len(SHAPES)])
    ta = "saw" if "saw" in low else "wire" if ("wire" in low and "grid" not in low) else "cleaver" if "cleaver" in low else list(TOOLS_A)[(h // 11) % 3]
    tb = "grid" if "grid" in low else list(TOOLS_B)[(h // 13) % 2]
    fin = "jar" if ("jar" in low or "glass" in low) else "reassemble" if ("back" in low or "rebuild" in low) else FINALES[h % 3]
    return {"palette": soap, "shape": shape, "toolA": ta, "toolB": tb, "finale": fin, "pattern": PATTERNS[(h // 3) % 3], "seed": h % 100000 + 1}


def _prepare(cfg):
    """Jeden rýchly prechod stránkou bez snímok: dĺžka videa a zvuk (WAV)."""
    import os
    from playwright.sync_api import sync_playwright
    blob = json.dumps(cfg)

    def serve(route):
        name = route.request.url.split("://", 1)[1].split("/", 1)[1].split("?")[0]
        if name == "data.json":
            return route.fulfill(body=blob, content_type="application/json")
        p = HERE / name
        if not p.is_file():
            return route.fulfill(status=404, body="")
        ct = "text/html" if p.suffix == ".html" else "text/javascript" if p.suffix == ".js" else "application/octet-stream"
        route.fulfill(body=p.read_bytes(), content_type=ct)

    with _render_lock, sync_playwright() as pw:
        exe = os.environ.get("SM_CHROMIUM")
        args = ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=default"]
        b = pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)
        try:
            pg = b.new_page(viewport={"width": 400, "height": 400})
            pg.route("http://fmt.local/**", serve)
            pg.goto("http://fmt.local/index.html")
            pg.wait_for_function("window.READY === true && !!window.makeAudio", timeout=120000)
            total = pg.evaluate("window.EVENTS.total")
            a = pg.evaluate(f"makeAudio({int(cfg['seed'])})")
        finally:
            b.close()
    return float(total), base64.b64decode(a["wav"]), float(a["lufs"])


def describe(title, cfg):
    shape = SHAPES.get(cfg["shape"], "Heart").lower()
    desc = (f"{SOAPS[cfg['palette']]} soap with a hidden {shape} inside, sliced in calm, crunchy 3D. "
            "Every slice shows a little more of the secret. No talking, no music, just the sound. Headphones on 🎧\n\n#asmr #satisfying")
    return desc, "#asmr #satisfying #soapcutting #oddlysatisfying"


def make(idea, out, ctx=None):
    title = (idea.get("title") if isinstance(idea, dict) else str(idea)) or ""
    cfg = params(title)
    cfg.update(w=1080, h=1920)
    why = []
    total, wav, lufs = _prepare(cfg)
    with tempfile.TemporaryDirectory() as tmp:
        wp = Path(tmp) / "zvuk.wav"
        wp.write_bytes(wav)
        _render(HERE, cfg, out, total, audio=wp, fps=30)
    if not (11 <= total <= 25):
        why.append(f"dĺžka {total:.1f} s mimo 11–25 s")
    if not (-13 <= lufs <= -9):
        why.append(f"hlasitosť {lufs:.1f} LUFS")
    desc, tags = describe(title, cfg)
    return {"ok": not why and Path(out).exists(), "why": why, "title": title[:100], "description": desc, "hashtags": tags, "voiceover": ""}
