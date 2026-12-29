"""Domino Bliss (21.12.2026): satisfying domino reťazové reakcie, všetko z kódu, bez AI a bez hlasu.

Každé video je náhodná, ale presne zopakovateľná zostava dielov (semienko = id nápadu):
čiara (vlna, cik-cak), rozdvojenie do 2-8 vetiev, pole, ktoré pri páde odkryje obrázok (srdce, hviezda,
smajlík, vlajka, nápis...), na konci domina stále väčšie až po obra alebo špirála do stredu.
Fyzika pádu, kamera, počítadlo aj zvuk (cvakanie každého domina) sa rátajú v stránke domino/scene.js.
Názov nápadu môže určiť obrázok („... flag of Germany“, „heart“, „2027“); inak sa vyberie podľa semienka.
Výsledný názov videa obsahuje presný počet domín (počítadlo vo videe sedí s názvom)."""
import base64
import hashlib
import json
import mimetypes
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent / "domino"

FLAGS = {"DE": "Germany", "FR": "France", "IT": "Italy", "AT": "Austria", "NL": "the Netherlands", "BE": "Belgium",
         "IE": "Ireland", "PL": "Poland", "HU": "Hungary", "RO": "Romania", "BG": "Bulgaria", "LT": "Lithuania",
         "EE": "Estonia", "LU": "Luxembourg", "UA": "Ukraine", "ES": "Spain", "LV": "Latvia", "SE": "Sweden",
         "FI": "Finland", "DK": "Denmark", "NO": "Norway", "CH": "Switzerland", "CZ": "Czechia", "GR": "Greece"}
SHAPES = ["heart", "star", "smiley", "target", "rainbow"]
WORDS = ["WOW", "2027", "HI", "LOL", "OMG", "YES", "100", "GG", "ZEN", "LOVE"]
PALETTES = ["dark", "light", "candy", "wood", "ocean", "neon", "sunset", "mint"]   # striedajú sa podľa id nápadu

SEED = [
    "What will these dominoes reveal?",
    "Each domino is bigger than the last",
    "Rainbow dominoes spiral into the middle",
    "Wait for the giant domino",
    "Dominoes reveal a heart",
    "Dominoes reveal the flag of Germany",
    "Dominoes reveal a smiley",
    "Neon dominoes in the dark",
    "Dominoes reveal the flag of France",
    "Dominoes on a wooden table",
    "Dominoes reveal a star",
    "Dominoes reveal the flag of Italy",
    "Domino zigzag into a spiral",
    "Dominoes reveal 2027",
    "Dominoes reveal a rainbow",
    "Dominoes reveal the flag of Spain",
    "8-way domino split",
    "Dominoes reveal the flag of Poland",
    "Tiny domino vs a giant one",
    "Dominoes reveal the flag of Sweden",
]


def _seed(idea):
    key = f"{idea.get('id') or ''}|{idea.get('title') or ''}"
    return int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)


def _picture(title, r):
    low = (title or "").lower()
    for code, name in FLAGS.items():
        if name.lower().replace("the ", "") in low:
            return {"kind": "flag", "value": code}
    for s in SHAPES:
        if s in low:
            return {"kind": s}
    m = re.search(r"reveal\s+([0-9]{2,4}|[A-Z]{2,5})\b", title or "")
    if m:
        return {"kind": "text", "value": m.group(1).upper()}
    k = r.random()
    if k < 0.45:
        return {"kind": "flag", "value": r.choice(list(FLAGS))}
    if k < 0.85:
        return {"kind": r.choice(SHAPES)}
    return {"kind": "text", "value": r.choice(WORDS), "c1": r.choice(["#ff6b00", "#ff2d55", "#2f7bff", "#18b26b"])}


def spec_for(idea):
    """Zostava videa z nápadu (bez AI). Rovnaký nápad = rovnaké video."""
    s = _seed(idea)
    r = random.Random(s)
    title = (idea.get("title") or "").lower()
    pal = "neon" if "neon" in title else "wood" if "wood" in title else PALETTES[int(idea.get("id") or s) % len(PALETTES)]
    parts = []
    first = r.choice(["line", "line", "zigzag"]) if "zigzag" not in title else "zigzag"
    if first == "line":
        parts.append({"type": "line", "len": r.choice([22, 26, 30]), "amp": r.choice([0, 4, 6, 8]), "waves": r.choice([1, 1.5, 2]), "side": r.choice([1, -1])})
    else:
        parts.append({"type": "zigzag", "seg": r.choice([5, 6, 7]), "n": r.choice([3, 4, 5]), "amp": r.choice([3, 4, 5])})
    want_field = not any(w in title for w in ("bigger than", "giant domino", "spiral", "tiny domino")) or "reveal" in title
    if want_field:
        levels = 3 if "8-way" in title else r.choice([1, 2, 3, 3])
        size = r.choice([40, 44, 48])
        parts.append({"type": "field", "cols": size, "rows": size, "levels": levels, "picture": _picture(idea.get("title"), r)})
    if "spiral" in title:
        end = "spiral"
    elif any(w in title for w in ("bigger than", "giant", "tiny domino")):
        end = "growth"
    else:
        end = r.choice(["growth", "growth", "spiral", "none"])
    if end == "growth":
        parts.append({"type": "growth", "steps": r.choice([8, 9, 10]), "k": r.choice([1.32, 1.35, 1.38])})
    elif end == "spiral":
        if want_field:
            parts.append({"type": "line", "len": 8, "amp": 0})
        parts.append({"type": "spiral", "r": r.choice([8, 9, 10]), "turns": r.choice([3, 3, 4])})
    return {"seed": s, "palette": pal, "parts": parts, "tc": 0.085, "hue0": r.random()}


def _title(spec, info, idea_title):
    n = f"{info['count']:,}"
    types = info["parts"]
    pic = info.get("picture") or {}
    if "field" in types:
        if pic.get("kind") == "flag" and "flag" in (idea_title or "").lower():
            return f"{n} Dominoes Reveal the Flag of {FLAGS.get(pic.get('value'), '')}"
        return f"What Will {n} Dominoes Reveal?"
    if "growth" in types:
        return "Each Domino Is Bigger Than the Last" if info.get("giant", 1) > 10 else f"{n} Dominoes vs a Giant One"
    if "spiral" in types:
        return f"{n} Rainbow Dominoes Spiral Into the Middle"
    return f"{n} Dominoes, One Chain Reaction"


def _render(spec, out):
    """Stránka spočíta pohyb, nakreslí snímky a vyrobí zvuk; ffmpeg spojí obraz so zvukom."""
    from playwright.sync_api import sync_playwright
    from .. import media
    from . import _render_lock
    blob = json.dumps(spec)

    def serve(route):
        p = HERE / route.request.url.split("://", 1)[1].split("/", 1)[1].split("?")[0]
        if p.name == "data.json":
            return route.fulfill(body=blob, content_type="application/json")
        if not p.is_file():
            return route.fulfill(status=404, body="")
        ct = "text/javascript" if p.suffix == ".js" else (mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        route.fulfill(body=p.read_bytes(), content_type=ct)

    tmp = Path(tempfile.mkdtemp(prefix="domino_"))
    vid, wav = tmp / "v.mp4", tmp / "a.wav"
    with _render_lock, sync_playwright() as pw:
        exe = os.environ.get("SM_CHROMIUM")
        args = ["--ignore-gpu-blocklist"]
        if sys.platform.startswith("linux"):   # v cloude bez grafickej karty; na Macu kreslí grafika (oveľa rýchlejšie)
            args += ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
        elif sys.platform == "darwin":
            args += ["--enable-gpu", "--use-angle=metal"]
        b = pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)
        ff = None
        try:
            pg = b.new_page(viewport={"width": 400, "height": 400})
            pg.route("http://fmt.local/**", serve)
            pg.goto("http://fmt.local/index.html")
            pg.wait_for_function("window.READY === true", timeout=180000)
            info = pg.evaluate("window.INFO")
            ff = subprocess.Popen([media.ffmpeg(), "-y", "-v", "error", "-f", "image2pipe", "-framerate", "30", "-c:v", "mjpeg", "-i", "-",
                                   *media.h264(19), "-pix_fmt", "yuv420p", "-r", "30", str(vid)], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
            for i in range(int(info["frames"])):
                ff.stdin.write(base64.b64decode(pg.evaluate(f"renderFrame({i})").split(",", 1)[1]))
            ff.stdin.close()
            ff.wait()
            wav.write_bytes(base64.b64decode(pg.evaluate("audioWav()")))
        finally:
            b.close()
            if ff and ff.poll() is None:
                ff.kill()
    if not vid.exists():
        raise RuntimeError("Domino video sa nepodarilo zložiť")
    # zvuk hlasný ako top Shorts (Oliver 21.12.: „nevyzerá moc hlasno“)
    media._run_ff([media.ffmpeg(), "-y", "-i", str(vid), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                   "-af", "volume=6dB,alimiter=limit=0.85:level=false,loudnorm=I=-10:TP=-1:LRA=9",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)])
    for p in (vid, wav):
        try:
            p.unlink()
        except Exception:
            pass
    try:
        tmp.rmdir()
    except Exception:
        pass
    return info


def make(idea, out, ctx=None):
    spec = spec_for(idea)
    try:
        info = _render(spec, out)
    except Exception as e:
        return {"ok": False, "why": [f"domino: {e}"]}
    if not Path(out).exists() or Path(out).stat().st_size < 200_000:
        return {"ok": False, "why": ["domino: video je prázdne"]}
    title = _title(spec, info, idea.get("title"))
    return {"ok": True, "why": [], "title": title,
            "description": f"{info['count']:,} dominoes, one chain reaction. Sound on and wait for the end.\n\n#satisfying #dominoes #shorts",
            "hashtags": "#satisfying #dominoes #shorts", "voiceover": "", "spec": spec}


def ideas(project=None, n=10):
    """Nové nápady bez AI: obrázky, vlajky, nápisy a finále v rôznych kombináciách."""
    r = random.Random()
    out = []
    pool = ([f"Dominoes reveal the flag of {v}" for v in FLAGS.values()] + [f"Dominoes reveal a {s}" for s in SHAPES]
            + [f"Dominoes reveal {w}" for w in WORDS] + ["What will these dominoes reveal?"] * 6
            + ["Each domino is bigger than the last", "Wait for the giant domino", "Rainbow dominoes spiral into the middle",
               "Neon dominoes in the dark", "Dominoes on a wooden table", "Domino zigzag into a spiral", "8-way domino split",
               "Tiny domino vs a giant one"] * 2)
    while len(out) < n:
        out.append(r.choice(pool))
    return out
