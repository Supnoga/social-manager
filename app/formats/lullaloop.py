"""Lullaloop (21.12.2026): nekonečné „satisfying“ 3D slučky bez hlasu a bez AI.

Každý nápad je kombinácia stroja (12 druhov), farieb, materiálu a pohybu kamery, napr. „Gears · ocean · gloss · orbit“.
Video má presne 20 s a koniec nadväzuje na začiatok (dá sa pozerať dokola). Zvuk (cinknutia, cvaknutia, údery)
vzniká z udalostí stroja, takže sedí presne na pohyb. Hlasitosť ako bežné Shorts (-11 LUFS).
Spotreba AI: žiadna."""
import base64
import hashlib
import random
import tempfile
from pathlib import Path

from . import _render_lock, render

PAGE = Path(__file__).parent / "lullaloop_page"
DUR, FPS = 20, 30

MACHINES = ["tower", "pendulum", "pins", "helix", "gears", "roll", "slice", "domino", "rings", "keys", "paddles", "cube"]
PALETTES = ["pastel", "mint", "sunset", "ocean", "candy", "neon"]
STYLES = ["soft", "gloss", "matte", "metal"]
CAMS = ["orbit", "sway"]

TITLES = {
    "tower": ["This tower never stops twisting", "The most relaxing tower you'll see today", "Watch the twist go round forever"],
    "pendulum": ["15 pendulums, one perfect pattern", "Wait for the pendulums to line up", "Pendulum wave you can't stop watching"],
    "pins": ["A wave of 225 pins", "This pin wave is pure calm", "Watch the ripple loop forever"],
    "helix": ["Marbles on an endless spiral", "Marble run that never ends", "Watch until the last marble drops"],
    "gears": ["Gears that fit perfectly", "Oddly satisfying gear machine", "Every tooth fits. Every time."],
    "roll": ["Cubes rolling in a perfect circle", "8 cubes, one endless loop", "The calmest cube parade"],
    "slice": ["Endless rainbow slicing", "Slicing a loaf that never ends", "The most satisfying cut"],
    "domino": ["Dominoes that stand back up", "A domino wave that never ends", "48 dominoes, infinite loop"],
    "rings": ["Rings spinning in perfect sync", "Hypnotic spinning rings", "Wait for the rings to align"],
    "keys": ["A ball playing piano forever", "Bouncing up and down the scale", "The calmest melody loop"],
    "paddles": ["A wave of paddles", "Watch the wave flip forever", "26 paddles, one perfect wave"],
    "cube": ["A cube that solves itself", "Twist, twist, and back again", "The most satisfying cube loop"],
}
ADJ = {"pastel": "pastel", "mint": "mint and peach", "sunset": "sunset colors", "ocean": "ocean blues", "candy": "candy colors", "neon": "glow edition"}
SAY = {
    "tower": "A twisting tower and bouncing balls", "pendulum": "Fifteen pendulums drifting in and out of sync",
    "pins": "A ripple running through a field of pins", "helix": "Marbles rolling down a spiral and riding the lift back up",
    "gears": "A train of gears meshing tooth by tooth", "roll": "Cubes flipping their way around a circle",
    "slice": "A rainbow loaf sliced again and again", "domino": "A ring of dominoes falling and rising again",
    "rings": "Rings spinning around a glowing core", "keys": "Balls bouncing up and down a little piano",
    "paddles": "A row of paddles flipping like a wave", "cube": "A pastel cube twisting its layers and undoing every move",
}


def _all():
    """Všetky kombinácie v poradí, kde sa stroje striedajú (každý deň iné)."""
    combos = [(m, p, s, c) for p in PALETTES for s in STYLES for c in CAMS for m in MACHINES]
    rnd = random.Random(21122026)
    by_m = {m: [x for x in combos if x[0] == m] for m in MACHINES}
    for v in by_m.values():
        rnd.shuffle(v)
    out = []
    for i in range(max(len(v) for v in by_m.values())):
        row = [by_m[m][i] for m in MACHINES if i < len(by_m[m])]
        rnd.shuffle(row)
        out += row
    return [" · ".join([m.capitalize(), p, s, c]) for m, p, s, c in out]


SEED = _all()[:60]


def ideas(project, n):
    return _all()[:max(60, n + 60) * 2]   # brainrot vezme len tie, ktoré ešte nemá


def parse(title):
    parts = [x.strip().lower() for x in (title or "").split("·")]
    m = parts[0] if parts and parts[0] in MACHINES else MACHINES[int(hashlib.md5((title or "").encode()).hexdigest(), 16) % len(MACHINES)]
    p = next((x for x in parts if x in PALETTES), "pastel")
    s = next((x for x in parts if x in STYLES), "soft")
    c = next((x for x in parts if x in CAMS), "orbit")
    return m, p, s, c


def _meta(title, m, p):
    h = int(hashlib.md5(title.encode()).hexdigest(), 16)
    name = f"{TITLES[m][h % len(TITLES[m])]} ({ADJ[p]})"
    desc = f"{SAY[m]}. A perfect loop, so watch it as long as you like.\n\nNew calming loops every day on Lullaloop."
    return name, desc, "#satisfying #oddlysatisfying #loop"


def _audio(data, wav):
    """Zvuk sa vyrobí v tej istej stránke (udalosti stroja -> cinknutia), potom hlasitosť ako Shorts."""
    import os
    from playwright.sync_api import sync_playwright
    from .. import media
    import json
    import mimetypes
    blob = json.dumps(data)

    def serve(route):
        f = PAGE / route.request.url.split("://", 1)[1].split("/", 1)[1].split("?")[0]
        if f.name == "data.json":
            return route.fulfill(body=blob, content_type="application/json")
        if not f.is_file():
            return route.fulfill(status=404, body="")
        route.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(f.name)[0] or "application/octet-stream")

    with _render_lock, sync_playwright() as pw:
        exe = os.environ.get("SM_CHROMIUM")
        args = ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=default"]
        b = pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)
        try:
            pg = b.new_page(viewport={"width": 400, "height": 400})
            pg.route("http://fmt.local/**", serve)
            pg.goto("http://fmt.local/index.html")
            pg.wait_for_function("window.READY === true", timeout=120000)
            raw = base64.b64decode(pg.evaluate("makeAudio()"))
        finally:
            b.close()
    src = Path(str(wav) + ".src.wav")
    src.write_bytes(raw)
    media._run_ff([media.ffmpeg(), "-y", "-i", str(src), "-af", "loudnorm=I=-11:TP=-1:LRA=7", "-ar", "48000", str(wav)])
    src.unlink(missing_ok=True)
    return wav


def make(idea, out, ctx=None):
    title = idea.get("title") or ""
    m, p, s, c = parse(title)
    seed = int(hashlib.md5(title.encode()).hexdigest()[:6], 16)
    data = {"m": m, "pal": p, "st": s, "cam": 1 if c == "sway" else 0, "seed": seed, "key": seed % 5 - 2, "w": 1080, "h": 1920}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            wav = _audio(data, Path(tmp) / "loop.wav")
            render(PAGE, data, out, DUR, audio=wav, fps=FPS)
    except Exception as e:
        return {"ok": False, "why": [f"Lullaloop: {str(e)[:200]}"]}
    name, desc, tags = _meta(title, m, p)
    return {"ok": True, "why": [], "title": name, "description": desc, "hashtags": tags, "voiceover": ""}
