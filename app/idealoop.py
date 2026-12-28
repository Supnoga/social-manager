"""Stály kolobeh nápadov (28.12.2026, Oliver: „aby sme vedeli robiť niečo originálne non-stop“).

1. ZBER (bez AI, zadarmo): skutočné prekvapivé fakty z Wikipédie („Did you know“ od roku 2004, bežné omyly, nezvyčajné články),
   videá, ktoré vystrelili konkurencii, otázky ľudí a naše vlastné víťazné videá.
2. SPOJENIE: AI z nich vymyslí krátke jednovetové nápady; každý musí mať zdroj a typ prekvapenia (TWISTS).
3. PRÍSNY VÝBER: iné volanie AI ich dostane naslepo, pomiešané so štyrmi našimi starými videami so známym výsledkom.
   Prejde asi 1 z 10, a len keď je lepší než naše prepadáky. Potom sa tvrdenie overí v článku.
4. UČENIE (bez AI): podľa toho, pri ktorom type prekvapenia diváci ostali, sa mení zadanie ďalšieho kola.

Zapína sa nastavením idea_loop {"on": true}. Keď kolo zlyhá alebo nič neprejde, výroba ide doterajším postupom.
"""
import datetime as dt
import html
import json
import random
import re
import statistics
import threading
import time

from . import ai, db

CFG = {"on": False, "group": "Xplained", "candidates": 24, "keep": 2, "judge": "", "months": 36}
TWISTS = {
    "underdog": "the weaker, slower, smaller or cheaper one wins",
    "tiny_big": "a tiny cause has a huge effect",
    "survives": "a thing survives what should destroy it",
    "hidden": "something unexpected is hidden inside an everyday thing",
    "myth": "what almost everybody believes about it is wrong",
    "price": "an absurd price, wage or bill",
    "accident": "a mistake or accident created it or ruined it",
    "scale": "an everyday thing next to something absurdly big, small, fast or heavy",
    "trick": "one simple clever trick solves a hard problem",
}

# Veci, podľa ktorých sa fakty delia na kanály (bez AI). Kanál, ktorý tu nie je, použije svoje kľúčové slová z Radaru.
THINGS = {
    "energy": "electricity battery solar wind turbine power heat gas oil boiler reactor grid nuclear coal energy lightning dam fuel",
    "cash": "money bank banknote coin cash inflation gold currency debt price mint cheque atm dollar treasury economy",
    "machines": "machine elevator escalator lock clock watch gear motor pump crane engine robot typewriter lathe device mechanism",
    "brands": "company brand logo store restaurant chain cola toy shoe burger supermarket founder advertisement slogan franchise",
    "engines": "engine car motor truck motorcycle turbo piston diesel vehicle automobile gearbox tractor fuel",
    "industry": "factory glass steel paper plastic concrete production manufactured mill brick chocolate paint furnace assembly",
    "digital": "internet website computer software password email app phone hacker virus algorithm code online data wifi",
    "mega": "bridge tower skyscraper dam tunnel stadium building tallest longest statue ship crane canal pyramid dome",
    "maps": "map border island city empire river country territory exclave village war capital road treaty wall",
    "nations": "country nation island population mountain capital king language border climate desert village king parliament",
    "flight": "plane aircraft pilot airport airline flight jet airliner helicopter runway passenger parachute wing balloon airship",
    "logistics": "ship container port cargo truck parcel train warehouse mail postal freight delivery pallet lorry stamp",
    "wallet": "money salary bank wage tax rent debt price coin insurance pension loan lottery savings card",
    "house": "house roof brick wall window door chimney building concrete wood foundation stairs apartment castle mansion",
    "underground": "underground tunnel subway metro sewer mine cave pipe bunker basement cable station shaft well",
    "arsenal": "tank submarine missile radar bomb warship fighter gun torpedo cannon bomber armour rifle helicopter battleship",
    "forces": "water ice gravity friction sound light magnet ball boat bubble heat wave pressure spin weight speed glass",
    "logic": "puzzle mathematician number probability dice chess paradox theorem prime game lottery coin geometry code",
    "trade": "trade tariff import export ship company market coffee sugar tea spice cotton oil port banana merchant",
    "routes": "road route railway silk spice canal caravan ship train tea amber trail highway expedition trader",
    "rivers": "river flood dam bridge waterfall canal lake delta water boat valley stream",
    "islands": "island volcano atoll lighthouse beach shipwreck lagoon reef castaway archipelago eruption sea",
    "climate": "climate ice glacier drought temperature carbon ocean forest storm volcano heat flood snow winter summer",
    "flags": "flag banner coat emblem star stripe colour country anthem",
    "tax": "tax duty toll customs revenue treasury window salt income levy smuggling",
    "fortune": "millionaire billionaire fortune richest auction diamond gold treasure heir sold bought palace yacht",
    "scam": "fraud scam hoax fake forged forgery counterfeit swindler impostor con cheated stolen thief heist bank",
    "brain": "brain memory sleep dream illusion eye pain fear smell taste psychology hearing neuron mind surgery",
    "weather": "storm tornado hurricane lightning rain snow fog hail wind thunder cloud weather blizzard flood rainbow",
    "wild": "shark whale elephant bird snake spider octopus fish wolf bear insect ant bee frog dog cat horse monkey lion turtle species animal",
    "sport": "football olympic runner athlete goal marathon tennis boxing basketball race swimmer record medal match goalkeeper team ball stadium",
    "home": "kitchen washing toilet refrigerator lamp bulb soap microwave oven vacuum toaster bed chair sofa iron towel furniture",
    "rail": "train railway locomotive station rail tram carriage tunnel steam conductor bridge subway platform",
    "ships": "ship boat titanic liner submarine sank cruise tanker captain crew vessel ferry lighthouse shipwreck iceberg anchor",
    "robots": "robot machine artificial automatic drone automaton computer arm intelligence android",
    "chips": "computer processor chip transistor memory nasa console calculator semiconductor silicon laptop",
    "medic": "doctor surgeon heart blood disease hospital vaccine bone operation patient virus medicine tooth surgery kidney transplant",
    "gadget": "phone camera watch calculator battery television radio printer cassette headphones laptop card console clock",
    "racing": "race racing car driver formula ferrari motorcycle lap prix championship rally horse tyre circuit",
    "tools": "tool knife hammer axe saw screw drill scissors nail rope glue tape bolt zipper needle blade",
    "ocean": "ocean sea whale shark fish coral submarine deep octopus squid shipwreck wave jellyfish diver seabed",
    "atom": "atom nuclear radioactive uranium reactor radiation metal element gold particle isotope physicist chemist bomb",
    "founder": "founder company invented inventor startup billionaire garage entrepreneur sold patent rejected bankruptcy",
    "coin": "coin bitcoin currency mint cryptocurrency gold silver banknote token money penny",
    "neural": "artificial intelligence computer chatbot algorithm neural robot chess software machine translation",
}
_BAD = re.compile(r"\b(rap(e|ed|ist)|murder\w*|genocide|suicid\w*|nazi\w*|holocaust|sexual\w*|porn\w*|massacre\w*|slave\w*|terroris\w*|paedophil\w*|lynch\w*)\b", re.I)
_DULL = re.compile(r"\b(songs?|album|single|episode|novel|novelist|opera|sitcom|soundtrack|lyrics|band|poet|poem|anime|VTuber|bishop|politician|senator|"
                   r"professor|composer|playwright|actress|footballer|theologian|mollusc|genus|cantata|hymn)\b")
_SPICY = re.compile(r"\b(only|never|despite|accidental\w*|survive\w*|mistake\w*|first|last|world's|more than|less than|fake|secret\w*|instead|because|exploded|"
                    r"stolen|lost|banned|refused|wrong|fell|cost|sold|without|even though|although|not)\b", re.I)
MONTHS = "January February March April May June July August September October November December".split()
STATE = {"running": "", "last": "", "error": ""}
_run_lock = threading.Lock()


def cfg():
    c = db.get_setting("idea_loop", {}) or {}
    return {**CFG, **(c if isinstance(c, dict) else {})}


def active(pid):
    """Kolobeh beží pre tento projekt (zapnutý a projekt patrí do skupiny Xplained)."""
    c = cfg()
    if not c["on"]:
        return False
    r = db.one("SELECT COALESCE(grp,'') g FROM projects WHERE id=?", (pid,))
    return bool(r) and r["g"] == c["group"]


def _t():
    db.run("""CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY AUTOINCREMENT, src TEXT, item TEXT DEFAULT '', text TEXT UNIQUE,
              url TEXT DEFAULT '', added TEXT DEFAULT (datetime('now','localtime')))""")
    db.run("CREATE TABLE IF NOT EXISTS facts_seen (project_id INTEGER, fact_id INTEGER, ts TEXT DEFAULT (datetime('now','localtime')), PRIMARY KEY(project_id, fact_id))")


# ---------- 1. zber (bez AI) ----------
def _api(**prm):
    from . import radar
    for n in range(4):   # 28.12.: Wikipédia pri rýchlom čítaní odmieta (429), stačí chvíľu počkať
        try:
            return radar._get("https://en.wikipedia.org/w/api.php", params={"format": "json", "formatversion": 2, "redirects": 1, **prm}).json()
        except Exception:
            if n == 3:
                raise
            time.sleep(5 * (n + 1))


def _wikitext(page):
    d = _api(action="parse", prop="wikitext", page=page)
    if d.get("error"):
        raise RuntimeError(f"Wikipédia: {page}: {d['error'].get('code')}")
    return d["parse"]["title"], d["parse"]["wikitext"]


def clean(s):
    """Text z wiki značiek."""
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"\{\{(?:nowrap|nobr|lang\|[a-z-]+)\|([^{}|]*)\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{(?:convert|cvt)\|([^{}|]*)\|([^{}|]*)[^{}]*\}\}", r"\1 \2", s, flags=re.I)
    for _ in range(4):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"''\([^)]*pictured[^)]*\)''|\([^)]*pictured[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\[\[(?:File|Image):(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", "", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"'{2,}", "", s))).strip()


def _save(src, pairs):
    """Uloží fakty naraz (jedným zápisom, aby výroba nečakala na databázu). Vráti počet nových."""
    rows = [(src, i, t.strip(), "https://en.wikipedia.org/wiki/" + i.replace(" ", "_") if i else "") for i, t in pairs
            if 30 <= len(t.strip()) <= 420 and not _BAD.search(t)]
    if not rows:
        return 0
    n = db.one("SELECT COUNT(*) n FROM facts")["n"]
    ph = ",".join(["(?,?,?,?)"] * 100)
    for k in range(0, len(rows), 100):
        part = rows[k:k + 100]
        db.run("INSERT OR IGNORE INTO facts(src,item,text,url) VALUES " + (ph if len(part) == 100 else ",".join(["(?,?,?,?)"] * len(part))), [x for r in part for x in r])
    return db.one("SELECT COUNT(*) n FROM facts")["n"] - n


def parse_dyk(w):
    out = []
    for line in w.split("\n"):
        m = re.match(r"^\*\s*\.\.\.\s*(that\b)?\s*(.+)$", line)
        if not m or not m.group(1):
            continue
        b = re.search(r"'''+[^\['\n]*\[\[([^\]|#]+)", line)
        out.append((b.group(1).strip() if b else "", re.sub(r"\?.*$", "", clean(m.group(2)))))
    return out


def parse_misconceptions(w):
    out = []
    for line in re.sub(r"<ref[^>]*/>|<ref.*?</ref>", "", w, flags=re.S).split("\n"):
        if re.match(r"^\*\s*[^*\s]", line) and len(line) > 60:
            links = re.findall(r"\[\[(?!File:|Image:)([^\]|#]+)", line)
            sent = re.split(r"(?<=[.!?])\s+(?=[A-Z])", clean(line.lstrip("* ")))
            t = ""
            for x in sent:
                if len(t) + len(x) > 400:
                    break
                t = (t + " " + x).strip()
            out.append((links[0].strip() if links else "", t))
    return out


def parse_unusual(w):
    return [(m.group(1).strip(), f"{m.group(1).strip()}: {clean(m.group(2))}")
            for m in re.finditer(r"'''+\"?\[\[([^\]|#]+)[^\n]*\n\|\s*([^\n]+)", w)]


def collect():
    """Raz denne: tento a minulý mesiac „Did you know“, k tomu jeden starší mesiac (až do 2006). Prvýkrát naraz posledné 3 roky a zoznamy."""
    _t()
    st = db.get_setting("idea_loop_state", {}) or {}
    done, new, errs = set(st.get("months", [])), 0, []
    now = dt.date.today()
    k = now.year * 12 + now.month - 1
    todo = [k, k - 1]
    old = [m for m in range(k - 2, 2006 * 12, -1) if m not in done]
    todo += old[:max(1, int(cfg()["months"]) - len(done))]   # čo sa minule nestiahlo, dobehne nabudúce
    for m in todo:
        page = f"Wikipedia:Did you know archive/{m // 12}/{MONTHS[m % 12]}"
        try:
            title, w = _wikitext(page)
            if title.endswith(MONTHS[m % 12]):   # aktuálny mesiac sa presmeruje na spoločnú stránku, tá sa berie len raz
                if m < k - 1:
                    done.add(m)
            new += _save("dyk", parse_dyk(w))
        except Exception as e:
            errs.append(str(e)[:120])
            if m < k - 1 and "missingtitle" in str(e):
                done.add(m)
        time.sleep(1)
    got = set(st.get("got", []))
    if len(got) < 2:
        for space, pre, fn, src in ((0, "List of common misconceptions about", parse_misconceptions, "myth"), (4, "Unusual articles/", parse_unusual, "odd")):
            if src in got:
                continue
            try:
                d = _api(action="query", list="allpages", apnamespace=space, apprefix=pre, aplimit=60, apfilterredir="nonredirects")
                for p in d["query"]["allpages"]:
                    if re.search(r"/(Removed|Categories|Lists|Other pages|Religion.*)$", p["title"]):
                        continue
                    new += _save(src, fn(_wikitext(p["title"])[1]))
                    time.sleep(1)
                got.add(src)
                st["got"] = sorted(got)
            except Exception as e:
                errs.append(str(e)[:120])
    st["months"], st["errors"] = sorted(done), errs[:5]
    db.set_setting("idea_loop_state", st)
    if errs and not new:
        raise RuntimeError("; ".join(errs[:3]))
    return {"new": new, "total": db.one("SELECT COUNT(*) n FROM facts")["n"], "errors": errs[:5]}


# ---------- čo z toho patrí na ktorý kanál (bez AI) ----------
def things(p):
    key = re.sub(r"\s*xplained\s*", "", (p.get("name") or "").lower()).strip()
    if key in THINGS:
        return THINGS[key].split()
    from . import radar
    return sorted({t for x in radar.keywords(p["id"]).values() if isinstance(x, (list, set, tuple)) for w in x for t in radar.normalize(str(w)) if len(t) > 3})[:30]


def _rx(words):
    return re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")(?:s|es)?\b", re.I) if words else None


def fact_score(rx, item, text):
    hit = {m.group(1).lower() for m in rx.finditer(text)}
    if not hit:
        return 0
    s = min(len(hit), 3) + (1.5 if rx.search(item or "") else 0) + (1 if re.search(r"\d", text) else 0)
    s += .7 * min(3, len(_SPICY.findall(text))) - (3 if _DULL.search(text) else 0) - (.5 if len(text) > 220 else 0)
    return s


def pick_facts(p, n=36, mark=True):
    _t()
    rx = _rx(things(p))
    if not rx:
        return []
    seen = {r["fact_id"] for r in db.q("SELECT fact_id FROM facts_seen WHERE project_id=?", (p["id"],))}
    sc = [(fact_score(rx, r["item"], r["text"]) + random.random(), r) for r in db.q("SELECT id, src, item, text, url FROM facts") if r["id"] not in seen]
    sc = sorted([x for x in sc if x[0] >= 2], key=lambda x: -x[0])
    out, items = [], set()
    for src, share in (("myth", n // 4), ("odd", n // 6), ("dyk", n)):   # z každého zdroja niečo
        for s, r in sc:
            if len(out) >= n or share <= 0:
                break
            if r["src"] == src and (r["item"] or r["text"]) not in items:
                items.add(r["item"] or r["text"])
                out.append(r)
                share -= 1
    if mark:
        for r in out:
            db.run("INSERT OR REPLACE INTO facts_seen(project_id,fact_id) VALUES(?,?)", (p["id"], r["id"]))
    return out


def related_facts(p, text, n=8):
    """Fakty k téme dlhého videa (pre jeho 3 krátke). Musia mať spoločnú konkrétnu vec z názvu."""
    _t()
    from . import radar
    words = [w for w in radar.normalize(text) if len(w) > 3 and not w.isdigit()]
    rx = _rx(sorted(set(words)))
    if not rx:
        return []
    sc = [(fact_score(rx, r["item"], r["text"]), r) for r in db.q("SELECT id, src, item, text, url FROM facts")]
    return [r for s, r in sorted(sc, key=lambda x: -x[0])[:n] if s >= 4]


def hits(p, n=10):
    """Videá konkurencie, ktoré mali niekoľkonásobok bežných pozretí ich kanála: vlastná konkurencia, k tomu krátke od konkurencie iných kanálov na našu tému."""
    from . import radar
    own = radar.proven(p["id"], "short", 12) + radar.proven(p["id"], "long", 20) + radar.outliers(p["id"])[:6]
    random.shuffle(own)
    rx, other = _rx(things(p)), []
    if rx:
        rows = db.q("""SELECT cp.id, cp.title, cp.views, cp.ratio_all, cp.ratio FROM comp_posts cp JOIN competitors c ON c.id=cp.competitor_id JOIN projects pr ON pr.id=c.project_id
                       WHERE c.project_id!=? AND COALESCE(pr.grp,'')=(SELECT COALESCE(grp,'') FROM projects WHERE id=?) AND cp.ratio_all>=3 AND cp.views>=100000
                       ORDER BY cp.ratio_all DESC LIMIT 2500""", (p["id"], p["id"]))
        other = [r for r in rows if rx.search(r["title"] or "")][:20]
        random.shuffle(other)
    out, seen = [], set()
    for r in own[:max(n // 2, n - len(other))] + other:
        if r["title"] not in seen and len(out) < n:
            seen.add(r["title"])
            out.append({"id": r["id"], "title": r["title"], "x": max(r.get("ratio_all") or 0, r.get("ratio") or 0), "views": r["views"]})
    return out


# ---------- 4. učenie (bez AI) ----------
def _own(days=60, pid=0):
    """Naše krátke zo skupiny so známym podielom divákov, ktorí ostali."""
    ago = (dt.datetime.now() - dt.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    return db.q(f"""SELECT v.title, i.id idea_id, i.hook, i.project_id, i.source_ref, i.source, MAX(ps.views) views, MAX(ps.stayed_pct) stayed
                   FROM post_stats ps JOIN posts p ON p.id=ps.post_id JOIN videos v ON v.id=p.video_id JOIN scripts s ON s.id=v.script_id
                   JOIN ideas i ON i.id=s.idea_id JOIN projects pr ON pr.id=v.project_id
                   WHERE ps.error='' AND ps.stayed_pct>0 AND ps.views>=30 AND p.scheduled_at>=? AND COALESCE(pr.grp,'')=? AND COALESCE(i.format,'short')!='long'
                   {'AND v.project_id=?' if pid else ''} GROUP BY v.id""", (ago, cfg()["group"], *((pid,) if pid else ())))


def winners(p, n=8):
    """Naše krátke, pri ktorých diváci ostali a mali najviac pozretí: vlastný kanál má prednosť, potom celá skupina."""
    rows = sorted([r for r in _own(45) if r["stayed"] >= 45 and r["views"] >= 900], key=lambda r: -r["views"])
    mine = [r for r in rows if r["project_id"] == p["id"]][:3]
    return mine + [r for r in rows if r not in mine][:n - len(mine)]


def _ref(r):
    try:
        return json.loads(r.get("source_ref") or "{}") or {}
    except Exception:
        return {}


def lessons(min_n=5):
    """Pri ktorom type prekvapenia a z ktorého zdroja diváci ostávajú (celá skupina, 90 dní). Kým je videí málo, prázdne."""
    out = {}
    for r in _own(90):
        ref = _ref(r)
        for k in ("twist", "kind"):
            if ref.get(k):
                out.setdefault((k, ref[k]), []).append(r)
    res = [{"by": k, "key": v, "n": len(a), "stayed": round(statistics.median(x["stayed"] for x in a), 1), "views": round(statistics.median(x["views"] for x in a)),
            "good": round(100 * sum(x["stayed"] >= 45 for x in a) / len(a))} for (k, v), a in out.items() if len(a) >= min_n]
    return sorted(res, key=lambda x: -x["stayed"])


def lessons_text():
    t = [x for x in lessons() if x["by"] == "twist"]
    if len(t) < 3:
        return ""
    f = lambda x: f'{x["key"]} ({x["stayed"]:.0f} % stayed, {x["n"]} videos)'
    return ("LEARNED FROM OUR OWN VIEWERS: twists that keep them: " + ", ".join(f(x) for x in t[:3]) + "; weakest: " + ", ".join(f(x) for x in t[-2:])
            + ". Use the strong ones for about 2 of 3 ideas, keep trying the others too.")


# ---------- 2. spojenie: krátke nápady zo skutočných vecí ----------
def candidates_prompt(p, fmt, n, facts, comp, qs, wins):
    from . import content
    prev = "; ".join(r["title"][:55] for r in db.q("SELECT title FROM ideas WHERE project_id=? AND status IN ('approved','scripted','done') ORDER BY id DESC LIMIT 60", (p["id"],)))
    L = lambda k, rows: "\n".join(f"{k}{i + 1}: {t}" for i, t in enumerate(rows)) or "none"
    what = ("long YouTube videos of 8-12 minutes: the topic must carry a whole story with several surprising steps" if fmt == "long"
            else "Shorts of 20-26 seconds: one single surprising thing")
    return f"""{content._ctx(p)}
You find video ideas in REAL things. Below is raw material. Make {n} ideas for this channel ({what}).

F = true facts (Wikipedia):
{L('F', [f['text'] for f in facts])}
K = other channels' videos that got many times their usual views (take the viewer's desire, never the title or story):
{L('K', [f'"{c["title"][:90]}" {c["x"]:.0f}x' for c in comp])}
Q = questions people type into Google:
{L('Q', [q['text'][:90] for q in qs])}
W = our own Shorts where viewers stayed (title, views). Make follow-ups: the SAME kind of surprise with ANOTHER famous thing, or another surprising true fact about the same thing:
{L('W', [f'"{w["title"][:70]}" {w["views"]}' for w in wins])}

TWISTS (every idea uses exactly one): {'; '.join(f'{k} = {v}' for k, v in TWISTS.items())}
{lessons_text()}
{content.IDEA_TEST}
Rules:
- Start from something a 12-year-old knows. When a fact is about an unknown person or place, lead with the famous thing it touches, or skip the fact.
- Every idea comes from one line above ("src"). At least a third from F and at least a quarter from W. Never invent or stretch a fact; a number only if you are sure of it.
- {n} really different things, no two about the same object. Nothing on sexual violence, massacres or living private people.
- If the channel's subject is abstract, tell it through an object you can hold or see.
Already made (never repeat or paraphrase): {prev or 'none'}
Return JSON, short texts only: {{"ideas":[{{"src":"F12","twist":"key","title":"40-60 characters, 'Thing: claim', no you/your","claim":"the whole idea in one spoken sentence, max 20 words",
"frame":"the very first picture, max 20 words, the famous thing with the surprise already happening, no text","wiki":"exact title of the English Wikipedia article where the claim can be checked"}}]}}"""


# ---------- 3. prísny výber naslepo ----------
def judge_prompt(items, k):
    from . import content
    return f"""You are a bored stranger with your thumb on the screen, not a reviewer. You swipe away 7 of 10 videos in the first second.
Below are {len(items)} video ideas from different people. Most of them are average. Be hard: you can only stop for a few.
{content.IDEA_TEST}
IDEAS:
{chr(10).join(f'{i + 1}. {t}' for i, t in enumerate(items))}

First answer the 4 questions for every idea. Then compare them with each other and order ALL idea numbers from the one you would surely watch to the end
to the one you would swipe away first. The first {k} are the only ones that get made.
Return JSON: {{"test":{{"1":[1,0,1,1]}},"order":[5,1]}}"""


def anchors(exclude=()):
    """Naše staré videá so známym výsledkom (najviac 4 dobré a 4 zlé), aby sa dalo overiť, či výber naslepo vie rozoznať dobré od zlého."""
    rows = [r for r in _own(60) if r["title"] not in exclude]
    good = [r for r in rows if r["stayed"] >= 48 and r["views"] >= 1500]
    bad = [r for r in rows if r["stayed"] <= 22 and r["views"] <= 300]
    if len(good) < 2 or len(bad) < 2:
        return [], []
    f = lambda r: f'{r["title"]}. {(r["hook"] or "")[:140]}'.strip()
    return [f(r) for r in random.sample(good, min(4, len(good)))], [f(r) for r in random.sample(bad, min(4, len(bad)))]


def judge(texts, keep, exclude=()):
    """Vráti poradie [index] nápadov, ktoré prešli, a správu o spoľahlivosti. Sudca nevie, ktoré nápady sú nové, ani čo si o nich myslel autor."""
    c, info = cfg(), {}
    # 28.12. merané na 3 × 40 našich videách: Sonnet spoznal dobré videá spoľahlivejšie než Haiku a stál rovnako (píše 4× menej)
    for model in [c["judge"] or "sonnet"] * 2:
        good, bad = anchors(exclude)   # druhý pokus má iné staré videá, inak by zopakoval tú istú chybu
        pool = [("new", i, t) for i, t in enumerate(texts)] + [("good", 0, t) for t in good] + [("bad", 0, t) for t in bad]
        random.shuffle(pool)
        d = ai.ask(judge_prompt([t for _, _, t in pool], keep + 2), "loop-judge", "cheap", use_cache=False, model=model)
        order = []
        for x in (d or {}).get("order", []):
            if str(x).isdigit() and 1 <= int(x) <= len(pool) and int(x) - 1 not in order:
                order.append(int(x) - 1)
        if len(order) < len(pool) * .7:
            info = {"ok": False, "why": "neúplné poradie"}
            continue
        order += [i for i in range(len(pool)) if i not in order]
        rank = {i: n for n, i in enumerate(order)}
        gi, bi = [i for i, x in enumerate(pool) if x[0] == "good"], [i for i, x in enumerate(pool) if x[0] == "bad"]
        right = sum(rank[g] < rank[b] for g in gi for b in bi)
        info = {"ok": not gi or right >= .6 * len(gi) * len(bi), "anchors": f"{right}/{len(gi) * len(bi)}", "model": model}
        if info["ok"]:
            floor = statistics.median([rank[b] for b in bi]) if bi else len(pool)
            passed = []
            for i in order:
                kind, idx, _ = pool[i]
                t = (d.get("test") or {}).get(str(i + 1))
                yes = sum(1 for x in t if x in (1, True, "1")) if isinstance(t, list) else 0
                if kind == "new" and rank[i] < floor and yes >= 3:
                    passed.append((idx, yes))
            return passed, info
    return [], info


# ---------- overenie tvrdenia v článku ----------
def article(title, claim, chars=2400):
    """Vety z článku Wikipédie, ktoré sa týkajú tvrdenia (bez AI)."""
    from . import radar
    if not title:
        return ""
    d = _api(action="query", prop="extracts", explaintext=1, titles=title)
    pg = (d.get("query", {}).get("pages") or [{}])[0]
    txt = pg.get("extract") or ""
    if not txt:
        return ""
    want = set(radar.stems(claim))
    nums = set(re.findall(r"\d[\d,.]*\d|\d", claim))
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", txt) if 25 < len(s.strip()) < 500]
    sc = sorted(range(len(sents)), key=lambda i: -(len(want & set(radar.stems(sents[i]))) + 2 * len(nums & set(re.findall(r"\d[\d,.]*\d|\d", sents[i]))) + (1 if i < 2 else 0)))
    keep, size = [], 0
    for i in sc[:20]:
        if size + len(sents[i]) > chars:
            break
        keep.append(i)
        size += len(sents[i])
    return " ".join(sents[i] for i in sorted(keep))


def _verdict(x):
    return str(x[-1] if isinstance(x, list) and x else x or "").strip().lower().startswith("ok")


def verify(rows):
    """Tvrdenia, ktoré prešli výberom, sa porovnajú so zdrojom. Čo zdroj vyvracia alebo o čom mlčí, sa neurobí."""
    for r in rows:
        try:
            r["src_text"] = article(r["wiki"], r["title"] + " " + r["claim"])
        except Exception:
            r["src_text"] = ""
        if r.get("fact"):
            r["src_text"] = (r["fact"]["text"] + ". " + r["src_text"]).strip()
    rows = [r for r in rows if len(r["src_text"]) > 60]
    if not rows:
        return []
    d = ai.ask("Check each claim against its source text. ok = the source supports the central fact (rounding, simpler words, a catchy tone and small commonly known details are fine). "
               "no = the source contradicts the central fact or never mentions it.\n"
               + "\n".join(f'{i + 1}. CLAIM: {r["title"]} - {r["claim"]}\nSOURCE: {r["src_text"]}' for i, r in enumerate(rows))
               + '\nFor each claim first copy the 3 to 10 source words that decide it (empty when there are none), then the verdict. Return JSON: {"1":["source words","ok|no"]}', "loop-facts", "cheap", model="sonnet")
    for i, r in enumerate(rows):
        r["ok"] = _verdict((d or {}).get(str(i + 1)))
    return [r for r in rows if r["ok"]]


# ---------- jedno kolo ----------
def round_(pid, fmt="short", save=True):
    """Jedno kolo pre jeden kanál: 2 až 3 malé volania AI. save=False = skúška, nič sa neuloží do výroby."""
    from . import content, inspire
    p = content._project(pid)
    c = cfg()
    facts, comp, wins = pick_facts(p, mark=save), hits(p), winners(p)
    try:
        qs = inspire.questions(pid, p["source_lang"], 6)
    except Exception:
        qs = []
    if len(facts) + len(wins) < 6:
        return {"made": [], "note": "málo podkladov"}
    d = ai.ask(candidates_prompt(p, fmt, int(c["candidates"]), facts, comp, qs, wins), "loop-ideas", "creative", use_cache=False)
    old = [r["title"] for r in db.q("SELECT title FROM ideas WHERE project_id=?", (pid,))]
    src = {"F": facts, "K": comp, "Q": qs, "W": wins}
    rows = []
    for i in (d or {}).get("ideas", []):
        m = re.match(r"([FKQW])(\d+)", str(i.get("src", "")))
        if not m or not i.get("title") or not i.get("claim") or not 1 <= int(m.group(2)) <= len(src[m.group(1)]) or content.title_seen(i["title"], old):
            continue
        old.append(i["title"])
        s = src[m.group(1)][int(m.group(2)) - 1]
        rows.append({"title": str(i["title"])[:120], "claim": str(i["claim"])[:300], "frame": str(i.get("frame") or "")[:400],
                     "twist": i.get("twist") if i.get("twist") in TWISTS else "", "kind": {"F": "fact", "K": "hit", "Q": "question", "W": "winner"}[m.group(1)],
                     "from": s.get("text") or s.get("title") or "", "fact": s if m.group(1) == "F" else None,
                     "wiki": str(i.get("wiki") or (s.get("item") if m.group(1) == "F" else "") or "")[:150]})
    if len(rows) < 6:
        return {"made": [], "note": "málo použiteľných nápadov", "candidates": len(rows)}
    keep = int(c["keep"])
    order, info = judge([f'{r["title"]}. {r["claim"]}' for r in rows], keep, {w["title"] for w in wins})
    top = []
    for idx, yes in order[:keep * 4]:
        rows[idx]["yes"] = yes
        top.append(rows[idx])
    good = verify(top)[:keep] if top else []
    made = []
    for r in good:
        ref = {"loop": 1, "twist": r["twist"], "kind": r["kind"], "from": r["from"][:200], "wiki": r["wiki"], "source": r["src_text"][:1800]}
        r["ref"] = ref
        if save:
            made.append(db.run("""INSERT INTO ideas(project_id,title,hook,angle,pillar,format,why,score,status,source,source_ref,first_frame)
                                  VALUES(?,?,?,?,'',?,?,9,'approved','loop',?,?)""",
                               (pid, r["title"], r["claim"], r["claim"], fmt, "Twist: " + TWISTS.get(r["twist"], ""), json.dumps(ref, ensure_ascii=False), r["frame"])))
    return {"made": made, "picked": [{k: r[k] for k in ("title", "claim", "frame", "twist", "kind", "from", "wiki")} for r in good], "candidates": len(rows),
            "passed": len(order), "judge": info, "refused": [{"title": r["title"], "claim": r["claim"], "wiki": r["wiki"], "source": r.get("src_text", "")[:500]} for r in top if not r.get("ok")], "all": [r["title"] for r in rows]}


def waiting(pid, fmt):
    return db.one("""SELECT COUNT(*) n FROM ideas i WHERE i.project_id=? AND i.source='loop' AND i.status='approved' AND COALESCE(i.format,'short')=?
                     AND NOT EXISTS (SELECT 1 FROM scripts s WHERE s.idea_id=i.id)""", (pid, fmt))["n"]


def ensure(pid, fmt):
    """Pred výberom nápadu: keď kanál nemá čakajúci nápad z kolobehu, spraví jedno kolo (najviac raz za 20 hodín). Nikdy nezastaví výrobu."""
    if not active(pid) or waiting(pid, fmt):
        return 0
    with _run_lock:
        key, now = f"{pid}:{fmt}", dt.datetime.now()
        last = db.get_setting("idea_loop_last", {}) or {}
        if waiting(pid, fmt) or last.get(key, "") > (now - dt.timedelta(hours=20)).strftime("%Y-%m-%d %H:%M"):
            return 0
        last[key] = now.strftime("%Y-%m-%d %H:%M")
        db.set_setting("idea_loop_last", last)
        STATE["running"] = key
        try:
            r = round_(pid, fmt)
            STATE.update(last=f"{last[key]} {key}: {len(r['made'])} z {r.get('candidates', 0)}", error="")
            return len(r["made"])
        except Exception as e:
            STATE["error"] = f"{key}: {e}"[:300]
            return 0
        finally:
            STATE["running"] = ""


# ---------- krátke z dlhého videa ----------
def teaser_picks(idea, src, p, n=3, avoid=()):
    """Lacné vymyslenie 14 jednovetových nápadov z dlhého videa a výber naslepo; celé scenáre sa potom píšu len pre víťazov.
    Prázdny zoznam = doterajší postup."""
    from . import content
    facts = related_facts(p, idea["title"], 8)
    wins = winners(p, 5)
    d = ai.ask(f"""{content._ctx(p)}
Find 14 different ideas for 25-second Shorts in this long video script. Each takes ONE small surprising part of its topic.
{('True extra facts on the same topic you may use too: ' + ' | '.join('F' + str(i + 1) + ': ' + f['text'] for i, f in enumerate(facts))) if facts else ''}
{('Our Shorts where viewers stayed (same kind of surprise works): ' + '; '.join(w['title'][:60] for w in wins)) if wins else ''}
TWISTS (each idea uses one): {'; '.join(f'{k} = {v}' for k, v in TWISTS.items())}
{lessons_text()}
{content.IDEA_TEST}
Lead with the most famous physical thing the part touches. Only facts from the script or from F. {('Already made, never repeat: ' + '; '.join(avoid)) if avoid else ''}
Return JSON, short texts only: {{"ideas":[{{"title":"40-60 characters, 'Thing: claim'","claim":"one spoken sentence, max 20 words","twist":"key","fact":"F2 or empty"}}]}}

SCRIPT:
{src['voiceover']}""", "loop-teasers", "creative")
    rows = [i for i in (d or {}).get("ideas", []) if i.get("title") and i.get("claim") and not content.title_seen(i["title"], list(avoid))]
    if len(rows) < n + 2:
        return []
    order, info = judge([f'{r["title"]}. {r["claim"]}' for r in rows], n, {w["title"] for w in wins})
    if not info.get("ok"):
        return []
    idx = [i for i, _ in order[:n]]
    if len(idx) < n:   # rytmus dlhé + 3 krátke ostáva: chýbajúce doplnia ďalšie nápady v pôvodnom poradí
        idx += [i for i in range(len(rows)) if i not in idx][:n - len(idx)]
    out = []
    for i in idx:
        r = rows[i]
        m = re.match(r"F(\d+)", str(r.get("fact") or ""))
        f = facts[int(m.group(1)) - 1] if m and 1 <= int(m.group(1)) <= len(facts) else None
        out.append({"title": r["title"], "claim": r["claim"], "twist": r.get("twist") if r.get("twist") in TWISTS else "", "fact": f["text"] if f else ""})
    return out


# ---------- skúška, či výber naslepo predpovedá skutočné výsledky ----------
def backtest(n=40, model="haiku", rounds=1):
    """Sudca zoradí naše staré krátke bez toho, aby videl čísla; porovná sa so skutočným podielom divákov, ktorí ostali."""
    rows = [r for r in _own(45) if r["views"] >= 60]
    out = []
    for _ in range(max(1, min(3, rounds))):
        s = random.sample(rows, min(n, len(rows)))
        d = ai.ask(judge_prompt([f'{r["title"]}. {(r["hook"] or "")[:140]}' for r in s], max(4, len(s) // 10)), "loop-judge-test", "cheap", use_cache=False, model=model)
        order = [int(x) - 1 for x in (d or {}).get("order", []) if str(x).isdigit() and 1 <= int(x) <= len(s)]
        order = list(dict.fromkeys(order))
        if len(order) < len(s) * .7:
            continue
        rk = lambda v: {i: k for k, i in enumerate(sorted(range(len(v)), key=lambda i: v[i]))}
        def rho(a, b):
            a, b, m = rk(a), rk(b), len(a)
            return round(1 - 6 * sum((a[i] - b[i]) ** 2 for i in range(m)) / (m * (m * m - 1)), 2)
        top, low = [s[i] for i in order[:len(order) // 4]], [s[i] for i in order[-(len(order) // 4):]]
        med = lambda a, k: round(statistics.median(x[k] for x in a), 1)
        out.append({"n": len(order), "rho_stayed": rho([-k for k in range(len(order))], [s[i]["stayed"] for i in order]),
                    "rho_views": rho([-k for k in range(len(order))], [s[i]["views"] for i in order]),
                    "top": [med(top, "stayed"), med(top, "views")], "low": [med(low, "stayed"), med(low, "views")]})
    return out


def status():
    _t()
    return {"cfg": cfg(), "state": STATE, "collected": {k: (len(v) if k == "months" else v) for k, v in (db.get_setting("idea_loop_state", {}) or {}).items()}, "facts": {r["src"]: r["n"] for r in db.q("SELECT src, COUNT(*) n FROM facts GROUP BY src")},
            "waiting": db.q("""SELECT project_id, format, COUNT(*) n FROM ideas i WHERE source='loop' AND status='approved'
                               AND NOT EXISTS (SELECT 1 FROM scripts s WHERE s.idea_id=i.id) GROUP BY project_id, format"""),
            "lessons": lessons(3), "ai": db.q("""SELECT purpose, model, COUNT(*) calls, SUM(input_tokens) inp, SUM(output_tokens) outp FROM ai_log
                                              WHERE purpose LIKE 'loop-%' AND ts>=datetime('now','localtime','-7 day') GROUP BY purpose, model""")}
