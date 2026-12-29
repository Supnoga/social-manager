"""Formát „Numimals“ (zvieratá z čísel, Oliver 21.12.2026).

Video: hádanka „2 → ?“, fixka z čísla dokreslí zviera, vyfarbí sa, číslo sa rozsvieti, zviera ožije, stránka sa zotrie (slučka).
Bez hlasu a bez AI: každé zviera je hotový súbor ťahov v numimals/animals.json, obraz aj hudbu robí prehliadač, nič sa neplatí.
Rešerš a plán: /mnt/project-files/app/ukazky/zvierata-z-cisel-2026-12-21/ (čísla v názve majú 10-100× viac pozretí).

Rozhranie skupiny Brainrot (app/formats/__init__.py): make(idea, out, ctx), SEED (názvy nápadov), ideas(project, n).
Názov nápadu určuje zviera (číslo + meno) aj obmenu (šablóna názvu = papier, hudba), takže každý názov je iné video.
"""
import base64
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

DIR = Path(__file__).parent / "numimals"
FPS = 30
PAPERS = [("cream", "lined"), ("white", "grid"), ("mint", "dots"), ("sky", "lined"), ("sand", "plain"), ("rose", "dots")]
TITLES = ["Turn {n} into a {a}", "{n} turns into... a {a}!", "{A} from Number {n}", "Can you see the {a} in {n}?",
          "Number {n} is secretly a {a}", "Draw a {a} from {n}"]
TAGS = "#drawing #numberart #satisfying"


def animals():
    return json.loads((DIR / "animals.json").read_text())


def _name(a):
    return a["name"].title()


def _an(text):
    """„a Owl“ -> „an Owl“."""
    return re.sub(r"\ba (?=[aeiou])", "an ", text, flags=re.I)


def title(a, v=0):
    return TITLES[v % len(TITLES)].format(n=a["num"], a=_name(a), A=_name(a))


def _all_titles():
    """Najprv každé zviera raz, potom ďalšie obmeny (iná šablóna názvu, papier a hudba)."""
    al = animals()
    return [title(a, (v + i) % len(TITLES)) for v in range(len(TITLES)) for i, a in enumerate(al)]


SEED = _all_titles()


def ideas(project=None, n=20):
    return []   # všetky obmeny sú už v SEED; nové zvieratá pribúdajú do animals.json


def texts(a, seed=1):
    return {"title": _an(title(a, seed - 1)),
            "description": _an(f"How to draw a {a['name'].lower()} from the number {a['num']}, step by step.\n\n{TAGS}"),
            "hashtags": TAGS, "caption": f"{a['num']} = {_name(a)} {TAGS}"}


def _find(idea):
    """(zviera, obmena) podľa názvu nápadu."""
    t = ((idea.get("title") if hasattr(idea, "get") else str(idea)) or "").strip().lower()
    for a in animals():
        for v in range(len(TITLES)):
            if title(a, v).lower() == t:
                return a, v
    for a in animals():
        if a["name"].lower() in t and a["num"] in t:
            return a, len(t) % len(TITLES)
    raise ValueError(f"Numimals: neznáme zviera ({t[:60]})")


def _html():
    return ("<!doctype html><html><head><meta charset='utf-8'></head><body style='margin:0;background:#000'>"
            "<canvas id='c' width='1080' height='1920'></canvas><script>" + (DIR / "engine.js").read_text() + "</script></body></html>")


def _ffmpeg():
    try:
        from .. import media
        return media.ffmpeg() or "ffmpeg"
    except Exception:
        return "ffmpeg"


def _h264():
    try:
        from .. import media
        return media.h264(19)
    except Exception:
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "19"]


def make(idea, out, ctx=None, stills=None):
    """Vyrobí video do `out` (.mp4). Vráti {ok, path, title, description, hashtags, caption, duration, style, qa}.
    stills = zoznam časov: namiesto videa uloží len obrázky (kontrola)."""
    try:
        a, v = _find(idea)
    except ValueError as e:
        return {"ok": False, "why": [str(e)]}
    seed = v + 1
    paper, lines = PAPERS[(seed - 1 + len(a["id"])) % len(PAPERS)]
    from playwright.sync_api import sync_playwright
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    exe = os.environ.get("SM_CHROMIUM")
    from . import _render_lock
    with _render_lock, tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe, args=["--disable-accelerated-2d-canvas"]) if exe else \
            pw.chromium.launch(args=["--disable-accelerated-2d-canvas"])
        try:
            pg = b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            pg.set_content(_html())
            info = pg.evaluate("([a,o])=>setup(a,o)", [a, {"paper": paper, "lines": lines, "seed": seed}])
            grab = "t=>{frame(t);return document.getElementById('c').toDataURL('image/jpeg',.92)}"
            if stills:
                paths = []
                for t in stills:
                    p = out.with_name(f"{out.stem}-{t}.jpg")
                    p.write_bytes(base64.b64decode(pg.evaluate(grab, t).split(",")[1]))
                    paths.append(str(p))
                return {"ok": True, "stills": paths, "duration": info["T"]}
            wav = Path(tmp) / "a.wav"
            wav.write_bytes(base64.b64decode(pg.evaluate("makeAudio()")))
            T = info["T"]
            ff = subprocess.Popen([_ffmpeg(), "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                   "-i", str(wav), "-af", "loudnorm=I=-11.5:TP=-1:LRA=7,aresample=44100",
                                   *_h264(), "-pix_fmt", "yuv420p",
                                   "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                                  stdin=subprocess.PIPE, stderr=subprocess.PIPE)
            n = round(T * FPS)
            for i in range(n):
                ff.stdin.write(base64.b64decode(pg.evaluate(grab, i / FPS).split(",")[1]))
            ff.stdin.close()
            err = ff.stderr.read().decode()[-300:]
            ff.wait()
        finally:
            b.close()
    ok = ff.returncode == 0 and out.exists() and out.stat().st_size > 100_000
    return dict(texts(a, seed), ok=ok, why=[] if ok else [err or "ffmpeg zlyhal"], voiceover="", path=str(out), duration=T,
                style="numimals", concept=a["id"], seed=seed)
