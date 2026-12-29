"""Formát kvíz s odpočítavaním „Only 1% get all 5 right“ (21.12.2026, Oliver: „jo sprav“).

5 otázok, 3 možnosti, 3 s odpočet, odhalenie správnej. Otázky napíše lacný model (Haiku, ~1 tisíc tokenov na video),
hlas Kokoro (zadarmo), obraz a zvuk skladá prehliadač (js/quiz.js). Téma je v názve nápadu („… Space Quiz“)."""
import base64
import json
import random
import re
import subprocess
import tempfile
import wave
import zlib
from pathlib import Path

from . import _canvas, voice

CD = 3.0
THEMES = ["Space", "Animals", "Human Body", "Geography", "Food", "History", "Science", "Ocean", "Sports", "Inventions",
          "World Records", "Countries", "Dinosaurs", "Movies", "Music", "Money", "Cars", "Weather", "Insects", "General Knowledge"]
# 29.12.2026: bez vymyslených „len 1 % ľudí“ a „len géniovia“ (ošúchané a nepravdivé)
TEMPLATES = ["{t} Quiz: 5 Questions, 3 Seconds Each", "{t} Quiz: Can You Get 5/5?", "{t} Quiz: Every Question Is Harder",
             "3 Seconds Per Question: {t} Quiz", "{t} Quiz: How Far Do You Get?"]
SEED = [TEMPLATES[i % len(TEMPLATES)].format(t=t) for i, t in enumerate(THEMES)]

PROMPT = """Write a 5-question YouTube Shorts quiz. Topic: {topic}. Audience: everyone, family friendly.
Questions get harder; each is short (max 9 words), has exactly 3 short options (max 3 words) and one correct answer.
Facts must be 100% correct and well known. Answer line: max 8 words, says the answer plus a tiny surprising fact.
Return only JSON: {{"questions": [{{"q": "...", "o": ["...", "...", "..."], "a": 0, "ans": "..."}}]}}"""


def ideas(project=None, n=10):
    return [random.choice(TEMPLATES).format(t=random.choice(THEMES)) for _ in range(n)]


# 28.12.2026: medzi otázkové kvízy idú hry bez AI a bez hlasu (Oliver: „veľa sa to opakuje“); poradie určuje id nápadu
MODES = ["cups", "quiz", "flags", "odd"]
EASY = ["USA", "Canada", "Japan", "Brazil", "Italy", "France", "Germany", "UK", "China", "India", "Spain", "Mexico", "Australia", "Switzerland", "South Korea", "Greece", "Türkiye", "Sweden", "Argentina"]
MEDIUM = ["Portugal", "Norway", "Finland", "Denmark", "Poland", "Austria", "Belgium", "Ireland", "Netherlands", "Ukraine", "Egypt", "South Africa", "Vietnam", "Thailand", "Croatia", "Colombia", "Chile", "Cuba", "Jamaica", "Israel", "Saudi Arabia", "Pakistan", "New Zealand", "Iceland", "Morocco", "Nigeria", "Kenya", "Peru"]


def _game(mode, idea, title, n, out):
    """Vlajky, nájdi iného a kde je loptička: všetko kreslí prehliadač (js/brain.js)."""
    data = {"mode": mode, "seed": zlib.crc32(f"{n}|{title}".encode()), "world": n % 6}
    if mode == "flags":
        d = Path(__file__).with_name("flagrace")
        names = [c["name"] for c in json.loads((d / "flags.json").read_text())]
        easy, mid = ([names.index(x) for x in g if x in names] for g in (EASY, MEDIUM))
        hard = [i for i in range(len(names)) if i not in easy and i not in mid]
        data |= {"names": names, "levels": [easy, easy, mid, mid, hard, hard], "atlas": "data:image/jpeg;base64," + base64.b64encode((d / "flags.jpg").read_bytes()).decode()}
    try:
        info = _canvas.render("brain", data, out)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    return {"ok": True, "why": [], "title": info["title"][:95], "description": info["description"], "hashtags": "#quiz #braintest #challenge",
            "voiceover": "", "duration": info["duration"]}


def _topic(title):
    known = next((t for t in sorted(THEMES, key=len, reverse=True) if t.lower() in (title or "").lower()), None)
    if known:   # inak by témou bolo celé „Only Geniuses Pass This Ocean“
        return known
    m = re.search(r"([A-Z][\w ]+?) Quiz", title or "")
    return m.group(1).strip() if m else "General Knowledge"


def _questions(title):
    from .. import ai
    r = ai.ask(PROMPT.format(topic=_topic(title)), "brainrot quiz", kind="cheap", effort="low")
    qs = []
    for q in (r or {}).get("questions", [])[:5]:
        o = [str(x)[:24] for x in (q.get("o") or [])][:3]
        if len(o) == 3 and str(q.get("q", "")).strip() and 0 <= int(q.get("a", -1)) < 3:
            qs.append({"q": str(q["q"]).strip()[:90], "o": o, "a": int(q["a"]), "ans": str(q.get("ans") or o[int(q["a"])]).strip()[:80]})
    if len(qs) < 3:
        raise RuntimeError("AI nevrátila otázky")
    return qs


def _wav(path):
    with wave.open(str(path)) as w:
        return w.getparams(), w.readframes(w.getnframes())


def make(idea, out, ctx=None):
    ctx = ctx or {}
    idea = dict(idea or {})
    title = (idea.get("title") or "").strip() or SEED[0]
    n = int(idea.get("id") or zlib.crc32(title.encode()))
    if MODES[n % 4] != "quiz":
        return _game(MODES[n % 4], idea, title, n, out)
    if re.search(r"only (1%|geniuses)", title, re.I):   # staršie nápady v zásobe
        title = TEMPLATES[n % len(TEMPLATES)].format(t=_topic(title))
    try:
        qs = _questions(title)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    idx, n = n, len(qs)
    lines = [(f"{n} questions, three seconds each, and every one is harder.", .3)]
    for i, q in enumerate(qs):
        lines += [(f"Question {i + 1}. {q['q']}", CD + .25), (q["ans"], .45)]
    lines.append(("How many did you get? Comment your score!", .4))
    with tempfile.TemporaryDirectory() as tmp:
        pcm, params, t, segs = b"", None, .3, []
        for k, (txt, gap) in enumerate(lines):
            p, _ = voice(txt, Path(tmp) / f"{k}.wav", ctx.get("voice") or "am_michael", 1.12)
            params, fr = _wav(p)
            if not pcm:
                pcm = b"\0" * int(params.framerate * .3) * params.nchannels * params.sampwidth
            d = len(fr) / (params.framerate * params.nchannels * params.sampwidth)
            segs.append((t, t + d))
            pcm += fr + b"\0" * (int(params.framerate * gap) * params.nchannels * params.sampwidth)
            t += d + gap
        vpath = Path(tmp) / "voice.wav"
        with wave.open(str(vpath), "wb") as w:
            w.setparams(params)
            w.writeframes(pcm)
        timeline = []
        for i, q in enumerate(qs):
            a, b = segs[1 + 2 * i], segs[2 + 2 * i]
            timeline.append({**q, "qs": a[0], "qe": a[1], "cd0": a[1] + .1, "cd1": a[1] + .1 + CD, "as": b[0]})
        T = round(t + .3, 2)
        raw = Path(tmp) / "raw.mp4"
        try:
            _canvas.render("quiz", {"qs": timeline, "T": T, "end": segs[-1][0], "cd": CD, "theme": _topic(title) + " quiz", "look": idx % 6}, raw)
        except Exception as e:
            return {"ok": False, "why": [str(e)[:300]]}
        r = subprocess.run([_canvas._ffmpeg(), "-v", "error", "-y", "-i", str(raw), "-i", str(vpath), "-filter_complex",
                            "[0:a]volume=0.45[m];[1:a]aresample=48000,volume=1.6[v];[m][v]amix=inputs=2:duration=first:normalize=0,"
                            "loudnorm=I=-11:TP=-1:LRA=9[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", str(out)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            return {"ok": False, "why": ["zvuk: " + r.stderr[-200:]]}
    desc = f"{_topic(title)} quiz: {n} questions, 3 seconds each. How many did you get? Comment your score!"
    return {"ok": True, "why": [], "title": title[:95], "description": desc, "hashtags": f"#quiz #trivia #{re.sub(r'[^a-z]', '', _topic(title).lower())}",
            "voiceover": " ".join(x for x, _ in lines), "duration": T}
