"""Formát „Warp Your Eyes“ (skupina Brainrot): krátke videá s optickými ilúziami, ktoré sa dejú v oku diváka.

Rozhranie formátov (app/formats/__init__.py): make(idea, out, ctx), SEED, ideas(project, n).
Nápad je len názov videa; z neho sa vyčíta druh ilúzie (roztápanie, farby, postava na stene, zmiznutie, bodky),
zvyšok (farby, vzor, obrázok) sa vyberie náhodne podľa čísla nápadu. AI sa nepoužíva vôbec: obraz kreslí kód,
hudba je vlastná syntéza, hlas je lokálny Kokoro. Skladá sa v samostatnom programe _illusions_engine.py
v Pythone lokálneho hlasu (má numpy). Rozbor a plán: /mnt/project-files/app/ukazky/iluzie-2026-12-21/."""
import json
import random
import re
import subprocess
import tempfile
from pathlib import Path

from .. import media, voices

ENGINE = Path(__file__).with_name("_illusions_engine.py")
HASHTAGS = "#opticalillusion #illusion #brain"

SCENES = {"sunset_lake": "SUNSET", "night_city": "CITY", "aurora": "NORTHERN LIGHTS", "desert": "DESERT",
          "tropical": "BEACH", "dawn_hills": "LAKE", "galaxy": "GALAXY", "snow_peaks": "MOUNTAIN"}
SHAPES = {"ghost": "GHOST", "star": "STAR", "heart": "HEART", "moon": "MOON", "cat": "CAT", "tree": "CHRISTMAS TREE",
          "rocket": "ROCKET", "skull": "SKULL"}
TINTS = {"GREEN": "GREEN", "BLUE": "BLUE", "RED": "RED", "YELLOW": "YELLOW", "PINK": "PINK"}
DOTS = ["GREEN", "YELLOW", "BLUE", "PINK"]
VOICES = ["am_michael", "am_michael", "am_fenrir", "af_heart"]

# Šablóny názvov (do 50 znakov, jedno slovo VEĽKÝMI). {n}=podstatné meno obrázka/tvaru/farby, {s}=sekundy.
T_MELT = ["This {n} will MELT in {s} seconds", "Watch this {n} MELT", "Stare {s} seconds and this {n} will MELT",
          "This {n} photo will make you HALLUCINATE"]
T_GROW = ["This {n} will GROW in {s} seconds", "Watch this {n} BREATHE", "Stare {s} seconds and this {n} will GROW"]
T_TWIST = ["This {n} will TWIST in {s} seconds", "Watch this {n} SPIN", "This {n} will HYPNOTIZE you"]
T_COLOR = ["This {n} is BLACK and white", "I can make this {n} COLORFUL", "This black and white {n} has COLORS?"]
T_TINT = ["Everything will turn {n} in {s} seconds", "Your world will turn {n}", "Stare {s} seconds, everything turns {n}"]
T_GHOST = ["You will see a {n} on your wall", "A {n} will appear on your wall", "Stare {s} seconds and see a {n}"]
T_VANISH = ["Can you make these colors VANISH?", "These colors will DISAPPEAR in {s} seconds", "Stare {s} seconds, the colors VANISH",
            "Can you make the {n} blobs DISAPPEAR?"]
T_DOTS = ["Do you see the {n} dot?", "A {n} dot will appear", "Stare {s} seconds and see a {n} dot"]

# denný poradie (5 videí denne): roztápanie najčastejšie (najlepšie čísla u konkurencie)
DAY_MIX = ["melt", "colors", "ghost", "melt", "dots", "melt", "tint", "vanish", "melt", "ghost"]
BLOBS = ["PASTEL", "RAINBOW", "COLOR", "SOFT"]


def _title(rnd, fam):
    if fam == "melt":
        motion = rnd.choice(["spiral", "tunnel", "spiral_in", "rays", "spiral", "tunnel"])
        tpl = {"spiral": T_MELT, "tunnel": T_MELT, "spiral_in": T_GROW, "rays": T_TWIST}[motion]
        return rnd.choice(tpl).format(n=rnd.choice(list(SCENES.values())), s=rnd.choice([22, 24, 27]))
    if fam == "colors":
        return rnd.choice(T_COLOR).format(n=rnd.choice(list(SCENES.values())))
    if fam == "tint":
        return rnd.choice(T_TINT).format(n=rnd.choice(list(TINTS)), s=20)
    if fam == "ghost":
        return rnd.choice(T_GHOST).format(n=rnd.choice(list(SHAPES.values())), s=20)
    if fam == "vanish":
        return rnd.choice(T_VANISH).format(n=rnd.choice(BLOBS), s=22)
    return rnd.choice(T_DOTS).format(n=rnd.choice(DOTS), s=20)


def ideas(project=None, n=20, seed=None):
    """n nových názvov podľa denného mixu (bez AI)."""
    rnd = random.Random(seed)
    out, k = [], rnd.randrange(len(DAY_MIX))
    while len(out) < n:
        t = _title(rnd, DAY_MIX[k % len(DAY_MIX)])
        if t not in out:
            out.append(t)
        k += 1
    return out


SEED = ideas(None, 30, seed=2112)


def parse(title, seed):
    """Z názvu vyčíta druh ilúzie a jej nastavenia; čo v názve nie je, vyberie náhodne podľa seed."""
    rnd = random.Random(seed)
    up = (title or "").upper()
    sec = re.search(r"(\d{2}) SECONDS", up)
    stare = int(sec.group(1)) if sec and 15 <= int(sec.group(1)) <= 30 else None
    scene = next((k for k, v in sorted(SCENES.items(), key=lambda x: -len(x[1])) if v in up), rnd.choice(list(SCENES)))
    it = {"seed": seed, "voice": rnd.choice(VOICES)}
    if " DOT" in up:
        it.update(family="lilac", color=next((c for c in DOTS if c in up), "GREEN"))
    elif "TURN" in up:
        it.update(family="colors", mode="tint", color=next((c for c in TINTS if c in up), "GREEN"))
    elif "BLACK AND WHITE" in up or "COLORFUL" in up or "HAS COLORS" in up or "DON'T EXIST" in up:
        it.update(family="colors", mode="photo", scene=scene)
    elif "WALL" in up or "APPEAR" in up or "SEE A " in up:
        it.update(family="ghost", shape=next((k for k, v in sorted(SHAPES.items(), key=lambda x: -len(x[1])) if v in up),
                                             rnd.choice(list(SHAPES))))
    elif "VANISH" in up or "DISAPPEAR" in up:
        it.update(family="vanish")
    else:
        if "GROW" in up or "BREATHE" in up:
            motion = "spiral_in"
        elif "TWIST" in up or "SPIN" in up or "HYPNOTIZE" in up:
            motion = "rays"
        else:
            motion = rnd.choice(["spiral", "tunnel"])
        it.update(family="melt", motion=motion, scene=scene)
    if stare:
        it["stare"] = stare
    return it


DESC = {
    "melt": "Stare at the red dot until the countdown ends, then look at the picture. It is not moving at all.",
    "colors": "Stare at the red dot without moving your eyes. The colors you see next are made by your brain.",
    "ghost": "Stare at the red dot, keep looking at it when the wall appears.",
    "vanish": "Keep your eyes on the red dot and watch the colors around it slowly disappear.",
    "lilac": "Stare at the black cross and don't follow the moving gap.",
}


def _engine_python():
    """Python lokálneho hlasu (má numpy a Kokoro); raz doň doinštaluje Pillow."""
    if not voices.local_ready():
        voices.local_ensure(wait=True)
        if not voices.local_ready():
            raise RuntimeError("Lokálny hlas nie je pripravený: " + (voices.LOCAL.get("error") or "sťahuje sa"))
    py = str(voices._local_py())
    flag = voices.LOCAL_DIR / ".pillow"
    if not flag.exists():
        import sys
        voices._sh([sys.executable, "-m", "uv", "pip", "install", "--python", py, "pillow"], 900)
        voices._sh([py, "-c", "import PIL, numpy, kokoro_onnx"], 300)
        flag.write_text("ok")
    return py


def make(idea, out, ctx=None):
    """Zloží jedno video (1080×1920, 30–40 s) do súboru out. Trvá 1 až 2 minúty, AI 0."""
    title = (idea or {}).get("title") or ideas(None, 1)[0]
    it = parse(title, int((idea or {}).get("id") or random.randrange(10 ** 6)) * 7919 + 17)
    try:
        py = _engine_python()
        with tempfile.TemporaryDirectory(prefix="iluzia-") as td:
            job = Path(td) / "job.json"
            job.write_text(json.dumps({"idea": it, "out": str(out), "ffmpeg": media.ffmpeg(), "model": str(voices.LOCAL_DIR),
                                       "venc": media.h264(18)}), encoding="utf-8")
            r = subprocess.run([py, str(ENGINE), str(job)], capture_output=True, text=True, errors="ignore",
                               stdin=subprocess.DEVNULL, timeout=1800)
        if r.returncode != 0 or "RESULT " not in r.stdout:
            raise RuntimeError((r.stderr or r.stdout).strip()[-400:])
        res = json.loads(r.stdout.split("RESULT ", 1)[1].strip().splitlines()[0])
    except Exception as e:
        Path(out).unlink(missing_ok=True)
        return {"ok": False, "why": [f"ilúzia sa nezložila: {str(e)[:300]}"], "title": title}
    why = []
    dur = media.duration(out) if Path(out).exists() else 0
    if not 20 <= (dur or 0) <= 60:
        why.append(f"zlá dĺžka videa {dur}")
    return {"ok": not why, "why": why, "title": title[:100],
            "description": DESC.get(it["family"], "") + "\nDid it work for you? Tell me in the comments.\n\n" + HASHTAGS,
            "hashtags": HASHTAGS, "voiceover": " ".join(res.get("lines", [])), "family": it["family"]}
