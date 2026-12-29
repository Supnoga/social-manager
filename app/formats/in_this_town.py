"""Formát „In this town…“ (brainrot Shorts, 21.12.2026).

Claude napíše krátky príbeh (pravidlo mesta, hrdina „except me“, zvrat, pointa) a ku každej vete jeden záber
z pevnej knižnice (miesta, postavy, pohyby, efekty). 3D svet je hotový v in_this_town/engine.js, Claude nič nekreslí,
preto je jedno video lacné (~3 tisíc výstupných tokenov). Hlas je Kokoro zrýchlený 1,3× ako originály."""
import json
import random
import re
from pathlib import Path

from . import finish, render, voice

HERE = Path(__file__).parent / "in_this_town"
SEED = json.loads((HERE / "seed.json").read_text())

LOCS = ["town", "street", "plaza", "landmark", "school", "kitchen", "bedroom", "classroom"]
WHO = ["hero", "mom", "dad", "teacher", "mayor", "friend", "bully", "grandma", "girl", "robot"]
ACTS = ["stand", "walk", "run", "dance", "wave", "point", "lookup", "sit", "sleep", "cheer", "cry", "phone", "fall",
        "float", "shrink", "grow", "shake", "talk", "hold", "angry", "jump"]
FACES = ["happy", "smug", "shock", "sad", "blank", "sleep", "angry"]
CAMS = ["wide", "medium", "close", "low", "high", "orbit", "aerial", "landmark"]
FX = ["confetti", "money", "beam", "papers", "rain", "stars", "shake", "flash", "zzz", "stack"]
PROPS = ["money", "paper_a", "phone", "ball", "pizza", "crown", "trophy", "gift", "coin", "cake", "book", "key"]
LANDMARKS = ["eye_tower", "clock_tower", "statue", "giant_coin", "giant_tree"]

PROMPT = """Write a viral YouTube Short in the "In this town" story format (Roblox-style animated story, fast narrator).
Premise: {idea}
Channel theme: {theme}

Story: "In this town, <strange rule>." opens it. Then something happens to ME because of the rule: I want one concrete thing, the rule blocks me,
I try a clever way around it, it works for a moment, and then the rule itself hits back in a way nobody saw coming.
- Every sentence is caused by the one before ("but", "so", "then", "until"). No list of what everybody in town does: one funny example is enough.
- One main person besides me with a clear wish (my dad, the mayor, the bully), and they change by the end.
- The twist follows from the rule, so a viewer could have guessed it but did not. The last sentence is the joke: new, short, never an explanation or a moral.
- Real things from a kid's life (homework, a dentist, a school bus, a wedding), exact and silly details instead of words like "crazy", "chaos", "insane".
First person (I/me), simple words, sentences of uneven length (4-14 words), 10-14 sentences, 130-165 words total. No emojis, no "Except me." as a line of its own.

For every sentence pick ONE shot from this fixed library (use only these words):
loc: {locs} ("town" = aerial view, "landmark" = close on the town landmark)
cam: {cams} (vary them, use "close" for reactions, "aerial"/"landmark" only with those locs)
cast: 0-3 people [{{"who": one of {who}, "act": one of {acts}, "face": one of {faces}}}], the narrator is "hero"
fx (optional list): {fx}   prop (optional, held by first cast member): {props}
big (optional, max 2 words in caps, only on 2-3 key moments), night (optional true)
crowd_down/crowd_face (optional, street crowd looks down / its face)
landmark for the whole story: one of {landmarks}

Return only JSON:
{{"title": "In this town, <rule>. <my problem in 2-5 words> (max 70 chars, never tells the twist)", "landmark": "...", "description": "1 sentence: who I am and what I want in this story, no question", "sentences": [{{"text": "...", "shot": {{"loc": "...", "cam": "...", "cast": [...], "fx": [], "prop": "", "big": ""}}}}]}}"""


def _theme(project):
    p = project or {}
    return (p.get("niche") or p.get("description") or p.get("name") or "general fun").strip()[:200]


def _clean(st):
    """Opraví, čo AI napíše mimo knižnice (nech sa stránka nezasekne)."""
    loc = st.get("loc") if st.get("loc") in LOCS else "street"
    cam = st.get("cam") if st.get("cam") in CAMS else "medium"
    if cam == "aerial":
        loc = "town"
    if cam == "landmark":
        loc = "landmark"
    cast = []
    for c in (st.get("cast") or [])[:3]:
        if not isinstance(c, dict) or c.get("who") not in WHO or any(x["who"] == c["who"] for x in cast):
            continue
        cast.append({"who": c["who"], "act": c.get("act") if c.get("act") in ACTS else "stand",
                     **({"face": c["face"]} if c.get("face") in FACES else {})})
    out = {"loc": loc, "cam": cam, "cast": cast,
           "fx": [f for f in (st.get("fx") or []) if f in FX][:2]}
    if st.get("prop") in PROPS:
        out["prop"] = st["prop"]
    if st.get("big"):
        out["big"] = str(st["big"]).upper()[:12]
    for k in ("night", "crowd_down"):
        if st.get(k):
            out[k] = True
    if st.get("crowd_face") in FACES:
        out["crowd_face"] = st["crowd_face"]
    return out


def _story(idea, project):
    from .. import ai, story
    txt = idea.get("title") or idea.get("text") or ""
    prompt = PROMPT.format(idea=txt, theme=_theme(project), locs=", ".join(LOCS), cams=", ".join(CAMS),
                           who=", ".join(WHO), acts=", ".join(ACTS), faces=", ".join(FACES), fx=", ".join(FX),
                           props=", ".join(PROPS), landmarks=", ".join(LANDMARKS))
    s = ai.ask(prompt, "brainrot in_this_town", kind="creative", effort="low", model=story.brainrot_model())
    if not isinstance(s, dict) or not s.get("sentences"):
        raise RuntimeError("AI nevrátila príbeh")
    return s


def _times(sentences, words):
    """Začiatok a koniec každej vety podľa časov slov z hlasu."""
    toks = [w for w in words if re.search(r"[A-Za-z0-9]", w["w"])]
    counts = [max(1, len(re.findall(r"[A-Za-z0-9']+", s["text"]))) for s in sentences]
    scale = len(toks) / max(1, sum(counts))
    out, k = [], 0
    for c in counts:
        a = min(len(toks) - 1, round(k * scale))
        k += c
        b = min(len(toks) - 1, max(a, round(k * scale) - 1))
        out.append((toks[a]["s"], toks[b]["e"]))
    return out


def make(idea, out, ctx):
    ctx = ctx or {}
    project = ctx.get("project") or {}
    s = _story(idea, project)
    sents = [x for x in s["sentences"] if isinstance(x, dict) and str(x.get("text", "")).strip()][:20]
    text = " ".join(x["text"].strip() for x in sents)
    out = Path(out)
    vpath, words = voice(text, out.with_suffix(".voice.wav"), ctx.get("voice") or "am_michael", float(ctx.get("tempo") or 1.3))
    if not words:
        return {"ok": False, "why": ["hlas bez časov slov"]}
    tt = _times(sents, words)
    shots = []
    for i, (x, (a, b)) in enumerate(zip(sents, tt)):
        sh = _clean(x.get("shot") or {})
        sh["s"] = 0 if i == 0 else round(a - 0.05, 3)
        shots.append(sh)
    for i in range(len(shots)):
        shots[i]["e"] = shots[i + 1]["s"] if i + 1 < len(shots) else 999
    total = round(words[-1]["e"] + 0.6, 2)
    data = {"words": words, "shots": shots, "T": total,
            "landmark": s.get("landmark") if s.get("landmark") in LANDMARKS else random.choice(LANDMARKS)}
    render(HERE, data, out, total, audio=vpath)
    finish(out, vpath, [x["s"] for x in shots[1:]], seed=hash(text) & 0xffff)
    why = []
    if not 20 <= total <= 95:
        why.append(f"dĺžka {total:.0f} s")
    title = str(s.get("title") or (idea.get("title") or "In this town"))[:95]
    try:
        vpath.unlink()
        Path(str(vpath) + ".words.json").unlink()
    except Exception:
        pass
    return {"ok": not why, "why": why, "title": title,
            "description": str(s.get("description") or "")[:400],
            "hashtags": "#inthistown #animatedstory #funnystory", "voiceover": text}


def ideas(project, n=20):
    """Nové premisy, keď sa minie zásoba (lacný model)."""
    from .. import ai, db
    have = [x["title"] for x in db.q("SELECT title FROM ideas WHERE project_id=? ORDER BY id DESC LIMIT 60", ((project or {}).get("id") or 0,))]
    r = ai.ask(f"Give {n} new, funny, surprising premises for 'In this town' Roblox-style YouTube Shorts. Channel theme: {_theme(project)}. "
               "Each: 'In this town, <strange rule>. <twist about me or my family>.' max 22 words. "
               + ("Do NOT repeat these: " + "; ".join(have) + ". " if have else "") +
               'Return only JSON: {"ideas": ["..."]}', "brainrot in_this_town ideas", kind="cheap", effort="low", use_cache=False)
    return [str(x)[:200] for x in (r or {}).get("ideas", []) if str(x).strip()][:n]
