"""Optické ilúzie „Warp Your Eyes“: skladanie jedného videa (beží ako samostatný program v Pythone lokálneho hlasu).

    python illusions_engine.py <úloha.json>

úloha.json: {"idea": {...}, "out": "video.mp4", "ffmpeg": "...", "model": "<priečinok Kokoro>", "venc": [...]}
Všetko sa kreslí kódom (numpy + Pillow), hudba je vlastná syntéza, hlas je lokálny Kokoro. Žiadna AI, žiadne cudzie obrázky.
Bez blikania rýchlejšieho ako 3× za sekundu (epilepsia)."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 44100
CX, CY = 540, 960
WHITE, YELLOW = (255, 255, 255), (255, 214, 10)
FONTS = ["/System/Library/Fonts/Supplemental/Arial Black.ttf", "/Library/Fonts/Arial Black.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
         "C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------- obrázky (kreslené kódom)
SCENES = {
    # obloha (zhora nadol), nebeské teleso, polárna žiara, hviezdy, farby hôr (od najvzdialenejšej), popredie, voda
    "sunset_lake": dict(sky=[(40, 20, 90), (150, 50, 140), (240, 90, 110), (255, 150, 70), (255, 215, 120)], body="sun",
                        aurora=False, stars=True, ridges=[(170, 70, 120), (120, 45, 100), (75, 25, 75), (45, 15, 50)],
                        fg="pines", water=True),
    "night_city": dict(sky=[(8, 10, 40), (20, 30, 90), (60, 50, 140), (150, 80, 150), (255, 140, 120)], body="moon",
                       aurora=False, stars=True, ridges=[(40, 40, 90), (30, 28, 70)], fg="city", water=True),
    "aurora": dict(sky=[(4, 10, 30), (10, 30, 60), (20, 60, 90), (40, 90, 110), (90, 140, 150)], body="moon",
                   aurora=True, stars=True, ridges=[(40, 70, 100), (25, 45, 70), (15, 25, 45)], fg="pines", water=True),
    "desert": dict(sky=[(60, 120, 200), (120, 170, 230), (250, 200, 150), (255, 170, 90), (255, 220, 150)], body="sun",
                   aurora=False, stars=False, ridges=[(220, 130, 80), (200, 100, 60), (160, 70, 45)], fg="cactus", water=False),
    "tropical": dict(sky=[(30, 60, 160), (80, 120, 220), (255, 140, 120), (255, 180, 90), (255, 230, 150)], body="sun",
                     aurora=False, stars=False, ridges=[(80, 90, 160)], fg="palms", water=True),
    "dawn_hills": dict(sky=[(30, 80, 120), (90, 160, 170), (200, 220, 170), (255, 210, 150), (255, 240, 200)], body="sun",
                       aurora=False, stars=False, ridges=[(90, 150, 120), (60, 120, 90), (40, 90, 70), (25, 60, 45)],
                       fg="pines", water=True),
    "galaxy": dict(sky=[(5, 0, 20), (30, 5, 60), (80, 20, 120), (40, 10, 80), (10, 5, 30)], body="planet",
                   aurora=True, stars=True, ridges=[(30, 20, 60), (18, 10, 40)], fg="none", water=False),
    "snow_peaks": dict(sky=[(20, 60, 140), (60, 120, 200), (150, 200, 240), (220, 235, 250), (255, 240, 220)], body="sun",
                       aurora=False, stars=False, ridges=[(230, 235, 245), (170, 190, 220), (100, 130, 170), (50, 70, 100)],
                       fg="pines", water=True),
}


def scene(name, seed):
    p = SCENES[name]
    rng = np.random.default_rng(seed)
    hor = 1130 if p["water"] else 1500
    ys = np.linspace(0, hor, len(p["sky"]))
    sky = np.zeros((H, W, 3), np.float32)
    col = np.arange(H, dtype=np.float32)
    for c in range(3):
        sky[:, :, c] = np.interp(col, ys, [s[c] for s in p["sky"]])[:, None]
    bx, by = int(rng.integers(380, 700)), hor - 80
    if p["body"] == "moon":
        bx, by = int(rng.integers(260, 820)), int(rng.integers(300, 600))
    if p["body"] == "planet":
        bx, by = int(rng.integers(300, 780)), int(rng.integers(500, 800))
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2).astype(np.float32)
    glow = {"sun": (90, 60, 20), "moon": (40, 40, 60), "planet": (60, 30, 90)}[p["body"]]
    sky += (np.clip(1 - d / 700, 0, 1) ** 2)[..., None] * np.array(glow, np.float32)
    if p["aurora"]:
        for k in range(3):
            ph, amp, y0 = rng.uniform(0, 6), rng.uniform(40, 120), rng.uniform(250, 650)
            band = y0 + amp * np.sin(xx / W * np.pi * rng.uniform(1.5, 3.5) + ph)
            a = np.exp(-((yy - band) / 70.0) ** 2) * np.clip((band + 220 - yy) / 220, 0, 1)
            sky += a[..., None] * np.array([(40, 200, 120), (120, 80, 200), (60, 220, 180)][k], np.float32) * .8
    img = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img, "RGBA")
    if p["stars"]:
        for _ in range(260):
            x, y, r = int(rng.integers(0, W)), int(rng.integers(0, 620)), int(rng.choice([1, 1, 2, 2, 3]))
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 240, int(rng.integers(90, 230))))
    if p["body"] == "sun":
        dr.ellipse([bx - 170, by - 170, bx + 170, by + 170], fill=(255, 240, 190))
    elif p["body"] == "moon":
        dr.ellipse([bx - 90, by - 90, bx + 90, by + 90], fill=(245, 240, 220))
        for _ in range(6):
            cx, cy, r = bx + int(rng.integers(-55, 55)), by + int(rng.integers(-55, 55)), int(rng.integers(8, 20))
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(220, 214, 195))
    else:
        dr.ellipse([bx - 160, by - 160, bx + 160, by + 160], fill=(230, 140, 90))
        for k in range(7):
            yb = by - 140 + k * 42
            dr.rectangle([bx - 160, yb, bx + 160, yb + 16], fill=(200, 100, 80, 120))
        dr.ellipse([bx - 300, by - 40, bx + 300, by + 40], outline=(255, 220, 180, 200), width=10)
    if p["body"] != "planet":
        cl = [(255, 180, 190), (255, 200, 160), (220, 220, 240)][int(rng.integers(0, 3))]
        for _ in range(60):
            cy = rng.uniform(380, hor - 160)
            cx, w, h = rng.uniform(-100, W + 100), rng.uniform(120, 380), rng.uniform(14, 34)
            dr.ellipse([cx - w, cy - h, cx + w, cy + h], fill=cl + (int(rng.uniform(50, 130)),))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    dr = ImageDraw.Draw(img, "RGBA")
    n = len(p["ridges"])
    for k, c in enumerate(p["ridges"]):
        base, amp = hor - 230 + k * (180 / max(1, n - 1) if n > 1 else 0), 150 - k * 25
        xs = np.arange(W + 1)
        hgt = np.zeros(W + 1)
        for j, f in enumerate([1.5, 3, 7, 15, 33, 70]):
            hgt += np.sin(xs / W * np.pi * f + rng.uniform(0, 6.28)) * amp / (j + 1) ** (1.1 - k * .1)
        dr.polygon([(0, hor)] + [(int(i), int(base - hgt[i])) for i in xs[::3]] + [(W, hor)], fill=c)
    dark = tuple(int(v * .25) for v in p["ridges"][-1])
    fg = p["fg"]
    if fg == "city":
        x = -10
        while x < W:
            w, h = int(rng.integers(60, 150)), int(rng.integers(150, 620))
            dr.rectangle([x, hor - h, x + w, hor], fill=(12, 12, 30))
            for wy in range(hor - h + 18, hor - 10, 26):
                for wx in range(x + 10, x + w - 12, 22):
                    if rng.random() < .45:
                        dr.rectangle([wx, wy, wx + 10, wy + 14], fill=(255, 215, 120, int(rng.integers(150, 255))))
            x += w + int(rng.integers(2, 14))
    elif fg in ("pines", "cactus", "palms"):
        for side in (0, 1):
            for _ in range(14 if fg == "pines" else 3):
                cx = rng.uniform(-20, 300) if side == 0 else rng.uniform(780, W + 20)
                h, base = rng.uniform(160, 380), hor + rng.uniform(5, 40)
                if fg == "pines":
                    for k in range(9):
                        t = k / 9
                        w, y = h * .28 * (1 - t) + 6, base - h * t
                        dr.polygon([(cx - w, y), (cx + w, y), (cx, y - h * .22)], fill=dark)
                elif fg == "cactus":
                    dr.rounded_rectangle([cx - 22, base - h, cx + 22, base], 22, fill=dark)
                    dr.rounded_rectangle([cx - 80, base - h * .65, cx - 50, base - h * .35], 15, fill=dark)
                    dr.rectangle([cx - 80, base - h * .4, cx - 20, base - h * .35 + 10], fill=dark)
                    dr.rounded_rectangle([cx + 50, base - h * .8, cx + 80, base - h * .5], 15, fill=dark)
                    dr.rectangle([cx + 20, base - h * .55, cx + 80, base - h * .5 + 10], fill=dark)
                else:
                    top = (cx + rng.uniform(-80, 80), base - h * 1.5)
                    dr.line([(cx, base), top], fill=dark, width=18)
                    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                        end = (top[0] + np.cos(a) * 170, top[1] + np.sin(a) * 70 + 40)
                        dr.line([top, end], fill=dark, width=16)
            dr.polygon([(0, hor - 10), (330, hor + 30), (260, hor + 70), (0, hor + 90)] if side == 0 else
                       [(W, hor - 10), (740, hor + 30), (820, hor + 70), (W, hor + 90)], fill=dark)
    a = np.array(img).astype(np.int16)
    if p["water"]:
        top = a[hor - (H - hor):hor][::-1].copy()
        rows = np.arange(H - hor)
        shift = (np.sin(rows * .35) * rows / 60 * 4).astype(int)
        for i in range(len(top)):
            top[i] = np.roll(top[i], shift[i], axis=0)
        k = np.linspace(.75, .45, H - hor)[:, None, None]
        a[hor:] = top * k + np.array([5, 10, 40]) * (1 - k)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        dr = ImageDraw.Draw(img, "RGBA")
        for _ in range(220):
            y = rng.uniform(hor + 5, H)
            w = rng.uniform(10, 90) * (1 + (y - hor) / 500)
            x = bx + rng.normal(0, 90 + (y - hor) * .3)
            dr.line([x - w, y, x + w, y], fill=(255, 220, 150, int(rng.uniform(60, 160))), width=int(rng.choice([2, 3, 4])))
    else:
        g = np.array(img).astype(np.int16)
        sand = np.array(p["ridges"][-1]) * .7
        g[hor:] = sand + rng.normal(0, 6, (H - hor, W, 1))
        img = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    return np.array(img.convert("RGB"))


def shape_mask(kind):
    """Čierna postava (biela na masku) v strede, okolo 600 px."""
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    if kind == "ghost":
        d.ellipse([CX - 230, CY - 420, CX + 230, CY + 40], fill=255)
        d.rectangle([CX - 230, CY - 190, CX + 230, CY + 250], fill=255)
        for k in range(4):
            x0 = CX - 230 + k * 115
            d.ellipse([x0, CY + 190, x0 + 115, CY + 310], fill=255 if k % 2 == 0 else 0)
        for ex in (-90, 90):
            d.ellipse([CX + ex - 45, CY - 220, CX + ex + 45, CY - 110], fill=0)
        d.ellipse([CX - 40, CY - 60, CX + 40, CY + 30], fill=0)
    elif kind == "star":
        pts = [(CX + np.cos(-np.pi / 2 + k * np.pi / 5) * (330 if k % 2 == 0 else 135),
                CY + np.sin(-np.pi / 2 + k * np.pi / 5) * (330 if k % 2 == 0 else 135)) for k in range(10)]
        d.polygon(pts, fill=255)
    elif kind == "heart":
        t = np.linspace(0, 2 * np.pi, 200)
        x = 16 * np.sin(t) ** 3
        y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
        d.polygon([(CX + a * 19, CY - 40 - b * 19) for a, b in zip(x, y)], fill=255)
    elif kind == "moon":
        d.ellipse([CX - 300, CY - 300, CX + 300, CY + 300], fill=255)
        d.ellipse([CX - 160, CY - 360, CX + 400, CY + 200], fill=0)
    elif kind == "cat":
        d.ellipse([CX - 250, CY - 200, CX + 250, CY + 260], fill=255)
        d.polygon([(CX - 250, CY - 40), (CX - 220, CY - 380), (CX - 60, CY - 190)], fill=255)
        d.polygon([(CX + 250, CY - 40), (CX + 220, CY - 380), (CX + 60, CY - 190)], fill=255)
        for ex in (-100, 100):
            d.ellipse([CX + ex - 45, CY - 40, CX + ex + 45, CY + 30], fill=0)
    elif kind == "tree":
        for k in range(4):
            w, y = 320 - k * 60, CY + 220 - k * 170
            d.polygon([(CX - w, y), (CX + w, y), (CX, y - 260)], fill=255)
        d.rectangle([CX - 50, CY + 220, CX + 50, CY + 340], fill=255)
    elif kind == "rocket":
        d.ellipse([CX - 110, CY - 420, CX + 110, CY + 100], fill=255)
        d.rectangle([CX - 110, CY - 160, CX + 110, CY + 220], fill=255)
        d.polygon([(CX - 110, CY + 40), (CX - 260, CY + 300), (CX - 110, CY + 220)], fill=255)
        d.polygon([(CX + 110, CY + 40), (CX + 260, CY + 300), (CX + 110, CY + 220)], fill=255)
        d.ellipse([CX - 55, CY - 180, CX + 55, CY - 70], fill=0)
    elif kind == "skull":
        d.ellipse([CX - 260, CY - 360, CX + 260, CY + 120], fill=255)
        d.rounded_rectangle([CX - 160, CY, CX + 160, CY + 260], 40, fill=255)
        for ex in (-105, 105):
            d.ellipse([CX + ex - 75, CY - 170, CX + ex + 75, CY - 30], fill=0)
        d.polygon([(CX, CY - 10), (CX - 35, CY + 60), (CX + 35, CY + 60)], fill=0)
        for k in range(-2, 3):
            d.rectangle([CX + k * 52 - 8, CY + 150, CX + k * 52 + 8, CY + 260], fill=0)
    return np.array(m.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255


# ---------------------------------------------------------------- titulky, bod, odpočet
def caption(lines, size=84):
    f = font(size)
    im = Image.new("RGBA", (W, size * len(lines) * 13 // 10 + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, (txt, col) in enumerate(lines):
        while d.textlength(txt, font=f) > 960 and size > 40:
            size -= 4
            f = font(size)
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, 20 + i * size * 12 // 10), txt, font=f, fill=col, stroke_width=max(6, size // 10), stroke_fill=(0, 0, 0))
    a = np.array(im)
    ys = np.where(a[..., 3] > 0)[0]
    return a[ys.min():ys.max() + 1]


def paste(fr, rgba, cx, cy):
    h, w = rgba.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    al = rgba[..., 3:4].astype(np.uint16)
    reg = fr[y0:y0 + h, x0:x0 + w]
    reg[:] = ((rgba[..., :3] * al + reg * (255 - al)) // 255).astype(np.uint8)


def overlay(prog=None, cross=False):
    """Červený bod (alebo krížik) a krúžok s časomierou ako jedna RGBA vrstva 200×200."""
    im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    c = 100
    if prog is not None:
        g.ellipse([c - 64, c - 64, c + 64, c + 64], outline=(0, 0, 0, 255), width=16)
        if prog > 0:
            g.arc([c - 64, c - 64, c + 64, c + 64], -90, -90 + 360 * prog, fill=(255, 60, 60, 255), width=12)
    if cross:
        g.rectangle([c - 24, c - 4, c + 24, c + 4], fill=(0, 0, 0, 255))
        g.rectangle([c - 4, c - 24, c + 4, c + 24], fill=(0, 0, 0, 255))
    else:
        g.ellipse([c - 30, c - 30, c + 30, c + 30], fill=(255, 255, 255, 255))
        g.ellipse([c - 22, c - 22, c + 22, c + 22], fill=(235, 20, 30, 255))
    return np.array(im)


# ---------------------------------------------------------------- jednotlivé rodiny ilúzií
def fam_melt(idea, rng):
    motion = idea.get("motion") or rng.choice(["spiral", "spiral_in", "tunnel", "rays"])
    sc = idea.get("scene") or rng.choice(list(SCENES))
    cut = float(idea.get("stare") or rng.choice([22, 24, 27]))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    th, r = np.arctan2(yy - CY, xx - CX), np.hypot(xx - CX, yy - CY)
    arms, lam = int(rng.choice([4, 6, 8])), float(rng.choice([130, 150, 170]))
    if motion in ("spiral", "spiral_in"):
        base = arms * th + 2 * np.pi * r / lam
    elif motion == "tunnel":
        base = 2 * np.pi * np.log1p(r / 40) * 3.2
    else:
        base = 16 * th
    base = base.astype(np.float32)
    sign = -1.0 if motion == "spiral_in" else 1.0
    spd = sign * 2 * np.pi * (0.55 if motion == "rays" else 1.3)
    fade = np.clip(r / 70, 0, 1).astype(np.float32)
    vign = (1 - .35 * np.clip((r - 700) / 500, 0, 1)).astype(np.float32)
    pal = [((18, 6, 40), (255, 255, 255)), ((0, 0, 0), (255, 255, 255)), ((40, 0, 60), (255, 214, 10)),
           ((0, 30, 60), (120, 255, 230))][int(rng.integers(0, 4))]
    c0, c1 = np.array(pal[0], np.float32), np.array(pal[1], np.float32)
    pic = scene(sc, int(rng.integers(0, 10 ** 6)))
    effect = {"spiral": "melting", "tunnel": "melting", "spiral_in": "growing", "rays": "twisting"}[motion]
    word = {"melting": "MELT", "growing": "GROW", "twisting": "TWIST"}[effect]

    def frame(t):
        if t < cut:
            v = np.clip(np.sin(base - spd * t) * 2.5, -1, 1) * fade * .5 + .5
            return ((c0 + (c1 - c0) * v[..., None]) * vign[..., None]).astype(np.uint8)
        return pic.copy()
    return dict(frame=frame, cut=cut, T=cut + 11.4, prog=True, cross=False,
                caps_pre=[[("STARE AT", WHITE), ("THE RED DOT", YELLOW)], [("DON'T BLINK", WHITE)],
                          [("YOUR BRAIN IS", WHITE), ("ADAPTING", YELLOW)], [("ALMOST THERE", WHITE)]],
                caps_post=[[("NOW LOOK", WHITE), ("AT THIS PICTURE", YELLOW)], [(f"IT'S {effect.upper()}?!", YELLOW), ("IT'S NOT MOVING", WHITE)],
                           [("THAT'S YOUR BRAIN", WHITE), ("WATCH AGAIN", YELLOW)]],
                voice_pre=["Stare at the red dot. Don't look away.", "Keep staring. Don't blink.", "Your brain is adapting right now.",
                           "Almost there. Don't move your eyes."],
                voice_post=["Now look at this picture.", f"It's {effect}, right? This picture is not moving at all.", "That's your brain. Watch again."],
                word=word)


def fam_colors(idea, rng):
    mode = idea.get("mode") or rng.choice(["photo", "photo", "tint"])
    cut = float(idea.get("stare") or 20)
    if mode == "photo":
        sc = idea.get("scene") or rng.choice(list(SCENES))
        pic = scene(sc, int(rng.integers(0, 10 ** 6))).astype(np.int16)
        lum = (pic @ np.array([.3, .59, .11])).astype(np.float32)
        # obrátené farby so zachovaným jasom: afterimage dá pôvodné farby na sivom obrázku
        neg = np.clip(lum[..., None] + (lum[..., None] - pic) * 1.15, 0, 255).astype(np.uint8)
        gray = np.repeat(lum[..., None], 3, 2).astype(np.uint8)
        pre, post, word = neg, gray, "COLOR"
        cp = [[("STARE AT", WHITE), ("THE RED DOT", YELLOW)], [("DON'T MOVE", WHITE), ("YOUR EYES", YELLOW)], [("ALMOST THERE", WHITE)]]
        po = [[("IT'S BLACK", WHITE), ("AND WHITE", YELLOW)], [("BUT YOU SEE", WHITE), ("COLORS?!", YELLOW)], [("WATCH AGAIN", YELLOW)]]
        vp = ["Stare at the red dot for twenty seconds.", "Don't move your eyes.", "Almost there."]
        vo = ["This picture is black and white.", "But you see colors, right? They don't exist.", "Your brain made them. Watch again."]
    else:
        names = {"GREEN": (230, 40, 200), "BLUE": (255, 170, 0), "RED": (0, 200, 190), "YELLOW": (90, 60, 255), "PINK": (40, 220, 60)}
        word = idea.get("color") or rng.choice(list(names))
        c = np.array(names[word], np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        rad = np.clip(np.hypot(xx - CX, yy - CY) / 1100, 0, 1)[..., None]
        pre = (c * (1 - .25 * rad)).astype(np.uint8)
        sc = rng.choice(["snow_peaks", "dawn_hills", "desert"])
        pic = scene(sc, int(rng.integers(0, 10 ** 6))).astype(np.float32)
        lum = pic @ np.array([.3, .59, .11], np.float32)
        post = np.clip(np.repeat(lum[..., None], 3, 2) * .55 + 110, 0, 255).astype(np.uint8)
        cp = [[("STARE AT", WHITE), ("THE RED DOT", YELLOW)], [("DON'T BLINK", WHITE)], [("ALMOST THERE", WHITE)]]
        po = [[("EVERYTHING", WHITE), (f"IS {word}?!", YELLOW)], [("IT'S GRAY", WHITE), ("I PROMISE", YELLOW)], [("WATCH AGAIN", YELLOW)]]
        vp = ["Stare at the red dot. Don't look away.", "Keep staring. Don't blink.", "Almost there."]
        vo = [f"Now everything looks {word.lower()}, right?", "This picture is just gray. Your eyes are tired of the color.", "Watch again."]

    def frame(t):
        return (pre if t < cut else post).copy()
    return dict(frame=frame, cut=cut, T=cut + 10.4, prog=True, cross=False, caps_pre=cp, caps_post=po, voice_pre=vp, voice_post=vo, word=word)


def fam_ghost(idea, rng):
    kind = idea.get("shape") or rng.choice(["ghost", "star", "heart", "moon", "cat", "tree", "rocket", "skull"])
    cut = float(idea.get("stare") or 20)
    m = shape_mask(kind)[..., None]
    bgc = np.array([(255, 214, 10), (255, 120, 40), (90, 220, 255), (255, 255, 255)][int(rng.integers(0, 4))], np.float32)
    pre = (bgc * (1 - m) + np.array([10, 5, 20], np.float32) * m).astype(np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wall = 150 + 6 * np.sin(xx / 37) * np.sin(yy / 53) + np.random.default_rng(1).normal(0, 3, (H, W)).astype(np.float32)
    post = np.repeat(np.clip(wall, 0, 255)[..., None], 3, 2).astype(np.uint8)
    name = {"tree": "Christmas tree", "skull": "skull"}.get(kind, kind)
    word = kind.upper()

    def frame(t):
        return (pre if t < cut else post).copy()
    return dict(frame=frame, cut=cut, T=cut + 10.4, prog=True, cross=False,
                caps_pre=[[("STARE AT", WHITE), ("THE RED DOT", YELLOW)], [("DON'T BLINK", WHITE)], [("ALMOST THERE", WHITE)]],
                caps_post=[[("KEEP LOOKING", WHITE), ("AT THE DOT", YELLOW)], [("DO YOU SEE", WHITE), (f"THE {word}?", YELLOW)], [("WATCH AGAIN", YELLOW)]],
                voice_pre=["Stare at the red dot for twenty seconds.", "Keep staring. Don't blink.", "Almost there."],
                voice_post=["Keep looking at the dot.", f"Do you see a glowing {name} on the wall?", "It isn't there. Watch again."], word=word)


def fam_vanish(idea, rng):
    cut = float(idea.get("stare") or 22)
    small = np.full((H // 8, W // 8, 3), 200, np.float32)
    yy, xx = np.mgrid[0:H // 8, 0:W // 8].astype(np.float32)
    cols = [(255, 150, 190), (150, 200, 255), (190, 255, 170), (255, 220, 140), (200, 170, 255)]
    bg = np.array(cols[int(rng.integers(0, 5))], np.float32) * .25 + 150
    small[:] = bg
    for _ in range(int(rng.integers(7, 12))):
        x, y, s = rng.uniform(10, W // 8 - 10), rng.uniform(15, H // 8 - 15), rng.uniform(10, 22)
        if abs(x - CX / 8) < 12 and abs(y - CY / 8) < 12:
            continue
        a = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))[..., None]
        small = small * (1 - a * .8) + np.array(cols[int(rng.integers(0, 5))], np.float32) * a * .8
    pre = np.array(Image.fromarray(np.clip(small, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC))

    def frame(t):
        return pre.copy()
    return dict(frame=frame, cut=cut, T=cut + 8.4, prog=True, cross=False, hard_cut=False,
                caps_pre=[[("STARE AT", WHITE), ("THE RED DOT", YELLOW)], [("THE COLORS", WHITE), ("WILL VANISH", YELLOW)],
                          [("KEEP STARING", WHITE)], [("ALMOST GONE", WHITE)]],
                caps_post=[[("DID THEY", WHITE), ("DISAPPEAR?", YELLOW)], [("MOVE YOUR EYES", WHITE)], [("WATCH AGAIN", YELLOW)]],
                voice_pre=["Stare at the red dot. Don't move your eyes.", "Watch the colors around it.", "They are slowly fading away.",
                           "Keep staring. Almost gone."],
                voice_post=["Did the colors disappear?", "Now move your eyes. They are back.", "Watch again."], word="VANISH")


def fam_lilac(idea, rng):
    cut = float(idea.get("stare") or 20)
    pairs = [((255, 120, 220), "GREEN"), ((120, 160, 255), "YELLOW"), ((255, 170, 60), "BLUE"), ((80, 220, 120), "PINK")]
    want = idea.get("color")
    col, word = next((x for x in pairs if x[1] == want), pairs[int(rng.integers(0, 4))])
    bgv = 190
    dots = []
    for k in range(12):
        a = 2 * np.pi * k / 12
        x, y = CX + np.cos(a) * 360, CY + np.sin(a) * 360
        im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([60, 60, 160, 160], fill=col + (255,))
        dots.append((np.array(im.filter(ImageFilter.GaussianBlur(18))), x, y))
    base = np.full((H, W, 3), bgv, np.uint8)
    per = 1.2

    def frame(t):
        fr = base.copy()
        miss = int((t % per) / per * 12)
        for k, (im, x, y) in enumerate(dots):
            if k != miss:
                paste(fr, im, x, y)
        return fr
    return dict(frame=frame, cut=cut, T=cut + 8.4, prog=False, cross=True, hard_cut=False,
                caps_pre=[[("STARE AT", WHITE), ("THE CROSS", YELLOW)], [("WATCH THE DOTS", WHITE)], [("KEEP STARING", WHITE)]],
                caps_post=[[(f"A {word} DOT?!", YELLOW)], [("THE OTHERS", WHITE), ("ARE GONE?", YELLOW)], [("WATCH AGAIN", YELLOW)]],
                voice_pre=["Stare at the black cross in the middle.", "Don't follow the gap. Just keep staring.", "Wait for it."],
                voice_post=[f"Do you see a {word.lower()} dot running around?", "And the other dots disappeared?", "They are all still there. Watch again."],
                word=word)


FAMILIES = {"melt": fam_melt, "colors": fam_colors, "ghost": fam_ghost, "vanish": fam_vanish, "lilac": fam_lilac}


# ---------------------------------------------------------------- hlas
def voice(model, lines, vname):
    """lines: [(text, čas)] -> (stopa SR, slová)"""
    from kokoro_onnx import Kokoro
    k = Kokoro(str(Path(model) / "kokoro-v1.0.onnx"), str(Path(model) / "voices-v1.0.bin"))
    clips = []
    for text, t0 in lines:
        a, sr = k.create(text, voice=vname, speed=1.0, lang="en-us")
        a = np.asarray(a, np.float32)
        nz = np.where(np.abs(a) > .01)[0]
        if len(nz):
            a = a[max(0, nz[0] - 200):nz[-1] + 400]
        a = np.interp(np.arange(0, len(a) - 1, 1.08 * sr / SR), np.arange(len(a)), a).astype(np.float32)  # 1,08× rýchlejšie
        clips.append((t0, a))
    return clips


# ---------------------------------------------------------------- hudba a zvuky (vlastná syntéza)
def smooth(x, n):
    k = np.exp(-np.arange(int(n * 5)) / n)
    k /= k.sum()
    L = len(x) + len(k)
    f = 1 << (L - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, f) * np.fft.rfft(k, f), f)[:len(x)]


def music(T, cut, voice_track, rng, hard_cut=True):
    N = int(T * SR)
    t = np.arange(N) / SR
    mus, fx = np.zeros(N), np.zeros(N)

    def add(d, s, t0):
        i = int(max(0, t0) * SR)
        j = min(len(d), i + len(s))
        if j > i:
            d[i:j] += s[:j - i]

    def env(a, b, fi=.5, fo=.5):
        return ((t >= a) & (t < b)) * np.clip((t - a) / fi, 0, 1) * np.clip((b - t) / fo, 0, 1)
    root = float(rng.choice([73.42, 82.41, 87.31, 98.0, 110.0]))  # D, E, F, G, A
    minor = [1, 1.189, 1.335, 1.498, 1.782, 2.0]
    pad = sum(np.sin(2 * np.pi * root * m * t + np.sin(2 * np.pi * .11 * t) * .8) / (1 + root * m / 200) for m in (1, 1.498, 2, 2.378, 3))
    pad *= .75 + .25 * np.sin(2 * np.pi * .5 * t)
    mus += pad * .22 * env(0, cut, .05, .05)
    bpm = float(rng.choice([92, 100, 108]))
    beat = 60 / bpm
    pat = [[0, 2, 4, 5, 4, 2, 0, 1], [0, 3, 4, 2, 5, 4, 3, 1], [0, 4, 2, 5, 3, 4, 1, 2]][int(rng.integers(0, 3))]
    k, tt = 0, 0.0
    while tt < cut - .1:
        f = root * 4 * minor[pat[k % 8]] * (2 if tt > cut - 8 else 1)
        x = np.arange(int(.28 * SR)) / SR
        add(mus, (np.sin(2 * np.pi * f * x) + .3 * np.sin(4 * np.pi * f * x)) * np.exp(-x * 9) * .16, tt)
        if k % 2 == 0:
            y = np.arange(int(.25 * SR)) / SR
            add(mus, np.sin(2 * np.pi * (55 + 60 * np.exp(-y * 30)) * y) * np.exp(-y * 14) * .5, tt)
        k += 1
        tt += beat / 2
    for s in range(1, int(cut)):
        x = np.arange(int(.04 * SR)) / SR
        add(fx, np.sin(2 * np.pi * 2000 * x) * np.exp(-x * 120) * (.25 if s < cut - 3 else .5), s)
    a = max(0, cut - 7)
    m = (t >= a) & (t < cut)
    q = ((t[m] - a) / (cut - a)) ** 2
    n0 = rng.normal(0, 1, m.sum())
    fx[m] += (smooth(n0, 20) * (1 - q) + smooth(n0, 1.5) * q) * q * 1.2 + np.sin(2 * np.pi * (200 * (t[m] - a) + 60 * (t[m] - a) ** 2)) * q * .12
    x = np.arange(int(2.5 * SR)) / SR
    if hard_cut:
        add(fx, np.sin(2 * np.pi * (40 + 50 * np.exp(-x * 6)) * x) * np.exp(-x * 2.2) * 1.1, cut)
    add(fx, smooth(rng.normal(0, 1, len(x)), 3) * np.exp(-x * 5) * .5, cut)
    for j in range(14):
        f = root * 16 * 2 ** (rng.integers(0, 12) / 12)
        y = np.arange(int(1.2 * SR)) / SR
        add(fx, np.sin(2 * np.pi * f * y) * np.exp(-y * 4) * .08, cut + .15 + j * .09)
    sh = sum(np.sin(2 * np.pi * root * 4 * m * t + 2 * np.sin(2 * np.pi * .3 * t)) for m in (1, 1.26, 1.498, 2))
    mus += sh * .07 * env(cut, T, 1.0, .3) + pad * .10 * env(cut + 1, T, 2.0, .3)
    v = voice_track
    duck = 1 - .45 * np.clip(smooth(np.abs(v) * 6, 400), 0, 1)
    mix = v * 1.6 + mus * duck * .55 + fx * .6
    return np.tanh(mix / (np.percentile(np.abs(mix), 99.9) + 1e-9) * 1.5) * .85


# ---------------------------------------------------------------- celé video
def render(job):
    idea = job.get("idea") or {}
    rng = np.random.default_rng(int(idea.get("seed") or np.random.SeedSequence().entropy % 10 ** 9))
    fam = idea.get("family") or "melt"
    spec = FAMILIES[fam](idea, rng)
    cut, T = spec["cut"], spec["T"]
    # časy viet: pred strihom rovnomerne, odpočet 3-2-1, po strihu 0,25 s / 3,2 s / koniec
    pre = spec["voice_pre"]
    lines = [(s, .15 + i * (cut - 4.5) / len(pre)) for i, s in enumerate(pre)]
    lines += [("Three.", cut - 3), ("Two.", cut - 2), ("One.", cut - 1)]
    po = spec["voice_post"]
    lines += [(po[0], cut + .25), (po[1], cut + 3.2), (po[2], T - 2.8)]
    clips = voice(job["model"], lines, idea.get("voice") or "am_michael")
    N = int(T * SR)
    vt = np.zeros(N)
    for t0, a in clips:
        i = int(t0 * SR)
        vt[i:i + len(a)] += a[:max(0, N - i)]
    mix = music(T, cut, vt, rng, spec.get("hard_cut", True))
    tmp = Path(tempfile.mkdtemp(prefix="iluzia-"))
    wav = tmp / "mix.wav"
    import wave
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    # titulky: pred strihom rovnomerne s hlasom, po strihu podľa viet
    cp = [caption(c) for c in spec["caps_pre"]]
    caps = [(i * (cut - 4.5) / len(cp), (i + 1) * (cut - 4.5) / len(cp) - .05, c, 420) for i, c in enumerate(cp)]
    cpo = [caption(c) for c in spec["caps_post"]]
    caps += [(cut, cut + 3.1, cpo[0], 400), (cut + 3.2, T - 2.9, cpo[1], 400), (T - 2.8, T + 1, cpo[2], 400)]
    nums = {n: caption([(str(n), WHITE)], 110) for n in range(0, int(cut) + 2)}
    ov = {}
    venc = job.get("venc") or ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]
    silent = tmp / "v.mp4"
    p = subprocess.Popen([job["ffmpeg"], "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", *venc, "-pix_fmt", "yuv420p", str(silent)], stdin=subprocess.PIPE)
    for i in range(int(T * FPS)):
        t = i / FPS
        fr = spec["frame"](t)
        if t < cut:
            key = round(t / cut * 120) if spec["prog"] else -1
            if key not in ov:
                ov[key] = overlay(key / 120 if spec["prog"] else None, spec["cross"])
            paste(fr, ov[key], CX, CY)
            if spec["prog"]:
                paste(fr, nums[int(np.ceil(cut - t))], CX, CY + 170)
        else:
            if "post_ov" not in ov:
                ov["post_ov"] = overlay(None, spec["cross"])
            paste(fr, ov["post_ov"], CX, CY)
        for a, b, img, cy in caps:
            if a <= t < b:
                paste(fr, img, W / 2, cy)
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg obraz zlyhal")
    r = subprocess.run([job["ffmpeg"], "-y", "-loglevel", "error", "-i", str(silent), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-af", "acompressor=threshold=0.05:ratio=4:attack=5:release=120:makeup=8,alimiter=limit=0.78:level=false",
                        "-ar", "44100", "-shortest", "-movflags", "+faststart", job["out"]], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg zvuk: " + r.stderr[-300:])
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    return {"duration": round(T, 2), "family": fam, "word": spec["word"], "lines": [x for x, _ in lines]}


if __name__ == "__main__":
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    try:
        os.nice(10)   # nebrzdí ostatnú výrobu na Macu
    except Exception:
        pass
    print("RESULT " + json.dumps(render(job)))
