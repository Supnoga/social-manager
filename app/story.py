"""Príbehy krátkych videí (29.12.2026, Oliver: „aby videá neboli klišé AI slop, ale fakt dobré príbehy“).

Prečo: rozbor 764 našich Shorts a prepisov najlepších kanálov. Recept zo 6.12. (2 čísla, prirovnania, posledná veta zopakuje prvú,
žiadny zvrat, názov vždy „Vec: tvrdenie s číslom“) robil zo scenárov zoznam faktov podľa jednej šablóny. Scenáre so zvratom mali
v naslepo hodnotenej vzorke 1,4x viac pozretí ako tie bez neho. Navyše tri štvrtiny textov na konci prepisoval najlacnejší model.

Teraz: text píše najlepší model, ale volanie je menšie, lebo pri štýle kino netreba schémy ku scénam (kreslenie ich nepoužíva).
Zapnutie: nastavenie story (predvolene vypnuté, potom ide všetko po starom), model: model_story.
Skúška bez zásahu do výroby: POST /api/story/test/{id dlhého nápadu}. Nové scenáre majú v scripts.post príznak "story".
"""
import json
import re

from fastapi import APIRouter, HTTPException

from . import ai, db, languages

router = APIRouter()
WORDS = (60, 100)          # tvrdé hranice (cieľ v zadaní 70-90 = 24-30 s)
LINKS = {"but", "so", "then", "until", "because", "when", "instead", "yet", "except", "while", "after", "before", "once", "now"}
_STOP = set("a an the of in on at to for and or is are was were be been by with from it its this that they their he his she her as had has have not no".split())

RULES = """HOW A SHORT IS WRITTEN (follow strictly; measured on our own Shorts and on the best storytelling channels):
- ONE story, not a list of facts. Somebody or something wants to do something, a problem gets in the way, they react, that causes the next thing, and it ends somewhere nobody expected.
- Start in the middle of the event, with a person or a well-known thing DOING something (first sentence 8-15 words, understandable to a 12-year-old with no introduction). No greeting, no "Did you know", no "Why ...".
- Every sentence is caused by the one before it. Read the joints aloud: they must be "but", "so", "then", "until", "because". If two sentences could swap places or one could be deleted without loss, the script is a list: rewrite it.
- At least one real turn: the plan works against them, the obvious reason is wrong, or the fix makes it worse.
- Keep the best thing for LAST. The last sentence gives a NEW fact (the ironic result, what they found, what happened to them later). It never repeats or rephrases the first sentence, never sums up, never says a moral.
- For a "how it works" subject, play a small scene of what happens without it: somebody does the ordinary thing, it goes wrong step by step, and the odd detail turns out to be what saves them.
- 70-90 spoken words, 6-8 sentences of natural, uneven length, the way a friend tells it: past or present tense, contractions, plain verbs, "he", "she", "they", "it".
- Numbers only when the number IS the point: at most 2 in the whole script. No comparison to everyday objects unless it is needed to understand.
- At most one question, only if a viewer would really ask it at that moment. "you" only when the viewer's own body or home is in the scene.
- True facts only. Real people by name only if the source names them, otherwise "a guard", "the captain", "two engineers". Never invent a person, a quote, a date or a detail. If a detail is uncertain, leave it out.
- Never write like an AI: no "Here's the thing", "the strange part", "it turns out", "That's why", "quietly", "silently", "not X, but Y" slogans, "still ... today", three-part lists for rhythm, or a clever slogan as the last line."""

EXAMPLES = """TWO EXAMPLES OF THE LEVEL (never reuse these subjects or sentences):
1. "In 1628, all of Stockholm comes to watch the king's new warship leave the harbor. He wants heavy cannons on two decks, but that makes the ship top-heavy. Weeks before, thirty sailors ran from side to side to test it, and it rocked so badly that the admiral told them to stop. Nobody dared to tell the king. So the Vasa sails, a light wind pushes it over, and water pours in through the open cannon hatches. It sinks in sight of the crowd, but the mud keeps it so well that people now buy tickets to see it."
2. "A passenger leans on a plane window and notices a tiny hole in it. It looks like damage, but somebody drilled it on purpose. The window has three layers, and up here the air in the cabin pushes hard against them. The hole lets that pressure slip past the middle layer, so only the outer one carries the load. If the outer one ever cracks, the middle one takes over until the plane lands. And the layer the passenger is leaning on? It isn't holding anything at all."
"""

TITLES = """TITLES: 25-60 characters, name the concrete thing or event, tell what happened but not how it ends. Every title in one batch has a DIFFERENT shape, choose from:
- the event as a headline: "The Warship That Sank Before It Left the Harbor"
- who did what: "Soldiers With Machine Guns Lose to Emus"
- why / how about a visible oddity: "Why Plane Windows Have a Tiny Hole"
- thing, colon, claim (at most ONE per batch): "Vasa: Sunk by Its Own Cannons"
A number only when it is the surprise. Never you/your, secret, actually, really, "!", a question that the picture already answers, or a title that fits any other video too."""

DESCRIPTION = ('"description":"1-2 plain sentences: names, place and year a person would search for, plus one true detail that is NOT said in the video. '
               'No question, no teaser phrase, no link","caption":"the event in max 90 characters, no hashtags","post":{"keywords":["2-4 phrases people type into search"]},'
               '"hashtags":"#a #b #c (3 tags about THIS video\'s subject that people really use, no channel name, no #shorts/#viral)"')


def enabled():
    c = db.get_setting("story", False)
    return bool(c.get("on")) if isinstance(c, dict) else bool(c)


def on(pid=None):
    """Zapnuté a projekt je Xplained kanál (iné projekty majú vlastné pravidlá, preklady a zakázané tvrdenia)."""
    from . import kino
    if not enabled() or not kino.enabled():
        return False
    return pid is None or (db.one("SELECT grp FROM projects WHERE id=?", (pid,)) or {}).get("grp") == "Xplained"


def control(idea):
    """Porovnávacia skupina: story = {"on":true,"control":4} nechá každé štvrté dlhé video (aj s jeho krátkymi) písať po starom."""
    c = db.get_setting("story", False)
    n = int(c.get("control") or 0) if isinstance(c, dict) else 0
    return n > 1 and int(idea.get("parent_id") or idea["id"]) % n == 0


def for_ideas(ids):
    rows = [db.one("SELECT id, project_id, parent_id FROM ideas WHERE id=?", (i,)) for i in ids or []]
    return bool(rows) and all(r and on(r["project_id"]) for r in rows) and not control(rows[0])


def model():
    return db.get_setting("model_story", "") or "claude-opus-5-6"


# ---------- kontrola bez AI ----------
def _w(s):
    return [x for x in re.findall(r"[a-z0-9']+", (s or "").lower())]


def _sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?…])[\"'”’]?\s+", (text or "").strip()) if x.strip()]


def echo(vo):
    """Podiel slov poslednej vety, ktoré boli už v prvej (0-1). Nad polovicu = koniec len opakuje začiatok."""
    s = _sentences(vo)
    if len(s) < 3:
        return 0.0
    a, b = set(_w(s[0])) - _STOP, set(_w(s[-1])) - _STOP
    return round(len(a & b) / max(1, len(b)), 2)


def problems(vo):
    """Čo na scenári nesedí s pravidlami príbehu: [(kľúč, vysvetlenie pre AI)]. Prázdne = v poriadku."""
    from . import recipe
    s, words, out = _sentences(vo), _w(vo), []
    n = len(re.findall(r"\S+", vo or ""))
    if not WORDS[0] <= n <= WORDS[1]:
        out.append(("dĺžka textu", f"it has {n} words, must have 70-90"))
    if s and len(s[0].split()) > 18:
        out.append(("prvá veta", "the first sentence is too long (max 15 words)"))
    if sum(w in LINKS for w in words) < 3:
        out.append(("spojenie viet", "the sentences are separate facts, each one must follow from the one before (but, so, then, until, because)"))
    if not any(w in words for w in ("but", "until", "instead", "except", "yet", "only")):
        out.append(("zvrat", "there is no turn"))
    if echo(vo) >= .5:
        out.append(("koniec", "the last sentence repeats the first one, it must bring a new fact"))
    if len(re.findall(r"\d[\d.,]*", vo or "")) > 4:
        out.append(("čísla", "too many numbers, keep at most 2"))
    if (vo or "").count("?") > 1:
        out.append(("otázky", "more than one question"))
    bad = [b for b in recipe.BANNED + CLICHE if b in (vo or "").lower()]
    if bad:
        out.append(("frázy", "banned phrases: " + ", ".join(bad)))
    return out


CLICHE = ("did you know", "it turns out", "quietly", "silently", "that's why", "the strange part", "little did", "game changer", "the real secret", "nobody talks about")


def bad_title(t):
    t = (t or "").strip()
    w = [x.strip(".,:;!?'\"").lower() for x in t.split()]
    return not 18 <= len(t) <= 66 or "!" in t or any(x in ("you", "your", "you're", "actually", "really", "secret") for x in w)


# ---------- zadania ----------
def _shape(first=""):
    return ('{"plan":"who - wants what - what goes wrong - the turn - the last fact (max 40 words)",' + first
            + '"voiceover":"full spoken text","title":"","hook":"the first sentence",'
            '"scenes":[{"visual":"one sentence of the voice-over as one physical picture: who or what, where, doing what (max 20 words, no text, no charts)"}] (one per sentence, in order),'
            + DESCRIPTION + "}")


def _first():
    from . import content
    return '"test":[1,1,1,1],' + content.FIRST_FRAME + ","


END = ("numbers as digits, no emojis or symbols in the voice-over, full sentences. Before you answer, read every script once more against the rules: delete the "
       "weakest sentence, check that the last one is new, and rewrite what still sounds like a list.")


def teasers_prompt(params):
    """Krátke z dlhého videa. Rovnaké vstupy aj výber nápadov ako content.teasers_prompt, iný spôsob rozprávania."""
    from . import content
    idea = db.one("SELECT * FROM ideas WHERE id=?", (params["idea_id"],))
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (idea["id"],))
    p = content._project(idea["project_id"])
    n = int(params.get("count") or 3)
    done = content._teaser_titles(idea)[-40:]
    picks = params.get("picks") or []
    cand = "" if picks else '"candidates":[{"idea":"","test":[1,1,0,1],"turn":"the turn in max 10 words"}],'
    if picks:
        steps = ("Write exactly these chosen ideas, in this order (keep the idea, give it a new title):\n"
                 + "\n".join(f'{k + 1}. {x["title"]} - {x["claim"]}' + (f' (checked fact you may use: {x["fact"]})' if x.get("fact") else "") for k, x in enumerate(picks)))
    else:
        steps = f"""STEP 1: list {max(8, n + 5)} different candidate ideas from the long video in "candidates" (max 14 words each), prefer events and accidents over explanations, and test each one.
{content.IDEA_TEST}
STEP 2: write the {n} with the most points; among equals take the one with the strongest turn."""
    avoid = ("\nThese Shorts already exist, never reuse their subject or title:\n- " + "\n- ".join(done)) if done else ""
    return f"""Channel: {p['name']}. Below is the script of our long YouTube video "{src['title']}". Write {n} YouTube Shorts, each telling ONE small story from it that stands completely on its own.{avoid}
{steps}
Facts come from the long video. You may add a well-documented fact about the same event only if you are certain of it.
Never mention the long video, never end with a call to action.

{RULES}

{EXAMPLES}

{TITLES}

Also: {END}
Return JSON: {{{cand}"scripts":[{_shape(_first())}]}}
Write in {languages.english(p['source_lang'])}.

LONG VIDEO SCRIPT:
{src['voiceover']}"""


def scripts_prompt(params):
    """Samostatné krátke (nie z dlhého videa)."""
    from . import content
    ideas = [i for i in (db.one("SELECT * FROM ideas WHERE id=?", (i,)) for i in params["idea_ids"]) if i]
    p = content._project(ideas[0]["project_id"])
    items = "\n".join(f'- id {i["id"]}: {i["title"]} | {i["hook"]} | {i["angle"]}' + (f' | first picture: {i["first_frame"]}' if i.get("first_frame") else "")
                      + content._source_text(i) for i in ideas)
    return f"""{content._ctx(p)}
Write a YouTube Short for each of these ideas:
{items}

{RULES}

{EXAMPLES}

{TITLES}

Also: {END}
Return JSON: {{"scripts":[{_shape('"idea_id":0,')}]}}
Write in {languages.english(p['source_lang'])}."""


def _mark(s):
    s["post"] = dict(s["post"] if isinstance(s.get("post"), dict) else {}, story=1)
    s["scenes"] = [x if isinstance(x, dict) else {"visual": str(x)} for x in (s.get("scenes") or [])]
    return s


def polish(scripts):
    """Scenáre, ktoré neprešli kontrolou, dostanú jednu spoločnú opravu (len text, žiadne ďalšie kolo). Horšia oprava sa nepoužije."""
    todo = [(k, problems(s.get("voiceover"))) for k, s in enumerate(scripts)]
    todo = [(k, b) for k, b in todo if b]
    if not todo:
        return scripts
    ask = (RULES + "\n\nRewrite these scripts so that the listed problems are gone. Keep the story and use no new facts.\n"
           + "\n".join(f'{k}. PROBLEMS: {"; ".join(x[1] for x in b)}\nSCRIPT: {scripts[k]["voiceover"]}' for k, b in todo)
           + '\nReturn JSON: {"scripts":[{"n":0,"voiceover":"","scenes":[{"visual":"one physical picture per sentence, max 20 words"}]}]}')
    try:
        data = ai.ask(ask, "story-fix", model=model()) or {}
    except ai.NeedManual:
        return scripts
    except Exception as e:
        print("príbeh: oprava:", e)
        return scripts
    old = dict(todo)
    for x in data.get("scripts") or []:
        try:
            k, vo = int(x.get("n")), str(x.get("voiceover") or "").strip()
        except (TypeError, ValueError):
            continue
        if k in old and vo and len(problems(vo)) < len(old[k]):
            scripts[k]["voiceover"] = vo
            scripts[k]["hook"] = _sentences(vo)[0]
            if x.get("scenes"):
                scripts[k]["scenes"] = x["scenes"]
    return scripts


def write(name, params):
    """Napíše scenáre (teasers | scripts). Vráti dáta v tvare, ktorý ukladá content.*_apply."""
    prompt = (teasers_prompt if name == "teasers" else scripts_prompt)(params)
    data = ai.ask(prompt, "story", model=model()) or {}
    good = [s for s in data.get("scripts") or [] if isinstance(s, dict) and str(s.get("voiceover") or "").strip()]
    if not good:
        raise ai.AIError("Claude nevrátil žiadny príbeh")
    data["scripts"] = [_mark(s) for s in polish(good)]
    return data


def ensure(idea_id):
    """Starší scenár krátkeho videa zo zásoby (ešte nenakreslený) prerozpráva ako príbeh. Nový príbeh sa nemení. Vráti True, keď niečo zmenil."""
    from . import content
    sc = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (idea_id,))
    idea = db.one("SELECT * FROM ideas WHERE id=?", (idea_id,)) or {}
    if not sc or idea.get("format") == "long" or (sc.get("kino") or "").strip():
        return False
    try:
        post = json.loads(sc.get("post") or "{}") or {}
    except ValueError:
        post = {}
    if post.get("story"):
        return False
    p = content._project(idea["project_id"])
    long_ = db.one("SELECT voiceover FROM scripts WHERE idea_id=? AND is_source=1", (idea["parent_id"],)) if idea.get("parent_id") else None
    ask = f"""Retell this YouTube Short as a real story. Same subject; the facts come from the script{' and from the long video it was cut from' if long_ else ''}, nothing invented.
Current title: {sc['title']}
Current script: {sc['voiceover']}

{RULES}

{EXAMPLES}

{TITLES}

Also: {END}
Return JSON: {{"scripts":[{_shape()}]}}
Write in {languages.english(p['source_lang'])}.""" + (f"\n\nLONG VIDEO SCRIPT:\n{long_['voiceover']}" if long_ else "")
    data = ai.ask(ask, "story-retell", model=model()) or {}
    s = next((x for x in data.get("scripts") or [] if isinstance(x, dict)), {})
    vo = str(s.get("voiceover") or "").strip()
    if not vo or len(problems(vo)) > len(problems(sc["voiceover"])):
        return False
    s = _mark(s)
    title = str(s.get("title") or "").strip()
    if bad_title(title) or content.title_seen(title, [r["title"] for r in db.q("SELECT title FROM scripts WHERE project_id=? AND id!=?", (p["id"], sc["id"]))]):
        title = sc["title"]
    db.run("UPDATE scripts SET title=?, voiceover=?, scenes=?, description=?, hashtags=?, caption=?, post=?, voice_path='' WHERE id=?",
           (title, vo, json.dumps(s["scenes"], ensure_ascii=False), s.get("description") or sc["description"], s.get("hashtags") or sc["hashtags"],
            s.get("caption") or sc["caption"], content._post_json(s["post"]), sc["id"]))
    return True


@router.get("/api/story")
def state():
    return {"on": on(), "model": model(), "cfg": db.get_setting("story", False)}


@router.post("/api/story/test/{iid}")
def test(iid: int):
    """Napíše 3 krátke z dlhého videa a nič neuloží. Ukáže text, názov, popis a čo by kontrola vytkla."""
    if not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,)):
        raise HTTPException(404, "Nápad nemá scenár")
    d = write("teasers", {"idea_id": iid, "count": 3, "picks": []})
    return {"candidates": d.get("candidates"), "scripts": [{k: s.get(k) for k in ("plan", "title", "voiceover", "first_frame", "description", "hashtags")}
                                                           | {"words": len(s["voiceover"].split()), "problems": [x[0] for x in problems(s["voiceover"])]} for s in d["scripts"]]}


def brainrot_model():
    """Príbehy Brainrot (In This Town, Nobodunnit): pri zapnutých príbehoch ten istý lepší model, inak bežný."""
    return model() if enabled() else None
