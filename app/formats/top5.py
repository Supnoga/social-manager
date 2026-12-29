"""Formát „Top 5“ (21.12.2026, Oliver: „ďalší koncept by mohol byť Top 5 niečo“, skúšobné video schválené ako „celkom dobre“).

Video: háčik (čo sa do rebríčka NEDOSTALO) -> 5 -> 4 -> 3 -> 2 -> #1 prekvapenie -> koniec nadväzuje na začiatok (slučka).
Hore tabuľka 1–5 s otáznikmi, ktorá sa postupne odkrýva; každá položka je veľký kreslený obrázok (Fluent Emoji, už v appke
pre kino), číslo naskakuje, žlté titulky po 1–2 slovách, bezplatný lokálny hlas (Kokoro) zrýchlený, výraznejšia hudba
(Oliver 21.12.: „hudba nevyzerá moc hlasno“).

Šetrenie limitu Max: AI nekreslí nič. Jedno volanie napíše naraz scenáre pre viac videí (ideas), alebo jeden scenár
k danej téme (script). Obraz skladá appka sama z hotových obrázkov, takže jedno video stojí len pár stoviek tokenov.

Rámec Brainrot (app/formats/__init__.py): make(idea, out, ctx) -> {ok, why, title, description, hashtags, voiceover},
ideas(project, n) -> názvy (celé scenáre sa odložia v nastavení top5_scripts).
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
NAME, LABEL = "top5", "Top 5"
VOICE, TEMPO = "am_michael", 1.25         # americký mužský hlas, zrýchlený (ako skúšobné video); rámec Brainrot môže dať iný
FPS = 30
MUSIC_UNDER_VOICE = 9.0                     # dB pod hlasom (bežné kino videá ~16,5 dB; Oliver chce hudbu hlasnejšie)

RULES = """Each video is a "Top 5" countdown Short (18-28 seconds when spoken) in simple, punchy American English.
Structure:
- hook: something famous that people THINK belongs on the list but does NOT make the top 5 (a surprise), with its real number.
- items: exactly 5, ranks 5,4,3,2,1. #1 must be the biggest surprise. Numbers must be real, well-known, rounded and safe to state
  ("about", "over", "nearly"); never invent precise figures. If the topic has no reliable numbers, skip it.
- every item must be a concrete THING that can be shown as one simple picture (an animal, object, vehicle, food, planet, building...).
Fields:
- title: YouTube title, max 60 chars, no emoji. It must NOT give away #1. Use a different shape in every video: "Top 5 Deadliest Animals: Sharks Don't Make It"
  (the famous thing that is missing), "The 5 Heaviest Animals Alive, Ranked", "Top 5 Fastest Hits in Sports: #1 Isn't Golf", "Top 5 Biggest Islands (#2 Is Mostly Jungle)".
- board: list heading in CAPS, max 22 chars (e.g. "DEADLIEST ANIMALS").
- unit: what the numbers measure, CAPS, max 22 chars (e.g. "DEATHS A YEAR", "KM/H", "TONNES"), or "".
- hook: {name: CAPS 1-2 words, pic: one plain English noun for its picture, label: short badge text max 12 chars (e.g. "6 / YEAR"),
  say: 2 short sentences, the 2nd says it does not make the list}.
- items: [{rank, name: CAPS max 14 chars, pic: plain English noun (e.g. "hippopotamus", "rocket", "volcano"),
  value: the number as a plain number (e.g. 500, 1000000) or null, pre: text before the number ("" or "$"), suf: text after ("+", " KM/H", "%"),
  say: "Number five. The hippo. About 500 people a year." (rank words, then the name, then the number written in DIGITS, max 14 words)}].
  The item with rank 1 also has tease: a 4-6 word line said before it is revealed ("And number one is tiny.").
- outro: one short sentence with a NEW surprising true fact about #1, never a recap and never a question ("One mosquito can smell a person from about 50 meters.").
- description: 1-2 sentences for YouTube: what is measured and which year or source the numbers come from, without telling #1. tags: 5 lowercase tags about the subject.
"""

SHAPE = ('{"title":"","board":"","unit":"","hook":{"name":"","pic":"","label":"","say":""},'
         '"items":[{"rank":5,"name":"","pic":"","value":0,"pre":"","suf":"","say":""},...,{"rank":1,...,"tease":"","say":""}],'
         '"outro":"","description":"","tags":[]}')


# ---------- scenáre ----------
def ideas(project=None, n=20):
    """Rámec Brainrot: nové nápady (názvy). Naraz napíše aj celé scenáre (jedno volanie AI = najlacnejšie) a odloží ich,
    takže samotné video už AI nestojí nič."""
    from .. import db
    avoid = [r["title"] for r in db.q("SELECT title FROM ideas WHERE project_id=?", ((project or {}).get("id") or 0,))] if project else []
    vids = scripts(min(20, max(1, n)), avoid, (project or {}).get("top5_topic") or "")
    _store({v["title"].strip().lower(): v for v in vids})
    return [v["title"] for v in vids]


def scripts(n=10, avoid=(), topic=""):
    """Naraz n hotových scenárov. avoid = názvy, ktoré už boli. topic = zameranie kanála."""
    from .. import ai
    # 28.12.: AI vyberala veci, na ktoré nemáme obrázok, celá dávka vypadla a uložená odpoveď sa vracala dookola
    prompt = (f"Write {n} different viral \"Top 5\" countdown YouTube Shorts" + (f" for a channel about {topic}" if topic else
              " about animals, space, the human body, money, machines, nature, history, sport and food (mix them)") + ".\n"
              + RULES + ("\nDo NOT repeat these topics: " + "; ".join(list(avoid)[-80:]) if avoid else "")
              + "\nEvery pic MUST be one of these names (pick topics where the REAL top 5 can all be shown with them, never swap in a "
              "similar thing): " + " ".join(_pic_list())
              + '\nAnswer as JSON: {"videos":[' + SHAPE + ',...]}')
    data = ai.ask(prompt, "top5 nápady", kind="creative", use_cache=False)
    out = []
    for v in (data or {}).get("videos") or []:
        try:
            out.append(check(v))
        except ValueError as e:
            print("top5 scenár vyradený:", e)
    return out


def script(title):
    """Jeden scenár k danej téme."""
    from .. import ai
    data = ai.ask(f"Write one viral \"Top 5\" countdown YouTube Short about: {title}\n" + RULES + "\nAnswer as JSON: " + SHAPE,
                  "top5 scenár", kind="creative")
    return check(data)


def _pic_list():
    """Názvy obrázkov, ktoré naozaj máme (bez ľudí, vlajok a hodín, aby bolo zadanie krátke)."""
    from .. import kino_lib
    skip = ("person", "man_", "woman_", "flag", "o_clock", "thirty", "keycap", "button", "arrow")
    return [k for k in kino_lib._pics()["n"] if not any(w in k for w in skip)]


def _key(name, fallback=None):
    from .. import kino_lib
    return kino_lib.resolve(name) or fallback


def check(v):
    """Skontroluje a doplní scenár (bez AI). ValueError = nepoužiteľný."""
    if not isinstance(v, dict):
        raise ValueError("scenár nie je objekt")
    items = sorted([i for i in v.get("items") or [] if isinstance(i, dict)], key=lambda i: -int(i.get("rank") or 0))
    if [int(i.get("rank") or 0) for i in items] != [5, 4, 3, 2, 1]:
        raise ValueError("treba presne položky 5 až 1")
    h = v.get("hook") or {}
    if not h.get("say") or not v.get("outro"):
        raise ValueError("chýba háčik alebo záver")
    for i in items:
        i["key"] = _key(i.get("pic")) or _key(i.get("name"))
        if not i["key"]:
            raise ValueError(f"chýba obrázok pre {i.get('name')}")
        if not str(i.get("say") or "").strip():
            raise ValueError("položka bez textu")
        try:
            i["value"] = None if i.get("value") in (None, "") else float(i["value"])
        except (TypeError, ValueError):
            i["value"] = None
    if not str(items[-1].get("tease") or "").strip():
        items[-1]["tease"] = "And number one?"
    h["key"] = _key(h.get("pic")) or _key(h.get("name")) or "sparkles"
    v["items"] = items
    v["title"] = str(v.get("title") or "")[:90]
    v["board"] = str(v.get("board") or "TOP 5").upper()[:26]
    v["unit"] = str(v.get("unit") or "").upper()[:26]
    return v


def segments(v):
    it = v["items"]
    return [v["hook"]["say"]] + [i["say"] for i in it[:4]] + [it[4]["tease"], it[4]["say"], v["outro"]]


def voiceover(v):
    return " ".join(re.sub(r"\s+", " ", s).strip() for s in segments(v))


# ---------- časy ----------
def _norm(w):
    return re.sub(r"[^a-z0-9]", "", str(w).lower())


def timing(v, words, total):
    """Kedy začína každá časť, kedy zaznie názov a číslo (z časov slov hlasu)."""
    segs = [s.split() for s in segments(v)]
    n_txt, n = sum(len(s) for s in segs), len(words)
    idx, pos = [], 0
    for s in segs:   # začiatok každej časti v zozname slov (pri nezhode počtu slov pomerne)
        idx.append(min(n - 1, round(pos * n / n_txt)) if n != n_txt else pos)
        pos += len(s)
    idx.append(n)
    st = lambda k: words[min(idx[k], n - 1)]["s"]
    out = {"words": words, "outro_t": st(7)}
    hk = v["hook"]
    hk["ts"] = words[max(0, idx[1] - 1)]["s"] - .1   # pečiatka „NOT IN TOP 5“ na poslednom slove háčika
    for k, it in enumerate(v["items"]):
        seg = k + 1 if k < 4 else 6
        a, b = idx[seg], idx[seg + 1]
        it["t0"] = st(k + 1) if k < 4 else st(5)          # pri #1 už od vety „And number one is…“
        it["t1"] = st(seg + 1)
        first = _norm((it.get("name") or "").split()[0] if it.get("name") else "")
        j = next((x for x in range(a, b) if first and _norm(words[x]["w"]).startswith(first[:5])), None)
        if j is None:   # názov nenájdený: tretie slovo časti („Number five. The …“)
            j = min(b - 1, a + 3)
        it["tn"] = words[j]["s"]
        m = next((x for x in range(j, b) if re.search(r"\d", words[x]["w"])), None)
        it["tv"] = words[m]["s"] if m is not None else it["tn"] + .7
    out["T"] = total + .35
    return out


# ---------- obraz ----------
def data(v, tm):
    """Dáta pre stránku top5/index.html (scenár, časy, len použité obrázky)."""
    from .. import kino_lib
    pics = kino_lib._pics()["n"]
    keys = {v["hook"]["key"]} | {i["key"] for i in v["items"]}
    d = {"fps": FPS, "board": v["board"], "unit": v["unit"], "outro_t": tm["outro_t"],
         "words": [{"w": w["w"], "s": round(w["s"], 3), "e": round(w["e"], 3)} for w in tm["words"]],
         "hook": {k: v["hook"].get(k) for k in ("key", "label", "ts")},
         "items": [{k: i.get(k) for k in ("rank", "name", "key", "value", "pre", "suf", "t0", "t1", "tn", "tv")} for i in v["items"]]}
    return {"D": d, "PICS": {k: pics[k] for k in keys if k in pics}}


def _mix(silent, voice, out, v, total):
    """Zvuk: hlas + výraznejšia hudba + efekty (prechod, číslo, úder pri #1 a pečiatkach). Len ffmpeg, žiadne knižnice navyše."""
    from .. import media
    snd = HERE.parent / "sound"
    fx = [("fx-prechod-1.ogg", i["t0"] - .1, .8) for i in v["items"][:4]] + [("fx-prechod-2.ogg", v["items"][4]["tn"] - .1, .9)]
    fx += [("fx-cislo.ogg", i["tv"], .7) for i in v["items"] if i.get("value") is not None]
    fx += [("fx-uder.ogg", v["hook"]["ts"], .8), ("fx-uder.ogg", v["items"][4]["tn"], 1.0), ("fx-uder.ogg", v["T_out"] + .9, .8)]
    fx = [(f, max(0, t), g) for f, t, g in fx if (snd / f).exists()]
    cmd = [media.ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(silent), "-i", str(voice),
           "-stream_loop", "-1", "-i", str(snd / "hudba-energicka.ogg")]
    for f, _, _ in fx:
        cmd += ["-i", str(snd / f)]
    T = f"{total:.2f}"
    fc = [f"[1:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=11,apad,atrim=0:{T}[v]",
          f"[2:a]aresample=48000,loudnorm=I={-14 - MUSIC_UNDER_VOICE:.1f}:TP=-3:LRA=11,atrim=0:{T},afade=t=out:st={max(0, total - .8):.2f}:d=0.8[m]"]
    lab = ["[v]", "[m]"]
    for k, (_, t, gn) in enumerate(fx):
        ms = int(t * 1000)
        fc.append(f"[{k + 3}:a]aresample=48000,volume={gn},adelay={ms}|{ms}[f{k}]")
        lab.append(f"[f{k}]")
    fc.append("".join(lab) + f"amix=inputs={len(lab)}:normalize=0:duration=first,alimiter=limit=0.93,atrim=0:{T}[a]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError("zvuk: " + (r.stderr or "")[-400:])


def _cached(title):
    c = (_store() or {}).get(title.strip().lower())
    return dict(c) if c else None


def _store(add=None):
    """Scenáre z ideas() čakajú tu, kým sa z nich urobí video (nápad v appke má len názov). Najviac 300."""
    from .. import db
    st = db.get_setting("top5_scripts", {}) or {}
    if add:
        st.update(add)
        st = dict(list(st.items())[-300:])
        db.set_setting("top5_scripts", st)
    return st


def make(idea, out, ctx=None):
    """Hotové video Top 5 (obraz, hlas, výraznejšia hudba, efekty). ctx = {project, voice, tempo} z rámca Brainrot."""
    from . import voice as fvoice, render
    from .. import media
    ctx = ctx or {}
    out = Path(out)
    title = (idea.get("title") or "").strip()
    v = idea.get("top5") or _cached(title)
    if isinstance(v, str) and v.strip():
        v = json.loads(v)
    v = check(v) if v else script(title)
    with tempfile.TemporaryDirectory() as tmp:
        wav, words = fvoice(voiceover(v), Path(tmp) / "voice.wav", ctx.get("voice") or VOICE, float(ctx.get("tempo") or TEMPO))
        total = media.duration(wav) or 0
        if total < 8 or len(words) < 20:
            return {"ok": False, "why": ["Hlas sa nepodaril"], "title": v["title"]}
        tm = timing(v, words, total)
        v["T_out"] = tm["outro_t"]
        silent = Path(tmp) / "video.mp4"
        render(HERE / "top5", {**(dd := data(v, tm)), "D": {**dd["D"], "look": int(idea.get("id") or 0) % 6}}, silent, tm["T"], fps=FPS)
        _mix(silent, wav, out, v, tm["T"])
    why = []
    d = media.duration(out) or 0
    if not 12 <= d <= 59:
        why.append(f"Dĺžka {d:.0f} s mimo 12–59 s")
    tags = [re.sub(r"[^a-z0-9]", "", str(t).lower()) for t in (v.get("tags") or [])]
    return {"ok": not why, "why": why, "title": v["title"], "description": v.get("description") or "",
            "hashtags": " ".join("#" + t for t in ["top5", "ranking"] + tags[:3] if t), "voiceover": voiceover(v)}


