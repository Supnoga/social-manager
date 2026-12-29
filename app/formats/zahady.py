"""Formát „záhady za 30 sekúnd“ (kanál Nobodunnit, 21.12.2026).

Jeden skutočný nevyriešený prípad na video, ~30 s: fakty z Wikipédie -> AI napíše 7–9 viet a ku každej vyberie
hotovú scénu z knižnice (zahady/zahady.js, kreslí kód, AI nekreslí = málo limitu) -> lokálny hlas Kokoro ->
vlastná hudba a zvuky (zahady/mix.py) -> render plátna. Koniec vždy „nikto nevie“ a slučka na prvý záber.
Pravidlá: prípady staršie ako ~50 rokov alebo bez obete, žiadne deti ako obete, žiadne zranenia, nevymýšľať riešenie."""
import json
import re
import tempfile
from pathlib import Path

from . import render, voice

HERE = Path(__file__).parent / "zahady"
VOICE, TEMPO = "am_fenrir", 1.0          # hlboký pokojný rozprávač (~2,9 slova/s), zadarmo
SCENES = ["place", "days", "count", "number", "document", "cipher", "signal", "ship", "plane", "object", "room",
          "footprints", "silhouette", "clock", "theories", "question"]
SETS = ["town", "forest", "snow", "mountains", "desert", "sea", "city", "field", "coast", "house", "museum", "space", "sky"]
ICONS = ["bread", "mind", "curse", "alien", "storm", "wave", "fire", "money", "ice", "gas", "animal", "person", "ship", "ghost",
         "poison", "eye", "bomb", "radio", "hoax"]
SHAPES = ["disc", "sphere", "box", "mask", "book", "gear", "cup", "stone", "sword", "map", "coin", "scroll", "statue", "frame"]

SEED = ["The Dancing Plague of 1518", "The Mary Celeste", "The Wow! signal", "The Green Children of Woolpit", "The Ourang Medan",
        "D. B. Cooper", "The Dyatlov Pass incident", "The Tunguska event", "The Isabella Stewart Gardner Museum theft", "The Bloop",
        "The Flannan Isles lighthouse keepers", "The Roanoke Colony", "Flight 19", "The Voynich manuscript", "The Antikythera mechanism",
        "The Carroll A. Deering", "Agatha Christie's disappearance", "The Max Headroom signal hijacking", "Kryptos", "The Baychimo ghost ship",
        "The Taos Hum", "The Phaistos Disc", "Roman dodecahedron", "The Copper Scroll", "The Bennington Triangle",
        "Louis Le Prince", "UVB-76", "The Beale ciphers", "The Hessdalen lights", "The Devil's Footprints",
        "MV Joyita", "SS Waratah", "USS Cyclops", "Percy Fawcett", "Frederick Valentich disappearance",
        "The Shugborough inscription", "The Dorabella Cipher", "Linear A", "Rongorongo", "The Baghdad Battery",
        "The Lycurgus Cup", "The Nebra sky disc", "Stone spheres of Costa Rica", "Oak Island", "The Nazca lines",
        "The Tanganyika laughter epidemic", "Kaspar Hauser", "Spring-heeled Jack", "The Mad Gasser of Mattoon", "The Kentucky meat shower",
        "Ball lightning", "The Upsweep sound", "Southern Television broadcast interruption", "Numbers stations", "The Piri Reis map",
        "Ulfberht swords", "Göbekli Tepe", "The Plain of Jars", "Derinkuyu underground city", "The Antwerp diamond heist",
        "The Baker Street robbery", "The 1911 theft of the Mona Lisa", "The Irish Crown Jewels theft", "Glenn Miller disappearance",
        "Ambrose Bierce disappearance", "Jim Sullivan disappearance", "The Bermuda Triangle", "Amelia Earhart's last flight",
        "Mothman", "The Lead Masks case", "Yonaguni Monument", "The Saqqara Bird", "The Coso artifact", "Lake Anjikuni",
        "The Phantom Barber of Pascagoula", "The Somerton Man code", "The Zodiac Z13 cipher", "Fafrotskies rain of animals",
        "Skyquakes", "High Aim 6", "The Kaz II", "The Dunbar armored robbery", "The Lufthansa heist money", "Banco Central burglary at Fortaleza",
        "The missing Fabergé eggs", "Puma Punku", "The Hinterkaifeck farm mystery", "The Princes in the Tower", "The Man from Taured",
        "The Lost Dutchman's Gold Mine", "The Overtoun Bridge", "The Sodder house fire mystery", "The Hum of Bristol", "Mount Shasta legends",
        "The Ica stones", "The Dropa stones", "The Shroud of Turin", "Stonehenge's stones", "The Mary Rogers riddle", "The Eltanin antenna"]

SYSTEM = ("You write 30-second YouTube Shorts about REAL unsolved mysteries for the channel Nobodunnit. "
          "You only use facts from the source text you are given. You answer with one JSON object and nothing else.")

PROMPT = """Case: {case}

Source (Wikipedia, use ONLY these facts; if a number is disputed, say a range or "some say"):
<<<
{facts}
>>>

Write a Short script about this case. Rules:
- 7 to 9 sentences, 80 to 95 words total. Spoken, simple, calm and eerie. At most one question.
- Sentence 1 (9-14 words): place + year + the strange thing happening (e.g. "In July 1518, a woman stepped into a street in Strasbourg and started dancing.").
- Then follow ONE person through it (a captain, a guard, a neighbour from the source): what they see, what they do about it, and why that makes it stranger. Every sentence follows from the one before (but, so, then, until).
- When somebody offers an explanation, the next sentence is the fact that breaks it. Name at most 2 theories, inside a normal sentence, not as a list of questions.
- Keep the strangest TRUE detail of the source for the last sentence and stop there. Never end with "nobody knows", "remains a mystery" or a question. Never invent a solution. If the case was later explained or is likely a hoax, that honest answer is the last sentence.
- NO graphic injuries, no blood detail, no children as victims, no names of living suspects. If the case cannot be told without that, set "safe": false.
- Write years as digits (1518). Keep proper names exactly as in the source.

For EACH sentence pick ONE scene from this library (the picture must show exactly what the sentence says):
- place {{set, figure: woman|man|group|none, act: stand|dance|walk|run|look|vanish, tag}}  a location at night with a person doing something; tag = short place/date label like "STRASBOURG · JULY 1518"
- days {{set, n, label, figure, act}}  time passing day/night, counter "label n" (e.g. label "DAY", n 7)
- count {{set, n, label, plus: bool, people: bool, act: dance|stand}}  a number of people counting up with silhouettes appearing
- number {{set, n, suffix, label}}  a big number counting up (money, distance, years) with a short label
- document {{head, stamp}}  an old paper/report/letter with header text and a red stamp word
- cipher {{text, label}}  paper with strange letters/symbols being written (text = up to 40 characters)
- signal {{label}}  a radio/oscilloscope trace that spikes, label = big word (e.g. "WOW!")
- ship {{state: sail|empty|drift, tag}}  a sailing ship at night on the sea
- plane {{state: fly|vanish, tag}}  a small plane flying into clouds
- object {{shape, label}}  a mysterious artifact on a pedestal; shape one of {shapes}
- room {{tag}}  an abandoned table: plates, a steaming cup, a lamp (everything left behind)
- footprints {{set: snow|desert, tag}}  footprints that suddenly stop
- silhouette {{set, tag}}  an unknown shadow man under a street lamp
- clock {{time: "HH:MM", label}}  a clock turning to a time
- theories {{items: [{{label, icon}}] x2-3}}  pinned cards on a detective board; label 1-2 words; icon one of {icons}
- question {{}}  final page with a big red question mark and the title (use ONLY for the last sentence)
set is one of {sets}. Add "mood": "worse" to the scene of the twist sentence (red tint, shaking camera).
Use at least 5 different scene types. First scene must show the main thing of sentence 1 (no text-only scene first).

Answer JSON:
{{"case": "short case name for the title card, 2-4 words", "safe": true,
 "title": "YouTube title, 30-60 chars, the strangest fact of the case as a headline, e.g. 'A Town Danced for Weeks and Could Not Stop' or 'Three Lighthouse Keepers Left One Coat Behind'; never 'nobody knows', 'mystery' or 'explained'",
 "description": "2 factual sentences with the case name, place and year people search for, plus one detail that is not in the script. No question",
 "music": "medieval|sea|space|eerie",
 "hot": ["key words to highlight in captions, e.g. 1518, thirty, hundreds"],
 "sentences": [{{"text": "...", "scene": {{"type": "...", ...}}}}]}}"""


def _facts(case):
    """Úvod a hlavné časti článku z anglickej Wikipédie (zadarmo, bez kľúča)."""
    import httpx
    h = {"User-Agent": "SocialManager/1.0 (video research)"}
    api = "https://en.wikipedia.org/w/api.php"
    with httpx.Client(timeout=30, headers=h, follow_redirects=True) as c:
        r = c.get(api, params={"action": "query", "list": "search", "srsearch": case, "srlimit": 1, "format": "json"}).json()
        hits = r.get("query", {}).get("search", [])
        if not hits:
            return "", ""
        title = hits[0]["title"]
        r = c.get(api, params={"action": "query", "prop": "extracts", "explaintext": 1, "titles": title, "format": "json", "redirects": 1}).json()
        page = next(iter(r.get("query", {}).get("pages", {}).values()), {})
        text = re.sub(r"\n==+ (See also|References|Further reading|External links|Notes|Bibliography|Citations|Sources) ==+.*", "", page.get("extract", ""), flags=re.S)
        return title, re.sub(r"\n{3,}", "\n\n", text)[:7000]


def _clean(s):
    """Opraví, čo AI napíše mimo knižnice (neznáma scéna, prostredie, ikona). Vráti zoznam problémov."""
    why = []
    sents = s.get("sentences") or []
    if not 6 <= len(sents) <= 10:
        why.append(f"script has {len(sents)} sentences")
    for k, x in enumerate(sents):
        sc = x.get("scene") or {}
        if sc.get("type") not in SCENES:
            sc = {"type": "place", "set": "town", "figure": "none"}
        if sc.get("set") and sc["set"] not in SETS:
            sc["set"] = "town"
        if sc["type"] == "object" and sc.get("shape") not in SHAPES:
            sc["shape"] = "box"
        if sc["type"] == "theories":
            sc["items"] = [{"label": str(i.get("label", "?"))[:18], "icon": i.get("icon") if i.get("icon") in ICONS else "q"}
                           for i in (sc.get("items") or [])[:3]] or [{"label": "?", "icon": "q"}]
        if sc["type"] == "question" and k != len(sents) - 1:
            sc = {"type": "place", "set": "town", "figure": "none"}
        x["scene"] = sc
    if sents:
        sents[-1]["scene"] = {"type": "question"}
        if sents[0]["scene"]["type"] in ("question", "theories"):
            sents[0]["scene"] = {"type": "place", "set": "town", "figure": "none"}
    if len({x["scene"]["type"] for x in sents}) < 4:
        why.append("too few different scenes")
    n = sum(len(x.get("text", "").split()) for x in sents)
    if not 60 <= n <= 115:
        why.append(f"script has {n} words")
    return why


def _sentence_times(sents, words):
    """Ku každej vete začiatok a koniec podľa časov slov z hlasu."""
    out, i = [], 0
    for k, x in enumerate(sents):
        n = len(x["text"].split())
        ws = words[i:i + n] if k < len(sents) - 1 else words[i:]
        if not ws:
            ws = words[-1:]
        out.append({"s": ws[0]["s"], "e": ws[-1]["e"], "scene": x["scene"]})
        i += n
    return out


def _script(case):
    from .. import ai, story
    title, facts = _facts(case)
    if not facts:
        raise RuntimeError("Wikipédia nepozná prípad " + case)
    s = ai.ask(PROMPT.format(case=title, facts=facts, shapes="|".join(SHAPES), icons="|".join(ICONS), sets="|".join(SETS)),
               "zahady", kind="creative", system=SYSTEM, model=story.brainrot_model())
    s["source"] = "https://en.wikipedia.org/wiki/" + title.replace(" ", "_")
    return s


def make(idea, out, ctx=None, script=None):
    case = (idea.get("title") if isinstance(idea, dict) else str(idea)).strip()
    s = script or _script(case)
    if s.get("safe") is False:
        return {"ok": False, "why": ["case is not safe for YouTube (graphic or child victims)"], "title": case}
    why = _clean(s)
    text = " ".join(x["text"].strip() for x in s["sentences"])
    from .. import media
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        vpath, words = voice(text, tmp / "voice.wav", VOICE, TEMPO)
        hot = {re.sub(r"\W", "", str(h)).lower() for h in s.get("hot") or []}
        for w in words:
            k = re.sub(r"\W", "", w["w"]).lower()
            w["hot"] = bool(k and (k in hot or k.isdigit()))
        sents = _sentence_times(s["sentences"], words)
        T = round(words[-1]["e"] + .9, 3)
        spec = {"T": T, "fps": 30, "words": words, "sents": sents, "title": s.get("case") or case, "music": s.get("music", "eerie"),
                "seed": abs(hash(case)) % 1000, "look": int((idea.get("id") if isinstance(idea, dict) else 0) or 0) % 6}
        (tmp / "spec.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        from .. import voices
        media._run_ff([str(voices._local_py()), str(HERE / "mix.py"), str(vpath), str(tmp / "spec.json"), str(tmp / "mix.wav")])
        media._run_ff([media.ffmpeg(), "-y", "-i", str(tmp / "mix.wav"), "-af", "loudnorm=I=-13:TP=-2:LRA=7,alimiter=limit=0.82:level=false",
                       "-ar", "48000", str(tmp / "final.wav")])
        render(HERE, spec, out, T, audio=tmp / "final.wav", page="index.html")
    if not 20 <= T <= 48:
        why.append(f"video is {T:.0f} s long")
    tags = "#mystery #unsolved #history"
    return {"ok": not why, "why": why, "title": (s.get("title") or case)[:100],
            "description": "\n\n".join(x for x in ((s.get("description") or "").strip(), ("Source: " + s["source"]) if s.get("source") else "", tags) if x),
            "hashtags": tags, "voiceover": text}


def ideas(project, n=20):
    """Ďalšie skutočné nevyriešené prípady (keď sa minie SEED)."""
    from .. import ai
    r = ai.ask(f"List {n} REAL unsolved mysteries with an English Wikipedia article, good for 30-second Shorts. Prefer ghost ships, "
               "vanished people more than 50 years ago, strange signals, codes, artifacts, places and phenomena. No cases with child victims, "
               "no recent murders, no living suspects. Avoid these: " + "; ".join(SEED) + '. Answer JSON: {"ideas": ["Wikipedia article title", ...]}',
               "zahady-napady", kind="cheap", use_cache=False)
    return [str(x)[:90] for x in (r.get("ideas") or [])][:n]
