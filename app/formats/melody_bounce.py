"""Melody Bounce: loptička padá po plošinkách a každý dopad zahrá ďalší tón známej melódie (Oliver 21.12.2026).

Bez AI a bez prehliadača: obraz kreslí Pillow, zvuk sa vypočíta (numpy), skladá ffmpeg. 0 tokenov.
Melódie len voľné (autor zomrel pred 70+ rokmi alebo ľudové), zvuk je vlastný, takže nikomu nič nepatrí.

Použitie:
    ideas(n, used)            -> n nových nápadov (melódia × štýl), ktoré ešte neboli
    make(idea, out)           -> zloží video do `out`, vráti dĺžku, popis a qa
Nápad nesie v `angle` text "melody_bounce:<melódia>:<štýl>" (spec() ho prečíta).
"""
import colorsys
import math
import random
import subprocess
import wave
import zlib
from pathlib import Path

W, H, FPS, SR = 1080, 1920, 60, 48000
TAG = "melody_bounce"

# ---------------------------------------------------------------------------------------------
# Melódie: "tón:dĺžka" (dĺžka v jednotkách, step = sekundy na jednotku). R = pauza.
# ---------------------------------------------------------------------------------------------
MELODIES = {
    "mountain_king": ("In the Hall of the Mountain King", "Edvard Grieg", .30,
        "B3:1 C#4:1 D4:1 E4:1 F#4:1 D4:1 F#4:2 F4:1 C#4:1 F4:2 E4:1 C4:1 E4:2 "
        "B3:1 C#4:1 D4:1 E4:1 F#4:1 D4:1 F#4:1 B4:1 A4:1 F#4:1 D4:1 F#4:1 A4:3"),
    "ode_to_joy": ("Ode to Joy", "Ludwig van Beethoven", .21,
        "E4:2 E4:2 F4:2 G4:2 G4:2 F4:2 E4:2 D4:2 C4:2 C4:2 D4:2 E4:2 E4:3 D4:1 D4:4 "
        "E4:2 E4:2 F4:2 G4:2 G4:2 F4:2 E4:2 D4:2 C4:2 C4:2 D4:2 E4:2 D4:3 C4:1 C4:4"),
    "fur_elise": ("Für Elise", "Ludwig van Beethoven", .17,
        "E5:1 D#5:1 E5:1 D#5:1 E5:1 B4:1 D5:1 C5:1 A4:3 C4:1 E4:1 A4:1 B4:3 E4:1 G#4:1 B4:1 C5:3 "
        "E4:1 E5:1 D#5:1 E5:1 D#5:1 E5:1 B4:1 D5:1 C5:1 A4:3 C4:1 E4:1 A4:1 B4:3 E4:1 C5:1 B4:1 A4:4"),
    "twinkle": ("Twinkle Twinkle Little Star", "Traditional", .26,
        "C4:1 C4:1 G4:1 G4:1 A4:1 A4:1 G4:2 F4:1 F4:1 E4:1 E4:1 D4:1 D4:1 C4:2 "
        "G4:1 G4:1 F4:1 F4:1 E4:1 E4:1 D4:2 G4:1 G4:1 F4:1 F4:1 E4:1 E4:1 D4:2 "
        "C4:1 C4:1 G4:1 G4:1 A4:1 A4:1 G4:2 F4:1 F4:1 E4:1 E4:1 D4:1 D4:1 C4:2"),
    "jingle_bells": ("Jingle Bells", "James Lord Pierpont", .13,
        "E4:2 E4:2 E4:4 E4:2 E4:2 E4:4 E4:2 G4:2 C4:3 D4:1 E4:8 F4:2 F4:2 F4:3 F4:1 "
        "F4:2 E4:2 E4:2 E4:1 E4:1 E4:2 D4:2 D4:2 E4:2 D4:4 G4:4"),
    "frere_jacques": ("Frère Jacques", "Traditional", .25,
        "C4:1 D4:1 E4:1 C4:1 C4:1 D4:1 E4:1 C4:1 E4:1 F4:1 G4:2 E4:1 F4:1 G4:2 "
        "G4:.5 A4:.5 G4:.5 F4:.5 E4:1 C4:1 G4:.5 A4:.5 G4:.5 F4:.5 E4:1 C4:1 C4:1 G3:1 C4:2 C4:1 G3:1 C4:2"),
    "happy_birthday": ("Happy Birthday", "Mildred & Patty Hill", .11,
        "G4:3 G4:1 A4:4 G4:4 C5:4 B4:8 G4:3 G4:1 A4:4 G4:4 D5:4 C5:8 "
        "G4:3 G4:1 G5:4 E5:4 C5:4 B4:4 A4:8 F5:3 F5:1 E5:4 C5:4 D5:4 C5:8"),
    "brahms_lullaby": ("Lullaby", "Johannes Brahms", .2,
        "E4:1 E4:1 G4:4 E4:1 E4:1 G4:4 E4:1 G4:1 C5:2 B4:3 A4:1 A4:2 G4:2 "
        "D4:1 E4:1 F4:2 D4:2 D4:1 E4:1 F4:4 D4:1 F4:1 B4:1 A4:1 G4:2 B4:2 C5:4"),
    "eine_kleine": ("Eine kleine Nachtmusik", "Wolfgang Amadeus Mozart", .16,
        "G4:3 D4:1 G4:3 D4:1 G4:1 D4:1 G4:1 B4:1 D5:4 C5:3 A4:1 C5:3 A4:1 C5:1 A4:1 F#4:1 A4:1 D4:4"),
    "turkish_march": ("Turkish March", "Wolfgang Amadeus Mozart", .12,
        "B4:1 A4:1 G#4:1 A4:1 C5:4 D5:1 C5:1 B4:1 C5:1 E5:4 F5:1 E5:1 D#5:1 E5:1 "
        "B5:1 A5:1 G#5:1 A5:1 B5:1 A5:1 G#5:1 A5:1 C6:4 A5:2 C6:2 B5:2 A5:2 G5:2 A5:2 B5:2 A5:2 "
        "G5:2 A5:2 B5:2 A5:2 G5:2 F#5:2 E5:4"),
    "greensleeves": ("Greensleeves", "Traditional", .17,
        "A4:2 C5:4 D5:2 E5:3 F5:1 E5:2 D5:4 B4:2 G4:3 A4:1 B4:2 C5:4 A4:2 A4:3 G#4:1 A4:2 B4:4 G#4:2 E4:4 "
        "A4:2 C5:4 D5:2 E5:3 F5:1 E5:2 D5:4 B4:2 G4:3 A4:1 B4:2 C5:3 B4:1 A4:2 G#4:3 F#4:1 G#4:2 A4:6"),
    "korobeiniki": ("Korobeiniki", "Russian folk song", .14,
        "E5:2 B4:1 C5:1 D5:2 C5:1 B4:1 A4:2 A4:1 C5:1 E5:2 D5:1 C5:1 B4:3 C5:1 D5:2 E5:2 C5:2 A4:2 A4:4 "
        "R:1 D5:2 F5:1 A5:2 G5:1 F5:1 E5:3 C5:1 E5:2 D5:1 C5:1 B4:2 B4:1 C5:1 D5:2 E5:2 C5:2 A4:2 A4:4"),
    "saints": ("When the Saints Go Marching In", "Traditional", .17,
        "C4:1 E4:1 F4:1 G4:5 C4:1 E4:1 F4:1 G4:5 C4:1 E4:1 F4:1 G4:2 E4:2 C4:2 E4:2 D4:6 "
        "E4:1 E4:1 D4:1 C4:3 C4:1 E4:2 G4:2 G4:1 F4:5 E4:1 F4:1 G4:2 E4:2 C4:2 D4:2 C4:6"),
    "we_wish": ("We Wish You a Merry Christmas", "Traditional", .17,
        "D4:2 G4:2 G4:1 A4:1 G4:1 F#4:1 E4:2 E4:2 E4:2 A4:2 A4:1 B4:1 A4:1 G4:1 F#4:2 D4:2 "
        "D4:2 B4:2 B4:1 C5:1 B4:1 A4:1 G4:2 E4:2 D4:1 D4:1 E4:2 A4:2 F#4:2 G4:4"),
    "silent_night": ("Silent Night", "Franz Xaver Gruber", .2,
        "G4:3 A4:1 G4:2 E4:6 G4:3 A4:1 G4:2 E4:6 D5:4 D5:2 B4:6 C5:4 C5:2 G4:6 "
        "A4:4 A4:2 C5:3 B4:1 A4:2 G4:3 A4:1 G4:2 E4:6"),
    "william_tell": ("William Tell Overture", "Gioachino Rossini", .1,
        "E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 E4:1 E4:1 A4:2 B4:2 C#5:2 E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 "
        "A4:1 C#5:1 B4:2 G#4:2 E4:2 E4:1 E4:1 E4:2 E4:1 E4:1 E4:2 E4:1 E4:1 A4:2 B4:2 C#5:2 "
        "A4:1 C#5:1 E5:3 C#5:1 A4:2 B4:2 G#4:2 A4:4"),
    "habanera": ("Habanera", "Georges Bizet", .16,
        "D5:3 C#5:1 C5:2 C5:2 B4:3 A#4:1 A4:2 A4:2 G#4:3 G4:1 F#4:2 F4:2 E4:2 F4:1 E4:1 D4:4"),
    "morning_mood": ("Morning Mood", "Edvard Grieg", .19,
        "G5:1 E5:1 D5:1 C5:1 D5:1 E5:1 G5:1 E5:1 D5:1 C5:1 D5:.5 E5:.5 D5:.5 E5:.5 "
        "G5:2 E5:1 G5:1 A5:2 E5:1 A5:1 G5:2 E5:1 D5:1 C5:4"),
    "canon_d": ("Canon in D", "Johann Pachelbel", .17,
        "F#5:4 E5:4 D5:4 C#5:4 B4:4 A4:4 B4:4 C#5:4 "
        "D4:1 F#4:1 A4:1 G4:1 F#4:1 D4:1 F#4:1 E4:1 D4:1 B3:1 D4:1 A4:1 G4:1 B4:1 A4:1 G4:1 "
        "F#4:1 D4:1 E4:1 C#5:1 D5:1 F#5:1 A5:1 A4:1 B4:1 G4:1 A4:1 F#4:1 D4:1 D5:2"),
    "entertainer": ("The Entertainer", "Scott Joplin", .12,
        "D5:1 D#5:1 E5:1 C6:2 E5:1 C6:2 E5:1 C6:5 C6:1 D6:1 D#6:1 E6:1 C6:1 D6:1 E6:2 B5:1 D6:2 C6:6"),
    "auld_lang_syne": ("Auld Lang Syne", "Traditional", .17,
        "C4:2 F4:3 F4:1 F4:2 A4:2 G4:3 F4:1 G4:2 A4:2 F4:3 F4:1 A4:2 C5:2 D5:6 "
        "D5:2 C5:3 A4:1 A4:2 F4:2 G4:3 F4:1 G4:2 A4:2 F4:3 D4:1 D4:2 C4:2 F4:6"),
    "old_macdonald": ("Old MacDonald Had a Farm", "Traditional", .26,
        "G4:1 G4:1 G4:1 D4:1 E4:1 E4:1 D4:2 B4:1 B4:1 A4:1 A4:1 G4:3 D4:1 "
        "G4:1 G4:1 G4:1 D4:1 E4:1 E4:1 D4:2 B4:1 B4:1 A4:1 A4:1 G4:3"),
    "london_bridge": ("London Bridge", "Traditional", .17,
        "G4:3 A4:1 G4:2 F4:2 E4:2 F4:2 G4:4 D4:2 E4:2 F4:4 E4:2 F4:2 G4:4 "
        "G4:3 A4:1 G4:2 F4:2 E4:2 F4:2 G4:4 D4:4 G4:4 E4:2 C4:6"),
    "fifth_symphony": ("Symphony No. 5", "Ludwig van Beethoven", .14,
        "R:1 G4:1 G4:1 G4:1 D#4:6 R:1 F4:1 F4:1 F4:1 D4:8 R:1 G4:1 G4:1 G4:1 D#4:1 G#4:1 G#4:1 G#4:1 G4:1 "
        "D#5:1 D#5:1 D#5:1 C5:6"),
    "row_boat": ("Row, Row, Row Your Boat", "Traditional", .13,
        "C4:3 C4:3 C4:2 D4:1 E4:3 E4:2 D4:1 E4:2 F4:1 G4:6 C5:1 C5:1 C5:1 G4:1 G4:1 G4:1 "
        "E4:1 E4:1 E4:1 C4:1 C4:1 C4:1 G4:2 F4:1 E4:2 D4:1 C4:6"),
    "yankee_doodle": ("Yankee Doodle", "Traditional", .2,
        "C4:1 C4:1 D4:1 E4:1 C4:1 E4:1 D4:2 C4:1 C4:1 D4:1 E4:1 C4:2 B3:2 "
        "C4:1 C4:1 D4:1 E4:1 F4:1 E4:1 D4:1 C4:1 B3:1 G3:1 A3:1 B3:1 C4:2 C4:2"),
    "oh_susanna": ("Oh! Susanna", "Stephen Foster", .13,
        "C4:1 D4:1 E4:2 G4:2 G4:2 A4:2 G4:2 E4:2 C4:3 D4:1 E4:2 E4:2 D4:2 C4:2 D4:6 "
        "C4:1 D4:1 E4:2 G4:2 G4:2 A4:2 G4:2 E4:2 C4:3 D4:1 E4:2 E4:2 D4:2 D4:2 C4:6"),
    "wedding_march": ("Bridal Chorus", "Richard Wagner", .2,
        "C4:2 F4:3 F4:1 F4:4 C4:2 G4:3 E4:1 F4:4 C4:2 F4:3 A#4:1 A#4:2 A4:3 G4:1 F4:2 E4:3 F4:1 G4:6"),
    "spring": ("Spring", "Antonio Vivaldi", .15,
        "E4:2 G#4:1 G#4:1 G#4:1 F#4:1 E4:1 B4:4 B4:1 A4:1 G#4:1 G#4:1 G#4:1 F#4:1 E4:1 B4:4 "
        "B4:1 A4:1 G#4:2 A4:1 B4:1 A4:2 G#4:2 F#4:4"),
    "la_cucaracha": ("La Cucaracha", "Mexican folk song", .13,
        "C4:1 C4:1 C4:1 F4:3 A4:2 C4:1 C4:1 C4:1 F4:3 A4:4 F4:2 F4:1 E4:1 E4:1 D4:1 D4:1 C4:5 "
        "C4:1 C4:1 C4:1 E4:3 G4:2 C4:1 C4:1 C4:1 E4:3 G4:4 C5:2 D5:1 C5:1 A#4:1 A4:1 G4:1 F4:5"),
}

STYLES = ("neon", "keys", "glass", "xylo")

TITLES = ("Guess the Song #{n} 🎵", "Can you name this song? #{n} 🎵", "Every bounce = one note #{n} 🎵",
          "Name it before the end #{n} 🎵")

_NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def _parse(s):
    out = []
    for tok in s.split():
        n, d = tok.split(":")
        out.append((None if n == "R" else 12 * (int(n[-1]) + 1) + _NOTE[n[:-1]], float(d)))
    return out


# ---------------------------------------------------------------------------------------------
# Nápady (0 tokenov): názov nápadu = "<melódia> | <štýl>", poradie strieda melódie aj štýly
# ---------------------------------------------------------------------------------------------
def _seed():
    keys = list(MELODIES)
    rnd = random.Random(2112)
    rnd.shuffle(keys)
    out = []
    for r, st in enumerate(STYLES):
        for i, k in enumerate(keys):
            out.append(f"{MELODIES[k][0]} | {STYLES[(i + r) % len(STYLES)]}")
    return out


SEED = _seed()   # 30 melódií × 4 štýly = 120 videí bez opakovania
_BY_NAME = {v[0].lower(): k for k, v in MELODIES.items()}


def spec(idea):
    """(melódia, štýl) z názvu nápadu "Für Elise | keys"; (None, štýl), ak melódiu nepozná."""
    t = str((idea or {}).get("title") or "")
    name, _, st = t.partition("|")
    st = st.strip().lower()
    return _BY_NAME.get(name.strip().lower()), (st if st in STYLES else "neon")


def ideas(project, n):
    """Nové melódie pribúdajú len v kóde (musia byť voľné a overené), AI ich nevymýšľa."""
    return []


# ---------------------------------------------------------------------------------------------
# Skladba: melódia 3–5× za sebou, vyššie a rýchlejšie, spolu ~30–40 s, na konci akord
# ---------------------------------------------------------------------------------------------
def _arrange(key, target=34.0):
    name, comp, step, txt = MELODIES[key]
    mel = _parse(txt)
    one = sum(d for _, d in mel) * step
    reps = max(2, min(6, round(target / (one * 0.8))))
    trans = [0, 12, 7, 12, 19, 24][:reps]
    hi = max(m for m, _ in mel if m)
    lo = min(m for m, _ in mel if m)
    for i, t in enumerate(trans):   # celé v príjemnom rozsahu (asi G3 až A6)
        while hi + t > 93:
            t -= 12
        while lo + t < 52:
            t += 12
        trans[i] = t
    notes, t, total_units = [], 0.7, sum(d for _, d in mel) * reps
    u = 0
    for r in range(reps):
        for m, d in mel:
            k = u / total_units
            st = step * (1.0 - 0.38 * k)  # zrýchľovanie
            if m is not None:
                notes.append((t, m + trans[r], d * st))
            t += d * st
            u += d
    end = t + 0.15
    last = notes[-1][1]
    root = last - 12
    notes.append((end, root + 12, 1.6))
    return name, comp, notes, end, end + 2.6, root


def _audio(notes, total, root, path):
    import numpy as np
    n = int(total * SR)
    au = np.zeros(n, np.float32)

    def tone(f, dur, bright=1.0):
        L = int(min(dur + .7, 2.2) * SR)
        tt = np.arange(L, dtype=np.float32) / SR
        s = (np.sin(2 * np.pi * f * tt) + .5 * bright * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 6)
             + .22 * bright * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 9) + .1 * np.sin(2 * np.pi * f * 3.99 * tt) * np.exp(-tt * 15))
        return (s * np.exp(-tt * 3.0) * np.minimum(1, tt / .003)).astype(np.float32)

    def add(a, s, g):
        e = min(n, a + len(s))
        au[a:e] += s[:e - a] * g

    for i, (t, m, d) in enumerate(notes):
        f = 440 * 2 ** ((m - 69) / 12)
        add(int(t * SR), tone(f, d), .34)
        add(int(t * SR), tone(f / 2, d, .4), .12)  # spodná oktáva = plnší zvuk
        if i == len(notes) - 1:
            for mm in (root, root + 4 if (m - root) % 12 == 0 else root + 3, root + 7, root + 12, root + 24):
                add(int(t * SR), tone(440 * 2 ** ((mm - 69) / 12), 2.2), .2)
    rv = np.zeros_like(au)
    for dl, g in ((.043, .25), (.071, .2), (.113, .15), (.17, .1), (.23, .06)):
        k = int(dl * SR)
        rv[k:] += au[:-k] * g
    au = au + rv
    au /= max(1e-6, float(np.abs(au).max())) * 1.05
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((au * 32767).astype(np.int16).tobytes())


# 28.12.2026 (Oliver: „veľa sa to opakuje“): osem prostredí namiesto vždy čierneho pozadia a väčšia loptička s postavičkou
THEMES = [
    {"bg": ((120, 205, 255), (225, 245, 255)), "deco": "clouds", "ball": (255, 210, 40), "ink": (20, 40, 80)},
    {"bg": ((8, 8, 14), (18, 12, 28)), "deco": "", "ball": (255, 255, 255), "ink": None},
    {"bg": ((255, 170, 205), (255, 225, 190)), "deco": "dots", "ball": (255, 80, 120), "ink": (110, 20, 70)},
    {"bg": ((10, 14, 48), (52, 24, 92)), "deco": "stars", "ball": (120, 255, 190), "ink": None},
    {"bg": ((180, 235, 160), (90, 185, 120)), "deco": "hills", "ball": (255, 120, 40), "ink": (15, 70, 35)},
    {"bg": ((0, 60, 100), (0, 130, 150)), "deco": "bubbles", "ball": (255, 200, 60), "ink": None},
    {"bg": ((255, 150, 70), (255, 215, 120)), "deco": "sun", "ball": (90, 70, 220), "ink": (110, 40, 10)},
    {"bg": ((70, 12, 24), (150, 30, 40)), "deco": "curtain", "ball": (255, 225, 120), "ink": None},
]


def _scene(bg, th, rnd):
    """Nehybné pozadie: nakreslí sa raz, takže video sa neskladá dlhšie."""
    from PIL import Image, ImageDraw
    lay = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d, k = ImageDraw.Draw(lay), th["deco"]
    if k == "clouds":
        for _ in range(9):
            x, y, s = rnd.randint(0, W), rnd.randint(350, H), rnd.randint(50, 95)
            for dx, dy, q in ((-1.1, .15, .75), (0, -.25, 1), (1.1, .15, .8), (0, .3, .8)):
                d.ellipse([x + dx * s - q * s, y + dy * s - q * s, x + dx * s + q * s, y + dy * s + q * s], fill=(255, 255, 255, 215))
    elif k in ("dots", "bubbles", "stars"):
        for _ in range({"dots": 46, "bubbles": 40, "stars": 170}[k]):
            x, y, s = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(2, 5) if k == "stars" else rnd.randint(12, 64)
            a = rnd.randint(110, 240) if k == "stars" else rnd.randint(28, 80)
            d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, a) if k != "bubbles" else None, outline=(255, 255, 255, a), width=4)
    elif k == "hills":
        for i, c in enumerate(((110, 200, 120, 255), (70, 165, 95, 255), (45, 135, 75, 255))):
            for x in range(-200 + i * 130, W + 300, 430):
                d.ellipse([x - 330, 1250 + i * 190, x + 330, 2400], fill=c)
    elif k == "sun":
        d.ellipse([W / 2 - 300, 620, W / 2 + 300, 1220], fill=(255, 245, 190, 235))
        for i in range(9):
            d.rectangle([0, 1000 + i * 34, W, 1004 + i * 34 + i * 2], fill=(255, 150, 70, 150))
    elif k == "curtain":
        for x in range(0, W, 90):
            d.rectangle([x, 0, x + 38, H], fill=(0, 0, 0, 55))
    bg.paste(Image.alpha_composite(bg.convert("RGBA"), lay).convert("RGB"))


# ---------------------------------------------------------------------------------------------
# Dráha: loptička dopadne na plošinku presne v čase každého tónu
# ---------------------------------------------------------------------------------------------
G = 5200.0
R = 38


def _path(notes, style, rnd):
    pitch_x = style in ("keys", "xylo")
    ms = [m for _, m, _ in notes]
    lo, hi = min(ms), max(ms)
    hits = []
    x, y, dirx = W / 2, 560.0, 1
    for i, (t, m, _) in enumerate(notes):
        if i == 0:
            nx = 170 + (m - lo) / max(1, hi - lo) * (W - 340) if pitch_x else W / 2
            hits.append((t, nx, y))
            x = nx
            continue
        dt = t - notes[i - 1][0]
        if pitch_x:  # vľavo nízke tóny, vpravo vysoké: melódia je vidieť
            nx = 170 + (m - lo) / max(1, hi - lo) * (W - 340)
            if abs(nx - x) < 8 and dt > .25:
                nx += rnd.choice((-40, 40))
        else:
            if x > W - 260:
                dirx = -1
            elif x < 260:
                dirx = 1
            elif rnd.random() < .22:
                dirx = -dirx
            nx = min(max(x + dirx * rnd.uniform(520, 820) * dt, 140), W - 140)
        y = y + .16 * G * dt * dt + 28
        hits.append((t, nx, y))
        x = nx
    return hits


def _pos(hits, tm):
    if tm <= hits[0][0]:
        tt = hits[0][0] - tm
        return hits[0][1], hits[0][2] - .5 * G * .6 * tt * tt, 0
    lo, hi = 0, len(hits) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if hits[mid][0] <= tm:
            lo = mid
        else:
            hi = mid
    if tm >= hits[-1][0]:
        return hits[-1][1], hits[-1][2], len(hits) - 1
    t0, x0, y0 = hits[lo]
    t1, x1, y1 = hits[lo + 1]
    T, s = t1 - t0, tm - t0
    vy = (y1 - y0 - .5 * G * T * T) / T
    return x0 + (x1 - x0) * s / T, y0 + vy * s + .5 * G * s * s, lo


# ---------------------------------------------------------------------------------------------
# Obraz
# ---------------------------------------------------------------------------------------------
def _font(size):
    from PIL import ImageFont
    for p in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _rgb(c, k=1.0):
    return tuple(max(0, min(255, int(v * 255 * k))) for v in c)


def make(idea, out, ctx=None, ffmpeg=None, encoder=None, seed=None):
    """Zloží jedno video (rámec Brainrot). idea = riadok nápadu s názvom "<melódia> | <štýl>".
    Vráti {ok, why, title, description, hashtags, voiceover}."""
    from PIL import Image, ImageDraw
    if ffmpeg is None or encoder is None:
        from .. import media
        ffmpeg = ffmpeg or media.ffmpeg()
        encoder = encoder or media.h264(crf=19)
    key, style = spec(idea)
    if not key:
        return {"ok": False, "why": [f"neznáma melódia: {(idea or {}).get('title')}"]}
    rnd = random.Random(seed if seed is not None else zlib.crc32(f"{key}:{style}".encode()))
    name, comp, notes, end, total, root = _arrange(key)
    out = Path(out)
    wav = out.with_suffix(".wav")
    _audio(notes, total, root, wav)
    hits = _path(notes, style, rnd)
    ms = [m for _, m, _ in notes]
    lo, hi = min(ms), max(ms)
    base_h = rnd.random()

    def hue(i):
        if style in ("keys", "xylo"):
            return colorsys.hsv_to_rgb(((notes[i][1] - lo) / max(1, hi - lo + 1) * .8 + base_h) % 1, .8, 1)
        return colorsys.hsv_to_rgb((i * .013 + base_h) % 1, .85, 1)

    th = THEMES[int((idea or {}).get("id") or 0) % len(THEMES)]
    c0, c1 = th["bg"]
    bg = Image.new("RGB", (W, H), c0)
    bd = ImageDraw.Draw(bg)
    for yy in range(0, H, 2):
        k = yy / H
        bd.rectangle([0, yy, W, yy + 1], fill=tuple(int(a + (b - a) * k) for a, b in zip(c0, c1)))
    _scene(bg, th, rnd)
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(wav), *encoder, "-pix_fmt", "yuv420p",
           "-af", "acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-9.5:TP=-2:LRA=7,alimiter=limit=0.79",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)]
    from . import _render_lock
    with _render_lock:   # skladá sa len jedno video naraz, Mac sa nesmie sekať
        _draw(cmd, hits, notes, hue, bg, rnd, style, lo, hi, name, comp, end, total, wav, th)
    if not out.exists() or out.stat().st_size < 100000:
        return {"ok": False, "why": ["video sa nezložilo"]}
    try:   # poradové číslo videa na kanáli: Guess the Song #1, #2, ...
        from .. import db
        num = db.one("SELECT COUNT(*) n FROM videos WHERE project_id=?", (int(((ctx or {}).get("project") or {}).get("id") or 0),))["n"] + 1
    except Exception:
        num = (SEED.index(idea["title"]) + 1) if idea.get("title") in SEED else rnd.randint(130, 999)
    desc = (f"Every bounce = one note. Can you guess the song? 🎵\n\nSong: {name} – {comp} (public domain).\n"
            "Music and animation made by Melody Bounce.")
    return {"ok": True, "why": [], "title": TITLES[num % len(TITLES)].format(n=num), "description": desc,
            "hashtags": "#shorts #satisfying #music #bouncingball #guessthesong", "voiceover": "",
            "duration": round(total, 2), "song": name, "style": style}


def _draw(cmd, hits, notes, hue, bg, rnd, style, lo, hi, name, comp, end, total, wav, th):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    f_big, f_sm = _font(72), _font(62)
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    light = th["ink"] is not None   # svetlé pozadie: plné farby a tmavý obrys namiesto žiary
    ink, mid = th["ink"] or (0, 0, 0), bg.getpixel((W // 2, H // 2))

    def fadeto(c, k):   # miznutie do farby pozadia, nie do čiernej
        k = max(0, min(1, k))
        return tuple(int(b + (a - b) * k) for a, b in zip(c, mid))
    camy, trail, parts, shards, lasthit = None, [], [], [], -1
    reveal_t = end + .4
    try:
        for fi in range(int(total * FPS)):
            tm = fi / FPS
            bx, by, hi_i = _pos(hits, tm)
            target = by - H * .42
            camy = target if camy is None else camy + (target - camy) * .12
            while lasthit + 1 < len(hits) and hits[lasthit + 1][0] <= tm:
                lasthit += 1
                _, hx, hy = hits[lasthit]
                c = hue(lasthit)
                final = lasthit == len(hits) - 1
                for _ in range(130 if final else 14):
                    a = rnd.uniform(0, 2 * math.pi) if final else rnd.uniform(math.pi, 2 * math.pi)
                    v = rnd.uniform(300, 1500) if final else rnd.uniform(250, 650)
                    parts.append([hx, hy - R, math.cos(a) * v, math.sin(a) * v, .7, c])
                if style == "glass" and not final:
                    for _ in range(9):
                        shards.append([hx + rnd.uniform(-60, 60), hy + R + 10, rnd.uniform(-260, 260), rnd.uniform(-200, 50),
                                       1.0, c, rnd.uniform(8, 18), rnd.uniform(0, 6.28), rnd.uniform(-9, 9)])
            img = bg.copy()
            d = ImageDraw.Draw(img)
            glow = Image.new("RGB", (W // 4, H // 4))
            gd = ImageDraw.Draw(glow)
            for i, (ht, hx, hy) in enumerate(hits):
                sy = hy - camy
                if sy < -80 or sy > H + 80:
                    continue
                age = tm - ht
                final = i == len(hits) - 1
                if age > 1.2 and not final:
                    continue
                if style == "glass" and age >= 0 and not final:
                    continue  # rozbitá kocka
                c = hue(i)
                fl = max(0, 1 - age / .25) if age >= 0 else 0
                fade = 1 if final or age < .4 else max(0, 1 - (age - .4) / .8)
                k = (.8 if light else .45) if age < 0 else 1
                col = fadeto(tuple(int(a + (255 - a) * fl) if age >= 0 else a for a in _rgb(c, k)), fade)
                dy = 8 * fl
                if style == "neon" or final:
                    w2 = 200 if final else 92
                    d.rounded_rectangle([hx - w2, sy + R + dy, hx + w2, sy + R + 26 + dy], radius=12, fill=col, outline=ink if light and fade == 1 else None, width=4)
                elif style == "keys":
                    w2 = 62
                    d.rounded_rectangle([hx - w2, sy + R + dy, hx + w2, sy + R + 30 + dy], radius=6,
                                        fill=tuple(int(v * .35 + 165 * k) for v in col))
                    d.rectangle([hx - w2, sy + R + dy, hx + w2, sy + R + 10 + dy], fill=col)
                elif style == "glass":
                    s2 = 52
                    d.rectangle([hx - s2, sy + R, hx + s2, sy + R + 2 * s2], outline=_rgb(c, .9), width=4,
                                fill=fadeto(_rgb(c), .55) if light else _rgb(c, .25))
                    d.line([hx - s2 + 10, sy + R + 12, hx - s2 + 30, sy + R + 12], fill=(255, 255, 255), width=4)
                else:  # xylo: dĺžka tyčky podľa výšky tónu
                    w2 = 110 - (notes[i][1] - lo) / max(1, hi - lo) * 60
                    d.rounded_rectangle([hx - w2, sy + R + dy, hx + w2, sy + R + 32 + dy], radius=14, fill=col)
                    for sx in (hx - w2 + 16, hx + w2 - 16):
                        d.ellipse([sx - 5, sy + R + 11 + dy, sx + 5, sy + R + 21 + dy], fill=(40, 30, 20))
                if age >= 0 and fl > 0:
                    gd.rounded_rectangle([(hx - 90) / 4, (sy + R - 8) / 4, (hx + 90) / 4, (sy + R + 40) / 4], radius=4, fill=_rgb(c, .9))
            trail.append((bx, by, hi_i))
            trail = trail[-22:]
            for k2, (tx, ty, th_i) in enumerate(trail[:-1]):
                f = (k2 + 1) / len(trail)
                r = R * f * .85
                d.ellipse([tx - r, ty - camy - r, tx + r, ty - camy + r], fill=fadeto(_rgb(hue(th_i)), .6 * f))
            keep = []
            for q in parts:
                q[0] += q[2] / FPS
                q[1] += q[3] / FPS
                q[3] += 1800 / FPS
                q[4] -= 1 / FPS
                if q[4] > 0:
                    keep.append(q)
                    s = 9 * q[4] + 3
                    d.ellipse([q[0] - s, q[1] - camy - s, q[0] + s, q[1] - camy + s], fill=fadeto(_rgb(q[5]), min(1, q[4] * 1.6)))
            parts = keep
            keep = []
            for q in shards:
                q[0] += q[2] / FPS
                q[1] += q[3] / FPS
                q[3] += 2200 / FPS
                q[4] -= .9 / FPS
                q[7] += q[8] / FPS
                if q[4] > 0:
                    keep.append(q)
                    s, a = q[6], q[7]
                    pts = [(q[0] + s * math.cos(a + j * 2.1), q[1] - camy + s * math.sin(a + j * 2.1)) for j in range(3)]
                    d.polygon(pts, fill=fadeto(_rgb(q[5]), .5 + .5 * q[4]))
            shards = keep
            c = hue(hi_i)
            gd.ellipse([(bx - R * 2.2) / 4, (by - camy - R * 2.2) / 4, (bx + R * 2.2) / 4, (by - camy + R * 2.2) / 4], fill=_rgb(c, .8))
            if not light:
                g = glow.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
                img = ImageChops.add(img, g)
            d = ImageDraw.Draw(img)
            cy = by - camy
            d.ellipse([bx - R, cy - R, bx + R, cy + R], fill=th["ball"], outline=(20, 20, 30), width=4)
            d.ellipse([bx - R * .62, cy - R * .72, bx - R * .2, cy - R * .42], fill=(255, 255, 255))
            for sx in (-13, 13):   # tvár
                d.ellipse([bx + sx - 9, cy - 13, bx + sx + 9, cy + 7], fill=(255, 255, 255))
                d.ellipse([bx + sx - 5, cy - 8, bx + sx + 5, cy + 4], fill=(20, 20, 30))
            d.arc([bx - 13, cy + 2, bx + 13, cy + 22], 15, 165, fill=(20, 20, 30), width=4)
            # text len hore (bezpečná zóna mimo tlačidiel YouTube)
            if tm < reveal_t:
                d.text((W / 2, 240), "Guess the song?", font=f_sm, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=ink)
            else:
                d.text((W / 2, 240), name, font=f_sm, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=ink)
                d.text((W / 2, 300), comp, font=_font(34), fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=ink)
            if tm < reveal_t:
                d.text((W / 2, 315), f"{max(0, lasthit + 1)} / {len(hits)}", font=f_big, fill=_rgb(hue(max(0, lasthit))), anchor="mm", stroke_width=6, stroke_fill=ink)
            p.stdin.write(img.tobytes())
    finally:
        p.stdin.close()
        p.wait()
        try:
            wav.unlink()
        except Exception:
            pass
    if p.returncode != 0:
        raise RuntimeError("ffmpeg nezložil video Melody Bounce")
