"""Formát kvíz s odpočítavaním „Only 1% get all 5 right“ (21.12.2026, Oliver: „jo sprav“).

5 otázok, 3 možnosti, 3 s odpočet, odhalenie správnej. Otázky napíše lacný model (Haiku, ~1 tisíc tokenov na video),
hlas Kokoro (zadarmo), obraz a zvuk skladá prehliadač (js/quiz.js). Téma je v názve nápadu („… Space Quiz“)."""
import json
import random
import re
import subprocess
import tempfile
import wave
from pathlib import Path

from . import _canvas, voice

CD = 3.0
THEMES = ["Space", "Animals", "Human Body", "Geography", "Food", "History", "Science", "Ocean", "Sports", "Inventions",
          "World Records", "Countries", "Dinosaurs", "Movies", "Music", "Money", "Cars", "Weather", "Insects", "General Knowledge"]
TEMPLATES = ["Only 1% Get All 5 Right: {t} Quiz", "{t} Quiz: Can You Get 5/5?", "Only Geniuses Pass This {t} Quiz",
             "3 Seconds Per Question: {t} Quiz", "Can You Beat This {t} Quiz?"]
SEED = [TEMPLATES[i % len(TEMPLATES)].format(t=t) for i, t in enumerate(THEMES)]

PROMPT = """Write a 5-question YouTube Shorts quiz. Topic: {topic}. Audience: everyone, family friendly.
Questions get harder; each is short (max 9 words), has exactly 3 short options (max 3 words) and one correct answer.
Facts must be 100% correct and well known. Answer line: max 8 words, says the answer plus a tiny surprising fact.
Return only JSON: {{"questions": [{{"q": "...", "o": ["...", "...", "..."], "a": 0, "ans": "..."}}]}}"""


def ideas(project=None, n=10):
    return [random.choice(TEMPLATES).format(t=random.choice(THEMES)) for _ in range(n)]


def _topic(title):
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
    try:
        qs = _questions(title)
    except Exception as e:
        return {"ok": False, "why": [str(e)[:300]]}
    n = len(qs)
    lines = [(f"Only one percent get all {n} right. You have three seconds.", .3)]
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
            _canvas.render("quiz", {"qs": timeline, "T": T, "end": segs[-1][0], "cd": CD, "theme": _topic(title) + " quiz"}, raw)
        except Exception as e:
            return {"ok": False, "why": [str(e)[:300]]}
        r = subprocess.run([_canvas._ffmpeg(), "-v", "error", "-y", "-i", str(raw), "-i", str(vpath), "-filter_complex",
                            "[0:a]volume=0.45[m];[1:a]aresample=48000,volume=1.6[v];[m][v]amix=inputs=2:duration=first:normalize=0,"
                            "loudnorm=I=-11:TP=-1:LRA=9[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", str(out)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            return {"ok": False, "why": ["zvuk: " + r.stderr[-200:]]}
    desc = f"{_topic(title)} quiz: {n} questions, 3 seconds each. How many did you get? Comment your score!"
    return {"ok": True, "why": [], "title": title[:95], "description": desc, "hashtags": "#quiz #trivia #shorts",
            "voiceover": " ".join(x for x, _ in lines), "duration": T}
