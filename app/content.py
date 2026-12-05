"""Vymýšľač obsahu: stratégia -> nápady -> scenáre -> lokalizácia do jazykov.

Každá úloha má 2 časti: vytvorenie promptu a uloženie výsledku. Vďaka tomu funguje aj
"ručný režim" (skopíruješ prompt do claude.ai a vložíš odpoveď späť), ak by CLI nebežalo.
"""
import json

from . import ai, db, languages


def _project(pid):
    p = db.one("SELECT * FROM projects WHERE id=?", (pid,))
    if not p:
        raise ai.AIError("Projekt neexistuje")
    p["languages"] = json.loads(p["languages"] or "[]")
    return p


def _ctx(p):
    """Krátky kontext projektu - posiela sa v každej požiadavke, preto je stručný (šetrí tokeny)."""
    parts = [f"Project: {p['name']}"]
    if p.get("design_summary"):
        parts.append(f"Brand/design guide: {p['design_summary']}")
    if p.get("sources_summary"):
        parts.append(f"Facts from project sources (use them, don't invent facts): {p['sources_summary']}")
    if p["strategy_short"]:
        parts.append(f"Strategy: {p['strategy_short']}")
    else:
        for k in ("description", "audience", "tone", "goals"):
            if p[k]:
                parts.append(f"{k.capitalize()}: {p[k][:400]}")
    from . import inspire
    if inspire.banned_ctx(p):
        parts.append(inspire.banned_ctx(p))
    parts.append(f"Source language: {languages.english(p['source_lang'])}")
    return "\n".join(parts)


# ---------- 1. STRATÉGIA ----------
def strategy_prompt(params):
    p = _project(params["project_id"])
    return f"""Create a sharp short-form video content strategy (TikTok, Reels, Shorts, Facebook) for this project.
Name: {p['name']}
About: {p['description']}
Target audience: {p['audience']}
Tone/brand voice: {p['tone']}
Goals: {p['goals']}
Markets: {', '.join(languages.english(l) for l in p['languages'])}
{('Facts from project sources: ' + p['sources_summary']) if p.get('sources_summary') else ''}
Think like a top creator-strategist: specific audience pains/desires, what makes people stop scrolling, save, share and follow.
Return JSON:
{{"positioning":"1-2 sentences","audience":[{{"persona":"","pains":"","desires":""}}] (2-3),
"pillars":[{{"name":"","why":"","examples":["",""]}}] (4-6),
"hooks":["proven hook patterns adapted to this niche"] (8),
"formats":[{{"name":"","structure":""}}] (4-5),
"cadence":"recommended posting frequency per platform",
"do":[""],"dont":[""],
"summary":"max 450 characters, dense English summary of the strategy used as context for future prompts"}}
Write all values in {languages.english(p['source_lang'])} except "summary" (English)."""


def strategy_apply(params, data):
    db.run("UPDATE projects SET strategy=?, strategy_short=? WHERE id=?",
           (json.dumps(data, ensure_ascii=False), (data.get("summary") or "")[:600], params["project_id"]))
    return data


# ---------- 2. NÁPADY ----------
def ideas_prompt(params):
    p = _project(params["project_id"])
    n = max(1, min(int(params.get("count", 10)), 30))
    prev = db.q("SELECT title FROM ideas WHERE project_id=? ORDER BY id DESC LIMIT 60", (p["id"],))
    prev_txt = "; ".join(r["title"][:60] for r in prev)
    pillars = ""
    if p["strategy"]:
        try:
            pillars = ", ".join(x["name"] for x in json.loads(p["strategy"]).get("pillars", []))
        except Exception:
            pass
    focus = params.get("focus", "").strip()
    fmt = params.get("format", "short")
    from . import inspire
    tpl = inspire.templates_prompt(p["id"], 6)
    qs = inspire.questions(p["id"], p["source_lang"], 5)
    qtxt = ("Real questions people ask (great topics): " + "; ".join(q["text"][:90] for q in qs)) if qs else ""
    from . import radar
    try:
        prv = radar.proven_prompt(p["id"], fmt)
    except Exception:
        prv = ""
    win = ""
    if fmt == "short":
        try:
            from . import stats
            gw = stats.group_winners(p["id"])
        except Exception:
            gw = ""
        win = ("WHAT WINS ON OUR CHANNELS (follow strictly): Shorts about one concrete, physical thing the viewer can picture at once, tied to a famous name "
               "(a known athlete, car, plane, ship, train, animal, city, brand) and one surprising number, go 10x further than abstract topics. "
               "If this channel's subject is abstract (money, software, AI, law), tell it through an object you can hold or see: a coin, a vault, "
               "a cash machine, a receipt, a chip, a robot arm, a cable. Never a topic that needs a diagram to understand."
               + (("\nOur best Shorts of the last 14 days across all our channels (title, views): " + gw
                   + ". Make close relatives and follow-ups of these for THIS channel's subject (same kind of object, name or question), never a copy.") if gw else ""))
    return f"""{_ctx(p)}
{tpl}
{qtxt}
{prv}
{win}
Pillars: {pillars or 'choose yourself'}
{('Focus for this batch: ' + focus) if focus else ''}
{('Our real results so far (build on what worked, avoid what flopped): ' + p['learnings']) if p.get('learnings') else ''}
Video format: {'short vertical 20-60s' if fmt == 'short' else 'long-form 5-12 min YouTube'}
Already used (do NOT repeat or paraphrase): {prev_txt or 'none'}

Brainstorm 3x more ideas than needed internally, then return only the {n} strongest.
Each must have a scroll-stopping hook for the first 2 seconds, a clear payoff, and work in any European country (avoid local-only references unless focus asks).
Score 1-10 = realistic viral/save/share potential, be strict.
Return JSON: {{"ideas":[{{"title":"","hook":"exact first sentence spoken","angle":"what makes it unique","pillar":"","template":"format key","why":"why it performs","score":7}}]}}
Write in {languages.english(p['source_lang'])}."""


def ideas_apply(params, data):
    pid = params["project_id"]
    fmt = params.get("format", "short")
    out = []
    for i in data.get("ideas", []):
        iid = db.run("INSERT INTO ideas(project_id,title,hook,angle,pillar,format,why,score,template) VALUES(?,?,?,?,?,?,?,?,?)",
                     (pid, i.get("title", "")[:300], i.get("hook", ""), i.get("angle", ""), i.get("pillar", ""),
                      fmt, i.get("why", ""), int(i.get("score") or 0), _tpl(i.get("template"))))
        out.append(iid)
    return {"created": len(out)}


def _cta_rule(p):
    """Výzva na konci podľa sietí projektu: na YouTube sa odoberá (subscribe), inde sleduje (follow)."""
    try:
        pl = json.loads(p.get("platforms") or "[]")
    except Exception:
        pl = []
    if pl == ["youtube"]:
        return "This project is published only on YouTube: the call to action must say \"subscribe\" (never \"follow\")."
    if "youtube" in pl:
        return "Published on several networks: use a neutral call to action (save, comment, more videos on the channel), not \"follow\" or \"subscribe\"."
    return ""


def _tpl(k):
    from . import inspire
    k = str(k or "").strip().lower()
    return k if k in inspire.FMT else ""


def _post_json(post):
    """Podklady k popisku (háčik je v caption): body, question, save, keywords."""
    if not isinstance(post, dict):
        return ""
    keep = {k: post[k] for k in ("body", "question", "save") if isinstance(post.get(k), str) and post[k].strip()}
    kw = post.get("keywords")
    if isinstance(kw, list):
        keep["keywords"] = [str(x).strip() for x in kw if str(x).strip()][:5]
    return json.dumps(keep, ensure_ascii=False) if keep else ""


WRITING = (
    "WRITING (rules taken from 21 Shorts and 8 long videos of the top explainer channels, follow strictly):\n"
    "- First sentence = a finished fact, picture or event, never a setup ('We're running out of water.', 'Ten tonnes rest on a spot the size of a coin.').\n"
    "- Give the answer fast: in a Short within the first 2-3 sentences, in a long video within 60 s. Never postpone it and never announce that you will "
    "answer later ('we will answer it at the end', 'keep that in your pocket', 'hold that thought' are banned).\n"
    "- Flowing natural sentences of 12-20 words on average; a very short sentence only as a punch, at most 1 in 6 sentences. Never chains of fragments "
    "('Same hours. Same sweat. Very different dinners.').\n"
    "- Speak like a person: always use contractions (it's, that's, don't, can't, here's, let's), never 'it is', 'let us', 'do not'.\n"
    "- Few questions: a Short has at most 1, a long video about 1 every 4-5 minutes. Twists come with a plain 'But...' sentence that states the surprising fact.\n"
    "- Comparisons sit inside the sentence, never announced: '78 tons. That's as much as a Boeing 737 on takeoff.' 4-5 numbers per minute, each turned into "
    "a human scale (per person, per day, as big as...).\n"
    "- Real people, real places, real dates, or the viewer as the character ('Your phone...'). Never invent named characters (no 'Meet Lena').\n"
    "- A little personality: one dry, translatable joke or personal remark per minute is welcome (no puns, no wordplay).\n"
    "- Banned template phrases: 'Here is', 'Here's the thing', 'Imagine', 'Most of us picture', 'But that is not what happens', 'Let us do the math', "
    "'So, in one sentence', 'Tell us in the comments', 'Next in this series', 'Now here is a small question'. Every script must sound different from the last.\n"
    "- Long videos: 3-5 parts announced with a count ('It comes down to three things... That's number one.'), each part ends on a new fact, not a summary.\n"
    "- News-like topics (aviation, military, energy, money, countries): start with the concrete event, date or number, more numbers, almost no questions. "
    "Machines, digital, inventions: start with 'This is X' or a real everyday situation. Physics and nature: start with the myth or the puzzle everyone gets wrong.\n"
    "- Titles: one plain sentence that is a paradox, stakes or a promise, no colon pattern 'Keyword: explanation' "
    "(good: 'The Tires That Won't Crush You', 'Airbnb Almost Died Until Cereal Paid the Rent'). "
    "SHORTS TITLES (our own numbers: short titles get twice the views): at most 40 characters, built on the concrete thing or famous name plus "
    "a number when there is one ('Bolt Won With Only 41 Steps', 'One Ship Does the Work of 1,500 Jets', 'A Steel Nail Sinks, a Ship Floats'); "
    "never start with Why, How or What, never a riddle that hides the subject ('Two Dots Can Rebuild a Whole Line' is bad).\n")


# ---------- 3. SCENÁRE (dávkovo viac nápadov naraz) ----------
def scripts_prompt(params):
    ideas = [db.one("SELECT * FROM ideas WHERE id=?", (i,)) for i in params["idea_ids"]]
    ideas = [i for i in ideas if i]
    p = _project(ideas[0]["project_id"])
    from . import explainer, inspire
    items = "\n".join(f'- id {i["id"]} [{i["format"]}]: {i["title"]} | hook: {i["hook"]} | angle: {i["angle"]}'
                      + (f' | format: {inspire.FMT[i["template"]][2]}' if i.get("template") in inspire.FMT else "") for i in ideas)
    return f"""{_ctx(p)}
Write production-ready video scripts for these ideas:
{items}

Rules: short = 55-65 spoken words (18-22 s; our own numbers: shorter Shorts are watched to the end and get about twice the views). long = 1900-2200 words for a horizontal YouTube video (it MUST run longer than 8 minutes, so never fewer than 1900 words).
STYLE (most important): tell it like a great popular-science storyteller, not like a datasheet. Talk to one curious person with no technical background. Describe what actually happens, step by step, in plain everyday words, so the viewer can picture it. Use comparisons from daily life (a fridge, a bicycle pump, a bathtub, a sponge). Explain every technical word the moment you first use it, or do not use it. Never list specs. Sound warm, calm and a little amazed by how things work.
{WRITING}{_long_rules(p, ideas)}Long videos: open with the strongest fact, answer the main question within 60 s, then go deeper in 3-5 counted parts that flow into each other (what really happens inside, what it means in real life, the surprising cases); end on the strongest final fact or consequence, not a recap; take your time, never rush, never pad.
{_cta_rule(p)}
Start with the hook verbatim (Short: max 8 words, and it names a famous person, brand, machine, animal or place or a surprising number; long video: max 14 words; no greeting), deliver value fast,
at least one concrete number, and make the key number visual with an everyday comparison ("as heavy as 3 cars", "a mirror the size of a football pitch"), a new visual every 2-4 s.
SHORTS (follow strictly): 0-1 s = the most surprising fact or question together with the strongest moving visual (never a title card, logo or empty scene);
every scene changes the picture, never keep one picture longer than 4 s; second hook at about 5-7 s (words 13-18): a twist or a bigger, unexpected fact ("But here's the strange part...", "And that's not even the weird bit") that makes the viewer stay for the answer, with a new picture on it; END AS A LOOP: the last sentence is the payoff and its final words lead straight back into the first sentence, so the Short replays seamlessly (first: "Usain Bolt won with fewer steps." last: "...and that is why the fastest man alive took fewer steps." or an unfinished "...which is exactly why"); nothing after the payoff; no goodbye, no subscribe and no "full video" line (the link is in the description).
Long videos: at most one short natural line asking to subscribe, placed after the final fact (follow the channel call to action rule above). Spoken text must sound natural for voice-over (TTS),
no emojis or symbols in voiceover. It will be machine-translated to many languages: clear sentences, no puns or rhymes
tied to one language, numbers as digits, brand/product names exact. Post texts: no emojis, no clickbait lies, never banned claims.
Return JSON: {{"scripts":[{{"idea_id":0,"title":"YouTube title: one plain sentence with the main search keyword, paradox, stakes or promise, no colon; long video max 60 chars, Short max 40 chars (see SHORTS TITLES)","voiceover":"full spoken text",
"scenes":[{{"visual":"what to show","onscreen":"short headline for the scene (max 6 words)","q":"2-5 English words to search stock footage","fox":"mascot reaction in this scene, one of surprised|thinking|worried|happy|no|point or empty (4-6 scenes per Short, first scene always has one)","anim":{{}}}}] (short: 5-7 scenes, long: 32-42 scenes; scene 1 = hook with the strongest visual; onscreen headlines in plain words, not jargon; SHOW, do not just tell: every scene shows the exact thing being described (animated mechanism or own "svg" cutaway, map or diagram, see PRIORITY; "svg" at most 3 scenes in a short, 6 in a long video);
scenes follow the voiceover in order, each covers about 10 spoken words (one sentence or half of a long one); EVERY scene gets {explainer.spec(p)}),
"description":"YouTube description: first sentence = what viewer learns incl. main search keyword, 2-4 sentences total",
"caption":"first line of the post = scroll-stopping hook, max 90 chars, contains the main search keyword, no hashtags",
"post":{{"body":"1-2 short sentences of concrete value, use the words people type into search","question":"one easy question that makes viewers comment (opinion or own experience)",
"save":"short reason to save or send it to someone, max 60 chars","keywords":["2-4 search phrases people type, lowercase"]}},
"hashtags":"#a #b #c (3-4 specific topic hashtags people really use, no brand, no #fyp/#viral)"{_thumb_field(ideas)}}}]}}
Write in {languages.english(p['source_lang'])}."""


def _thumb_field(ideas):
    if not any(i.get("format") == "long" for i in ideas):
        return ""
    return (',\n"thumb":{{"text":"LONG VIDEOS ONLY: thumbnail hook, 2-5 words, max 28 chars, never repeats the title. '
            'The picture already shows the object, so the text is the emotional hook a viewer reacts to: a short dramatic claim, '
            'a reaction or a question (styles that won 3-100x on top explainer channels: \'THEY REMOVED THE HILL\', \'THEY\'RE BACK??\', '
            '\'IT\'S HAPPENING!\', \'DOES ANYONE WIN?\', \'HE ACTUALLY HAS A PLAN\', \'THIS CAN\'T MOVE!\', \'NO ONE SAW THIS\'). '
            'Clickbait is fine, lies are not: it must be true in the video","scene":"index (0-based) of the most striking, '
            'most visual scene that shows the main object, not a number chart"}}').replace("{{", "{").replace("}}", "}")


def _long_rules(p, ideas):
    """Pravidlá pre dlhé videá: titul + náhľad + prvých 30 sekúnd rozhodujú o kliknutí a pozeraní (bez ďalšieho volania AI)."""
    if not any(i.get("format") == "long" for i in ideas):
        return ""
    try:
        from . import radar
        tp = radar.title_patterns(p["id"], "long")
        pat = ", ".join([radar.PATTERN_EN[x["key"]] for x in tp["patterns"] if x["lift"] >= 1.15][:3])
    except Exception:
        pat = ""
    return ("LONG VIDEO PACKAGING (decides clicks and watch time, follow strictly):\n"
            "- Title 40-60 chars, clickbait but true: a strong promise, stakes or an extreme a normal person can't scroll past "
            "(winners on top explainer channels: 'The 1,000 km Road Australia Can't Keep Open', 'How North Korea Made It Impossible to Escape', "
            "'Why Japan Can't Raise Interest Rates', 'The Only Bridge That Moves 5 Meters a Day'). Use mechanism words (How, Why, What) and stakes or "
            "extremes (can't, only, biggest, impossible, never, nobody); no year, no first person (I/my/we), no series names or episode numbers. "
            "The plain topic word people search (interest rates, dishwasher, bank run) MUST be in the title; no ALL CAPS, no lies."
            + (f" Title styles that win in this niche: {pat}." if pat else "") + "\n"
            "- The first spoken sentence confirms the title promise within 5 seconds (viewer must feel: I clicked the right video).\n"
            "- 0-30 s: no intro, no channel name, no 'in this video'. 0-5 s: the most surprising fact with the strongest visual. "
            "5-20 s: why it matters to the viewer (money, safety, daily life) + one concrete number. By 60 s: the core answer, then go deeper. Never say or show 'what you will understand', 'in the next minutes', 'let us start' or any agenda/overview. "
            "The first 6 scenes (first minute) must each show a DIFFERENT picture (never the same machine or chart twice in a row).\n"
            "- Every 45-60 s a new surprising fact introduced with a plain 'But...' sentence; never summarise what was already said.\n"
            "- Every long video must be different in structure and story from the previous ones: own example, real people, own numbers.\n"
            "- Ending: the strongest final fact or consequence, no recap, no 'tell us in the comments', no 'next in this series'.\n"
            + _finance_rule(p))


def _finance_rule(p):
    """Finančné kanály: od 7/2026 YouTube nepodporuje AI postavy, ktoré dávajú finančné rady -> len vysvetľovať."""
    txt = " ".join(str(p.get(k) or "") for k in ("name", "description", "strategy_short")).lower()
    if not any(w in txt for w in ("money", "financ", "stock", "invest", "wallet", "cash", "economy", "business model", "peniaze", "akcie")):
        return ""
    return ("- FINANCE: explain how things work, never give advice. Never say 'buy', 'sell', 'invest in', 'I recommend', 'you should', "
            "never name a stock or coin to pick, no promises of returns. Add one neutral line: 'This is an explanation, not financial advice.'\n")


def scripts_apply(params, data):
    n = 0
    for s in data.get("scripts", []):
        idea = db.one("SELECT * FROM ideas WHERE id=?", (int(s.get("idea_id") or 0),))
        if not idea:
            continue
        p = _project(idea["project_id"])
        db.run("""INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover,scenes,description,hashtags,caption,post)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(idea_id,lang) DO UPDATE SET title=excluded.title,
                  voiceover=excluded.voiceover, scenes=excluded.scenes, description=excluded.description,
                  hashtags=excluded.hashtags, caption=excluded.caption, post=excluded.post""",
               (p["id"], idea["id"], p["source_lang"], 1, s.get("title", ""), s.get("voiceover", ""),
                json.dumps(s.get("scenes", []), ensure_ascii=False), s.get("description", ""),
                s.get("hashtags", ""), s.get("caption", ""), _post_json(s.get("post"))))
        th = s.get("thumb")
        if isinstance(th, dict) and str(th.get("text") or "").strip():
            db.run("UPDATE scripts SET thumb=? WHERE idea_id=? AND lang=?",
                   (json.dumps({"text": str(th["text"]).strip()[:40], "scene": th.get("scene")}, ensure_ascii=False), idea["id"], p["source_lang"]))
        db.run("UPDATE ideas SET status='scripted' WHERE id=?", (idea["id"],))
        n += 1
    return {"created": n}


# ---------- 3b. SHORTS Z DLHÉHO VIDEA (návnada na celé video; jedno volanie, scenár už existuje) ----------
def teasers_prompt(params):
    idea = db.one("SELECT * FROM ideas WHERE id=?", (params["idea_id"],))
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (idea["id"],))
    p = _project(idea["project_id"])
    from . import explainer
    n = int(params.get("count") or 3)
    return f"""{_ctx(p)}
Below is the script of our long YouTube video "{src['title']}". Write {n} Shorts that make people want to watch that full video.
Each Short takes ONE different small part of the long video (one surprising fact, one mistake, one "how it works" moment) and tells it on its own.
Rules for each Short: 55-65 spoken words (18-22 s; our own numbers: shorter Shorts are watched to the end and get about twice the views). First sentence = scroll-stopping hook, max 8 words, naming a famous person, brand, machine, animal or place or a surprising number, no greeting, different opening style in each Short; the first scene shows the strongest moving visual right away (never a title card). Put a second hook at about 5-7 s (words 13-18): a twist or a bigger, unexpected fact ("But here's the strange part...", "And that's not even the weird bit") that makes the viewer stay for the answer, with a new picture on it.
The Short must fully pay off its own small question, so the viewer feels they learned something real. END AS A LOOP: the last sentence is the payoff and its final words lead straight back into the first sentence, so the Short replays seamlessly (first: "Usain Bolt won with fewer steps." last: "...and that is why the fastest man alive took fewer steps." or an unfinished "...which is exactly why"); nothing after the payoff.
Only the LAST of the {n} Shorts may end with one short line pointing to the full video ("Full video linked."); the others never mention it (the link is in the description).
No goodbye, no subscribe line, never read the long video's title aloud.
Never stop mid-sentence, never promise something the long video does not contain, never repeat the same closing words in two Shorts.
Same style as the long video: simple everyday words, warm storyteller, numbers as digits, no emojis or symbols in voiceover.
{WRITING}
Return JSON: {{"scripts":[{{"title":"Shorts title, max 40 characters, the concrete thing or famous name plus a number, never starting with Why/How/What, no colon","hook":"first sentence","voiceover":"full spoken text",
"scenes":[{{"visual":"what to show","onscreen":"short headline (max 6 words)","q":"2-5 English words","fox":"mascot reaction in this scene, one of surprised|thinking|worried|happy|no|point or empty (4-6 scenes per Short, first scene always has one)","anim":{{}}}}] (5-7 scenes of about 10 spoken words each in voiceover order, never one picture longer than 4 s; EVERY scene gets {explainer.spec(p)}),
"description":"1-2 sentences incl. main search keyword","caption":"hook line max 90 chars, no hashtags",
"post":{{"body":"1 sentence of value","question":"one easy question for comments","save":"reason to save, max 60 chars","keywords":["2-4 search phrases"]}},
"hashtags":"#a #b #c"}}]}}
Write in {languages.english(p['source_lang'])}.

LONG VIDEO SCRIPT:
{src['voiceover']}"""


def teasers_apply(params, data):
    idea = db.one("SELECT * FROM ideas WHERE id=?", (params["idea_id"],))
    p = _project(idea["project_id"])
    ids = []
    for s in data.get("scripts", [])[:int(params.get("count") or 3)]:
        if not (s.get("voiceover") or "").strip():
            continue
        iid = db.run("""INSERT INTO ideas(project_id,title,hook,angle,pillar,format,why,score,status,source,parent_id)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                     (p["id"], s.get("title", "")[:120] or idea["title"], s.get("hook", ""), "Short from the long video: " + idea["title"],
                      idea.get("pillar") or "", "short", "", idea.get("score") or 0, "scripted", "teaser", idea["id"]))
        db.run("""INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover,scenes,description,hashtags,caption,post)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
               (p["id"], iid, p["source_lang"], 1, s.get("title", ""), s.get("voiceover", ""),
                json.dumps(s.get("scenes", []), ensure_ascii=False), s.get("description", ""),
                s.get("hashtags", ""), s.get("caption", ""), _post_json(s.get("post"))))
        ids.append(iid)
    return {"created": len(ids), "idea_ids": ids}


# ---------- 4. LOKALIZÁCIA (lacný model, viac jazykov v 1 volaní) ----------
def translate_prompt(params):
    src = db.one("SELECT * FROM scripts WHERE id=?", (params["script_id"],))
    langs = params["langs"]
    scenes = [s.get("onscreen", "") for s in json.loads(src["scenes"] or "[]")]
    from . import anim
    anims = {str(i): anim.texts(s.get("anim")) for i, s in enumerate(json.loads(src["scenes"] or "[]")) if s.get("anim")}
    payload = {"title": src["title"], "voiceover": src["voiceover"], "onscreen": scenes, **({"anim_texts": anims} if anims else {}),
               "description": src["description"], "caption": src["caption"], "hashtags": src["hashtags"],
               **({"post": json.loads(src["post"])} if (src.get("post") or "").startswith("{") else {})}
    names = ", ".join(f"{c}={languages.english(c)}" for c in langs)
    return f"""Localize (not literal translation) this short video script for native speakers. Keep meaning, punch and length
(voiceover must take about the same time to speak). Use natural idioms. Hashtags: ones locals really use for this topic in that language (not word-for-word), no #fyp/#viral.
Languages: {names}
Source: {json.dumps(payload, ensure_ascii=False)}
Return JSON: {{"<lang code>":{{"title":"","voiceover":"","onscreen":[""],"description":"","caption":"","hashtags":""{', "post":{}' if 'post' in payload else ''}{', "anim_texts":{"<scene>":[""]}' if anims else ''}}}}}"""


def translate_apply(params, data):
    src = db.one("SELECT * FROM scripts WHERE id=?", (params["script_id"],))
    scenes = json.loads(src["scenes"] or "[]")
    n = 0
    for lang, t in data.items():
        if lang not in params["langs"] or not isinstance(t, dict):
            continue
        sc = [dict(s) for s in scenes]
        for i, txt in enumerate(t.get("onscreen", []) or []):
            if i < len(sc):
                sc[i]["onscreen"] = txt
        from . import anim
        for k, tr in (t.get("anim_texts") or {}).items():
            if str(k).isdigit() and int(k) < len(sc) and sc[int(k)].get("anim") and isinstance(tr, list):
                sc[int(k)]["anim"] = anim.with_texts(sc[int(k)]["anim"], tr)
        db.run("""INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover,scenes,description,hashtags,caption,post)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(idea_id,lang) DO UPDATE SET title=excluded.title,
                  voiceover=excluded.voiceover, scenes=excluded.scenes, description=excluded.description,
                  hashtags=excluded.hashtags, caption=excluded.caption, post=excluded.post""",
               (src["project_id"], src["idea_id"], lang, 0, t.get("title", ""), t.get("voiceover", ""),
                json.dumps(sc, ensure_ascii=False), t.get("description", ""), t.get("hashtags", ""), t.get("caption", ""),
                _post_json(t.get("post"))))
        n += 1
    return {"created": n}


# ---------- 5. POPIS K HOTOVÉMU VIDEU (keď máš vlastné video bez scenára) ----------
def meta_prompt(params):
    v = db.one("SELECT * FROM videos WHERE id=?", (params["video_id"],))
    p = _project(v["project_id"])
    lang = v["lang"] or p["source_lang"]
    return f"""{_ctx(p)}
Write publishing metadata for a short video. What the video is about: {params.get('about') or v['original_name']}
Language: {languages.english(lang)}
Return JSON: {{"title":"max 60 chars, main search keyword first","caption":"hook first line max 90 chars with keyword",
"description":"2-4 sentences, first one with main keyword","post":{{"body":"1-2 sentences of value","question":"easy question for comments",
"save":"short reason to save/share","keywords":["2-4 search phrases"]}},"hashtags":"#a #b #c (3-4 specific topic tags people use, no brand, no #fyp)"}}"""


def meta_apply(params, data):
    db.run("UPDATE videos SET title=?, description=?, hashtags=?, caption=?, post=? WHERE id=?",
           (data.get("title", ""), data.get("description", ""), data.get("hashtags", ""), data.get("caption", ""),
            _post_json(data.get("post")), params["video_id"]))
    return data


# ---------- 6. DIZAJN (MD súbory -> krátky brand guide, robí sa len raz) ----------
def design_prompt(params):
    p = _project(params["project_id"])
    md = (p.get("design_md") or "")[:12000]
    return f"""Summarize this brand/design document into a compact guide used as context for video content creation.
Document:
{md}
Return JSON: {{"summary":"max 500 chars, English: visual style, tone of voice, audience, key do/don't","colors":["#hex"] (main brand colors, max 5),"font":"main font name or empty"}}"""


def design_apply(params, data):
    db.run("UPDATE projects SET design_summary=?, design_colors=? WHERE id=?",
           ((data.get("summary") or "")[:600], json.dumps((data.get("colors") or [])[:5]), params["project_id"]))
    return data


# ---------- 7. ZDROJE (weby, texty, súbory -> krátky výťah faktov, robí sa len raz) ----------
def sources_prompt(params):
    p = _project(params["project_id"])
    items = json.loads(p.get("sources") or "[]")
    per = max(2000, 36000 // max(1, len(items)))
    doc = "\n\n".join(f"### {it['name']}\n{it['text'][:per]}" for it in items)
    return f"""Extract the most useful facts for creating social media videos for project "{p['name']}" from these sources.
Keep: concrete facts, numbers, products/services, prices, USPs, stories, customer problems, FAQs, claims that can be made.
Sources:
{doc}
Return JSON: {{"summary":"max 1500 chars, dense English bullet-style facts (use ; as separator)"}}"""


def sources_apply(params, data):
    db.run("UPDATE projects SET sources_summary=? WHERE id=?", ((data.get("summary") or "")[:1800], params["project_id"]))
    return data


# ---------- RADAR (trendy, konkurencia, schránka nápadov) ----------
import datetime as _dt


def radar_keywords(pid):
    """Kľúčové slová projektu pre každý jazyk (1 lacné volanie, raz za projekt / po zmene popisu)."""
    p = _project(pid)
    langs = p["languages"][:40]
    data = ai.ask(f"""{_ctx(p)}
About: {(p['description'] or '')[:500]}
For trend monitoring, give search keywords for this project in each language: {', '.join(langs)}.
core = 4-8 exact topic words people search, related = 4-8 adjacent topics, negative = 2-5 words that look related but are off-topic,
entities = 0-5 brands/people/places relevant. Single words or short phrases, lowercase, in that language.
Return JSON: {{"<lang code>":{{"core":[],"related":[],"negative":[],"entities":[]}}}}""", "radar_keywords", "cheap")
    n = 0
    for lang, kw in (data or {}).items():
        if lang in langs and isinstance(kw, dict):
            db.run("""INSERT OR REPLACE INTO project_keywords(project_id, lang, core, related, negative, entities, updated_at)
                      VALUES(?,?,?,?,?,?,datetime('now','localtime'))""",
                   (pid, lang, *(json.dumps([str(x) for x in kw.get(k, [])][:10], ensure_ascii=False)
                                 for k in ("core", "related", "negative", "entities"))))
            n += 1
    return {"langs": n}


def _radar_ideas(p, sig, n, purpose, kind, extra=""):
    from . import inspire
    prev = db.q("SELECT title FROM ideas WHERE project_id=? ORDER BY id DESC LIMIT 40", (p["id"],))
    lines = "\n".join(f'{s["id"]} [{",".join(s["mk"]) if isinstance(s["mk"], list) else s["mk"]}] {s["txt"]}' for s in sig)
    data = ai.ask(f"""{_ctx(p)}
{('Our results: ' + p['learnings']) if p.get('learnings') else ''}
Signals this week (T = trend, K = competitor video far above its normal views, E = upcoming event/holiday: video must be ready for that date,
O = real question people ask: answer it, Z = inspiration the owner saved: prefer these,
W = weather forecast for some countries: video must be ready for that date):
{lines or 'none'}
{extra}
{inspire.templates_prompt(p["id"], 5)}
Already have (don't repeat): {'; '.join(r['title'][:50] for r in prev) or 'none'}
Propose the {n} best short-video ideas for this project. Use a signal only if it truly fits the project; it's fine to ignore weak ones.
For K signals copy the format/angle, never the content. Score 1-10 strictly.
Return JSON: {{"ideas":[{{"title":"","hook":"exact first sentence","angle":"","template":"format key","why":"","why_now":"1 short sentence, which signal and why now","signal":"T1|K2|O1|Z1|W1|none","markets":"all|list of lang codes","score":7}}]}}
Write in {languages.english(p['source_lang'])}.""", purpose, kind)
    refs = {s["id"]: s["ref"] for s in sig}
    exp = (_dt.datetime.now() + _dt.timedelta(days=14)).strftime("%Y-%m-%d")
    made = 0
    for i in (data or {}).get("ideas", [])[:n]:
        if not i.get("title"):
            continue
        ref = refs.get(str(i.get("signal", "")).strip(), {})
        if ref.get("event"):
            from . import events
            events._db()
            db.run("""INSERT INTO ideas(project_id,title,hook,angle,pillar,format,why,score,status,source,source_ref,why_now,
                      expires_at,due_date,markets,template) VALUES(?,?,?,?,'','short',?,?,'inbox','event',?,?,?,?,?,?)""",
                   (p["id"], i["title"][:300], i.get("hook", ""), i.get("angle", ""), i.get("why", ""), int(i.get("score") or 0),
                    ref["event"], i.get("why_now", ""), ref["date"], ref["date"],
                    ",".join(ref.get("langs") or []), _tpl(i.get("template"))))
            made += 1
            continue
        db.run("""INSERT INTO ideas(project_id,title,hook,angle,pillar,format,why,score,status,source,source_ref,why_now,expires_at,template)
                  VALUES(?,?,?,?,'','short',?,?,'inbox','radar',?,?,?,?)""",
               (p["id"], i["title"][:300], i.get("hook", ""), i.get("angle", ""), i.get("why", ""), int(i.get("score") or 0),
                json.dumps(ref, ensure_ascii=False), i.get("why_now", ""), exp, _tpl(i.get("template"))))
        inspire.mark_used(ref)
        made += 1
    return made


def radar_weekly(pid, n=5):
    """Raz týždenne: výťah trendov a konkurencie + naše výsledky -> 5 nápadov do schránky (1 volanie)."""
    from . import radar
    p = _project(pid)
    sig = radar.signals(pid)
    if not sig and not p.get("learnings"):
        return {"created": 0, "note": "zatiaľ nič nové"}
    return {"created": _radar_ideas(p, sig, n, "radar_weekly", "creative")}


def radar_quick(pid, ref):
    """„Nápad z tohto“: 2 nápady z jedného trendu alebo videa konkurencie (malé volanie)."""
    p = _project(pid)
    if ref.get("trend"):
        from . import radar
        t = next((x for x in radar.project_trends(pid, 80) if x["key"] == ref["trend"]), None)
        if not t:
            raise ai.AIError("Trend už nie je aktuálny")
        sig = [{"id": "T1", "mk": t["langs"] or "all", "txt": f'"{t["label"]}" {t["stage"]}; ctx: {t["ctx"][:200]}',
                "ref": {"trend": t["key"], "label": t["label"]}}]
    elif ref.get("weather"):
        from . import weather
        w = weather.signal_for(pid, ref["weather"])
        if not w:
            raise ai.AIError("Výstraha už nie je aktuálna")
        sig = [w]
    elif ref.get("question") or ref.get("swipe"):
        from . import inspire
        if ref.get("question"):
            q = db.one("SELECT * FROM questions WHERE id=?", (int(ref["question"]),))
            if not q:
                raise ai.AIError("Otázka už neexistuje")
            sig = [{"id": "O1", "mk": [q["lang"]] if q["source"] == "search" and q["lang"] else "all",
                    "txt": f'people ask: "{q["text"]}" (language {q["lang"]})', "ref": {"question": q["id"], "label": q["text"][:80]}}]
        else:
            w = db.one("SELECT * FROM swipes WHERE id=?", (int(ref["swipe"]),))
            if not w:
                raise ai.AIError("Položka už neexistuje")
            sig = [{"id": "Z1", "mk": "all", "txt": f'owner likes this ({w["platform"] or "note"}): "{w["title"] or w["url"]}"'
                    + (f'; note: {w["note"][:300]}' if w["note"] else "") + ". Copy the format/idea, never the content.",
                    "ref": {"swipe": w["id"], "label": (w["title"] or w["note"] or w["url"])[:80]}}]
    else:
        c = db.one("SELECT * FROM comp_posts WHERE id=?", (int(ref["comp_post"]),))
        sig = [{"id": "K1", "mk": "all", "txt": f'competitor video "{c["title"]}" {max(c["ratio"] or 0, c["ratio_all"] or 0)}x its normal, {c["views"]} views',
                "ref": {"comp_post": c["id"], "label": c["title"][:80]}}]
    return {"created": _radar_ideas(p, sig, 2, "radar_quick", "cheap", "Make both ideas about this signal.")}


TASKS = {
    "sources": (sources_prompt, sources_apply, "cheap"),
    "design": (design_prompt, design_apply, "cheap"),
    "strategy": (strategy_prompt, strategy_apply, "creative"),
    "ideas": (ideas_prompt, ideas_apply, "creative"),
    "scripts": (scripts_prompt, scripts_apply, "creative"),
    "teasers": (teasers_prompt, teasers_apply, "creative"),
    "translate": (translate_prompt, translate_apply, "cheap"),
    "meta": (meta_prompt, meta_apply, "cheap"),
}


def _register_late():
    from . import captions
    TASKS["hashtag_bank"] = (captions.bank_prompt, captions.bank_apply, "cheap")


_register_late()


def _all_long(ids):
    if not ids:
        return False
    rows = db.q(f"SELECT COALESCE(format,'short') f FROM ideas WHERE id IN ({','.join('?' * len(ids))})", tuple(ids))
    return bool(rows) and all(r["f"] == "long" for r in rows)


def run_task(name, params):
    prompt_fn, apply_fn, kind = TASKS[name]
    prompt = prompt_fn(params)
    if name == "scripts" and _all_long(params.get("idea_ids") or []):
        kind = "premium"  # dlhé video: lepší model, bežné Shorts a nápady ostávajú na lacnejšom
    try:
        data = ai.ask(prompt, name, kind)
    except ai.NeedManual as e:
        e.params = params
        raise
    return apply_fn(params, data)


def apply_manual(name, params, text):
    prompt_fn, apply_fn, kind = TASKS[name]
    data = ai.extract_json(text)
    return apply_fn(params, data)


def translate_all(script_id, langs, chunk=6):
    """Preklad: najprv bezplatné strojové prekladače (0 tokenov), Claude len pre zvyšok a na opravu označených kúskov."""
    from . import explainer, translate
    try:
        explainer.ensure_boards(script_id)  # animované schémy raz v origináli, preklad ich prenesie do všetkých jazykov
    except Exception as e:
        print("schémy:", e)
    try:
        from . import captions
        captions.ensure_bank(db.one("SELECT project_id FROM scripts WHERE id=?", (script_id,))["project_id"])
    except Exception as e:
        print("hashtagy:", e)
    done, rest, flags, used = ([], list(langs), {}, [])
    if translate.any_enabled():
        done, rest, flags, used = translate.machine_translate(script_id, langs)
    if flags:
        try:
            fix_flagged(script_id, flags)
            flags = {}
        except ai.NeedManual:
            pass
        except Exception:
            pass
    for l, why in flags.items():
        db.run("UPDATE scripts SET qa=? WHERE idea_id=(SELECT idea_id FROM scripts WHERE id=?) AND lang=?",
               (json.dumps(why, ensure_ascii=False), script_id, l))
    total = len(done)
    for i in range(0, len(rest), chunk):
        total += run_task("translate", {"script_id": script_id, "langs": rest[i:i + chunk]})["created"]
    return {"created": total, "machine": len(done), "ai": len(rest), "by": used, "check": flags}


def scene_queries(scenes, title=""):
    """Pre staršie scenáre bez 'q': krátke anglické výrazy na hľadanie záberov (1 malé lacné volanie)."""
    need = [i for i, sc in enumerate(scenes) if not sc.get("q")]
    if not need:
        return scenes
    items = {str(i): (scenes[i].get("visual") or scenes[i].get("onscreen") or "")[:160] for i in need}
    data = ai.ask(f"""Video: {title}. For each scene give 2-5 English words to search stock video (concrete, visual, no text).
Scenes: {json.dumps(items, ensure_ascii=False)}
Return JSON: {{"<scene number>":"words"}}""", "queries", "cheap")
    for k, v in (data or {}).items():
        if k.isdigit() and int(k) < len(scenes) and isinstance(v, str):
            scenes[int(k)]["q"] = v
    return scenes


def fix_flagged(script_id, flags):
    """Malé AI volanie: opraví len polia, ktoré neprešli automatickou kontrolou (všetky jazyky naraz)."""
    src = db.one("SELECT * FROM scripts WHERE id=?", (script_id,))
    items = {}
    for lang, fields in flags.items():
        t = db.one("SELECT * FROM scripts WHERE idea_id=? AND lang=?", (src["idea_id"], lang))
        items[lang] = {f: t[f] for f in fields}
    prompt = f"""Fix these machine translations of a short video script (problems: {json.dumps(flags, ensure_ascii=False)}).
Keep numbers and brand names, natural native style, similar length to source.
Source ({languages.english(src['lang'])}): {json.dumps({f: src[f] for fs in flags.values() for f in fs}, ensure_ascii=False)}
Translations: {json.dumps(items, ensure_ascii=False)}
Return JSON with the same shape: {{"<lang>":{{"<field>":"fixed text"}}}}"""
    data = ai.ask(prompt, "fix", "cheap")
    for lang, fields in (data or {}).items():
        if lang in flags and isinstance(fields, dict):
            for f, v in fields.items():
                if f in ("title", "voiceover", "description", "caption") and isinstance(v, str) and v.strip():
                    db.run(f"UPDATE scripts SET {f}=?, qa='' WHERE idea_id=? AND lang=?", (v, src["idea_id"], lang))


def bad_short_title(t):
    """Názov krátkeho videa proti našim číslam (6.12.): dlhší než 40 znakov, začína Why/How/What alebo má dvojbodku."""
    t = (t or "").strip()
    return len(t) > 40 or ":" in t or t.lower().split(" ")[0] in ("why", "how", "what")


def shorten_short(idea_id):
    """Scenár krátkeho videa podľa pravidiel zo 6.12. (Oliver: body 1 a 2 analýzy): 55-65 slov (18-22 s), koniec nadviaže na začiatok,
    názov do 40 znakov. Jedno volanie lacného modelu a len keď treba; AI vyberie scény a vety (opis scén ostáva). Vráti True, keď niečo zmenil."""
    sc = db.one("SELECT id, title, voiceover, scenes FROM scripts WHERE idea_id=? AND is_source=1", (idea_id,))
    if not sc:
        return False
    idea = db.one("SELECT format FROM ideas WHERE id=?", (idea_id,)) or {}
    if (idea.get("format") or "short") == "long":
        return False
    scenes = json.loads(sc["scenes"] or "[]")
    long_ = len((sc["voiceover"] or "").split()) > 70 and len(scenes) >= 3
    title_ = bad_short_title(sc["title"])
    if not long_ and not title_:
        return False
    TT = ('"title":"new title, at most 40 characters: the concrete thing or famous name plus a number when there is one '
          "('Bolt Won With Only 41 Steps', 'One Ship Does the Work of 1,500 Jets'), never starting with Why/How/What, no colon, no riddle that hides the subject\"")
    if long_:
        items = {str(i): (x.get("visual") or x.get("onscreen") or "")[:120] for i, x in enumerate(scenes)}
        ask = f"""Shorten this YouTube Short voiceover to 55-65 words (18-22 s). First sentence = the hook, max 8 words, a finished fact that names the famous person, brand, machine, animal or place or a surprising number. Keep the main fact and a second hook at about 4-6 s: a twist or a bigger, unexpected fact that makes the viewer stay for the answer.
Pick 5-7 of the existing scenes (by number, in order) and write exactly ONE spoken sentence for each picked scene that matches what that scene shows.
END AS A LOOP: the last sentence is the payoff and its final words lead straight back into the first sentence, so the Short replays seamlessly; nothing after it, no "full video" line, no greeting, no goodbye. Natural sentences with contractions (it's, that's, don't), no chains of fragments, at most 1 question.
Current title: {sc["title"]}
Voiceover: {sc["voiceover"]}
Scenes: {json.dumps(items, ensure_ascii=False)}
Return JSON: {{"scenes":[<scene numbers>],"say":["sentence for each picked scene"],{TT}}}"""
    else:
        ask = f"""Rewrite the title of this YouTube Short. Current title: {sc["title"]}
What the Short says: {(sc["voiceover"] or "")[:500]}
Return JSON: {{{TT}}}"""
    data = ai.ask(ask, "shorten_short", "cheap") or {}
    done = False
    if long_:
        keep, say = data.get("scenes") or [], data.get("say") or []
        keep = [int(k) for k in keep if str(k).isdigit() and int(k) < len(scenes)]
        if len(keep) >= 3 and len(keep) == len(say) and 42 <= len(" ".join(say).split()) <= 75:
            db.run("UPDATE scripts SET voiceover=?, scenes=?, voice_path='' WHERE id=?",
                   (" ".join(str(x).strip() for x in say), json.dumps([scenes[k] for k in keep], ensure_ascii=False), sc["id"]))
            done = True
    t = str(data.get("title") or "").strip().strip('"')
    if title_ and 8 <= len(t) <= 44 and not bad_short_title(t[:40] if len(t) <= 40 else t):
        db.run("UPDATE scripts SET title=? WHERE id=?", (t, sc["id"]))
        done = True
    return done

